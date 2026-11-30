#!/usr/bin/env python3
"""Authenticated request helper for the HG8145V5 web UI."""
import base64, json, sys, time, urllib.request, urllib.parse, http.cookiejar

H = "http://192.168.100.1"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Referer": H + "/index.asp"}

class Session:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))

    def raw(self, path, data=None, extra=None):
        h = dict(UA)
        if extra:
            h.update(extra)
        if data is not None:
            h["Content-Type"] = "application/x-www-form-urlencoded"
        r = urllib.request.Request(H + path, data=data, headers=h)
        with self.op.open(r, timeout=20) as resp:
            return resp.read().decode("utf-8-sig", errors="replace")

    def login(self, user="telecomadmin", password="admintelecom"):
        self.raw("/login.asp")
        time.sleep(1)
        tok = self.raw("/asp/GetRandCount.asp").strip()
        time.sleep(1)
        data = urllib.parse.urlencode({
            "UserName": user,
            "PassWord": base64.b64encode(password.encode()).decode(),
            "Language": "english",
            "x.X_HW_Token": tok,
        }).encode()
        body = self.raw("/login.cgi", data, {
            "Referer": H + "/login.asp",
            "Cookie": "Cookie=body:Language:english:id=-1",
        })
        return "pageName = 'index.asp'" in body

    def token(self):
        return self.raw("/html/ssmp/common/GetRandToken.asp").strip()

if __name__ == "__main__":
    s = Session()
    print("login:", s.login())
    for p in sys.argv[1:]:
        print("=== " + p)
        try:
            body = s.raw(p)
            fn = "/tmp/opencode/fetch_" + p.strip("/").replace("/", "_")
            open(fn, "w").write(body)
            print(f"saved {fn} ({len(body)} bytes)")
            print(body[:1500])
        except Exception as e:
            print("ERR", e)
        time.sleep(1)
