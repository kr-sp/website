# Read-only probe of the Property Finder Enterprise API. Prints status codes and field names only, never secrets.
import os, json, base64, urllib.request, urllib.error
K, S = os.environ.get("PF_API_KEY", ""), os.environ.get("PF_API_SECRET", "")
out = {"have_key": bool(K), "have_secret": bool(S), "tries": []}
def call(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, str(e).encode()
def shape(b):
    try:
        j = json.loads(b)
    except Exception:
        return b[:200].decode("utf-8", "replace")
    def sk(x, d=0):
        if isinstance(x, dict): return {k: sk(v, d+1) if d < 3 else type(v).__name__ for k, v in x.items()}
        if isinstance(x, list): return [sk(x[0], d+1)] if x else []
        return type(x).__name__
    return sk(j)
token = None
basic = base64.b64encode(f"{K}:{S}".encode()).decode()
hosts = ["https://atlas.propertyfinder.com/v1"]
for h in hosts:
    for name, hdr, body in [
        ("json", {"Content-Type": "application/json"}, json.dumps({"apiKey": K, "apiSecret": S}).encode()),
        ("basic", {"Authorization": "Basic " + basic, "Content-Type": "application/json"}, json.dumps({"grant_type": "client_credentials"}).encode()),
    ]:
        st, b = call("POST", h + "/auth/token", hdr, body)
        rec = {"url": h + "/auth/token", "mode": name, "status": st, "shape": shape(b)}
        if st == 200:
            j = json.loads(b)
            token = j.get("accessToken") or j.get("access_token")
            rec["shape"] = {k: type(v).__name__ for k, v in j.items()}
        out["tries"].append(rec)
        if token: break
    if token:
        for p in ["/listings?page=1&perPage=2", "/listings?page=1&per_page=2", "/listings?page=1&perPage=2&filter[state]=live"]:
            st, b = call("GET", h + p, {"Authorization": "Bearer " + token, "Accept": "application/json"})
            out["tries"].append({"url": h + p, "status": st, "shape": shape(b)})
        break
os.makedirs("probe", exist_ok=True)
json.dump(out, open("probe/result.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:3000])
