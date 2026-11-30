#!/usr/bin/env python3
import pexpect, sys, time

cmd = ("sshpass -p adminHW ssh -tt "
       "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
       "-o HostKeyAlgorithms=ssh-rsa -o PubkeyAcceptedAlgorithms=ssh-rsa "
       "-o KexAlgorithms=diffie-hellman-group14-sha256 "
       "-c aes128-ctr -m hmac-sha2-256 -o RequiredRSASize=512 "
       "root@192.168.100.1")

c = pexpect.spawn(cmd, encoding="utf-8", timeout=15, dimensions=(40, 140))
c.logfile_read = sys.stdout

def step(line, patterns, waits=4):
    time.sleep(0.5)
    print(f"\n>>> {line}")
    c.sendline(line)
    try:
        i = c.expect(patterns, timeout=waits)
        print(f"\n[matched pattern {i}]")
        return i
    except Exception as e:
        print(f"\n[timeout waiting after {line}: {e}]")
        return -1

try:
    c.expect(r"WAP>|[$#] ", timeout=20)
    print("\n--- CLI ready")
    i = step("su", [r"[Pp]assword:", r"WAP>", r"[$#] ", r"ERROR"])
    if i == 0:
        step("adminHW", [r"WAP>", r"[$#] ", r"ERROR", r"[Pp]assword:"])
    step("shell", [r"WAP\(Dopra Linux\)[#>]", r"[$#] ", r"WAP>", r"ERROR"])
    for cmdline in ["id", "uname -a", "pwd", "ls /mnt/jffs2 | head"]:
        step(cmdline, [r"WAP\(Dopra Linux\)[#>]", r"[$#] ", r"WAP>", r"ERROR"])
except Exception as e:
    print("\nERR:", e)
finally:
    time.sleep(1)
    c.close(force=True)
