"""
Vérifications automatiques — Chapitre 20 (Authenticating Wireless Clients)
Lancement :  python3 scripts/lab.py check part06-wireless/ch20-wireless-auth [--level 1|2]
Le niveau 2 interroge ISE : nœud ISE démarré, WLC1 déclaré comme équipement réseau et utilisateur alice créé.
"""
import re
import time


def wlc_ping(ctx, wlc, target):
    return re.search(r"Receive count=[1-9]", ctx.run(wlc, f"ping {target}", timeout=30)) is not None


def l1_wlan_security(ctx):
    s = ctx.run("WLC1", "show radius summary")
    ctx.ok(re.search(r"172\.16\.30\.10\s+1812\s+Enabled", s), "WLC1 : serveur RADIUS 172.16.30.10:1812 activé",
           "config radius auth add 1 172.16.30.10 1812 ascii <secret>  (puis config radius auth enable 1 si besoin)")
    w1 = ctx.run("WLC1", "show wlan 1")
    ctx.ok(re.search(r"Authentication\.+\s*172\.16\.30\.10", w1), "WLC1 : WLAN 1 associé au serveur RADIUS 1",
           "config wlan radius_server auth add 1 1")
    ctx.ok(re.search(r"802\.1x\.+\s*Enabled", w1, re.I), "WLC1 : WLAN 1 en 802.1X")
    for wlc in ("WLC1", "WLC2"):
        w2 = ctx.run(wlc, "show wlan 2")
        ctx.ok(re.search(r"PSK\.+\s*Enabled", w2), f"{wlc} : WLAN 2 en PSK")
        w3 = ctx.run(wlc, "show wlan 3")
        ctx.ok(re.search(r"Web Based Authentication\.+\s*Enabled", w3), f"{wlc} : WLAN 3 en WebAuth",
               "config wlan security web-auth enable 3 (et pas web-passthrough)")
    ctx.ok("guest1" in ctx.run("WLC2", "show netuser summary"), "WLC2 (ancre) : compte invité guest1")


def l2_radius(ctx):
    ctx.ok(wlc_ping(ctx, "WLC1", "172.16.30.10"), "WLC1 → ISE (172.16.30.10)")
    ctx.run("WLC1", "test aaa radius username alice password NetCorpAlice1 wlan-id 1")
    time.sleep(6)
    r = ctx.run("WLC1", "test aaa show radius")
    ctx.ok(re.search(r"Result Code:\s*Success", r, re.I), "WLC1 : test RADIUS d'alice accepté par ISE",
           "ISE : Network Device WLC1 + secret identique, utilisateur alice ; R1/SW1 ne doivent pas bloquer UDP 1812")


CHECKS = [
    (1, "Sécurité des WLAN (802.1X, PSK, WebAuth)", l1_wlan_security),
    (2, "Authentification RADIUS de bout en bout (ISE)", l2_radius),
]
