#!/usr/bin/env python3
import base64, re, sys, time
import urllib.request, urllib.parse, http.cookiejar

HOST = "http://192.168.100.1"
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))

# Candidates ordered by likelihood for a generic (COMMON4) HG8145V5
CANDS = [
    ("root", "adminHW"),
    ("Epuser", "userEp"),
    ("telecomadmin", "admintelecom"),
]

def get_token():
    req = urllib.request.Request(HOST + "/asp/GetRandCount.asp", headers={"User-Agent": "Mozilla/5.0"})
    with OPENER.open(req, timeout=8) as r:
        body = r.read().decode("utf-8-sig", errors="replace").strip()
    return body

def attempt(user, password):
    token = get_token()
    data = urllib.parse.urlencode({
        "UserName": user,
        "PassWord": base64.b64encode(password.encode()).decode(),
        "Language": "english",
        "x.X_HW_Token": token,
    }).encode()
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Cookie": "Cookie=body:Language:english:id=-1",
        "Content-Type": "application/x-www-form-urlencoded",
        "Referer": HOST + "/login.asp",
    }
    req = urllib.request.Request(HOST + "/login.cgi", data=data, headers=headers)
    try:
        with OPENER.open(req, timeout=8) as r:
            body = r.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"HTTP error: {e}"
    if "index.asp" in body:
        return "SUCCESS: " + body[:300]
    if "pageName = '/'" in body:
        return "FAIL (bad creds / expired session)"
    if "LockLeftTime" in body or "lock" in body.lower():
        return "LOCKOUT or lock page: " + body[:300]
    return "UNKNOWN: " + body[:400]

for i, (u, p) in enumerate(CANDS):
    print(f"--- attempt {i+1}: {u} / {p}")
    print(attempt(u, p))
    if i < len(CANDS) - 1:
        time.sleep(3)
