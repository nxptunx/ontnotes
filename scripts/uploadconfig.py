#!/usr/bin/env python3
import base64, re, sys, time
import requests

H = "http://192.168.100.1"
s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})

# --- login ---
s.get(H + "/login.asp", timeout=20)
time.sleep(1)
tok = s.get(H + "/asp/GetRandCount.asp", timeout=20).text.lstrip("\ufeff").strip()
time.sleep(1)
r = s.post(H + "/login.cgi", data={
    "UserName": "telecomadmin",
    "PassWord": base64.b64encode(b"admintelecom").decode(),
    "Language": "english",
    "x.X_HW_Token": tok,
}, headers={
    "Referer": H + "/login.asp",
    "Cookie": "Cookie=body:Language:english:id=-1",
}, timeout=20)
print("login:", "OK" if "pageName = 'index.asp'" in r.text else "FAILED")
if "pageName = 'index.asp'" not in r.text:
    sys.exit(1)
time.sleep(1)

# --- get fresh tokens from config page ---
page = s.get(H + "/html/ssmp/cfgfile/cfgfile.asp", timeout=20).text
mt = re.search(r"RequestToken=([0-9a-f]+)", page)
mo = re.search(r'name="onttoken"[^>]*value="([0-9a-f]+)"', page)
if not (mt and mo):
    sys.exit("tokens not found")
reqtok, onttk = mt.group(1), mo.group(1)
print("RequestToken:", reqtok)
print("onttoken:", onttk)
time.sleep(1)

url = (H + "/html/ssmp/cfgfile/cfgfileupload.cgi?RequestFile=html/ssmp/reset/reset.asp"
       "&FileType=config&RequestToken=" + reqtok)
with open("/tmp/opencode/config_modified.xml", "rb") as f:
    try:
        r = s.post(url, data={"onttoken": onttk},
                   files={"browse": ("config.xml", f, "application/xml")},
                   timeout=40)
        print("upload status:", r.status_code, "len:", len(r.content))
        print("body:", r.text[:500])
    except Exception as e:
        print("upload exception (device may be rebooting):", e)
