"""
Vérifications automatiques — Chapitre 21 (Troubleshooting Wireless Connectivity)
Bilan de santé complet du lab sans-fil (chapitres 18 à 20).
Lancement :  python3 scripts/lab.py check part06-wireless/ch21-wireless-troubleshooting [--level 1|2]
"""
import re

EXCLUDED = {"172.16.99.1 172.16.99.99", "172.16.99.200 172.16.99.254", "172.16.50.1 172.16.50.99",
            "172.16.50.200 172.16.50.254", "172.16.40.1 172.16.40.99", "172.16.40.200 172.16.40.254"}


def wlc_ping(ctx, wlc, target):
    return re.search(r"Receive count=[1-9]", ctx.run(wlc, f"ping {target}", timeout=30)) is not None


def l1_infra(ctx):
    tr = ctx.run("SW1", "show interfaces trunk")
    for port in ("Et0/1", "Et0/2"):
        allowed = re.findall(rf"^{port}\s+(\S+)\s*$", tr, re.M)
        ctx.ok(len(allowed) >= 1 and all(v in allowed[0].split(",") for v in ("40", "50", "99")),
               f"SW1 : trunk {port} autorise 40, 50 et 99")
    ex = set(re.findall(r"ip dhcp excluded-address (\S+ \S+)", ctx.run("R1", "show running-config | include excluded-address")))
    ctx.ok(ex == EXCLUDED, "R1 : plages exclues du DHCP conformes (aucun pool vidé)", "show running-config | include excluded")
    for wlc, n in (("WLC1", 21), ("WLC2", 22)):
        ctx.ok(ctx.ping("R1", f"172.16.99.{n}"), f"R1 → {wlc} (management)")
        m = ctx.run(wlc, "show interface detailed management")
        ctx.ok(re.search(r"Gateway\.+\s*172\.16\.99\.254", m), f"{wlc} : passerelle de management 172.16.99.254")


def l1_wlc(ctx):
    for wlc in ("WLC1", "WLC2"):
        s = ctx.run(wlc, "show wlan summary")
        en = re.findall(r"^\s*([123])\s+\S+\s*/\s*\S+\s+Enabled", s, re.M)
        ctx.ok(sorted(en) == ["1", "2", "3"], f"{wlc} : WLAN 1, 2 et 3 activés")
        for band in ("802.11a", "802.11b"):
            ctx.ok(re.search(rf"{re.escape(band)} Network\.+\s*Enabled", ctx.run(wlc, f"show {band}")), f"{wlc} : réseau {band} activé")
    g = ctx.run("WLC2", "show interface detailed guest")
    ctx.ok(re.search(r"Primary DHCP Server\.+\s*172\.16\.40\.254", g), "WLC2 : serveur DHCP 172.16.40.254 sur l'interface guest")


def l2_services(ctx):
    for wlc, peer in (("WLC1", "172.16.99.22"), ("WLC2", "172.16.99.21")):
        ctx.ok(re.search(rf"{re.escape(peer)}\s+NETCORP\s.*\bUp\b", ctx.run(wlc, "show mobility summary")), f"{wlc} : pair de mobilité Up")
    ctx.ok(re.search(r"^\s*3\s+172\.16\.99\.22\s+Up", ctx.run("WLC1", "show mobility anchor"), re.M), "WLC1 : ancre invités Up")
    ctx.ok(re.search(r"172\.16\.30\.10\s+1812\s+Enabled", ctx.run("WLC1", "show radius summary")), "WLC1 : RADIUS activé")
    ctx.ok(wlc_ping(ctx, "WLC1", "172.16.30.10"), "WLC1 → ISE")


CHECKS = [
    (1, "Infrastructure filaire (trunks, DHCP, management)", l1_infra),
    (1, "Contrôleurs (WLAN, radios, interfaces)", l1_wlc),
    (2, "Mobilité, ancre et RADIUS", l2_services),
]
