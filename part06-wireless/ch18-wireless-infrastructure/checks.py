"""
Vérifications automatiques — Chapitre 18 (Wireless Infrastructure)
Lancement :  python3 scripts/lab.py check part06-wireless/ch18-wireless-infrastructure [--level 1|2]
Prérequis : assistant de 1er démarrage des deux vWLC terminé (Lab 1.1). Support WLC expérimental dans lab.py.
"""
import re


def wlc_ping(ctx, wlc, target):
    out = ctx.run(wlc, f"ping {target}", timeout=30)
    return re.search(r"Receive count=[1-9]", out) is not None


def l1_services(ctx):
    pool = ctx.run("R1", "show running-config | section ip dhcp pool AP-MGMT").replace(".", "").lower()
    ctx.ok("option 43 hex f108ac106315ac106316" in pool, "R1 : pool AP-MGMT avec l'option 43 (WLC1 puis WLC2)",
           "option 43 hex f108ac106315ac106316 : type f1, longueur 08, puis les deux adresses en hexadécimal")
    hosts = ctx.run("R1", "show hosts")
    ctx.ok(re.search(r"CISCO-CAPWAP-CONTROLLER\S*.*172\.16\.99\.21", hosts, re.I | re.S),
           "R1 : enregistrement DNS CISCO-CAPWAP-CONTROLLER.netcorp.local",
           "ip dns server · ip host CISCO-CAPWAP-CONTROLLER.netcorp.local 172.16.99.21 172.16.99.22")
    ctx.ok(ctx.ping("R1", "172.16.99.21"), "R1 → WLC1 (management 172.16.99.21)")
    ctx.ok(ctx.ping("R1", "172.16.99.22"), "R1 → WLC2 (management 172.16.99.22)")


def l1_interfaces(ctx):
    for wlc, n in (("WLC1", 21), ("WLC2", 22)):
        s = ctx.run(wlc, "show interface summary")
        ctx.ok(re.search(rf"^\s*corp\s+1\s+50\s+172\.16\.50\.{n}\s+Dynamic", s, re.M),
               f"{wlc} : interface dynamique corp (port 1, VLAN 50, 172.16.50.{n})",
               "config interface create corp 50 · address dynamic-interface · port · dhcp")
        ctx.ok(ctx.ping("R1", f"172.16.50.{n}"), f"R1 → {wlc} sur le VLAN 50 (trunk de bout en bout)")
        ctx.ok("172.16.99.254" in ctx.run(wlc, "show time"), f"{wlc} : serveur NTP 172.16.99.254")
        ctx.ok(wlc_ping(ctx, wlc, "172.16.99.254"), f"{wlc} → passerelle 172.16.99.254")


def l2_wlan(ctx):
    for wlc in ("WLC1", "WLC2"):
        s = ctx.run(wlc, "show wlan summary")
        for wid, name in ((1, "NETCORP-CORP"), (2, "NETCORP-DEVICES")):
            ctx.ok(re.search(rf"^\s*{wid}\s+{name}\s*/\s*{name}\s+Enabled\s+corp\b", s, re.M),
                   f"{wlc} : WLAN {wid} {name} activé sur l'interface corp")
    t = ctx.run("WLC1", "show advanced timers")
    ctx.ok(re.search(r"Heartbeat Timeout\.*\s*10\b", t), "WLC1 : heartbeat des AP à 10 s",
           "config advanced timers ap-heartbeat-timeout 10")
    ctx.ok("172.16.99.22" in ctx.run("WLC1", "show advanced backup-controller"), "WLC1 : WLC2 déclaré contrôleur de secours")
    ctx.ok("AP-HQ" in ctx.run("WLC1", "show wlan apgroups"), "WLC1 : groupe d'AP AP-HQ")
    ctx.ok("RF-HQ-5G" in ctx.run("WLC1", "show rf-profile summary"), "WLC1 : profil RF RF-HQ-5G")


CHECKS = [
    (1, "Services de découverte sur R1 (DHCP option 43, DNS)", l1_services),
    (1, "Interfaces des WLC et NTP", l1_interfaces),
    (2, "WLAN, disponibilité, groupe d'AP et profil RF", l2_wlan),
]
