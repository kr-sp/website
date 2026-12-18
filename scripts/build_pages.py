#!/usr/bin/env python3
"""Build static, search-friendly pages for kr-sp.com from data/listings.json.

Creates (all regenerated from scratch on every run, so sold/removed listings disappear):
  property/<slug>-<id>/index.html   one page per listing
  rent/, buy/, commercial/          hub pages
  rent/<area>/, buy/<area>/         one page per area
  rent/<area>/<n>-bedroom/          rent pages per area and bedroom count (3+ listings)
  areas/index.html                  index of every area
  photos/<id>-<k>.jpg               up to 6 photos per listing, cropped from pk/ sheets
  sitemap.xml, llms.txt

Run from the repository root:  python3 scripts/build_pages.py
data/featured.json is read (featured listings are kept and badged) but never written.
"""
import json, os, re, shutil, html, datetime
from collections import Counter, defaultdict
from PIL import Image

SITE = "https://kr-sp.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
D = json.load(open("data/listings.json"))
PK = json.load(open("data/packs.json"))
try:
    FEAT = [str(i) for i in json.load(open("data/featured.json")).get("ids", [])]
except Exception:
    FEAT = []
AG = D["agents"]
AMEN = D.get("amen", [])
UPDATED = D.get("updated", datetime.date.today().isoformat())
WA = "97336634994"
GOLDEN = 130000

AR_AREA = {
    "Al Juffair": "الجفير", "Seef": "السيف", "The Lagoon": "اللاجون", "Bahrain Bay": "خليج البحرين",
    "Amwaj Avenue": "أمواج أفينيو", "Reef Island": "جزيرة الريف", "Hidd": "الحد",
    "Marassi Al Bahrain": "مراسي البحرين", "Amwaj Marina": "مارينا أمواج", "Adliya": "العدلية",
    "Water Garden City": "ووتر جاردن سيتي", "Sanabis": "السنابس", "Busaiteen": "البسيتين",
    "Breeze of Dilmunia": "بريز ديلمونيا", "Essence of Dilmunia": "إسنس ديلمونيا", "Mahooz": "الماحوز",
    "Manama Sea Front": "واجهة المنامة البحرية", "Al Naseem": "النسيم", "Arad": "عراد",
    "Canal View": "كانال فيو", "Amwaj Islands": "جزر أمواج", "Marassi Residences": "مراسي ريزيدنسز",
    "Karbabad": "كرباباد", "Muharraq": "المحرق", "Riffa Al Sharqi": "الرفاع الشرقي",
    "The Treasure": "ذا تريجر", "Amwaj Homes": "أمواج هومز", "Al Marsa Floating City": "المرسى المدينة العائمة",
    "Amwaj Beachfront": "واجهة أمواج البحرية", "Diyar Al Muharraq": "ديار المحرق", "Dilmunia Island": "جزيرة ديلمونيا",
    "Manama": "المنامة", "Riffa": "الرفاع",
}
AR_TYPE = {"Apartment": "شقة", "Villa": "فيلا", "Whole Building": "مبنى كامل", "Office Space": "مكتب", "Duplex": "دوبلكس"}
AR_TYPE_PL = {"Apartment": "شقق", "Villa": "فلل", "Whole Building": "مبانٍ", "Office Space": "مكاتب", "Duplex": "دوبلكس"}
FURN = {"YES": ("Furnished", "مفروشة"), "PARTLY": ("Semi-furnished", "شبه مفروشة"), "NO": ("Unfurnished", "غير مفروشة")}

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)
def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^al\s+", "", str(s).lower())).strip("-")
    return s or "bahrain"
def money(n): return f"{int(n):,}"

class L:  # one listing
    def __init__(s, r):
        s.id = str(r[0]); s.c = r[1]; s.t = r[2]; s.pr = r[3]; s.per = r[4]; s.ti = (r[5] or "").strip(" |")
        s.ln = r[6]; s.lf = r[7]; s.b = r[8]; s.ba = r[9]; s.sz = r[10]; s.f = r[11]; s.u = r[12]
        s.ag = str(r[16]); s.v = r[17]; s.dt = r[18]; s.am = [AMEN[i] for i in (r[19] or []) if i < len(AMEN)]
        parts = [p.strip() for p in (s.lf or "").split(",")]
        s.district = parts[1] if len(parts) >= 3 and parts[1] != s.ln else None
        s.rent = s.per in ("monthly", "yearly")
        s.commercial = s.c in (3, 4)
        s.ar_area = AR_AREA.get(s.ln, s.ln)
        n = len(PK.get(s.id, {}).get("g", []))
        s.nphotos = min(5, n) if n else (1 if PK.get(s.id, {}).get("t") else 0)
    @property
    def beds_en(s):
        if s.b == "studio": return "Studio"
        if not s.b: return ""
        return f"{s.b} Bed"
    @property
    def beds_ar(s):
        if s.b == "studio": return "استوديو"
        if not s.b: return ""
        return f"{s.b} غرف نوم" if s.b != "1" else "غرفة نوم واحدة"
    @property
    def deal_en(s): return "for Rent" if s.rent else "for Sale"
    @property
    def deal_ar(s): return "للإيجار" if s.rent else "للبيع"
    @property
    def type_en(s): return "Studio" if s.b == "studio" and s.t == "Apartment" else s.t
    @property
    def url(s):
        bits = [s.beds_en if s.b != "studio" else "", s.type_en, s.deal_en, "in", s.ln]
        return f"/property/{slug(' '.join(b for b in bits if b))}-{s.id}/"
    @property
    def price_en(s):
        p = f"BHD {money(s.pr)}"
        return p + (" / month" if s.per == "monthly" else " / year" if s.per == "yearly" else "")
    @property
    def price_ar(s):
        p = f"{money(s.pr)} د.ب"
        return p + (" شهرياً" if s.per == "monthly" else " سنوياً" if s.per == "yearly" else "")
    @property
    def h1(s):
        b = s.beds_en + " " if s.b and s.b != "studio" else ""
        return f"{b}{s.type_en} {s.deal_en} in {s.ln}, Bahrain"
    @property
    def h1_ar(s):
        t = "استوديو" if s.b == "studio" else AR_TYPE.get(s.t, s.t)
        b = f" {s.beds_ar}" if s.b and s.b != "studio" else ""
        return f"{t}{b} {s.deal_ar} في {s.ar_area}، البحرين"
    def photo(s, k=0): return f"/photos/{s.id}-{k}.jpg"

ALL = [L(r) for r in D["rows"]]
BYID = {x.id: x for x in ALL}

# ---------- photos ----------
def build_photos():
    os.makedirs("photos", exist_ok=True)
    want = set()
    sheets = {}
    def sheet(n):
        if n not in sheets: sheets[n] = Image.open(f"pk/{n}.jpg").convert("RGB")
        return sheets[n]
    for x in ALL:
        p = PK.get(x.id, {})
        cells = p.get("g") or ([p["t"]] if p.get("t") else [])
        for k, cell in enumerate(cells[:5]):
            fn = f"photos/{x.id}-{k}.jpg"; want.add(fn)
            if os.path.exists(fn): continue
            n, cx, cy, w, h = cell
            sheet(n).crop((cx, cy, cx + w, cy + h)).save(fn, quality=74, optimize=False, progressive=True)
    for f in os.listdir("photos"):
        if f"photos/{f}" not in want: os.remove(f"photos/{f}")

# ---------- layout ----------
CSS = "/assets/pages.css"
def page(path, title, desc, body, *, h1=None, ld=None, og_img="/img/bahrain_bay.jpg", crumbs=None):
    canon = SITE + path
    lds = "".join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in (ld or []))
    if crumbs:
        lds += '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(crumbs)]}, ensure_ascii=False) + "</script>"
    bc = ""
    if crumbs:
        bc = '<nav class="bc" aria-label="Breadcrumb">' + " › ".join(f'<a href="{u}">{e(n)}</a>' for n, u in crumbs[:-1]) + f" › <span>{e(crumbs[-1][0])}</span></nav>"
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{canon}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}{og_img}"><meta property="og:url" content="{canon}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/img/logo.png"><link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500;600&family=Montserrat:wght@400;500;600&family=Amiri:wght@400;700&display=swap">
<link rel="stylesheet" href="{CSS}"><script src="/assets/pages.js" defer></script>{lds}</head>
<body><header class="top"><a class="logos" href="/"><img src="/img/logo.png" alt="Khawla Real Estate" height="44"><img src="/img/sahala_logo.jpg" alt="Sahala Properties" height="44"></a>
<nav><a href="/rent/">Rent <span lang="ar">إيجار</span></a><a href="/buy/">Buy <span lang="ar">بيع</span></a><a href="/commercial/">Commercial</a><a href="/areas/">Areas <span lang="ar">المناطق</span></a><a href="/#contact">Contact</a></nav></header>
<main class="wrap">{bc}{f'<h1>{e(h1)}</h1>' if h1 else ''}{body}</main>
<footer class="foot"><div class="wrap"><p><b>Khawla Real Estate</b> · RERA licence B201804/0115 · since 1991 · <b>Sahala Properties &amp; Trading</b> · RERA PM202508/1158</p>
<p><a href="https://wa.me/{WA}">WhatsApp +973 3663 4994</a> · <a href="tel:+97313300603">+973 1330 0603</a> · <a href="mailto:info@kr-sp.com">info@kr-sp.com</a> · <a href="https://www.instagram.com/khawlarealestate/">Instagram</a> · <a href="https://www.tiktok.com/@khawla.real.estate">TikTok</a></p>
<p class="small">Listings updated {e(UPDATED)} from our Property Finder account. <a href="/">Back to the full search</a></p></div></footer></body></html>"""
    out = path.strip("/")
    os.makedirs(out, exist_ok=True) if out else None
    open(os.path.join(out, "index.html") if out else "index.html", "w").write(doc)
    return canon

def wa_link(x):
    a = AG.get(x.ag, {})
    msg = f"Hello, I'm interested in {x.h1} ({x.price_en}), ref {x.id}: {SITE}{x.url}"
    from urllib.parse import quote
    return f"https://wa.me/{a.get('wa') or WA}?text={quote(msg)}"

def card(x):
    feat = '<span class="b feat">★ Featured</span>' if x.id in FEAT else ""
    vid = '<span class="b vid">▶ Video</span>' if x.v else ""
    n = min(3, x.nphotos)
    img = "".join(f'<img src="{x.photo(k)}" alt="{e(x.h1)}{" photo " + str(k + 1) if k else ""}" loading="lazy" width="320" height="213"{"" if k == 0 else " hidden"}>' for k in range(n))
    nav = '<button type="button" class="sa l" aria-label="Previous photo">‹</button><button type="button" class="sa r" aria-label="Next photo">›</button><span class="dots">' + "<i></i>" * n + "</span>" if n > 1 else ""
    facts = " · ".join(f for f in [x.beds_en or "", f"{x.ba} bath" if x.ba else "", f"{x.sz} m²" if x.sz else "", FURN.get(x.f, ("", ""))[0]] if f)
    return f"""<article class="card"><div class="ph sl"><a href="{x.url}" tabindex="-1">{img}</a>{nav}{feat}{vid}</div><a href="{x.url}">
<div class="cb"><p class="pr">{e(x.price_en)}</p><h3>{e(x.h1)}</h3><p class="ar" lang="ar" dir="rtl">{e(x.h1_ar)}</p><p class="fx">{e(facts)}</p></div></a></article>"""

def grid(xs): return '<div class="grid">' + "".join(card(x) for x in xs) + "</div>"

def offer_ld(x):
    o = {"@context": "https://schema.org", "@type": "RealEstateListing", "name": x.h1, "url": SITE + x.url,
         "datePosted": x.dt, "image": [SITE + x.photo(k) for k in range(x.nphotos)],
         "offers": {"@type": "Offer", "price": x.pr, "priceCurrency": "BHD", "availability": "https://schema.org/InStock",
                    "businessFunction": "http://purl.org/goodrelations/v1#LeaseOut" if x.rent else "http://purl.org/goodrelations/v1#Sell",
                    "seller": {"@type": "RealEstateAgent", "name": "Khawla Real Estate", "url": SITE + "/"}},
         "about": {"@type": "Apartment" if x.t in ("Apartment", "Duplex") else "SingleFamilyResidence" if x.t == "Villa" else "Place",
                   "address": {"@type": "PostalAddress", "addressLocality": x.ln, "addressRegion": (x.lf or "").split(",")[-1].strip(), "addressCountry": "BH"}}}
    if x.sz: o["about"]["floorSize"] = {"@type": "QuantitativeValue", "value": x.sz, "unitCode": "MTK"}
    if x.b and x.b not in ("studio", "7+"): o["about"]["numberOfRooms"] = int(x.b)
    if x.ba: o["about"]["numberOfBathroomsTotal"] = x.ba
    if x.am: o["about"]["amenityFeature"] = [{"@type": "LocationFeatureSpecification", "name": a, "value": True} for a in x.am]
    return o

def deal_path(x): return "/commercial/" if x.commercial else ("/rent/" if x.rent else "/buy/")

# ---------- listing pages ----------
def build_listing(x):
    a = AG.get(x.ag, {})
    furn = FURN.get(x.f, ("", ""))
    facts = [("Price", x.price_en, "السعر", x.price_ar), ("Type", x.type_en, "النوع", AR_TYPE.get(x.t, x.t)),
             ("Bedrooms", "Studio" if x.b == "studio" else x.b, "غرف النوم", "استوديو" if x.b == "studio" else x.b),
             ("Bathrooms", x.ba, "الحمامات", x.ba), ("Size", f"{x.sz} m²" if x.sz else "", "المساحة", f"{x.sz} م²" if x.sz else ""),
             ("Furnishing", furn[0], "الأثاث", furn[1]), ("Location", x.lf, "الموقع", x.ar_area),
             ("Bills", "Included" if x.u == "inclusive" else "", "الفواتير", "شاملة" if x.u == "inclusive" else ""),
             ("Reference", x.id, "الرقم المرجعي", x.id), ("Listed", x.dt, "تاريخ الإعلان", x.dt)]
    rows = "".join(f"<tr><th>{k}</th><td>{e(v)}</td><td lang='ar' dir='rtl'>{e(av)}</td><th lang='ar' dir='rtl'>{ak}</th></tr>" for k, v, ak, av in facts if v)
    photos = "".join(f'<img src="{x.photo(k)}" alt="{e(x.h1)} photo {k+1}" loading="{"eager" if k == 0 else "lazy"}" width="640" height="480"{"" if k == 0 else " hidden"}>' for k in range(x.nphotos))
    if x.nphotos > 1:
        photos += '<button type="button" class="sa l" aria-label="Previous photo">‹</button><button type="button" class="sa r" aria-label="Next photo">›</button>' + f'<span class="cnt">1 / {x.nphotos}</span>'
    vframe = (f'<div class="vid"><iframe src="https://www.youtube-nocookie.com/embed/{e(x.v)}?rel=0&amp;modestbranding=1&amp;playsinline=1" title="Video tour of {e(x.h1)}" loading="lazy" '
              'allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>') if x.v else ""
    golden = ""
    if not x.rent and x.pr >= GOLDEN:
        golden = f'<p class="note">At BHD {money(x.pr)} this property is above the BD 130,000 property threshold for Bahrain Golden Residency (other conditions apply). <span lang="ar" dir="rtl">السعر أعلى من حد 130,000 دينار للإقامة الذهبية في البحرين (تطبق شروط أخرى).</span></p>'
    beds = x.beds_en.lower() + " " if x.b and x.b != "studio" else ""
    intro = (f"This {furn[0].lower() + ' ' if furn[0] else ''}{beds}{x.type_en.lower()} is {'available to rent' if x.rent else 'for sale'} in {x.ln}"
             f"{', ' + x.district if x.district else ''}, Bahrain, at {x.price_en}"
             f"{' with bills included' if x.u == 'inclusive' else ''}. {('It has ' + str(x.ba) + ' bathrooms') if x.ba else ''}"
             f"{(' and ' + str(x.sz) + ' m² of space') if x.sz else ''}{'.' if x.ba or x.sz else ''} Listed by {a.get('n', 'Khawla Real Estate')} of Khawla Real Estate, a RERA-licensed Bahrain brokerage.")
    intro_ar = (f"{x.h1_ar}، بسعر {x.price_ar}{' شامل الفواتير' if x.u == 'inclusive' else ''}. "
                f"{(str(x.sz) + ' متر مربع. ') if x.sz else ''}يعرضها {a.get('n', 'خولة للعقارات')} من خولة للعقارات، وسيط عقاري مرخص من مؤسسة التنظيم العقاري.")
    amen = ("<h2>Amenities <span lang='ar'>المرافق</span></h2><ul class='am'>" + "".join(f"<li>{e(m)}</li>" for m in x.am) + "</ul>") if x.am else ""
    video = ""
    similar = [y for y in ALL if y.id != x.id and y.ln == x.ln and y.rent == x.rent][:6]
    if len(similar) < 3: similar += [y for y in ALL if y.id != x.id and y.rent == x.rent and y.b == x.b and y not in similar][:6 - len(similar)]
    agent = f"""<aside class="agent"><img src="/{e(a.get('img', 'img/logo.png'))}" alt="{e(a.get('n', ''))}" width="72" height="72">
<div><b>{e(a.get('n', 'Khawla Real Estate'))}</b><br><small>Khawla Real Estate · RERA {e(a.get('lic', 'B201804/0115'))}</small></div>
<a class="btn wa" href="{wa_link(x)}" rel="noopener">WhatsApp {e(a.get('n', '').split(' ')[0])}</a>
<a class="btn o" href="/#p-{x.id}">All photos &amp; book a viewing</a></aside>"""
    dp = deal_path(x)
    crumbs = [("Home", "/"), ("Rent" if x.rent and not x.commercial else "Commercial" if x.commercial else "Buy", dp),
              (x.ln, f"{dp}{slug(x.ln)}/"), (x.h1, x.url)]
    title = f"{x.h1.replace(', Bahrain', '')} {x.price_en.replace(' / month', '/mo')} | Khawla"
    desc = f"{x.h1}: {x.price_en}{', ' + furn[0].lower() if furn[0] else ''}{', ' + str(x.sz) + ' m²' if x.sz else ''}. {x.ti[:80]}. WhatsApp the agent directly. Ref {x.id}."
    body = f"""<p class="ar h1ar" lang="ar" dir="rtl">{e(x.h1_ar)}</p><p class="pr big">{e(x.price_en)} <span lang="ar" dir="rtl">{e(x.price_ar)}</span></p>
{'<p class="feat-note">★ Featured property</p>' if x.id in FEAT else ''}
<div class="gal sl big">{photos}</div>{vframe}
<div class="two"><div><p class="lead">{e(x.ti)}</p><p>{e(intro)}</p><p lang="ar" dir="rtl">{e(intro_ar)}</p>{golden}{video}
<table class="facts">{rows}</table>{amen}</div>{agent}</div>
<h2>Similar properties <span lang="ar">عقارات مشابهة</span></h2>{grid(similar)}
<p><a href="{dp}{slug(x.ln)}/">See all {'rentals' if x.rent else 'properties for sale'} in {e(x.ln)} →</a></p>"""
    page(x.url, title, desc, body, h1=x.h1, ld=[offer_ld(x)], og_img=x.photo(0) if x.nphotos else "/img/bahrain_bay.jpg", crumbs=crumbs)
    return x.url

# ---------- area & hub pages ----------
def avg_table(xs):
    by = defaultdict(list)
    for x in xs:
        if x.per == "monthly": by[x.b or "-"].append(x.pr)
    order = ["studio", "1", "2", "3", "4", "5", "7+"]
    rows = "".join(f"<tr><td>{'Studio' if b == 'studio' else b + ' bedroom'}</td><td>{len(v)}</td><td>BHD {money(sorted(v)[len(v)//2])}</td><td>BHD {money(min(v))} – {money(max(v))}</td></tr>"
                   for b in order if (v := by.get(b)))
    if not rows: return ""
    return f"<h2>Rents in this area right now <span lang='ar'>الإيجارات الحالية</span></h2><table class='avg'><tr><th>Size</th><th>Listings</th><th>Typical (median) rent</th><th>Range per month</th></tr>{rows}</table><p class='small'>From Khawla's live listings on {e(UPDATED)}.</p>"

def build_area(deal, area, xs, sub=None):
    ar = AR_AREA.get(area, area)
    beds = None
    if sub:
        beds = sub
    types = Counter(x.t for x in xs)
    main_t = types.most_common(1)[0][0] if xs else "Apartment"
    share = types[main_t] / max(1, len(xs))
    noun = {"Apartment": "Flats", "Villa": "Villas", "Office Space": "Offices"}.get(main_t, "Properties") if share >= 0.7 else "Properties"
    if deal == "rent":
        bed_txt = ("Studio " if beds == "studio" else f"{beds} Bedroom ") if beds else ""
        h1 = f"{bed_txt}{noun if not beds else 'Flats'} for Rent in {area}, Bahrain"
        h1ar = f"{'استوديو' if beds == 'studio' else ''}{AR_TYPE_PL.get(main_t, 'عقارات') if beds != 'studio' else ''} للإيجار في {ar}" + (f" ({beds} غرف نوم)" if beds and beds != "studio" else "")
    elif deal == "buy":
        h1 = f"{'Apartments' if noun == 'Flats' else noun} for Sale in {area}, Bahrain"
        h1ar = f"{AR_TYPE_PL.get(main_t, 'عقارات')} للبيع في {ar}"
    else:
        h1 = f"Commercial Property in {area}, Bahrain"; h1ar = f"عقارات تجارية في {ar}"
    base = f"/{deal}/{slug(area)}/"
    path = base + (f"{'studio' if beds == 'studio' else beds + '-bedroom'}/" if beds else "")
    prices = [x.pr for x in xs]
    lead = (f"{len(xs)} {h1.split(' in ')[0].lower()} in {area} listed with Khawla Real Estate right now, from BHD {money(min(prices))}"
            f"{' a month' if deal == 'rent' else ''}. Every listing has photos, the price and a direct WhatsApp line to a RERA-licensed agent.")
    lead_ar = f"{len(xs)} عقار {'للإيجار' if deal == 'rent' else 'للبيع'} في {ar} لدى خولة للعقارات الآن، تبدأ من {money(min(prices))} د.ب. تواصل مباشرة مع الوسيط عبر واتساب."
    subs = ""
    if deal == "rent" and not beds:
        bc = Counter(x.b for x in xs if x.b)
        links = [f'<a href="{base}{"studio" if b == "studio" else b + "-bedroom"}/">{"Studios" if b == "studio" else b + " bedroom"} ({n})</a>' for b, n in sorted(bc.items(), key=lambda t: (t[0] != "studio", t[0])) if n >= 3]
        if links: subs = '<p class="chips">' + "".join(links) + "</p>"
    other = "buy" if deal == "rent" else "rent"
    cross = ""
    if any(y.ln == area and (y.rent if other == "rent" else (not y.rent and not y.commercial)) for y in ALL):
        cross = f'<p><a href="/{other}/{slug(area)}/">{"Properties for sale" if other == "buy" else "Rentals"} in {e(area)} →</a></p>'
    xs = sorted(xs, key=lambda x: (x.id not in FEAT, x.dt), reverse=False)
    xs = sorted(xs, key=lambda x: (x.id in FEAT, x.dt), reverse=True)
    body = f"""<p class="ar h1ar" lang="ar" dir="rtl">{e(h1ar)}</p><p class="lead">{e(lead)}</p><p lang="ar" dir="rtl">{e(lead_ar)}</p>{subs}
{avg_table(xs) if deal == 'rent' and not beds else ''}{grid(xs)}{cross}
<p><a class="btn wa" href="https://wa.me/{WA}?text={e('Hello Khawla, I am looking for a property in ' + area)}">Tell us what you need in {e(area)} on WhatsApp</a></p>"""
    hub = {"rent": "Rent", "buy": "Buy", "commercial": "Commercial"}[deal]
    crumbs = [("Home", "/"), (hub, f"/{deal}/"), (area, base)] + ([(h1, path)] if beds else [])
    ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": h1, "numberOfItems": len(xs),
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE + x.url} for i, x in enumerate(xs[:50])]}]
    title = f"{h1.replace(', Bahrain', '')}, Bahrain | Khawla"
    if len(title) > 62: title = f"{h1.replace(', Bahrain', '')} | Khawla"
    page(path, title, f"{lead} {lead_ar}"[:300], body, h1=h1, ld=ld, og_img=xs[0].photo(0) if xs and xs[0].nphotos else "/img/bahrain_bay.jpg", crumbs=crumbs)
    return path

def build_hub(deal, xs, groups):
    names = {"rent": ("Flats and Villas for Rent in Bahrain", "شقق وفلل للإيجار في البحرين"),
             "buy": ("Property for Sale in Bahrain", "عقارات للبيع في البحرين"),
             "commercial": ("Commercial Property for Rent and Sale in Bahrain", "مكاتب ومحلات وعقارات تجارية في البحرين")}
    h1, h1ar = names[deal]
    links = "".join(f'<li><a href="/{deal}/{slug(a)}/">{e(a)} <span lang="ar">{e(AR_AREA.get(a, ""))}</span></a> <small>{len(v)} listings</small></li>'
                    for a, v in sorted(groups.items(), key=lambda t: -len(t[1])))
    extra = ""
    if deal == "buy":
        extra = ("<h2>Buying in Bahrain as a foreigner <span lang='ar'>تملّك الأجانب</span></h2><p>Foreign buyers can own freehold property in Bahrain's designated freehold areas, which include Amwaj Islands, Reef Island, Bahrain Bay, Seef, Juffair and Diyar Al Muharraq. "
                 "Property worth BD 130,000 or more can also count toward Bahrain's Golden Residency (other conditions apply). Ask our agents which listings qualify.</p>")
    feat = [x for x in xs if x.id in FEAT]
    body = f"""<p class="ar h1ar" lang="ar" dir="rtl">{e(h1ar)}</p><p class="lead">{len(xs)} live listings across {len(groups)} areas, updated daily from Khawla's Property Finder account. Pick an area:</p>
<ul class="areas">{links}</ul>{extra}{('<h2>★ Featured</h2>' + grid(feat)) if feat else ''}<h2>Newest listings <span lang="ar">أحدث العقارات</span></h2>{grid(sorted(xs, key=lambda x: x.dt, reverse=True)[:24])}"""
    page(f"/{deal}/", f"{h1} | Khawla Real Estate"[:65], f"{h1}: {len(xs)} live listings with photos and prices in {', '.join(list(groups)[:6])}. {h1ar}.", body, h1=h1,
         crumbs=[("Home", "/"), (h1, f"/{deal}/")])
    return f"/{deal}/"

def build_areas_index(groups):
    rows = []
    for a in sorted({a for g in groups.values() for a in g}, key=lambda a: -sum(len(g.get(a, [])) for g in groups.values())):
        cells = " · ".join(f'<a href="/{d}/{slug(a)}/">{ {"rent": "Rent", "buy": "Buy", "commercial": "Commercial"}[d]} ({len(groups[d][a])})</a>' for d in ("rent", "buy", "commercial") if a in groups[d])
        rows.append(f"<li><b>{e(a)}</b> <span lang='ar'>{e(AR_AREA.get(a, ''))}</span><br>{cells}</li>")
    body = f"<p class='ar h1ar' lang='ar' dir='rtl'>المناطق في البحرين</p><p class='lead'>Every Bahrain area where Khawla has live listings today.</p><ul class='areas'>{''.join(rows)}</ul>"
    page("/areas/", "Bahrain Areas: Flats for Rent and Sale by Area | Khawla", "Browse flats and villas for rent and sale in Juffair, Seef, Amwaj, Reef Island, Bahrain Bay and more. المناطق في البحرين.", body,
         h1="Property in Bahrain by Area", crumbs=[("Home", "/"), ("Areas", "/areas/")])
    return "/areas/"

# ---------- llms.txt ----------
def build_llms(groups):
    rc = Counter(x.ln for x in ALL if x.rent and not x.commercial)
    med = lambda v: sorted(v)[len(v) // 2]
    jr = defaultdict(list)
    for x in ALL:
        if x.per == "monthly" and x.ln == "Al Juffair": jr[x.b].append(x.pr)
    jtxt = ", ".join(f"{'studio' if b == 'studio' else b + '-bed'} about BHD {money(med(v))}" for b, v in sorted(jr.items(), key=lambda t: str(t[0])) if b and len(v) >= 3)
    txt = f"""# Khawla Real Estate & Sahala Properties (kr-sp.com)

> Khawla Real Estate is a RERA-licensed real estate brokerage in the Kingdom of Bahrain (licence B201804/0115), led by Hind Alkawari, who has worked in Bahrain real estate since 1991. It lists apartments, villas, offices and shops for rent and for sale. Its sister company Sahala Properties & Trading W.L.L. (RERA PM202508/1158, CR 140450-1, founded 2020) manages more than 100 properties for owners: tenant finding, rent collection, bills, maintenance and monthly statements.

## Contact
- WhatsApp / mobile: +973 3663 4994
- Office: +973 1330 0603
- Email: info@kr-sp.com
- Address: Building 94, Road 17, Block 917, Riffa, Bahrain
- Instagram: @khawlarealestate (Khawla), @sahala.properties (Sahala); TikTok: @khawla.real.estate
- Property Finder: https://www.propertyfinder.bh/en/broker/khawla-real-estate-918

## Live listings ({len(ALL)} on {UPDATED}, updated daily)
- Rentals: {SITE}/rent/
- For sale: {SITE}/buy/
- Commercial: {SITE}/commercial/
- All areas: {SITE}/areas/
- Areas with the most rentals: {', '.join(f'{a} ({n})' for a, n in rc.most_common(8))}
{('- Typical monthly rents in Juffair right now: ' + jtxt) if jtxt else ''}

## Services
- Leasing and sales brokerage across Bahrain, including Juffair, Seef, Amwaj Islands, Reef Island, Bahrain Bay, The Lagoon, Marassi Al Bahrain and Hidd.
- Government transactions related to leases and sales.
- Property management for owners (Sahala): {SITE}/#sahala
- Every listing names its agent and has a direct WhatsApp contact.

## Agents
""" + "\n".join(f"- {a['n']}, RERA {a.get('lic', '')}" for a in AG.values()) + f"""

## Facts people ask
- Bahrain Golden Residency through property: the minimum property value is BD 130,000 (other conditions apply).
- Foreigners can buy freehold property in Bahrain's designated freehold areas.
- Khawla is licensed by Bahrain's Real Estate Regulatory Authority (RERA), licence B201804/0115.
"""
    open("llms.txt", "w").write(txt)

def build_sitemap(urls):
    today = datetime.date.today().isoformat()
    items = "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>{p}</priority></url>\n" for u, p in urls)
    open("sitemap.xml", "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}</urlset>\n')

def main():
    for d in ("property", "rent", "buy", "commercial", "areas"):
        shutil.rmtree(d, ignore_errors=True)
    build_photos()
    urls = [("/", "1.0")]
    groups = {"rent": defaultdict(list), "buy": defaultdict(list), "commercial": defaultdict(list)}
    for x in ALL:
        urls.append((build_listing(x), "0.6"))
        deal = "commercial" if x.commercial else ("rent" if x.rent else "buy")
        groups[deal][x.ln].append(x)
        if x.district and x.district not in ("Manama", "Riffa"):
            groups[deal][x.district].append(x)
    for deal, g in groups.items():
        if not g: continue
        xs = [x for x in ALL if ("commercial" if x.commercial else ("rent" if x.rent else "buy")) == deal]
        urls.append((build_hub(deal, xs, g), "0.9"))
        for area, ys in g.items():
            urls.append((build_area(deal, area, ys), "0.8"))
            if deal == "rent":
                for b, n in Counter(y.b for y in ys if y.b).items():
                    if n >= 3:
                        urls.append((build_area(deal, area, [y for y in ys if y.b == b], sub=b), "0.7"))
    urls.append((build_areas_index(groups), "0.8"))
    build_sitemap(urls)
    json.dump({x.id: x.url for x in ALL}, open("data/urls.json", "w"), separators=(",", ":"))
    build_llms(groups)
    print(f"{len(ALL)} listings, {len(urls)} pages, {len(os.listdir('photos'))} photos")

if __name__ == "__main__":
    main()
