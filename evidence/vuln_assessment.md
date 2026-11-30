# Vulnerability Assessment — 192.168.100.1

**Date:** 2026-11-30  
**Assessor host:** 192.168.100.244 (Kali Linux)  
**Scope:** Non-invasive network reconnaissance and version/fingerprint-based vulnerability identification. No disruptive exploit was executed against the target.

## Target profile

| Item | Value |
|---|---|
| Device | Huawei EchoLife HG8145V5 ONT / home gateway |
| MAC / vendor | `xx:xx:xx:xx:xx:xx` (Huawei Technologies) |
| OS | Linux 4.4.219 (aarch64) — detected via UPnP banner and nmap OS fingerprint |
| Web assets | Dated `20220705…` (build ≈ July 2022); `APPVersion = 1.1.1.1` |
| Certificates | `CN=ont.huawei.com` (port 80), `CN=ONT-Plugin` (port 27998), self-signed by `Huawei Fixed Network Product CA` |
| Config mode | `COMMON4` (generic, not ISP-customised) |

Open TCP ports (full 1–65535 scan): `53`, `80`, `27998`, `37443`, `37444`.  
Filtered: `21`, `22`, `23`, `8022`.  
Open UDP: `53`, `67` (DHCP), `1900` (SSDP).

---

## Findings

### 1. High — Pre-authentication stack buffer overflow in `ont-Plugin` (TCP 27998)

**Evidence**
- TLS listener on 27998 presents `CN=ONT-Plugin, O=Huawei, C=CN`.
- Protocol is a 4-byte big-endian length-prefixed JSON request; responses are likewise length-prefixed, e.g. `{"Result":"0","FailReason":"Invalid Request"}` for any malformed request. Reproduced locally with a Python TLS client.
- A public proof-of-concept for this exact model and port describes a fixed 20480-byte stack buffer with no validation of the declared input length; a body ≥ 20480 bytes overflows it and crashes the handler **without authentication**.
- Source: https://github.com/granita112/hg8145v5 (public PoC repository). No CVE was found assigned to this issue.

**Impact:** Denial of service of the plugin daemon; because it is a stack overflow, code execution is plausible but **not verified** here.

**Status:** Not exercised against the live device — doing so would crash the service. Identification is based on the exact service fingerprint matching the published PoC.

**Recommendation:** Restrict TCP 27998 to trusted management hosts, and obtain firmware from the ISP/Huawei that fixes the daemon. Report to Huawei PSIRT if not already disclosed.

---

### 2. High — End-of-life Linux kernel 4.4.219

**Evidence:** nmap service fingerprint on port 37443 reports `Portable SDK for UPnP devices 1.12.0 (Linux 4.4.219; UPnP 1.0)`; OS detection reports Linux 3.x/4.x/5.x, matching a 4.4 long-term branch.

**Impact:** Kernel 4.4 reached end of life in 2022 and accumulates many published privilege-escalation and memory-corruption CVEs. Exploitability from the LAN depends on enabled features and compiler/config mitigations.

**Recommendation:** Update to vendor firmware with a supported kernel; isolate the ONT management plane from general LAN/Wi-Fi clients.

---

### 3. Medium — Outdated libupnp 1.12.0 (CVE-2020-13848 and related)

**Evidence:** Port 37443 fingerprinted as libupnp/Portable SDK for UPnP devices **1.12.0**; UDP 1900 (SSDP) is exposed. libupnp ≤ 1.12.1 is affected by **CVE-2020-13848** — NULL-pointer dereference / crash from a crafted SSDP message — plus older SSDP parser overflows.

**Impact:** Remote (adjacent-network) denial of service of the UPnP daemon. SSDP M-SEARCH probes from this host received no response, so the discovery side appears quiet, but the TCP listener is active.

**Recommendation:** Disable UPnP if unused; otherwise apply firmware with libupnp ≥ 1.14.x and block UDP 1900 / TCP 37443 from untrusted segments.

---

### 4. Medium — Deprecated TLS 1.1 enabled on management web port

**Evidence:** `nmap --script ssl-enum-ciphers -p 80` shows both `TLSv1.1` and `TLSv1.2` accepted on port 80 (least strength A). Port 80 also answers TLS directly (`openssl s_client -connect …:80` succeeds with `TLSv1.2/ECDHE-RSA-AES128-GCM-SHA256`) as well as plain HTTP — an unusual dual-protocol configuration. Certificate is self-signed (`CN=ont.huawei.com`, valid 2020–2030).

**Impact:** TLS 1.1 is deprecated (RFC 8996) and subject to downgrade/legacy-cipher attacks; self-signed cert provides no authenticity, so LAN MITM is possible. HTTP-on-80 with TLS increases misconfiguration/scanning noise.

**Recommendation:** Disable TLS 1.1, serve HTTPS on 443 with a trusted certificate, and redirect plain HTTP.

---

### 5. Medium — Open recursive DNS resolver

**Evidence:** `dig @192.168.100.1 example.com A` returns `flags: qr rd ra` with real external answers (`104.20.23.154`, `172.66.147.243`). CHAOS `version.bind` queries time out, so version disclosure is limited.

**Impact:** The device acts as a recursive resolver for LAN clients. If reachable from a broader network it can be abused for DNS amplification/reflection and cache poisoning; it also leaks browsing-resolution activity to the ONT.

**Recommendation:** Restrict recursion to the local LAN subnets and rate-limit/limit query sources.

---

### 6. Medium (conditional) — CVE-2025-49599 applicability

**Evidence:** CVE-2025-49599 affects Huawei EG8145V5 / HG8145V5 devices through **V5R019C00S100** (and EG8145V5-V2 through V5R021C00S184). It allows the `Epuser` account to disable the ONT firewall (e.g. unblocking SSH/TELNET). Web assets date to 2022, which is consistent with affected builds, but the exact firmware string was **not obtainable without authentication**.

**Impact:** An adjacent attacker with the low-privilege `Epuser` account can weaken device firewalling.

**Recommendation:** Check the firmware version in the authenticated web UI; if ≤ V5R019C00S100, update. Ensure `Epuser` uses a unique, non-default password.

---

### 7. Low — Web session design: no cookies, single session bound to client IP

**Evidence:** Public reverse-engineering notes for this exact model (https://github.com/hg/Huawei-HG8145V5-reboot/blob/master/FINDINGS.md) document that `/login.cgi` sends no `Set-Cookie`; the authenticated session is tracked by **source IP**, only one web session is supported, and the CSRF/one-time token is embedded in the page and obtainable from `/asp/GetRandCount.asp` (verified reachable unauthenticated in this assessment).

**Impact:** Session state can be pre-empted by an attacker able to spoof the victim's LAN IP, and a new login kicks the legitimate user (session denial). Token endpoints are accessible pre-auth.

**Recommendation:** Prefer server-issued, cryptographically random session cookies with `HttpOnly`/`Secure`/`SameSite`, and rotate tokens per session.

---

### 8. Informational — Default credentials not tested

The UI enforces a lockout after 3 failed logins (`errloginlockNum = 3`). To avoid locking the device owner out, no password guessing was performed. Commonly reported defaults for this model are `root`/`admin` and `Epuser`/`userEp`; the `COMMON4` config mode is generic, so ISP-specific credentials may be printed on the device label. **Verify and change these manually.**

---

## Positive observations

- FTP (21), SSH (22), Telnet (23) and port 8022 are **filtered** — remote management is not exposed over TCP.
- Web UI sets `X-Frame-Options`, `X-XSS-Protection` and a `Content-Security-Policy` header.
- TLS 1.2 with AEAD ciphers is available (though TLS 1.1 should be removed).

## Prioritised remediation

1. Update ONT firmware (addresses kernel, libupnp, and likely the `ont-Plugin` overflow); ask the ISP for a fixed build.
2. Block/limit access to TCP 27998 and TCP 37443/UDP 1900 from LAN clients that do not need them.
3. Disable UPnP and restrict DNS recursion to needed subnets.
4. Remove TLS 1.1; move management HTTPS to port 443 with a trusted certificate.
5. Set strong unique passwords for all accounts; confirm no defaults remain.
6. Isolate the ONT management network from general Wi-Fi/LAN traffic (management VLAN / firewall rules).

## Tooling / evidence files

- `/tmp/opencode/nmap_initial.txt`, `/tmp/opencode/nmap_alltcp.txt`, `/tmp/opencode/nmap_udp.txt`
- `/tmp/opencode/ont_login.html`
- `/tmp/opencode/probe27998.py`, `/tmp/opencode/msearch.py`

**Note:** This assessment intentionally stopped short of exploiting the buffer overflow or logging in with guessed credentials. Findings 1, 6 and 7 are version/fingerprint-based and should be confirmed by the device owner or through an authorised, coordinated test.
