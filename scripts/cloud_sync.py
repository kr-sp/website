"""Hourly cloud sync of Khawla's live listings from the Property Finder Enterprise API.

Runs in GitHub Actions (no laptop needed). Reads PF_API_KEY / PF_API_SECRET from the
environment; never prints them. Updates data/listings.json and data/packs.json, adds
photo sheets for new listings to pk/, then the workflow runs scripts/build_pages.py.

Existing listings keep their public Property Finder id (matched by image folder,
row[13]); listings first seen here use the API listing id.
Set DRY=1 to only write a report to probe/sync_report.json.
"""
import os, re, io, json, datetime, urllib.request, urllib.error, concurrent.futures as cf

B = "https://atlas.propertyfinder.com/v1"
CDN = "https://static.shared.propertyfinder.bh/media/images/listing"
DRY = os.environ.get("DRY") == "1"
TODAY = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).date().isoformat()


def call(method, url, headers=None, body=None, tries=3):
    for i in range(tries):
        req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise SystemExit(f"API {method} {url.split('?')[0]} failed: HTTP {e.code}")
        except Exception:
            if i == tries - 1:
                raise


tok = call("POST", B + "/auth/token", {"Content-Type": "application/json"},
           json.dumps({"apiKey": os.environ["PF_API_KEY"], "apiSecret": os.environ["PF_API_SECRET"]}).encode())["accessToken"]
H = {"Authorization": "Bearer " + tok, "Accept": "application/json"}

live, page = [], 1
while True:
    j = call("GET", f"{B}/listings?page={page}&perPage=100&filter[state]=live", H)
    live += j["results"]
    if not j["pagination"].get("nextPage"):
        break
    page += 1
live = [l for l in live if l.get("portals", {}).get("propertyfinder", {}).get("isLive", True)]

LOCF = "data/pf_locations.json"
LOC = json.load(open(LOCF)) if os.path.exists(LOCF) else {}
for lid in {str(l["location"]["id"]) for l in live} - set(LOC):
    d = call("GET", f"{B}/locations?filter[id]={lid}", H)["data"]
    if d:
        tree = [n["name"] for n in d[0]["tree"]]
        LOC[lid] = [tree[-1], ", ".join(reversed(tree))]

D = json.load(open("data/listings.json"))
PK = json.load(open("data/packs.json"))
FEAT = set(json.load(open("data/featured.json")).get("ids", []))

# Listings that leave Property Finder stay on kr-sp.com for CLOSED_DAYS, marked Rented or Sold
# (data/closed.json). An agent can put one back live from the Agent Zone: its id is then in
# "keep" of team.kr-sp.com/pub/site.json, and the sync keeps it live like a featured listing.
CLOSEDF, KEEPF, CLOSED_DAYS = "data/closed.json", "data/keep.json", 30
CLOSED = json.load(open(CLOSEDF)) if os.path.exists(CLOSEDF) else {}
OLD_CLOSED = json.dumps(CLOSED, sort_keys=True)
KEEP = set(json.load(open(KEEPF))) if os.path.exists(KEEPF) else set()
try:
    _t = json.loads(urllib.request.urlopen(urllib.request.Request("https://team.kr-sp.com/pub/site.json", headers={"User-Agent": "kr-sp-sync"}), timeout=30).read())
    KEEP = {re.sub(r"^pf-", "", str(i)) for i in _t.get("keep", [])}
except Exception:
    pass  # Agent Zone unreachable: use the last list we saw
held = lambda r: r[0] in FEAT or str(r[0]) in KEEP or str(r[13]) in KEEP

slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower().replace("'", "").replace("/", "")).strip("-")
AMEN = {slug(n): i for i, n in enumerate(D["amen"])}
TYPES = {slug(t): t for t in {r[2] for r in D["rows"]}}
FURN = {"furnished": "YES", "semi-furnished": "PARTLY", "unfurnished": "NO"}


def yt(u):
    m = re.search(r"(?:youtu\.be/|v=|shorts/|embed/)([A-Za-z0-9_-]{11})", u or "")
    return m.group(1) if m else ""


def uuids(l):
    out = []
    for im in l.get("media", {}).get("images", []):
        u = (im.get("watermarked") or im.get("original") or {}).get("url", "")
        m = re.search(r"/listing/[^/]+/([^/?]+)", u)
        if not m:
            continue
        seg = m.group(1)
        if re.search(r"\.(jpe?g|png|webp)$", seg):
            seg = re.sub(r"\.(jpe?g|png|webp)$", "", seg)
        out.append(seg)
    return out


def row(l, rid, old=None):
    p = l["price"]; per = p.get("type", "")
    deal = "sell" if per == "sale" else per
    rent = deal != "sell"
    com = l.get("category") == "commercial"
    cat = (4 if rent else 3) if com else (2 if rent else 1)
    amt = (p.get("amounts") or {}).get(per) or (p.get("amounts") or {}).get("sale") or 0
    for a in l.get("amenities", []):
        if a not in AMEN:
            D["amen"].append(a.replace("-", " ").title()); AMEN[a] = len(D["amen"]) - 1
    lo = LOC.get(str(l["location"]["id"]), ["Bahrain", "Bahrain"])
    util = "notSelected" if not rent or "utilitiesInclusive" not in p else ("inclusive" if p["utilitiesInclusive"] else "exclusive")
    ims = uuids(l)
    def rooms(v, beds=False):
        v = str(v if v is not None else "").strip()
        if v == "" or (beds and com): return None
        return "7+" if v.isdigit() and int(v) >= 7 else v
    r = [rid, cat, TYPES.get(l.get("type", ""), l.get("type", "").replace("-", " ").title()), amt, deal,
         (l.get("title") or {}).get("en", ""), lo[0], lo[1], rooms(l.get("bedrooms"), True), rooms(l.get("bathrooms")),
         l.get("size") or 0, FURN.get(l.get("furnishingType", ""), ""), util, l["id"], ims[:3], len(ims),
         str((l.get("assignedTo") or {}).get("id", "")), yt((l.get("media", {}).get("videos") or {}).get("default")),
         (l.get("portals", {}).get("propertyfinder", {}).get("publishedAt") or l.get("createdAt", TODAY))[:10],
         [AMEN[a] for a in l.get("amenities", [])]]
    if old:  # keep public id, photos and first-listed date of rows we already have
        r[0], r[13], r[14], r[15], r[18] = old[0], old[13], old[14], old[15], old[18]
        if r[12] == "notSelected": r[12] = old[12]
        if old[8] is None: r[8] = None
        if old[9] is None: r[9] = None
        for i in (8, 9):
            if r[i] == "7+" and str(old[i]).isdigit() and int(old[i]) >= 7: r[i] = old[i]
    return r


byfolder = {c["row"][13]: c["row"] for c in CLOSED.values()}  # a closed listing that comes back keeps its page
byfolder.update({r[13]: r for r in D["rows"]})
livef = {l["id"] for l in live}
new, changed, rows = [], [], []
CMP = (1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 16, 17)
for l in live:
    old = byfolder.get(l["id"])
    r = row(l, l["id"], old)
    if old is None:
        new.append(r)
    else:
        diff = [i for i in CMP if r[i] != old[i]]
        if diff:
            changed.append([old[0], {i: [old[i], r[i]] for i in diff}])
        else:
            r = old
    rows.append(r)
gone = [r for r in D["rows"] if r[13] not in livef]
restored = [c for i, c in CLOSED.items() if held(c["row"]) and c["row"][13] not in livef]

# full listing details the cards don't carry: description, Arabic title, parking, floor, developer, status, etc.
DETF = "data/details.json"
OLD_DET = json.load(open(DETF)) if os.path.exists(DETF) else {}
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)


EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(\+?973[\s-]?)?\b((?:3\d|66)\d{2})[\s-]?(\d{4})\b")


def contacts(txt, ag):
    """Show the listing agent's own company email and correct number on our site."""
    a = D["agents"].get(str(ag), {})
    em, wa = a.get("em", ""), str(a.get("wa", ""))[-8:]
    if em:
        txt = EMAIL_RE.sub(lambda m: m.group(0) if m.group(0).lower().endswith("@kr-sp.com") else em, txt)
        txt = re.sub(re.escape(em) + r"\.+", em, txt)
    if len(wa) == 8:
        def ph(m):
            if m.group(2) + m.group(3) in {str(v.get("wa", ""))[-8:] for v in D["agents"].values()}: return m.group(0)
            return (m.group(1) or "") + wa[:4] + " " + wa[4:]
        txt = PHONE_RE.sub(ph, txt)
    return txt


def clean(txt, ag=None):
    if not txt: return ""
    if ag is not None: txt = contacts(str(txt), ag)
    lines = [URL_RE.sub("", ln).rstrip() for ln in str(txt).replace("\r", "").split("\n")]
    lines = [ln for ln in lines if not re.search(r"property\s*finder", ln, re.I)]
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out


def details(l):
    p = l.get("price") or {}
    v3 = (l.get("media", {}).get("videos") or {}).get("view360") or ""
    ag = (l.get("assignedTo") or {}).get("id", "")
    d = {"d": clean((l.get("description") or {}).get("en"), ag), "da": clean((l.get("description") or {}).get("ar"), ag),
         "ta": ((l.get("title") or {}).get("ar") or "").strip(), "pk": l.get("parkingSlots") or 0,
         "fl": l.get("floorNumber") or "", "nf": l.get("numberOfFloors") or 0, "dev": l.get("developer") or "",
         "ps": l.get("projectStatus") or "", "av": (l.get("availableFrom") or "")[:10], "age": l.get("age") or 0,
         "dp": p.get("downpayment") or 0, "my": p.get("numberOfMortgageYears") or 0, "chq": p.get("numberOfCheques") or 0,
         "v3": v3 if v3 and "propertyfinder" not in v3.lower() else ""}
    return {k: v for k, v in d.items() if v not in ("", 0, None)}


DET = {}
for l, r in zip(live, rows):
    DET[r[0]] = details(l)
for r in gone:
    if held(r) and r[0] in OLD_DET: DET[r[0]] = OLD_DET[r[0]]
for c in restored:
    if c.get("det"): DET[c["row"][0]] = c["det"]
det_changed = DET != OLD_DET
kept_feat = [r for r in gone if held(r)]
for r in gone:
    if not held(r): CLOSED[r[0]] = {"gone": TODAY, "row": r, "pk": PK.get(r[0]), "det": OLD_DET.get(r[0])}
for c in restored:
    CLOSED.pop(c["row"][0], None); PK[c["row"][0]] = c.get("pk") or {}
kept_feat += [c["row"] for c in restored]
for r in rows:  # back on Property Finder: photos come from its closed record
    if r[0] in CLOSED and r[0] not in PK: PK[r[0]] = CLOSED[r[0]].get("pk") or {}
cutoff = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=CLOSED_DAYS)).isoformat()
liveids = {r[0] for r in rows}
CLOSED = {i: c for i, c in CLOSED.items() if c["gone"] > cutoff and i not in liveids}
n_gone = sum(1 for r in gone if not held(r))
closed_changed = json.dumps(CLOSED, sort_keys=True) != OLD_CLOSED
report = {"details_changed": det_changed, "with_description": sum(1 for v in DET.values() if v.get("d")), "live": len(live), "new": [r[0] for r in new], "gone": [r[0] for r in gone],
          "changed": changed[:40], "changed_count": len(changed)}
if DRY:
    os.makedirs("probe", exist_ok=True)
    json.dump(report, open("probe/sync_report.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items()}))
    raise SystemExit(0)
json.dump(sorted(KEEP), open(KEEPF, "w"))
if closed_changed:
    json.dump(CLOSED, open(CLOSEDF, "w"), ensure_ascii=False, separators=(",", ":"))
if det_changed:
    json.dump(DET, open(DETF, "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(sorted(k for k, v in DET.items() if "off" in str(v.get("ps", "")).lower()), open("data/offplan.json", "w"))
if not (new or changed or gone or closed_changed):
    if det_changed and D.get("updated") == TODAY:
        open("probe_summary.txt", "w").write("listing descriptions and details updated"); raise SystemExit(0)
    if D.get("updated") == TODAY:
        print("no changes"); raise SystemExit(0)
    D["updated"] = TODAY  # daily "checked" stamp even when nothing changed
    json.dump(D, open("data/listings.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(LOC, open(LOCF, "w"), ensure_ascii=False, indent=0)
    open("probe_summary.txt", "w").write("no listing changes, date refreshed")
    raise SystemExit(0)

# photos for new listings -> new sheets appended to pk/
from PIL import Image, ImageOps


def fetch(job):
    rid, folder, k, u = job
    url = f"{CDN}/{folder}/{u}/668x452.jpg"
    for _ in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            im = Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((640, 480)); return (rid, k, im)
        except Exception:
            pass
    return (rid, k, None)


nums = lambda p: max([int(f[1:-4]) for f in os.listdir("pk") if f.startswith(p) and f.endswith(".jpg")] + [-1]) + 1


class Sheet:
    def __init__(s, pre, cw, ch, cols, rws, q):
        s.pre, s.cw, s.ch, s.cols, s.rows, s.q = pre, cw, ch, cols, rws, q; s.n = nums(pre); s.k = 0; s.im = None
    def add(s, im):
        if s.im is None: s.im = Image.new("RGB", (s.cw * s.cols, s.ch * s.rows), (12, 19, 48))
        x = (s.k % s.cols) * s.cw; y = (s.k // s.cols) * s.ch; s.im.paste(im, (x, y)); r = [f"{s.pre}{s.n}", x, y, im.width, im.height]
        s.k += 1
        if s.k == s.cols * s.rows: s.flush()
        return r
    def flush(s):
        if s.im is None: return
        used = (s.k + s.cols - 1) // s.cols
        s.im.crop((0, 0, s.im.width, used * s.ch)).save(f"pk/{s.pre}{s.n}.jpg", quality=s.q, progressive=True)
        s.n += 1; s.k = 0; s.im = None


if new:
    live_by = {l["id"]: l for l in live}
    jobs = [(r[0], r[13], k, u) for r in new for k, u in enumerate(uuids(live_by[r[13]]))]
    with cf.ThreadPoolExecutor(8) as ex:
        got = list(ex.map(fetch, jobs))
    T = Sheet("t", 480, 320, 6, 10, 74); G = Sheet("g", 640, 480, 4, 12, 72)
    for r in new:
        ims = [im for (rid, k, im) in sorted(got, key=lambda g: g[1]) if rid == r[0] and im is not None]
        e = {"t": None, "g": []}
        for k, im in enumerate(ims):
            e["g"].append(G.add(im))
            if k == 0: e["t"] = T.add(ImageOps.fit(im, (480, 320)))
        PK[r[0]] = e
        r[15] = len(ims) or r[15]
    T.flush(); G.flush()

for r in gone:
    if not held(r): PK.pop(r[0], None)
newids = {r[0] for r in new}
D["rows"] = sorted(new, key=lambda r: r[18], reverse=True) + [r for r in rows if r[0] not in newids] + kept_feat
for r in new:
    a = r[16]
    if a and a not in D["agents"]:
        l = next(x for x in live if x["id"] == r[13])
        D["agents"][a] = {"n": (l.get("assignedTo") or {}).get("name", ""), "sa": False}
D["updated"] = TODAY
json.dump(D, open("data/listings.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(PK, open("data/packs.json", "w"), separators=(",", ":"))
json.dump(LOC, open(LOCF, "w"), ensure_ascii=False, indent=0)
with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write(f"{len(new)} new, {n_gone} removed, {len(changed)} changed\n")
open("probe_summary.txt", "w").write(f"{len(new)} new, {n_gone} removed, {len(changed)} changed" + (f", {len(restored)} put back live" if restored else ""))
print(open("probe_summary.txt").read())
