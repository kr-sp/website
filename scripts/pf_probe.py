# Read-only probe of the Property Finder Enterprise API. Never prints the key, secret or token.
import os, json, urllib.request, urllib.error
B = "https://atlas.propertyfinder.com/v1"
def call(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
st, b = call("POST", B + "/auth/token", {"Content-Type": "application/json"},
             json.dumps({"apiKey": os.environ["PF_API_KEY"], "apiSecret": os.environ["PF_API_SECRET"]}).encode())
tok = json.loads(b)["accessToken"]
H = {"Authorization": "Bearer " + tok, "Accept": "application/json"}
out = {}
for q in ["", "&filter[state]=live", "&filter[state][type]=live", "&filter[stage]=live"]:
    st, b = call("GET", B + "/listings?page=1&perPage=1" + q, H)
    out["count" + q] = [st, json.loads(b).get("pagination") if st == 200 else b[:200].decode()]
st, b = call("GET", B + "/listings?page=1&perPage=3", H)
L = json.loads(b)["results"]
def strip(x):
    if isinstance(x, dict): return {k: strip(v) for k, v in x.items() if k not in ("email", "phone", "mobile", "photos", "description")}
    if isinstance(x, list): return [strip(v) for v in x[:3]]
    return x
out["sample"] = [strip(l) for l in L]
lid = L[0]["location"]["id"]
for p in [f"/locations?filter[id]={lid}", f"/locations/{lid}", f"/locations?search=Seef"]:
    st, b = call("GET", B + p, H); out[p] = [st, b[:1500].decode("utf-8", "replace")]
for p in ["/users?page=1&perPage=20"]:
    st, b = call("GET", B + p, H)
    try: out[p] = [st, [{k: u.get(k) for k in ("id", "firstName", "lastName", "publicProfile")} for u in json.loads(b).get("data", json.loads(b).get("results", []))]]
    except Exception: out[p] = [st, b[:800].decode("utf-8", "replace")]
os.makedirs("probe", exist_ok=True)
json.dump(out, open("probe/result.json", "w"), indent=1, ensure_ascii=False)
