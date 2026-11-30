#!/usr/bin/env python3
import base64, urllib.request, urllib.parse, http.cookiejar

HOST = "http://192.168.100.1"
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))
H = {"User-Agent": "Mozilla/5.0"}

def fetch(path, data=None, referer=None):
    hdr = dict(H)
    if referer:
        hdr["Referer"] = referer
    if data is not None:
        hdr["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(HOST + path, data=data, headers=hdr)
    with OPENER.open(req, timeout=8) as r:
        return r.read().decode("utf-8-sig", errors="replace")

import time
tok = fetch("/asp/GetRandCount.asp").strip()
print("token:", repr(tok))
time.sleep(2)
data = urllib.parse.urlencode({
    "UserName": "telecomadmin",
    "PassWord": base64.b64encode(b"admintelecom").decode(),
    "Language": "english",
    "x.X_HW_Token": tok,
}).encode()
hdr = dict(H)
hdr["Cookie"] = "Cookie=body:Language:english:id=-1"
hdr["Content-Type"] = "application/x-www-form-urlencoded"
hdr["Referer"] = HOST + "/login.asp"
with OPENER.open(urllib.request.Request(HOST + "/login.cgi", data=data, headers=hdr), timeout=8) as r:
    loginbody = r.read().decode(errors="replace")
print("login result:", "SUCCESS" if "index.asp" in loginbody else "FAIL")
print("login body:", repr(loginbody[:400]))
print("cookies after login:", [(c.name, c.value) for c in CJ])

for p in ["/index.asp", "/CustomApp/mainpage.asp", "/refresh.asp", "/asp/GetRandCount.asp"]:
    print("=== ", p)
    try:
        b = fetch(p, referer=HOST + "/index.asp")
        print(b[:500].replace("\n", " "))
    except Exception as e:
        print("ERR", e)
