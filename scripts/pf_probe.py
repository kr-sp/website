# Read-only probe of the Property Finder API: which fields the feed has. Never prints the key, secret or token, or contact details.
import os, json, urllib.request, collections
B = "https://atlas.propertyfinder.com/v1"
def call(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
tok = call("POST", B + "/auth/token", {"Content-Type": "application/json"},
           json.dumps({"apiKey": os.environ["PF_API_KEY"], "apiSecret": os.environ["PF_API_SECRET"]}).encode())["accessToken"]
H = {"Authorization": "Bearer " + tok, "Accept": "application/json"}
live, p = [], 1
while True:
    d = call("GET", f"{B}/listings?page={p}&perPage=100&filter[state]=live", H)
    live += d["results"]
    if p >= (d.get("pagination") or {}).get("totalPages", 1): break
    p += 1
cnt = collections.Counter()
def walk(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items(): walk(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        if x: cnt[path + "[]"] += 1
        for v in x[:1]: walk(v, path + "[]")
    elif x not in (None, "", 0, False):
        cnt[path] += 1
for l in live: walk(l)
SKIP = ("email", "phone", "mobile", "whatsapp", "contact")
def strip(x, k=""):
    if any(s in k.lower() for s in SKIP): return "<hidden>"
    if isinstance(x, dict): return {kk: strip(v, kk) for kk, v in x.items()}
    if isinstance(x, list): return [strip(v, k) for v in x[:2]]
    if isinstance(x, str) and len(x) > 400: return x[:400] + "..."
    return x
out = {"live": len(live), "fields_filled": dict(sorted(cnt.items())), "sample": strip(live[0]),
       "desc_samples": [{"id": l["id"], "desc": strip(l.get("description"))} for l in live[:3]]}
os.makedirs("probe", exist_ok=True)
json.dump(out, open("probe/result.json", "w"), indent=1, ensure_ascii=False)
