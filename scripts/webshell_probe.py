#!/usr/bin/env python3
import base64, time, urllib.request, urllib.parse, http.cookiejar

H = "http://192.168.100.1"
CJ = http.cookiejar.CookieJar()
OP = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}

def req(path, data=None, extra=None):
    h = dict(UA)
    if extra:
        h.update(extra)
    if data is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    r = urllib.request.Request(H + path, data=data, headers=h)
    with OP.open(r, timeout=20) as resp:
        return resp.read().decode("utf-8-sig", errors="replace"), dict(resp.headers)

def show(label, body, headers=None):
    page = "index.asp" if "pageName = 'index.asp'" in body else ("/" if "pageName = '/'" in body else "?")
    print(f"[{label}] page={page} len={len(body)}")

# 1. login page
b, _ = req("/login.asp")
show("login.asp", b)
time.sleep(2)

# 2. token
b, _ = req("/asp/GetRandCount.asp")
tok = b.strip()
print("token:", repr(tok))
time.sleep(2)

# 3. login
data = urllib.parse.urlencode({
    "UserName": "telecomadmin",
    "PassWord": base64.b64encode(b"admintelecom").decode(),
    "Language": "english",
    "x.X_HW_Token": tok,
}).encode()
b, hdr = req("/login.cgi", data, {
    "Referer": H + "/login.asp",
    "Cookie": "Cookie=body:Language:english:id=-1",
})
show("login.cgi", b)
print("login headers:", {k: v for k, v in hdr.items() if k.lower() in ("set-cookie", "location", "content-type")})
print("jar:", [(c.name, c.value) for c in CJ])
time.sleep(2)

# 4. authenticated pages
for p in ["/index.asp", "/CustomApp/mainpage.asp", "/refresh.asp",
          "/html/ssmp/accoutcfg/ontmngt.asp"]:
    try:
        b, _ = req(p, extra={"Referer": H + "/index.asp"})
        show(p, b)
        open("/tmp/opencode/auth_" + p.strip("/").replace("/", "_"), "w").write(b)
    except Exception as e:
        print(f"[{p}] ERR {e}")
    time.sleep(2)
