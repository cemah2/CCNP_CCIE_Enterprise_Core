"""
Vérifications automatiques — Chapitre 25 (Secure Network Access Control)
Lancement :  python3 scripts/lab.py check part08-security/ch25-network-access-control [--level 1|2]
Prérequis : ISE configuré (§3) et les terminaux relancés après la configuration (shut / no shut ou clear access-session).
"""
import re


def session(ctx, port):
    out = ctx.run("SW1", "show access-session")
    m = re.search(rf"^Gi{re.escape(port)}\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", out, re.M)
    return m.groups() if m else None   # (MAC, méthode, domaine, état)


def addr(ctx, node):
    m = re.search(r"Ethernet0/0\s+(\d+\.\d+\.\d+\.\d+)", ctx.run(node, "show ip interface brief"))
    return m.group(1) if m else ""


def l1_radius(ctx):
    ctx.ok(ctx.ping("SW1", "172.16.30.10", source="Vlan99"), "SW1 → ISE (172.16.30.10) depuis Vlan99")
    srv = ctx.run("SW1", "show aaa servers")
    ctx.ok("172.16.30.10" in srv and re.search(r"State: current UP", srv), "SW1 : serveur RADIUS 172.16.30.10 joignable (current UP)",
           "radius server ISE1 · key identique dans ISE (Network Devices, adresse 172.16.99.101)")
    ctx.ok("dot1x system-auth-control" in ctx.run("SW1", "show running-config | include system-auth"), "SW1 : 802.1X activé globalement")


def l1_dot1x(ctx):
    s = session(ctx, "1/0/1")
    ctx.ok(s and s[1] == "dot1x" and s[3].startswith("Auth"), "Gi1/0/1 : PC1 authentifié par 802.1X",
           "PC1 : dot1x pae supplicant, credentials bob · ISE : EAP-MD5 autorisé, utilisateur bob")
    det = ctx.run("SW1", "show access-session interface GigabitEthernet1/0/1 details")
    ctx.ok(re.search(r"Vlan(?: Policy:| Group:\s*Vlan:)\s*10\b", det), "Gi1/0/1 : VLAN 10 renvoyé par ISE")
    ctx.ok(addr(ctx, "PC1").startswith("172.16.10."), "PC1 : adresse DHCP dans 172.16.10.0/24")


def l2_mab(ctx):
    for port, node, vlan in (("1/0/3", "PRN1", 30), ("1/0/4", "CAM1", 40)):
        s = session(ctx, port)
        ctx.ok(s and s[1] == "mab" and s[3].startswith("Auth"), f"Gi{port} : {node} authentifié par MAB",
               "mab sur le port, authentication order dot1x mab · ISE : MAB, « If user not found : Continue »")
        det = ctx.run("SW1", f"show access-session interface GigabitEthernet{port} details")
        ctx.ok(re.search(rf"Vlan(?: Policy:| Group:\s*Vlan:)\s*{vlan}\b", det), f"Gi{port} : VLAN {vlan} renvoyé par ISE")
        ctx.ok(addr(ctx, node).startswith(f"172.16.{vlan}."), f"{node} : adresse DHCP dans 172.16.{vlan}.0/24")
    s = session(ctx, "1/0/2")
    ctx.ok(s and s[1] == "dot1x" and s[3].startswith("Auth"), "Gi1/0/2 : WIN11 authentifié par 802.1X (PEAP)",
           "Windows : service « Configuration automatique de réseau câblé » démarré, PEAP-MSCHAPv2, utilisatrice alice")


def l4_exam(ctx):
    """Lab chronométré (§14) : VLAN critique, port multi-domain, journalisation."""
    run = ctx.run("SW1", "show running-config | include radius-server dead|radius-server deadtime")
    ctx.ok(re.search(r"dead-criteria time 10 tries 3", run), "Ex. 4 : dead-criteria 10 s × 3")
    ctx.ok(re.search(r"deadtime 5", run), "Ex. 4 : deadtime 5 min")
    for port in ("1/0/1", "1/0/6"):
        i = ctx.run("SW1", f"show running-config interface GigabitEthernet{port}")
        ctx.ok("server dead action authorize vlan 10" in i and "server alive action reinitialize" in i, f"Ex. 4 : Gi{port} VLAN critique 10 + reinitialize")
    i6 = ctx.run("SW1", "show running-config interface GigabitEthernet1/0/6")
    ctx.ok("host-mode multi-domain" in i6 and "voice vlan 20" in i6, "Ex. 5 : Gi1/0/6 multi-domain, VLAN voix 20")
    ctx.ok("order dot1x mab" in i6 and "mab" in i6 and "port-control auto" in i6 and "pae authenticator" in i6, "Ex. 5 : 802.1X puis MAB, port fermé par défaut")
    ctx.ok("timer reauthenticate server" in i6 and "authentication periodic" in i6, "Ex. 5 : réauthentification périodique par le serveur")
    ctx.ok("no-response action authorize vlan 40" in i6, "Ex. 5 : sans réponse → VLAN 40")
    ctx.ok("authentication open" not in i6, "C3 : pas de mode ouvert sur Gi1/0/6")
    for port in ("1/0/1", "1/0/2", "1/0/3", "1/0/4"):
        s = session(ctx, port)
        ctx.ok(s and s[3].startswith("Auth"), f"Ex. 7 : Gi{port} toujours autorisé")
    ctx.ok(re.search(r"State: current UP", ctx.run("SW1", "show aaa servers")), "Ex. 7 : ISE UP")
    lg = ctx.run("SW1", "show logging | include DOT1X-5|MAB-5")
    ctx.ok(bool(lg.strip()), "Ex. 6 : succès/échecs 802.1X/MAB présents dans le journal", "logging buffered informational ; shut/no shut d'un port pour générer un événement")


CHECKS = [
    (1, "RADIUS entre SW1 et ISE", l1_radius),
    (1, "802.1X du poste PC1", l1_dot1x),
    (2, "MAB, VLAN dynamiques et poste Windows", l2_mab),
    (4, "Lab chronométré : résilience et port multi-domain", l4_exam),
]
