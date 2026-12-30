#!/usr/bin/env python3
"""Build static, search-friendly pages for kr-sp.com from data/listings.json.

Creates (all regenerated from scratch on every run, so sold/removed listings disappear):
  property/<slug>-<id>/index.html   one page per listing
  rent/, buy/, commercial/          hub pages
  rent/<area>/, buy/<area>/         one page per area
  rent/<area>/<n>-bedroom/          rent pages per area and bedroom count (3+ listings)
  sell/, faq/                       owner page and FAQ (FAQPage schema)
  areas/index.html                  index of every area
  photos/<id>-<k>.jpg               up to 6 photos per listing, cropped from pk/ sheets
  sitemap.xml, llms.txt

Run from the repository root:  python3 scripts/build_pages.py
data/featured.json is read (featured listings are kept and badged) but never written.
"""
import json, os, re, shutil, html, datetime
from collections import Counter, defaultdict
from PIL import Image
from urllib.parse import quote

SITE = "https://kr-sp.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
D = json.load(open("data/listings.json"))
PK = json.load(open("data/packs.json"))
DET = json.load(open("data/details.json")) if os.path.exists("data/details.json") else {}
try:
    FEAT = [str(i) for i in json.load(open("data/featured.json")).get("ids", [])]
except Exception:
    FEAT = []
AG = D["agents"]
AMEN = D.get("amen", [])
GUIDES = json.load(open("data/area_guides.json")) if os.path.exists("data/area_guides.json") else {}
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
AR_AREA.update({"Capital Governorate": "محافظة العاصمة", "Muharraq Governorate": "محافظة المحرق", "Northern Governorate": "المحافظة الشمالية", "Southern Governorate": "المحافظة الجنوبية"})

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
        s.det = DET.get(s.id, {})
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

# Listings that left Property Finder in the last 30 days (scripts/cloud_sync.py keeps them in
# data/closed.json): their page stays, marked Rented or Sold, with similar homes and the agent.
# They are left out of hubs, area pages, counts, the sitemap and the home page.
CLOSED = {}
for _i, _c in (json.load(open("data/closed.json")) if os.path.exists("data/closed.json") else {}).items():
    if _i in BYID: continue
    if _c.get("pk"): PK[_i] = _c["pk"]
    if _c.get("det"): DET[_i] = _c["det"]
    _x = L(_c["row"]); _x.gone = _c["gone"]; CLOSED[_i] = _x
# Often the same home is re-posted on Property Finder under a new reference. Then the old page
# is not Rented/Sold: it sends visitors (and Google) to the new listing instead.
_spec = lambda x: (x.ln, x.t, x.pr, x.per, x.b, x.sz)
_live = {}
for _x in ALL: _live.setdefault(_spec(_x), _x)
MOVED = {i: _live[_spec(x)] for i, x in CLOSED.items() if _spec(x) in _live}
CLOSED_ALL = dict(CLOSED)
for _i in MOVED: CLOSED.pop(_i)

# ---------- photos ----------
def build_photos():
    os.makedirs("photos", exist_ok=True)
    want = set()
    sheets = {}
    def sheet(n):
        if n not in sheets: sheets[n] = Image.open(f"pk/{n}.jpg").convert("RGB")
        return sheets[n]
    for x in ALL + list(CLOSED.values()):
        p = PK.get(x.id, {})
        cells = p.get("g") or ([p["t"]] if p.get("t") else [])
        for k, cell in enumerate(cells[:5]):
            fn = f"photos/{x.id}-{k}.jpg"; want.add(fn)
            if os.path.exists(fn): continue
            n, cx, cy, w, h = cell
            sheet(n).crop((cx, cy, cx + w, cy + h)).save(fn, quality=74, optimize=False, progressive=True)
    for f in os.listdir("photos"):
        if f"photos/{f}" not in want: os.remove(f"photos/{f}")

# ---------- language ----------
LANG = "en"
def AR(): return LANG == "ar"
def t(en, ar): return ar if AR() else en
def P(path): return ("/ar" + path) if AR() else path
AR_AMEN = {"Balcony": "شرفة", "Barbecue Area": "منطقة شواء", "Built in Wardrobes": "خزائن مدمجة", "Central A/C": "تكييف مركزي",
    "Covered Parking": "موقف مغطى", "Private Gym": "نادٍ رياضي خاص", "Private Jacuzzi": "جاكوزي خاص", "Kitchen Appliances": "أجهزة مطبخ",
    "Pets Allowed": "يسمح بالحيوانات الأليفة", "Shared Pool": "مسبح مشترك", "View of Water": "إطلالة على الماء", "Security": "أمن وحراسة",
    "Shared Gym": "نادٍ رياضي مشترك", "Children's Pool": "مسبح أطفال", "Children's Play Area": "منطقة ألعاب أطفال", "Lobby in Building": "ردهة استقبال",
    "Walk-in Closet": "غرفة ملابس", "Shared Spa": "سبا مشترك", "Maids Room": "غرفة خادمة", "Study": "غرفة مكتب", "Concierge": "خدمة الكونسيرج",
    "View of Landmark": "إطلالة على معلم", "Maid Service": "خدمة تنظيف", "Private Garden": "حديقة خاصة", "Private Pool": "مسبح خاص"}
def amen_t(a): return AR_AMEN.get(a, a) if AR() else a
def area_t(a): return AR_AREA.get(a, a) if AR() else a
def guide(area):
    g = GUIDES.get(area)
    if g and g.get("same_as"): return GUIDES.get(g["same_as"]), g["same_as"]
    return g, area

# ---------- layout ----------
CSS = "/assets/pages.css"
TOP_AREAS = ["Al Juffair", "Seef", "Amwaj Islands", "Reef Island", "Bahrain Bay", "Marassi Al Bahrain", "Hidd", "Adliya", "Diyar Al Muharraq", "Sanabis", "Busaiteen", "Water Garden City"]
def first_look():
    opts = "".join(f'<option value="{e(a)}">{e(area_t(a))}</option>' for a in TOP_AREAS)
    return f"""<section class="fl" id="first-look"><h2>{t("★ First Look: see new flats before anyone else", "★ أول نظرة: شاهد العقارات الجديدة قبل الجميع")}</h2>
<p>{t("Tell us what you want. When a matching home comes in, we send it to you on WhatsApp first, before it goes online.", "أخبرنا بما تبحث عنه، وعندما يتوفر عقار مناسب نرسله لك عبر واتساب أولاً قبل نشره.")}</p>
<form class="flf" data-wa="{WA}" data-lang="{LANG}">
<label>{t("Looking to", "أبحث عن")}<select name="deal"><option value="rent">{t("Rent", "إيجار")}</option><option value="buy">{t("Buy", "شراء")}</option></select></label>
<label>{t("Area", "المنطقة")}<select name="area"><option value="">{t("Any area", "أي منطقة")}</option>{opts}</select></label>
<label>{t("Bedrooms", "غرف النوم")}<select name="beds"><option value="">{t("Any", "أي عدد")}</option><option value="Studio">{t("Studio", "استوديو")}</option><option>1</option><option>2</option><option>3</option><option value="4+">4+</option></select></label>
<label>{t("Budget (BHD)", "الميزانية (د.ب)")}<input name="budget" inputmode="numeric" placeholder="{t("e.g. 600 a month", "مثال: 600 شهرياً")}"></label>
<label>{t("Your name", "اسمك")}<input name="name" autocomplete="name"></label>
<button class="btn wa" type="submit">{t("Send on WhatsApp", "أرسل عبر واتساب")}</button></form></section>"""

def page(path, title, desc, body, *, h1=None, ld=None, og_img="/img/bahrain_bay.jpg", crumbs=None, alt=True):
    me = P(path); canon = SITE + me
    lds = "".join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in (ld or []))
    if crumbs:
        lds += '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + P(u)} for i, (n, u) in enumerate(crumbs)]}, ensure_ascii=False) + "</script>"
    bc = ""
    if crumbs:
        pu = crumbs[-2][1] if len(crumbs) > 1 else "/"
        pu = P(pu) if pu != "/" else ("/?lang=ar" if AR() else "/")
        bk = (f'<a class="bk" href="{pu}" onclick="if(document.referrer.indexOf(location.host)>-1&&history.length>1){{history.back();return false}}">'
              + t("‹ Back", "› رجوع") + '</a>')
        bc = '<nav class="bc" aria-label="Breadcrumb">' + bk + " › ".join(f'<a href="{P(u) if u != "/" else ("/?lang=ar" if AR() else "/")}">{e(n)}</a>' for n, u in crumbs[:-1]) + f" › <span>{e(crumbs[-1][0])}</span></nav>"
    hl = f'<link rel="alternate" hreflang="en" href="{SITE}{path}"><link rel="alternate" hreflang="ar" href="{SITE}/ar{path}"><link rel="alternate" hreflang="x-default" href="{SITE}{path}">' if alt else ""
    sec = 'm' if me.strip('/').split('/')[-2:-1]==['market'] or me.rstrip('/').endswith('market') else ('a' if '/agents' in me else 'l')
    on = lambda k: ' class="on" aria-current="page"' if k == sec else ''
    sw = f'<a class="lang" href="{path if AR() else "/ar" + path}" hreflang="{"en" if AR() else "ar"}">{"English" if AR() else "العربية"}</a>'
    home = "/"
    doc = f"""<!DOCTYPE html>
<html lang="{LANG}" dir="{"rtl" if AR() else "ltr"}"{' style="color-scheme:light"' if sec == "m" else ""}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{canon}">{hl}
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}{og_img}"><meta property="og:url" content="{canon}"><meta property="og:locale" content="{"ar_BH" if AR() else "en_BH"}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/img/logo.png"><link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500;600&family=Montserrat:wght@400;500;600&family=Amiri:wght@400;700&display=swap">
<link rel="stylesheet" href="{CSS}?v=20261227m"><script src="/assets/pages.js?v=20261220y" defer></script><script src="/assets/track.js" defer></script>{lds}</head>
<body><header class="top"><div class="hw"><span class="logos"><a href="/#listings" title="Khawla Real Estate"><img class="lk" src="/img/logo.png" alt="Khawla Real Estate" height="50"></a><a href="/#sahala" title="Sahala Properties – Property Management"><img class="ls" src="/img/sahala_logo.jpg" alt="Sahala Properties" height="56"></a></span><nav aria-label="Main"><a class="home" href="{"/?lang=ar" if AR() else "/"}" title="{t("Home","الرئيسية")}" aria-label="{t("Home","الرئيسية")}"><svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M3 11 12 3l9 8M6 9.5V20h12V9.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a><a href="/#listings"{on("l")}>{t("Listings", "العقارات")}</a><a href="/#agents"{on("a")}>{t("Agents", "الوسطاء")}</a><a href="/#sahala">{t("Property Management", "إدارة العقارات")}</a><a href="/#interior">{t("Interior Design", "التصميم الداخلي")}</a><a href="{P('/market/')}"{on("m")}>{t("Market Report", "تقرير السوق")}</a><a href="/#about">{t("About Us", "من نحن")}</a><a href="/#contact">{t("Contact", "تواصل معنا")}</a></nav>{sw}</div></header>
<main class="wrap">{bc}{f'<h1>{e(h1)}</h1>' if h1 else ''}{body}{first_look()}</main>
<footer class="foot"><div class="wrap"><div class="fgrid"><div class="fco"><div class="fh"><img src="/img/logo.png" alt="" width="56" height="40"><div><b>{t("Khawla Real Estate", "خولة للعقارات")}</b><small>{t("Leasing and sales brokerage since 1991", "وساطة عقارية للتأجير والبيع منذ 1991")}</small></div></div><p class="lic">{t("CR No.", "سجل تجاري رقم")} <span dir="ltr">25342-1</span> · {t("RERA Licence", "ترخيص RERA")} <span dir="ltr">B201804/0115</span></p><p class="soc"><a href="https://www.instagram.com/khawlarealestate/" aria-label="Instagram"><svg viewBox="0 0 24 24" class="ln"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".9" fill="currentColor"/></svg></a><a href="https://www.tiktok.com/@khawla.real.estate" aria-label="TikTok"><svg viewBox="0 0 24 24" class="ff"><path d="M16.6 2h-3.3v13.4a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .8.1V9.2a6.3 6.3 0 1 0 5.4 6.2V8.6a8 8 0 0 0 4.7 1.5V6.8a4.7 4.7 0 0 1-4.7-4.8z"/></svg></a><a href="https://youtube.com/@khawlaRealEstate" target="_blank" rel="noopener" aria-label="YouTube"><svg viewBox="0 0 24 24" class="ff"><path fill-rule="evenodd" d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2C2 8.8 2 12 2 12s0 3.2.4 4.8a2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8c.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8zM10 15V9l5.2 3z"/></svg></a><a href="mailto:info@kr-sp.com" aria-label="Email"><svg viewBox="0 0 24 24" class="ln"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg></a></p></div><div class="fco"><div class="fh"><img src="/img/sahala_logo.jpg" alt="" width="40" height="40"><div><b>{t("Sahala Properties and Trading", "سهالة للعقارات والتجارة")}</b><small>{t("Property management for owners", "إدارة العقارات للملاك")}</small></div></div><p class="lic">{t("CR No.", "سجل تجاري رقم")} <span dir="ltr">140450-1</span> · {t("RERA Licence", "ترخيص RERA")} <span dir="ltr">PM202508/1158</span></p><p class="soc"><a href="https://www.instagram.com/sahala.properties/" aria-label="Instagram"><svg viewBox="0 0 24 24" class="ln"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".9" fill="currentColor"/></svg></a><a href="mailto:info@kr-sp.com" aria-label="Email"><svg viewBox="0 0 24 24" class="ln"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg></a><a href="https://share.google/VI4ZS7LJcAa7OVO7i" target="_blank" rel="noopener" aria-label="Map"><svg viewBox="0 0 24 24" class="ln"><path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/></svg></a></p></div></div><nav class="fnav"><a href="{P('/market/')}">{t("Market report", "تقرير السوق")}</a><a href="{P('/rent/')}">{t("Flats for rent", "شقق للإيجار")}</a><a href="{P('/buy/')}">{t("Property for sale", "عقارات للبيع")}</a><a href="{P('/commercial/')}">{t("Commercial", "تجاري")}</a><a href="{P('/areas/')}">{t("Area guides", "أدلة المناطق")}</a><a href="{P('/sell/')}">{t("Sell or rent out your property", "بيع أو تأجير عقارك")}</a><a href="{P('/faq/')}">{t("FAQ", "أسئلة شائعة")}</a></nav><div class="fbtn"><a class="fwa" href="https://wa.me/{WA}" aria-label="WhatsApp" title="WhatsApp"><svg viewBox="0 0 24 24" class="ff"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.5-3.9-4.7-4.1-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.3.5-.4.4c-.1.1-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.7-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.2z"/></svg></a><a class="fb" href="tel:+97336634994"><svg viewBox="0 0 24 24" class="ln"><path d="M5 3h3l2 5-2.5 1.5a11 11 0 0 0 5 5L14 12l5 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/></svg><span>{t("Mobile", "الجوال")} <span dir="ltr">+973 3663 4994</span></span></a><a class="fb" href="tel:+97313300603"><svg viewBox="0 0 24 24" class="ln"><path d="M5 3h3l2 5-2.5 1.5a11 11 0 0 0 5 5L14 12l5 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/></svg><span>{t("Office", "المكتب")} <span dir="ltr">+973 1330 0603</span></span></a></div><p class="fcopy">© {(datetime.datetime.utcnow() + datetime.timedelta(hours=3)).year} {t("Khawla Real Estate · Sahala Properties and Trading", "خولة للعقارات · سهالة للعقارات والتجارة")} · {t("Listings updated", "آخر تحديث للعقارات")} <span dir="ltr">{e(UPDATED)}</span></p></div></footer></body></html>"""
    if AR(): doc = doc.replace('href="/#', 'href="/?lang=ar#').replace('<a href="/">', '<a href="/?lang=ar">')
    out = me.strip("/")
    if out: os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html") if out else "index.html", "w").write(doc)
    return me

def H1(x): return x.h1_ar if AR() else x.h1
def H1o(x): return x.h1 if AR() else x.h1_ar
def PRICE(x): return x.price_ar if AR() else x.price_en

def enq_msg(x):
    return t(f"Hello, I'm interested in {x.h1} ({x.price_en}).\nRef: {x.id}\nLink: {SITE}{x.url}\nMy name: ",
             f"مرحباً، أنا مهتم بـ {x.h1_ar} ({x.price_ar}).\nالرقم المرجعي: {x.id}\nالرابط: {SITE}/ar{x.url}\nاسمي: ")

def wa_link(x):
    a = AG.get(x.ag, {})
    msg = enq_msg(x)
    return f"https://wa.me/{a.get('wa') or WA}?text={quote(msg)}"

def card(x):
    feat = f'<span class="b feat">★ {t("Featured", "مميز")}</span>' if x.id in FEAT else ""
    vid = f'<span class="b vid" title="{t("Video tour", "جولة فيديو")}">▶</span>' if x.v else ""
    n = min(3, x.nphotos); u = P(x.url)
    img = "".join(f'<img src="{x.photo(k)}" alt="{e(H1(x))}{" " + str(k + 1) if k else ""}" loading="lazy" width="320" height="213"{"" if k == 0 else " hidden"}>' for k in range(n))
    nav = f'<button type="button" class="sa l" aria-label="{t("Previous photo", "الصورة السابقة")}">‹</button><button type="button" class="sa r" aria-label="{t("Next photo", "الصورة التالية")}">›</button><span class="dots">' + "<i></i>" * n + "</span>" if n > 1 else ""
    furn = FURN.get(x.f, ("", ""))
    if AR():
        facts = " · ".join(f for f in [x.beds_ar or "", f"{x.ba} حمام" if x.ba else "", f"{x.sz} م²" if x.sz else "", furn[1]] if f)
    else:
        facts = " · ".join(f for f in [x.beds_en or "", f"{x.ba} bath" if x.ba else "", f"{x.sz} m²" if x.sz else "", furn[0]] if f)
    return f"""<article class="card"><div class="ph sl"><a href="{u}" tabindex="-1">{img}</a>{nav}<span class="bs">{feat}{vid}</span></div><a href="{u}">
<div class="cb"><p class="pr">{e(PRICE(x))}</p><h3>{e(H1(x))}</h3><p class="ar" lang="{"en" if AR() else "ar"}" dir="{"ltr" if AR() else "rtl"}">{e(H1o(x))}</p><p class="fx">{e(facts)}</p><p class="ref">{t("Ref", "رقم")} <span dir="ltr">{x.id}</span></p></div></a></article>"""

def grid(xs): return '<div class="grid">' + "".join(card(x) for x in xs) + "</div>"

def offer_ld(x):
    o = {"@context": "https://schema.org", "@type": "RealEstateListing", "name": H1(x), "url": SITE + P(x.url), "inLanguage": LANG,
         "datePosted": x.dt, "image": [SITE + x.photo(k) for k in range(x.nphotos)],
         "offers": {"@type": "Offer", "price": x.pr, "priceCurrency": "BHD", "availability": "https://schema.org/SoldOut" if x.id in CLOSED else "https://schema.org/InStock",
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
def area_path(x):
    """The area page of a listing, or the Rent/Buy/Commercial page when nothing is left in that area."""
    dp = deal_path(x)
    return f"{dp}{slug(x.ln)}/" if any(y.ln == x.ln and deal_path(y) == dp for y in ALL) else dp
def deal_name(x): return t("Commercial", "تجاري") if x.commercial else (t("Rent", "إيجار") if x.rent else t("Buy", "شراء"))

def guide_html(area, ln=None):
    g, name = guide(area)
    if not g: return ""
    paras = g.get("ar" if AR() else "en") or g.get("en")
    return f'<section class="guide"><h2>{t("Living in " + name, "السكن في " + AR_AREA.get(name, name))}</h2>' + "".join(f"<p>{e(p)}</p>" for p in paras) + "</section>"

AREA_LL = json.loads('''{"Al Juffair":[26.214,50.604],"Seef":[26.235,50.545],"The Lagoon":[26.290,50.660],"Amwaj Avenue":[26.293,50.657],"Amwaj Marina":[26.288,50.664],"Amwaj Islands":[26.290,50.660],"Amwaj Homes":[26.295,50.663],"Amwaj Beachfront":[26.297,50.660],"Al Marsa Floating City":[26.286,50.668],"Bahrain Bay":[26.244,50.585],"Reef Island":[26.244,50.565],"Hidd":[26.245,50.650],"Marassi Al Bahrain":[26.267,50.643],"Marassi Residences":[26.267,50.643],"Adliya":[26.211,50.590],"Water Garden City":[26.228,50.595],"Sanabis":[26.224,50.544],"Busaiteen":[26.265,50.610],"Breeze of Dilmunia":[26.258,50.625],"Essence of Dilmunia":[26.258,50.625],"Canal View":[26.256,50.627],"The Treasure":[26.260,50.623],"Mahooz":[26.212,50.580],"Manama Sea Front":[26.235,50.572],"Al Naseem":[26.205,50.560],"Arad":[26.250,50.630],"Karbabad":[26.230,50.530],"Muharraq":[26.257,50.611],"Riffa Al Sharqi":[26.120,50.565]}''')
def area_map(x):
    ll = AREA_LL.get(x.ln) or AREA_LL.get(x.district or "")
    if not ll: return ""
    la, lo = ll; d = 0.012
    src = f"https://www.openstreetmap.org/export/embed.html?bbox={lo-d}%2C{la-d*0.7}%2C{lo+d}%2C{la+d*0.7}&amp;layer=mapnik"
    return (f'<h2>{t("Area", "المنطقة")}: {e(area_t(x.ln))}</h2><div class="amap"><iframe src="{src}" loading="lazy" title="{t("Map of " + x.ln, "خريطة " + AR_AREA.get(x.ln, x.ln))}"></iframe></div>'
            f'<p class="small">{t("The map shows the area only, not the exact building. Your agent shares the exact location when you book a viewing.", "الخريطة تبيّن المنطقة فقط وليس المبنى بالتحديد. يرسل لك الوسيط الموقع الدقيق عند حجز المعاينة.")}</p>')
OFFPLAN = re.compile(r"off.?plan|payment plan|\d+\s*(?:yrs?|years?)\s*payment|handover|under construction", re.I)
def is_offplan(x): return bool(OFFPLAN.search(x.ti or "")) or "off" in str(x.det.get("ps", "")).lower()
def mortgage(x):
    # Standing rule (Mohamad, 19 Dec): no mortgage estimate on off-plan, no title deed yet.
    if x.rent or x.pr <= 0 or is_offplan(x): return ""
    return (f'<section class="mort" data-pr="{int(x.pr)}" data-lang="{LANG}"><h2>{t("Mortgage estimate", "تقدير التمويل العقاري")}</h2>'
            f'<div class="mrow"><label>{t("Down payment %", "الدفعة الأولى %")}<input type="number" name="dp" value="20" min="0" max="90"></label>'
            f'<label>{t("Years", "السنوات")}<input type="number" name="yr" value="25" min="1" max="30"></label>'
            f'<label>{t("Interest %", "الفائدة %")}<input type="number" name="rt" value="5.5" step="0.1" min="0" max="15"></label></div>'
            f'<p class="mout"></p><p class="mdeed">{t("Note: you can apply for a mortgage only when the property\'s title deed is available.", "ملاحظة: لا يمكن التقدّم بطلب تمويل عقاري إلا عند توفر سند ملكية العقار.")}</p><p class="small">{t("A rough guide only. Your bank sets the final rate and terms.", "تقدير تقريبي فقط، والبنك يحدد النسبة والشروط النهائية.")}</p></section>')

# ---------- listing pages ----------
def listing_title(x, furn):
    """Unique, stable listing title: built only from the listing's own facts plus its ref,
    so it never changes when other listings are added or removed."""
    resi = not x.commercial
    if AR():
        kind = "استوديو" if x.b == "studio" else AR_TYPE.get(x.t, x.t)
        beds = f" {x.beds_ar}" if x.b and x.b != "studio" else ""
        fr = f" {furn[1]}" if furn[1] and resi else ""
        size = f" {x.sz} م²" if x.sz else ""
        return f"{kind}{beds}{fr} {x.deal_ar}، {x.ar_area}{size} · {x.price_ar} · مرجع {x.id}"
    beds = f"{x.beds_en} " if x.b and x.b != "studio" else ""
    fr = f"{furn[0]} " if furn[0] and resi else ""
    size = f" {x.sz} m²" if x.sz else ""
    price = x.price_en.replace(" / month", "/mo").replace(" / year", "/yr")
    return f"{beds}{fr}{x.type_en} {x.deal_en}, {x.ln}{size} · {price} · Ref {x.id}"

def extra_facts(x):
    d = x.det; out = []
    ps = str(d.get("ps", "")).lower()
    if ps: out.append((t("Status", "الحالة"), t("Off plan", "على الخارطة") if "off" in ps else t("Ready", "جاهز")))
    if d.get("dev"): out.append((t("Developer", "المطور"), d["dev"]))
    if d.get("fl") not in (None, ""): out.append((t("Floor", "الطابق"), str(d["fl"]) + (f" / {d['nf']}" if d.get("nf") else "")))
    if d.get("pk"): out.append((t("Parking", "مواقف السيارات"), str(d["pk"])))
    if d.get("age"): out.append((t("Building age", "عمر المبنى"), t(f"{d['age']} years", f"{d['age']} سنوات")))
    if d.get("av") and x.rent and d["av"] > datetime.date.today().isoformat(): out.append((t("Available from", "متاح من"), d["av"]))
    if d.get("dp"): out.append((t("Down payment", "الدفعة المقدمة"), f"BHD {money(d['dp'])}" if not AR() else f"{money(d['dp'])} د.ب"))
    if d.get("chq"): out.append((t("Cheques", "عدد الشيكات"), str(d["chq"])))
    return out

def desc_html(x):
    d = x.det
    txt = (d.get("da") or d.get("d")) if AR() else (d.get("d") or d.get("da"))
    out = ""
    if txt:
        lang = "ar" if txt == d.get("da") else "en"
        out = (f'<h2>{t("Description", "الوصف")}</h2><div class="pdesc" lang="{lang}" dir="{"rtl" if lang == "ar" else "ltr"}">'
               + "".join(f"<p>{e(par).replace(chr(10), '<br>')}</p>" for par in txt.split("\n\n") if par.strip()) + "</div>")
    if d.get("v3"):
        out += f'<p><a class="btn o" href="{e(d["v3"])}" target="_blank" rel="noopener">{t("360° virtual tour", "جولة افتراضية 360°")}</a></p>'
    return out

def shut_word(x): return t("Rented", "تم التأجير") if x.rent else t("Sold", "تم البيع")

def build_listing(x):
    a = AG.get(x.ag, {})
    shut = x.id in CLOSED
    furn = FURN.get(x.f, ("", ""))
    if AR():
        facts = [("السعر", x.price_ar), ("النوع", AR_TYPE.get(x.t, x.t)), ("غرف النوم", "استوديو" if x.b == "studio" else x.b), ("الحمامات", x.ba),
                 ("المساحة", f"{x.sz} م²" if x.sz else ""), ("الأثاث", furn[1]), ("الموقع", "، ".join(AR_AREA.get(q.strip(), q.strip()) for q in x.lf.split(","))),
                 ("الفواتير", "شاملة" if x.u == "inclusive" else ""), *extra_facts(x), ("الرقم المرجعي", x.id), ("تاريخ الإعلان", x.dt)]
    else:
        facts = [("Price", x.price_en), ("Type", x.type_en), ("Bedrooms", "Studio" if x.b == "studio" else x.b), ("Bathrooms", x.ba),
                 ("Size", f"{x.sz} m²" if x.sz else ""), ("Furnishing", furn[0]), ("Location", x.lf),
                 ("Bills", "Included" if x.u == "inclusive" else ""), *extra_facts(x), ("Reference", x.id), ("Listed", x.dt)]
    rows = "".join(f"<tr><th>{k}</th><td>{e(v)}</td></tr>" for k, v in facts if v)
    photos = "".join(f'<img src="{x.photo(k)}" alt="{e(H1(x))} {k+1}" loading="{"eager" if k == 0 else "lazy"}" width="640" height="480"{"" if k == 0 else " hidden"}>' for k in range(x.nphotos))
    if x.nphotos > 1:
        photos += f'<button type="button" class="sa l" aria-label="{t("Previous photo", "الصورة السابقة")}">‹</button><button type="button" class="sa r" aria-label="{t("Next photo", "الصورة التالية")}">›</button><span class="cnt">1 / {x.nphotos}</span>'
    vframe = (f'<div class="vid"><iframe src="https://www.youtube-nocookie.com/embed/{e(x.v)}?rel=0&amp;modestbranding=1&amp;playsinline=1" title="{t("Video tour", "جولة فيديو")}" loading="lazy" '
              'allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>') if x.v else ""
    golden = ""
    if not x.rent and not shut and x.pr >= GOLDEN:
        golden = '<p class="note">' + t(f"At BHD {money(x.pr)} this property is above the BD 130,000 property threshold for Bahrain Golden Residency (other conditions apply).",
                                        f"السعر {money(x.pr)} د.ب أعلى من حد 130,000 دينار للإقامة الذهبية في البحرين (تطبق شروط أخرى).") + "</p>"
    beds = x.beds_en.lower() + " " if x.b and x.b != "studio" else ""
    intro_en = (f"This {furn[0].lower() + ' ' if furn[0] else ''}{beds}{x.type_en.lower()} is {'available to rent' if x.rent else 'for sale'} in {x.ln}"
             f"{', ' + x.district if x.district else ''}, Bahrain, at {x.price_en}"
             f"{' with bills included' if x.u == 'inclusive' else ''}. {('It has ' + str(x.ba) + ' bathrooms') if x.ba else ''}"
             f"{(' and ' + str(x.sz) + ' m² of space') if x.sz else ''}{'.' if x.ba or x.sz else ''} Listed by {a.get('n', 'Khawla Real Estate')} of Khawla Real Estate, a RERA-licensed Bahrain brokerage.")
    intro_ar = (f"{x.h1_ar}، {furn[1] + '، ' if furn[1] else ''}بسعر {x.price_ar}{' شامل الفواتير' if x.u == 'inclusive' else ''}. "
                f"{('عدد الحمامات ' + str(x.ba) + '. ') if x.ba else ''}{('المساحة ' + str(x.sz) + ' متر مربع. ') if x.sz else ''}يعرضها {a.get('n', 'خولة للعقارات')} من خولة للعقارات، وسيط عقاري مرخص من مؤسسة التنظيم العقاري في البحرين.")
    amen = (f"<h2>{t('Amenities', 'المرافق')}</h2><ul class='am'>" + "".join(f"<li>{e(amen_t(m))}</li>" for m in x.am) + "</ul>") if x.am else ""
    if shut:
        intro_en = (f"This {beds}{x.type_en.lower()} in {x.ln}{', ' + x.district if x.district else ''}, Bahrain, was listed at {x.price_en} "
                    f"and has been {'rented' if x.rent else 'sold'}. {a.get('n', 'Khawla Real Estate')} of Khawla Real Estate can show you similar homes that are available now.")
        intro_ar = f"{x.h1_ar} بسعر {x.price_ar}، {'وقد تم تأجيره' if x.rent else 'وقد تم بيعه'}. يمكن لـ{a.get('n', 'خولة للعقارات')} من خولة للعقارات أن يعرض عليك عقارات مشابهة متاحة الآن."
    similar = [y for y in ALL if y.id != x.id and y.ln == x.ln and y.rent == x.rent and (not shut or (y.b == x.b and y.commercial == x.commercial))][:6]
    if shut and len(similar) < 3: similar += [y for y in ALL if y.id != x.id and y.ln == x.ln and y.rent == x.rent and y not in similar][:6 - len(similar)]
    if len(similar) < 3: similar += [y for y in ALL if y.id != x.id and y.rent == x.rent and y.b == x.b and y not in similar][:6 - len(similar)]
    first = a.get('n', '').split(' ')[0]
    if shut:
        msg = t(f"Hello, I saw {x.h1} (Ref {x.id}) on your website. It is {'rented' if x.rent else 'sold'}; do you have something similar?\nMy name: ",
                f"مرحباً، رأيت {x.h1_ar} (رقم {x.id}) على موقعكم، {'وقد تم تأجيره' if x.rent else 'وقد تم بيعه'}. هل لديكم عقار مشابه؟\nاسمي: ")
        wa = f"https://wa.me/{a.get('wa') or WA}?text={quote(msg)}"
        agent = f"""<aside class="agent"><img src="/{e(a.get('img', 'img/logo.png'))}" alt="{e(a.get('n', ''))}" width="72" height="72">
<div><b>{e(a.get('n', 'Khawla Real Estate'))}</b><br>{('<small class="ati">' + e(t(a['ti'], a.get('tia', a['ti']))) + '</small><br>') if a.get('ti') else ''}<small>{t("Khawla Real Estate", "خولة للعقارات")} · RERA {e(a.get('lic', 'B201804/0115'))}</small></div>
<a class="btn wa" href="{wa}" rel="noopener">{t("Ask " + first + " for similar homes", "اسأل " + first + " عن عقار مشابه")}</a>{f'<a class="elink" href="mailto:{a["em"]}">✉ {e(a["em"])}</a>' if a.get("em") else ""}</aside>
<div class="sticky-wa"><a class="btn wa" href="{wa}" rel="noopener">{t("Ask " + first + " for similar homes", "اسأل " + first + " عن عقار مشابه")}</a></div>"""
    else:
        agent = f"""<aside class="agent"><img src="/{e(a.get('img', 'img/logo.png'))}" alt="{e(a.get('n', ''))}" width="72" height="72">
<div><b>{e(a.get('n', 'Khawla Real Estate'))}</b><br>{('<small class="ati">' + e(t(a['ti'], a.get('tia', a['ti']))) + '</small><br>') if a.get('ti') else ''}<small>{t("Khawla Real Estate", "خولة للعقارات")} · RERA {e(a.get('lic', 'B201804/0115'))}</small></div>
<a class="btn wa" href="{wa_link(x)}" rel="noopener">{t("WhatsApp " + first, "واتساب " + first)}</a>{f'<a class="elink" href="mailto:{a["em"]}?subject={quote("Enquiry: " + x.h1 + " (Ref " + x.id + ")")}&amp;body={quote(enq_msg(x))}">✉ {e(a["em"])}</a>' if a.get("em") else ""}
<a class="btn o" href="/#p-{x.id}">{t("All photos &amp; book a viewing", "كل الصور وحجز معاينة")}</a>
<div class="shr"><b>{t("Share this property", "شارك هذا العقار")}</b>
<a class="btn wa" href="https://wa.me/?text={quote(H1(x) + ' – ' + PRICE(x) + chr(10) + SITE + P(x.url))}" target="_blank" rel="noopener">{t("Share on WhatsApp", "مشاركة عبر واتساب")}</a>
<button class="btn o" type="button" data-copy="{SITE}{P(x.url)}"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5"/></svg> {t("Copy link", "نسخ الرابط")}</button>
<button class="btn o nat" type="button" hidden data-native="{SITE}{P(x.url)}" data-title="{e(H1(x))}"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11A2.99 2.99 0 0 0 21 5a3 3 0 1 0-5.91.7L8.04 9.81A3 3 0 1 0 6 15c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65A2.92 2.92 0 1 0 18 16.08z"/></svg> {t("Share (Instagram &amp; more)", "مشاركة (إنستغرام والمزيد)")}</button></div></aside>
<div class="sticky-wa"><a class="btn wa" href="{wa_link(x)}" rel="noopener">{t("WhatsApp " + first, "واتساب " + first)}</a><a class="btn o" href="/#p-{x.id}">{t("Book a viewing", "احجز معاينة")}</a></div>"""
    dp = deal_path(x)
    crumbs = [(t("Home", "الرئيسية"), "/"), (deal_name(x), dp), (area_t(x.ln), area_path(x)), (H1(x), x.url)]
    if AR():
        title = (shut_word(x) + ": " if shut else "") + listing_title(x, furn)
        desc = f"{x.h1_ar}: {x.price_ar}{'، ' + furn[1] if furn[1] else ''}{'، ' + str(x.sz) + ' م²' if x.sz else ''}. تواصل مع الوسيط مباشرة عبر واتساب. رقم {x.id}."
    else:
        title = (shut_word(x) + ": " if shut else "") + listing_title(x, furn)
        desc = f"{x.h1}: {x.price_en}{', ' + furn[0].lower() if furn[0] else ''}{', ' + str(x.sz) + ' m²' if x.sz else ''}. {x.ti[:80]}. WhatsApp the agent directly. Ref {x.id}."
    if shut:
        desc = t(f"{shut_word(x)}: {x.h1}, listed at {x.price_en}. See similar homes available now with Khawla Real Estate. Ref {x.id}.",
                 f"{shut_word(x)}: {x.h1_ar}، بسعر {x.price_ar}. شاهد عقارات مشابهة متاحة الآن لدى خولة للعقارات. رقم {x.id}.")
    shutbox = (f'<div class="shut"><span class="tag">{shut_word(x)}</span><p>' + t(f"This home has been {'rented' if x.rent else 'sold'}. Here are similar homes available now.",
               ("تم تأجير هذا العقار" if x.rent else "تم بيع هذا العقار") + ". إليك عقارات مشابهة متاحة الآن.") + f'</p></div>{grid(similar[:3])}<p><a href="{P(area_path(x))}">' + t(("See all rentals" if x.rent else "See all properties for sale") + " in " + x.ln, ("كل العقارات للإيجار" if x.rent else "كل العقارات للبيع") + " في " + x.ar_area) + ' →</a></p>') if shut else ""
    body = f"""{shutbox}<p class="ar h1ar" lang="{"en" if AR() else "ar"}" dir="{"ltr" if AR() else "rtl"}">{e(H1o(x))}</p><p class="pr big">{e(PRICE(x))}</p>
{'<p class="feat-note">★ ' + t("Featured property", "عقار مميز") + '</p>' if x.id in FEAT else ''}
<div class="gal sl big{" off" if shut else ""}">{photos}{f'<span class="offtag">{shut_word(x)}</span>' if shut else ""}</div>{vframe}
<div class="two"><div><p class="refno">{t("Ref", "الرقم المرجعي")} <b dir="ltr">{x.id}</b> · <span dir="ltr">{PRICE(x)}</span></p><p class="lead" dir="auto">{e(x.det.get("ta") if AR() and x.det.get("ta") else x.ti)}</p><p>{e(intro_ar if AR() else intro_en)}</p>{golden}{desc_html(x)}
<table class="facts">{rows}</table>{amen}{"" if shut else mortgage(x)}{area_map(x)}</div>{agent}</div>
{"" if shut else '<h2>' + t("Similar properties", "عقارات مشابهة") + '</h2>' + grid(similar)}
<p><a href="{P(area_path(x))}">{t(("See all rentals" if x.rent else "See all properties for sale") + " in " + x.ln, ("كل العقارات للإيجار" if x.rent else "كل العقارات للبيع") + " في " + x.ar_area)} →</a></p>"""
    return page(x.url, title, desc, body, h1=H1(x), ld=[offer_ld(x)], og_img=x.photo(0) if x.nphotos else "/img/bahrain_bay.jpg", crumbs=crumbs)

def build_moved(x, y):
    """Old address of a re-posted listing: point it at the live one."""
    to = SITE + P(y.url)
    out = P(x.url).strip("/"); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w").write(f"""<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><title>{e(H1(y))}</title>
<link rel="canonical" href="{to}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={to}"></head>
<body><p><a href="{to}">{e(H1(y))}</a></p><script>location.replace({json.dumps(P(y.url))}+location.hash)</script></body></html>""")

# ---------- area & hub pages ----------
def avg_table(xs):
    by = defaultdict(list)
    for x in xs:
        if x.per == "monthly": by[x.b or "-"].append(x.pr)
    order = ["studio", "1", "2", "3", "4", "5", "7+"]
    def lab(b): return t("Studio" if b == "studio" else b + " bedroom", "استوديو" if b == "studio" else b + " غرف")
    rows = "".join(f"<tr><td>{lab(b)}</td><td>{len(v)}</td><td>{t('BHD ', '')}{money(sorted(v)[len(v)//2])}{t('', ' د.ب')}</td><td>{money(min(v))} – {money(max(v))}</td></tr>"
                   for b in order if (v := by.get(b)))
    if not rows: return ""
    return (f"<h2>{t('Rents in this area right now', 'الإيجارات الحالية في المنطقة')}</h2><table class='avg'><tr><th>{t('Size', 'الحجم')}</th><th>{t('Listings', 'العقارات')}</th>"
            f"<th>{t('Typical (median) rent', 'الإيجار المعتاد (الوسيط)')}</th><th>{t('Range per month (BHD)', 'النطاق الشهري (د.ب)')}</th></tr>{rows}</table>"
            f"<p class='small'>{t('From Khawla live listings on', 'من عقارات خولة الحالية بتاريخ')} {e(UPDATED)}.</p>")

def build_area(deal, area, xs, sub=None):
    ar = AR_AREA.get(area, area)
    beds = sub
    types = Counter(x.t for x in xs)
    main_t = types.most_common(1)[0][0] if xs else "Apartment"
    share = types[main_t] / max(1, len(xs))
    noun = {"Apartment": "Flats", "Villa": "Villas", "Office Space": "Offices"}.get(main_t, "Properties") if share >= 0.7 else "Properties"
    noun_ar = AR_TYPE_PL.get(main_t, "عقارات") if share >= 0.7 else "عقارات"
    if deal == "rent":
        bed_txt = ("Studio " if beds == "studio" else f"{beds} Bedroom ") if beds else ""
        h1en = f"{bed_txt}{noun if not beds else 'Flats'} for Rent in {area}, Bahrain"
        if beds == "studio": h1ar = f"استوديو للإيجار في {ar}، البحرين"
        elif beds: h1ar = f"شقق {beds} غرف نوم للإيجار في {ar}، البحرين"
        else: h1ar = f"{noun_ar} للإيجار في {ar}، البحرين"
    elif deal == "buy":
        h1en = f"{'Apartments' if noun == 'Flats' else noun} for Sale in {area}, Bahrain"; h1ar = f"{noun_ar} للبيع في {ar}، البحرين"
    else:
        h1en = f"Commercial Property in {area}, Bahrain"; h1ar = f"عقارات تجارية في {ar}، البحرين"
    h1 = t(h1en, h1ar)
    base = f"/{deal}/{slug(area)}/"
    path = base + (f"{'studio' if beds == 'studio' else beds + '-bedroom'}/" if beds else "")
    prices = [x.pr for x in xs]
    lead = t(f"{len(xs)} {h1en.split(' in ')[0].lower()} in {area} listed with Khawla Real Estate right now, from BHD {money(min(prices))}"
             f"{' a month' if deal == 'rent' else ''}. Every listing has photos, the price and a direct WhatsApp line to a RERA-licensed agent.",
             f"{len(xs)} عقار {'للإيجار' if deal == 'rent' else 'للبيع'} في {ar} لدى خولة للعقارات الآن، تبدأ من {money(min(prices))} د.ب{' شهرياً' if deal == 'rent' else ''}. كل عقار بالصور والسعر وتواصل مباشر مع وسيط مرخص عبر واتساب.")
    subs = ""
    if deal == "rent" and not beds:
        bc = Counter(x.b for x in xs if x.b)
        links = [f'<a href="{P(base + ("studio" if b == "studio" else b + "-bedroom") + "/")}">{t("Studios" if b == "studio" else b + " bedroom", "استوديو" if b == "studio" else b + " غرف")} ({n})</a>'
                 for b, n in sorted(bc.items(), key=lambda q: (q[0] != "studio", q[0])) if n >= 3]
        if links: subs = '<p class="chips">' + "".join(links) + "</p>"
    other = "buy" if deal == "rent" else "rent"
    cross = ""
    if deal != "commercial" and any(y.ln == area and (y.rent if other == "rent" else (not y.rent and not y.commercial)) for y in ALL):
        cross = f'<p><a href="{P("/" + other + "/" + slug(area) + "/")}">{t(("Properties for sale" if other == "buy" else "Rentals") + " in " + area, ("عقارات للبيع" if other == "buy" else "عقارات للإيجار") + " في " + ar)} →</a></p>'
    xs = sorted(xs, key=lambda x: (x.id in FEAT, x.dt), reverse=True)
    msg = quote(t("Hello Khawla, I am looking for a property in " + area, "مرحباً خولة، أبحث عن عقار في " + ar))
    body = f"""<p class="ar h1ar" lang="{"en" if AR() else "ar"}" dir="{"ltr" if AR() else "rtl"}">{e(h1ar if not AR() else h1en)}</p><p class="lead">{e(lead)}</p>{subs}
{avg_table(xs) if deal == 'rent' and not beds else ''}{grid(xs)}{'' if beds else guide_html(area)}{cross}
<p><a class="btn wa" href="https://wa.me/{WA}?text={msg}">{t("Tell us what you need in " + area + " on WhatsApp", "أخبرنا بما تحتاجه في " + ar + " عبر واتساب")}</a></p>"""
    hub = {"rent": t("Rent", "إيجار"), "buy": t("Buy", "شراء"), "commercial": t("Commercial", "تجاري")}[deal]
    crumbs = [(t("Home", "الرئيسية"), "/"), (hub, f"/{deal}/"), (area_t(area), base)] + ([(h1, path)] if beds else [])
    ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": h1, "numberOfItems": len(xs), "inLanguage": LANG,
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE + P(x.url)} for i, x in enumerate(xs[:50])]}]
    if AR(): title = f"{h1ar} | خولة للعقارات"
    else:
        title = f"{h1en.replace(', Bahrain', '')}, Bahrain | Khawla"
        if len(title) > 62: title = f"{h1en.replace(', Bahrain', '')} | Khawla"
    return page(path, title, lead[:300], body, h1=h1, ld=ld, og_img=xs[0].photo(0) if xs and xs[0].nphotos else "/img/bahrain_bay.jpg", crumbs=crumbs)

def build_hub(deal, xs, groups):
    names = {"rent": ("Flats and Villas for Rent in Bahrain", "شقق وفلل للإيجار في البحرين"),
             "buy": ("Property for Sale in Bahrain", "عقارات للبيع في البحرين"),
             "commercial": ("Commercial Property for Rent and Sale in Bahrain", "مكاتب ومحلات وعقارات تجارية في البحرين")}
    h1en, h1ar = names[deal]; h1 = t(h1en, h1ar)
    links = "".join(f'<li><a href="{P("/" + deal + "/" + slug(a) + "/")}">{e(area_t(a))}</a> <small>{len(v)} {t("listings", "عقار")}</small></li>'
                    for a, v in sorted(groups.items(), key=lambda q: -len(q[1])))
    extra = ""
    if deal == "buy":
        extra = (f"<h2>{t('Buying in Bahrain as a foreigner', 'تملّك الأجانب في البحرين')}</h2><p>" + t(
            "Foreign buyers can own freehold property in Bahrain's designated freehold areas, which include Amwaj Islands, Reef Island, Bahrain Bay, Seef, Juffair and Diyar Al Muharraq. "
            "Property worth BD 130,000 or more can also count toward Bahrain's Golden Residency (other conditions apply). Ask our agents which listings qualify.",
            "يمكن للأجانب تملّك العقارات في مناطق التملك الحر المحددة في البحرين، ومنها جزر أمواج وجزيرة الريف وخليج البحرين والسيف والجفير وديار المحرق. "
            "والعقار بقيمة 130,000 دينار أو أكثر قد يؤهل للإقامة الذهبية في البحرين (تطبق شروط أخرى). اسأل وسطاءنا عن العقارات المؤهلة.") + "</p>")
    feat = [x for x in xs if x.id in FEAT]
    body = f"""<p class="lead">{t(f"{len(xs)} live listings across {len(groups)} areas, updated daily. Pick an area:", f"{len(xs)} عقاراً في {len(groups)} منطقة، تُحدَّث يومياً. اختر المنطقة:")}</p>
<ul class="areas">{links}</ul>{extra}{('<h2>★ ' + t('Featured', 'عقارات مميزة') + '</h2>' + grid(feat)) if feat else ''}<h2>{t("Newest listings", "أحدث العقارات")}</h2>{grid(sorted(xs, key=lambda x: x.dt, reverse=True)[:24])}"""
    title = t(f"{h1en} | Khawla Real Estate"[:65], f"{h1ar} | خولة للعقارات")
    desc = t(f"{h1en}: {len(xs)} live listings with photos and prices in {', '.join(list(groups)[:6])}.", f"{h1ar}: {len(xs)} عقاراً بالصور والأسعار في {'، '.join(AR_AREA.get(a, a) for a in list(groups)[:6])}.")
    return page(f"/{deal}/", title, desc, body, h1=h1, crumbs=[(t("Home", "الرئيسية"), "/"), (h1, f"/{deal}/")])

def build_market():
    def med(v): v = sorted(v); return v[len(v)//2]
    rent = defaultdict(lambda: defaultdict(list)); sale = defaultdict(list)
    for x in ALL:
        if x.commercial: continue
        if x.rent and x.per == "monthly" and x.b in ("studio", "1", "2", "3", "4"): rent[x.ln][x.b].append(x.pr)
        elif not x.rent and x.sz and x.t == "Apartment" and x.pr > 0: sale[x.ln].append(x.pr / x.sz)
    beds = ["studio", "1", "2", "3", "4"]
    def lab(b): return t("Studio" if b == "studio" else b + " bed", "استوديو" if b == "studio" else b + " غرف")
    areas = sorted([a for a in rent if sum(len(v) for v in rent[a].values()) >= 4], key=lambda a: -sum(len(v) for v in rent[a].values()))
    rows = "".join(f'<tr><th><a href="{P("/rent/" + slug(a) + "/")}">{e(area_t(a))}</a></th>' + "".join(
        f'<td>{money(med(rent[a][b])) if len(rent[a][b]) >= 2 else "–"}</td>' for b in beds) + "</tr>" for a in areas)
    sareas = sorted([a for a in sale if len(sale[a]) >= 3], key=lambda a: -med(sale[a]))
    srows = "".join(f'<tr><th><a href="{P("/buy/" + slug(a) + "/")}">{e(area_t(a))}</a></th><td>{money(med(sale[a]))}</td><td>{len(sale[a])}</td></tr>' for a in sareas)
    h1 = t("Bahrain Property Market Report", "تقرير سوق العقارات في البحرين")
    body = f"""<p class="lead">{t("What homes rent and sell for right now, from Khawla's live listings. Updated every day.", "أسعار الإيجار والبيع الحالية من عقارات خولة المعروضة، تُحدَّث يومياً.")}</p>
<h2>{t("Typical monthly rent by area (BHD)", "الإيجار الشهري المعتاد حسب المنطقة (د.ب)")}</h2>
<div class="tw"><table class="avg mkt"><tr><th>{t("Area", "المنطقة")}</th>{"".join(f"<th>{lab(b)}</th>" for b in beds)}</tr>{rows}</table></div>
<p class="small">{t("Median asking rent of our live listings; – means too few listings to show.", "الوسيط لأسعار الإيجار المطلوبة في عقاراتنا الحالية؛ (–) تعني أن العدد قليل.")}</p>
{f'<h2>{t("Apartments for sale: typical price per m² (BHD)", "الشقق للبيع: السعر المعتاد للمتر المربع (د.ب)")}</h2><div class="tw"><table class="avg mkt"><tr><th>{t("Area", "المنطقة")}</th><th>{t("BHD per m²", "د.ب للمتر²")}</th><th>{t("Listings", "العقارات")}</th></tr>{srows}</table></div>' if srows else ""}
<h2>{t("Market Minute videos", "فيديوهات دقيقة السوق")}</h2><p>{t("Short videos from Mohamad Jamal on what is moving in Bahrain property are coming soon. Follow", "قريباً: فيديوهات قصيرة من محمد جمال عن حركة سوق العقارات في البحرين. تابع")} <a href="https://www.instagram.com/sahala.properties/">@sahala.properties</a>.</p>
<p class="small">{t("Asking prices, not sale prices. Source: Khawla Real Estate listings on", "أسعار معروضة وليست أسعار بيع نهائية. المصدر: عقارات خولة بتاريخ")} {e(UPDATED)}.</p>
<p><a class="btn wa" href="https://wa.me/{WA}?text={quote(t("Hello, I would like a valuation for my property.", "مرحباً، أرغب في تقييم عقاري."))}">{t("Get a free valuation on WhatsApp", "اطلب تقييماً مجانياً عبر واتساب")}</a></p>"""
    return page("/market/", t("Bahrain Property Market Report: Rents & Prices by Area | Khawla", "تقرير سوق العقارات في البحرين: الإيجارات والأسعار حسب المنطقة | خولة"),
                t("Typical monthly rents by bedroom and apartment prices per m² across Juffair, Seef, Amwaj, Bahrain Bay, Marassi and more, updated daily.", "الإيجارات الشهرية المعتادة حسب عدد الغرف وأسعار الشقق للمتر المربع في الجفير والسيف وأمواج وخليج البحرين ومراسي وغيرها، تُحدَّث يومياً."),
                body, h1=h1, crumbs=[(t("Home", "الرئيسية"), "/"), (h1, "/market/")])

AGENT_SLUG = {"5177": "hind", "5183": "mohamad", "5189": "maher", "7724": "milkah", "7301": "osama", "6179": "obaida"}
AGENT_ORDER = ["5177", "5183", "5189", "7724", "7301", "6179"]
# Agent profile licence shown on agent card/page (listings keep the company licence)
PROFILE_LIC = {"5183": "PM202508/1158"}

def build_agent(aid):
    a = AG[aid]; sl = AGENT_SLUG[aid]; path = f"/agents/{sl}/"
    xs = sorted([x for x in ALL if x.ag == aid], key=lambda x: (x.id in FEAT, x.dt), reverse=True)
    rent = [x for x in xs if x.rent]; sale = [x for x in xs if not x.rent]
    first = a["n"].split(" ")[0] if aid != "6179" else "Obaida"
    title_ = t(a.get("ti", ""), a.get("tia", a.get("ti", "")))
    yrs = int(UPDATED[:4]) - int(a.get("exp") or UPDATED[:4])
    facts = []
    if a.get("areas"): facts.append((t("Areas", "المناطق"), a["areas"]))
    if a.get("lang"): facts.append((t("Languages", "اللغات"), t("English", "الإنجليزية")))
    if yrs > 0: facts.append((t("In real estate since", "في العقارات منذ"), a["exp"]))
    facts.append((t("RERA licence", "ترخيص التنظيم العقاري"), PROFILE_LIC.get(aid) or a.get("lic", "B201804/0115")))
    msg = quote(t(f"Hello {first}, I found you on kr-sp.com. I am looking for a property.", f"مرحباً {first}، وجدتك على موقع kr-sp.com. أبحث عن عقار."))
    btns = [f'<a class="btn wa" href="https://wa.me/{a.get("wa") or WA}?text={msg}" rel="noopener">{t("WhatsApp " + first, "واتساب " + first)}</a>',
            f'<a class="btn o" href="tel:+{a.get("wa") or WA}" dir="ltr">{t("Call", "اتصال")}</a>']
    if a.get("em"): btns.append(f'<a class="btn o" href="mailto:{e(a["em"])}">{e(a["em"])}</a>')
    soc = []
    if a.get("ig"): soc.append(f'<a href="https://www.instagram.com/{e(a["ig"])}/" rel="noopener">Instagram @{e(a["ig"])}</a>')
    if a.get("tt"): soc.append(f'<a href="https://www.tiktok.com/@{e(a["tt"])}" rel="noopener">TikTok @{e(a["tt"])}</a>')
    img = "/" + a.get("img", "img/logo.png")
    intro = t(f"{a['n']} is {'the ' if aid in ('5177', '5183') else 'a '}{a.get('ti', 'agent').lower() if aid not in ('5177', '5183') else a.get('ti')} at Khawla Real Estate, a RERA-licensed brokerage in Bahrain since 1991. Message {first} directly on WhatsApp to view any of the homes below or to ask about something not listed yet.",
              f"{a['n']}، {title_} في خولة للعقارات، الوسيط المرخص من مؤسسة التنظيم العقاري في البحرين منذ 1991. راسل {first} مباشرة عبر واتساب لمعاينة أي عقار أدناه أو للسؤال عن عقار غير معروض بعد.")
    if aid == "5177":
        intro = t("Since 1991, Hind Alkawari has been a pioneer in Bahrain real estate, one of the first women to build a name in this field. Her vision is simple: trust first, honest advice, and service that treats every client like family. Today she leads a team of licensed agents who carry her standard in every viewing, negotiation and deal.",
                  "منذ عام 1991، تُعد هند الكواري من رواد العقار في البحرين، ومن أوائل النساء اللواتي صنعن اسماً في هذا المجال. رؤيتها بسيطة: الثقة أولاً، والنصيحة الصادقة، وخدمة تعامل كل عميل كفرد من العائلة. وتقود اليوم فريقاً من الوسطاء المرخصين الذين يحملون معاييرها في كل معاينة وتفاوض وصفقة.")
    team = "".join(f'<a class="tm" href="{P("/agents/" + AGENT_SLUG[k] + "/")}"><img src="/{e(AG[k]["img"])}" alt="" width="56" height="56" loading="lazy"><span>{e(AG[k]["n"])}<small>{e(t(AG[k].get("ti", ""), AG[k].get("tia", "")))}</small></span></a>' for k in AGENT_ORDER if k != aid)
    lists = ""
    if rent: lists += f'<h2>{t(f"{first}\'s homes for rent ({len(rent)})", f"عقارات للإيجار لدى {first} ({len(rent)})")}</h2>' + grid(rent)
    if sale: lists += f'<h2>{t(f"{first}\'s properties for sale ({len(sale)})", f"عقارات للبيع لدى {first} ({len(sale)})")}</h2>' + grid(sale)
    if not xs: lists = f'<p><a class="btn o" href="{P("/rent/")}">{t("See all our rentals", "كل عقارات الإيجار")}</a> <a class="btn o" href="{P("/buy/")}">{t("See all properties for sale", "كل العقارات للبيع")}</a></p>'
    body = f"""<section class="aghero"><img src="{img}" alt="{e(a['n'])}" width="160" height="160"><div><p class="ati">{e(title_)} · {t("Khawla Real Estate", "خولة للعقارات")}</p>
<p>{e(intro)}</p><table class="facts">{"".join(f"<tr><th>{k}</th><td>{e(v)}</td></tr>" for k, v in facts)}</table>
<p class="abtns">{"".join(btns)}</p><p class="soc">{" · ".join(soc)}</p></div></section>{lists}
<h2>{t("Meet the rest of the team", "تعرّف على بقية الفريق")}</h2><div class="team">{team}</div>"""
    ld = [{"@context": "https://schema.org", "@type": "RealEstateAgent", "name": a["n"], "jobTitle": a.get("ti"), "image": SITE + img, "url": SITE + P(path),
           "telephone": "+" + (a.get("wa") or WA), "email": a.get("em"), "worksFor": {"@type": "RealEstateAgent", "name": "Khawla Real Estate", "url": SITE + "/"},
           "sameAs": [u for u in ([f"https://www.instagram.com/{a['ig']}/"] if a.get("ig") else []) + ([f"https://www.tiktok.com/@{a['tt']}"] if a.get("tt") else [])]}]
    return page(path, t(f"{a['n']}, {a.get('ti', '')} | Khawla Real Estate Bahrain", f"{a['n']}، {title_} | خولة للعقارات"),
                t(f"{a['n']}, {a.get('ti', '')} at Khawla Real Estate Bahrain. {len(xs)} live listings. WhatsApp {first} directly.", f"{a['n']}، {title_} في خولة للعقارات. {len(xs)} عقاراً متاحاً. راسل {first} مباشرة عبر واتساب."),
                body, h1=a["n"], ld=ld, og_img=img.split("?")[0], crumbs=[(t("Home", "الرئيسية"), "/"), (t("Our agents", "وكلاء خولة"), "/agents/"), (a["n"], path)])

def build_agents_index():
    cards = "".join(f'<a class="tm big" href="{P("/agents/" + AGENT_SLUG[k] + "/")}"><img src="/{e(AG[k]["img"])}" alt="" width="96" height="96" loading="lazy"><span>{e(AG[k]["n"])}<small>{e(t(AG[k].get("ti", ""), AG[k].get("tia", "")))} · {sum(1 for x in ALL if x.ag == k)} {t("listings", "عقار")}</small></span></a>' for k in AGENT_ORDER)
    h1 = t("Our agents", "وكلاء خولة")
    return page("/agents/", t("Our Agents | Khawla Real Estate Bahrain", "وكلاء خولة | خولة للعقارات"), t("Meet Khawla Real Estate's RERA-licensed agents and message them directly on WhatsApp.", "تعرّف على وسطاء خولة للعقارات المرخصين وراسلهم مباشرة عبر واتساب."),
                f'<p class="lead">{t("Pick an agent to see their homes and message them directly.", "اختر وسيطاً لرؤية عقاراته ومراسلته مباشرة.")}</p><p class="agyt"><a href="https://youtube.com/@khawlaRealEstate" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2C2 8.8 2 12 2 12s0 3.2.4 4.8a2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8c.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8zM10 15V9l5.2 3z"/></svg>{t("Watch our agents on YouTube", "شاهد وكلاء خولة على يوتيوب")}</a></p><div class="team">{cards}</div>', h1=h1, crumbs=[(t("Home", "الرئيسية"), "/"), (h1, "/agents/")])

def build_areas_index(groups):
    rows = []
    for a in sorted({a for g in groups.values() for a in g}, key=lambda a: -sum(len(g.get(a, [])) for g in groups.values())):
        cells = " · ".join(f'<a href="{P("/" + d + "/" + slug(a) + "/")}">{ {"rent": t("Rent", "إيجار"), "buy": t("Buy", "شراء"), "commercial": t("Commercial", "تجاري")}[d]} ({len(groups[d][a])})</a>' for d in ("rent", "buy", "commercial") if a in groups[d])
        g, _ = guide(a)
        rows.append(f"<li><b>{e(area_t(a))}</b>{' <small>· ' + t('area guide', 'دليل المنطقة') + '</small>' if g else ''}<br>{cells}</li>")
    body = f"<p class='lead'>{t('Every Bahrain area where Khawla has live listings today.', 'كل المناطق في البحرين التي لدى خولة عقارات فيها اليوم.')}</p><ul class='areas'>{''.join(rows)}</ul>"
    return page("/areas/", t("Bahrain Areas: Flats for Rent and Sale by Area | Khawla", "المناطق في البحرين: شقق للإيجار والبيع حسب المنطقة | خولة"),
                t("Browse flats and villas for rent and sale in Juffair, Seef, Amwaj, Reef Island, Bahrain Bay and more.", "تصفح الشقق والفلل للإيجار والبيع في الجفير والسيف وأمواج وجزيرة الريف وخليج البحرين وغيرها."), body,
                h1=t("Property in Bahrain by Area", "العقارات في البحرين حسب المنطقة"), crumbs=[(t("Home", "الرئيسية"), "/"), (t("Areas", "المناطق"), "/areas/")])
# ---------- owner page (sell / let) and FAQ: pages for "sell my property" and question-style searches ----------
def build_sell():
    h1 = t("Sell or Rent Out Your Property in Bahrain", "بيع أو تأجير عقارك في البحرين")
    msg = quote(t("Hello, I would like to sell / rent out my property. Area: , Type: , Bedrooms: ", "مرحباً، أرغب في بيع / تأجير عقاري. المنطقة: ، النوع: ، عدد الغرف: "))
    steps = [
        (t("Free valuation", "تقييم مجاني"), t("Send us the area, type and size on WhatsApp. We compare it with what similar homes rent and sell for today (see our live market report) and tell you a realistic price.", "أرسل لنا المنطقة والنوع والمساحة عبر واتساب، ونقارن عقارك بأسعار العقارات المشابهة اليوم (راجع تقرير السوق) ونعطيك سعراً واقعياً.")),
        (t("Photos, video and listing", "صور وفيديو وإعلان"), t("Our team photographs and films the property and lists it on Property Finder, on kr-sp.com and on our Instagram and TikTok.", "يصوّر فريقنا العقار بالصور والفيديو وننشره على بروبرتي فايندر وعلى kr-sp.com وعلى إنستغرام وتيك توك.")),
        (t("Viewings and offers", "المعاينات والعروض"), t("A RERA-licensed agent handles enquiries, shows the property and brings you the offers.", "يتولى وسيط مرخص من RERA الاستفسارات والمعاينات ويعرض عليك العروض.")),
        (t("Contract and handover", "العقد والتسليم"), t("We prepare the lease or sale paperwork and the related government transactions.", "نجهّز عقد الإيجار أو البيع والمعاملات الحكومية المتعلقة به.")),
    ]
    li = "".join(f"<li><b>{s}</b><br>{d}</li>" for s, d in steps)
    body = f"""<p class="lead">{t("Khawla Real Estate has helped owners in Bahrain sell and let property since 1991. Tell us about your flat, villa, office or building and get a free valuation.", "تساعد خولة للعقارات الملاك في البحرين على بيع وتأجير عقاراتهم منذ 1991. أخبرنا عن شقتك أو فيلتك أو مكتبك أو مبناك واحصل على تقييم مجاني.")}</p>
<p><a class="btn wa" href="https://wa.me/{WA}?text={msg}">{t("Get a free valuation on WhatsApp", "اطلب تقييماً مجانياً عبر واتساب")}</a> <a class="btn o" href="tel:+97336634994">{t("Call", "اتصل")} <span dir="ltr">+973 3663 4994</span></a></p>
<h2>{t("How it works", "كيف نعمل")}</h2><ol>{li}</ol>
<h2>{t("Want someone to run it for you?", "تريد من يدير عقارك نيابة عنك؟")}</h2>
<p>{t("Our sister company Sahala Properties manages more than 100 properties: finding tenants, collecting rent, paying bills, arranging maintenance and sending you a monthly statement.", "شركتنا الشقيقة سهالة للعقارات تدير أكثر من 100 عقار: إيجاد المستأجرين وتحصيل الإيجار ودفع الفواتير وترتيب الصيانة وإرسال كشف شهري لك.")} <a href="/#sahala">{t("About Sahala property management", "عن إدارة العقارات من سهالة")}</a></p>
<h2>{t("Areas we cover", "المناطق التي نغطيها")}</h2><p>{" · ".join(e(area_t(a)) for a in TOP_AREAS)}. <a href="{P('/market/')}">{t("See current rents and prices", "شاهد الإيجارات والأسعار الحالية")}</a></p>"""
    ld = [{"@context": "https://schema.org", "@type": "Service", "name": h1, "serviceType": t("Real estate brokerage", "وساطة عقارية"),
           "areaServed": {"@type": "Country", "name": "Bahrain"},
           "provider": {"@type": "RealEstateAgent", "name": "Khawla Real Estate", "url": SITE + "/", "telephone": "+97336634994"}}]
    return page("/sell/", t("Sell or Rent Out Your Property in Bahrain | Free Valuation | Khawla", "بيع أو تأجير عقارك في البحرين | تقييم مجاني | خولة"),
                t("Selling or letting a flat, villa or office in Bahrain? Get a free valuation from RERA-licensed agents at Khawla Real Estate, in business since 1991.", "تريد بيع أو تأجير شقة أو فيلا أو مكتب في البحرين؟ احصل على تقييم مجاني من وسطاء خولة للعقارات المرخصين منذ 1991."),
                body, h1=h1, ld=ld, crumbs=[(t("Home", "الرئيسية"), "/"), (t("Sell or rent out", "بيع أو تأجير عقارك"), "/sell/")])

def build_faq(groups):
    med = lambda v: sorted(v)[len(v) // 2]
    jr = defaultdict(list)
    for x in ALL:
        if x.per == "monthly" and x.ln == "Al Juffair" and not x.commercial: jr[x.b].append(x.pr)
    lab = lambda b: t("studio" if b == "studio" else b + "-bedroom", {"studio": "استوديو", "1": "غرفة واحدة", "2": "غرفتان"}.get(b, b + " غرف"))
    jtxt = t(", ", "، ").join(f"{lab(b)} {t('about BHD', 'حوالي')} {money(med(v))}{t('', ' د.ب')}" for b, v in sorted(jr.items(), key=lambda q: str(q[0])) if b and len(v) >= 3)
    nr = sum(1 for x in ALL if x.rent and not x.commercial); ns = sum(1 for x in ALL if not x.rent and not x.commercial)
    top = [a for a, _ in Counter(x.ln for x in ALL if x.rent and not x.commercial).most_common(6)]
    qa = [
        (t("Where can I find flats for rent in Bahrain?", "أين أجد شققاً للإيجار في البحرين؟"),
         t(f"Khawla Real Estate has {nr} homes for rent on kr-sp.com today, updated daily, mostly in {', '.join(top)}. Every listing has photos, the price and a direct WhatsApp line to a licensed agent.",
           f"لدى خولة للعقارات {nr} عقاراً للإيجار على kr-sp.com اليوم، تُحدَّث يومياً، وأغلبها في {'، '.join(area_t(a) for a in top)}. كل إعلان فيه صور والسعر وتواصل مباشر عبر واتساب مع وسيط مرخص."), P("/rent/")),
        (t("Where can I buy property in Bahrain?", "أين أشتري عقاراً في البحرين؟"),
         t(f"We have {ns} apartments, villas and plots for sale across Bahrain, including off-plan projects. Message us on WhatsApp to arrange viewings.",
           f"لدينا {ns} شقة وفيلا وأرضاً للبيع في البحرين، منها مشاريع على الخارطة. راسلنا عبر واتساب لترتيب المعاينة."), P("/buy/")),
        (t("How much is rent in Juffair?", "كم الإيجار في الجفير؟"),
         t(f"Asking rents in Al Juffair right now: {jtxt} a month. Our market report shows typical rents for every area.", f"الإيجارات المطلوبة في الجفير حالياً شهرياً: {jtxt}. يعرض تقرير السوق الإيجارات المعتادة لكل منطقة."), P("/market/")),
        (t("Can foreigners buy property in Bahrain?", "هل يستطيع الأجانب شراء عقار في البحرين؟"),
         t("Yes. Foreigners can buy freehold property in Bahrain's designated freehold areas, such as Juffair, Seef, Amwaj Islands, Reef Island, Bahrain Bay and Diyar Al Muharraq.", "نعم. يستطيع الأجانب شراء عقار بنظام التملك الحر في المناطق المخصصة لذلك في البحرين، مثل الجفير والسيف وجزر أمواج وجزيرة الريف وخليج البحرين وديار المحرق."), P("/buy/")),
        (t("Does buying property in Bahrain give Golden Residency?", "هل يمنح شراء عقار في البحرين الإقامة الذهبية؟"),
         t(f"Bahrain's Golden Residency through property needs a property worth at least BD {money(GOLDEN)}, and other conditions apply. Approval is by the Bahrain government.", f"تتطلب الإقامة الذهبية في البحرين عن طريق العقار عقاراً لا تقل قيمته عن {money(GOLDEN)} د.ب، مع شروط أخرى. الموافقة من الجهات الرسمية في البحرين."), None),
        (t("How do I sell or rent out my property in Bahrain?", "كيف أبيع أو أؤجر عقاري في البحرين؟"),
         t("Send Khawla Real Estate the area, type and size on WhatsApp for a free valuation. We photograph, list and show the property, and prepare the contract.", "أرسل لخولة للعقارات المنطقة والنوع والمساحة عبر واتساب لتقييم مجاني. نحن نصوّر العقار وننشره ونعرضه ونجهّز العقد."), P("/sell/")),
        (t("Who can manage my rental property in Bahrain?", "من يدير عقاري المؤجر في البحرين؟"),
         t("Sahala Properties & Trading (RERA PM202508/1158) manages more than 100 properties for owners: tenants, rent collection, bills, maintenance and monthly statements.", "سهالة للعقارات والتجارة (ترخيص RERA PM202508/1158) تدير أكثر من 100 عقار للملاك: المستأجرون وتحصيل الإيجار والفواتير والصيانة والكشوف الشهرية."), "/#sahala"),
        (t("Is Khawla Real Estate licensed?", "هل خولة للعقارات مرخصة؟"),
         t("Yes. Khawla Real Estate is licensed by Bahrain's Real Estate Regulatory Authority (RERA), licence B201804/0115, CR 25342-1, and has worked in Bahrain real estate since 1991.", "نعم. خولة للعقارات مرخصة من مؤسسة التنظيم العقاري في البحرين (RERA) برقم B201804/0115 وسجل تجاري 25342-1، وتعمل في العقارات بالبحرين منذ 1991."), P("/agents/")),
    ]
    body = '<p class="lead">' + t("Quick answers for people looking to rent, buy, sell or let property in Bahrain.", "إجابات سريعة لمن يبحث عن استئجار أو شراء أو بيع أو تأجير عقار في البحرين.") + "</p>" + "".join(
        f'<h2>{e(q)}</h2><p>{e(a)}' + (f' <a href="{u}">{t("More", "المزيد")}</a>' if u else "") + "</p>" for q, a, u in qa)
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a, _ in qa]}]
    h1 = t("Bahrain Property: Questions and Answers", "العقارات في البحرين: أسئلة وأجوبة")
    return page("/faq/", t("Renting, Buying & Selling Property in Bahrain: FAQ | Khawla", "استئجار وشراء وبيع العقارات في البحرين: أسئلة شائعة | خولة"),
                t("Where to find flats for rent in Bahrain, Juffair rents, can foreigners buy, Golden Residency, and how to sell or let your property.", "أين تجد شققاً للإيجار في البحرين، إيجارات الجفير، تملك الأجانب، الإقامة الذهبية، وكيف تبيع أو تؤجر عقارك."),
                body, h1=h1, ld=ld, crumbs=[(t("Home", "الرئيسية"), "/"), (t("FAQ", "أسئلة شائعة"), "/faq/")])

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
- Main office (Sahala Properties): Office 55, Building 104, Manama Center, Manama, Bahrain
- Khawla Real Estate: Riffa office
- Instagram: @khawlarealestate (Khawla), @sahala.properties (Sahala); TikTok: @khawla.real.estate

## Live listings ({len(ALL)} on {UPDATED}, updated daily)
- Rentals: {SITE}/rent/
- For sale: {SITE}/buy/
- Commercial: {SITE}/commercial/
- All areas: {SITE}/areas/
- Sell or rent out your property (free valuation): {SITE}/sell/
- Questions and answers: {SITE}/faq/
- Market report (rents and prices by area): {SITE}/market/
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
    global LANG
    for d in ("property", "rent", "buy", "commercial", "areas", "market", "agents", "sell", "faq", "ar"):
        shutil.rmtree(d, ignore_errors=True)
    build_photos()
    urls = [("/", "1.0")]
    groups = {"rent": defaultdict(list), "buy": defaultdict(list), "commercial": defaultdict(list)}
    for x in ALL:
        deal = "commercial" if x.commercial else ("rent" if x.rent else "buy")
        groups[deal][x.ln].append(x)
        if x.district and x.district not in ("Manama", "Riffa"):
            groups[deal][x.district].append(x)
    for LANG in ("en", "ar"):
        for x in ALL:
            urls.append((build_listing(x), "0.6"))
        for x in CLOSED.values():
            build_listing(x)  # kept for a month, not in the sitemap
        for i, y in MOVED.items(): build_moved(CLOSED_ALL[i], y)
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
        urls.append((build_market(), "0.8"))
        urls.append((build_agents_index(), "0.7"))
        urls.append((build_sell(), "0.9"))
        urls.append((build_faq(groups), "0.8"))
        for k in AGENT_ORDER: urls.append((build_agent(k), "0.7"))
    LANG = "en"
    build_sitemap(urls)
    json.dump({x.id: x.url for x in ALL}, open("data/urls.json", "w"), separators=(",", ":"))
    build_llms(groups)
    print(f"{len(ALL)} listings, {len(CLOSED)} rented/sold kept, {len(MOVED)} re-posted redirects, {len(urls)} pages, {len(os.listdir('photos'))} photos")

if __name__ == "__main__":
    main()
