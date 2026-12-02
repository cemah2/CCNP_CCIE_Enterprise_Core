"""
Vérifications automatiques — Chapitre 19 (Roaming and Location Services)
Lancement :  python3 scripts/lab.py check part06-wireless/ch19-roaming-location [--level 1|2]
"""
import re


def l1_mobility(ctx):
    for wlc, peer in (("WLC1", "172.16.99.22"), ("WLC2", "172.16.99.21")):
        s = ctx.run(wlc, "show mobility summary")
        ctx.ok(re.search(r"Default Mobility Domain\.*\s*NETCORP\b", s), f"{wlc} : domaine de mobilité NETCORP")
        ctx.ok(re.search(rf"{re.escape(peer)}\s+NETCORP\s.*\bUp\b", s), f"{wlc} : pair {peer} dans le groupe NETCORP, état Up",
               "config mobility group member add <MAC du pair> <IP> NETCORP — des deux côtés ; UDP 16666 et EoIP doivent passer")


def l2_anchor(ctx):
    s = ctx.run("WLC2", "show interface summary")
    ctx.ok(re.search(r"^\s*guest\s+1\s+40\s+172\.16\.40\.22\s+Dynamic", s, re.M), "WLC2 : interface guest (VLAN 40, 172.16.40.22)")
    ctx.ok(ctx.ping("R1", "172.16.40.22"), "R1 → WLC2 sur le VLAN 40")
    a1 = ctx.run("WLC1", "show mobility anchor")
    ctx.ok(re.search(r"^\s*3\s+172\.16\.99\.22\s+Up", a1, re.M), "WLC1 (foreign) : WLAN 3 ancré sur WLC2, ancre Up",
           "config wlan mobility anchor add 3 172.16.99.22 (WLAN désactivé pendant la modification)")
    a2 = ctx.run("WLC2", "show mobility anchor")
    ctx.ok(re.search(r"^\s*3\s+172\.16\.99\.22\b", a2, re.M), "WLC2 : ancre locale pour le WLAN 3")
    w = ctx.run("WLC2", "show wlan 3")
    ctx.ok(re.search(r"Wi-Fi Protected Access \([^)]*\)\.+\s*Disabled", w), "WLC2 : WLAN 3 sans WPA (même sécurité que sur WLC1)")
    ctx.ok("WIFI-GUEST" in ctx.run("R1", "show ip dhcp pool"), "R1 : pool DHCP WIFI-GUEST")
    for wlc in ("WLC1", "WLC2"):
        ctx.ok(re.search(r"FT Support\.+\s*Enabled", ctx.run(wlc, "show wlan 1")), f"{wlc} : 802.11r activé sur le WLAN 1")


CHECKS = [
    (1, "Groupe de mobilité NETCORP", l1_mobility),
    (2, "Ancre invités et 802.11r", l2_anchor),
]
