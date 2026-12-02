"""
Vérifications automatiques — Chapitre 30 (lab d'intégration NetCorp)
Lancement :  python3 scripts/lab.py check part10-final/ch30-integration --level N
Le niveau N vérifie les journées 1 à N (1 : campus L2 · 2 : passerelles et OSPF · 3 : BGP et NAT · 4 : agence · 5 : services).
"""
import re


def established(summary: str, neighbor: str) -> bool:
    """Ligne du voisin dans show ip bgp summary : un nombre de préfixes en dernière colonne = session établie."""
    m = re.search(rf"^{re.escape(neighbor)}\s.*\s(\S+)\s*$", summary, re.M)
    return bool(m and m.group(1).isdigit())


def j1_campus(ctx):
    tr = ctx.run("HQ-ACC1", "show interfaces trunk")
    ctx.ok(all(re.search(rf"^{p}\s+on\s+802\.1q\s+trunking\s+999", tr, re.M) for p in ("Et0/0", "Et0/1")),
           "HQ-ACC1 : trunks Et0/0 et Et0/1 (802.1Q, natif 999)")
    ec = ctx.run("HQ-DSW1", "show etherchannel summary")
    ctx.ok(re.search(r"Po1\(SU\)\s+LACP\s+Et0/1\(P\)\s+Et0/2\(P\)", ec), "HQ-DSW1 : Po1 en LACP, deux membres actifs",
           "channel-group 1 mode active des deux côtés, configurations de trunk identiques")
    for sw, vlan in (("HQ-DSW1", 10), ("HQ-DSW2", 20)):
        ctx.ok("This bridge is the root" in ctx.run(sw, f"show spanning-tree vlan {vlan}"), f"{sw} : racine du VLAN {vlan}")
    bg = ctx.run("HQ-ACC1", "show spanning-tree interface Ethernet0/2 detail")
    ctx.ok(re.search(r"(?i)bpdu guard is enabled", bg), "HQ-ACC1 : BPDU Guard sur le port de HQ-PC1")


def j2_gateways(ctx):
    for sw, vlan in (("HQ-DSW1", 10), ("HQ-DSW2", 20)):
        ctx.ok(re.search(rf"Vl{vlan}\s+{vlan}\s+110\s+P\s+Active", ctx.run(sw, "show standby brief")),
               f"{sw} : HSRP actif du VLAN {vlan} (aligné sur la racine STP)")
    nb = ctx.run("HQ-EDGE1", "show ip ospf neighbor")
    ctx.ok(len(re.findall(r"\bFULL\b", nb)) >= 2, "HQ-EDGE1 : voisins OSPF FULL avec les deux distributions")
    ctx.ok(ctx.ping("HQ-PC1", "10.255.255.1"), "HQ-PC1 → HQ-EDGE1")
    ctx.ok(ctx.ping("HQ-PC2", "10.255.255.1"), "HQ-PC2 → HQ-EDGE1")


def j3_internet(ctx):
    s = ctx.run("HQ-EDGE1", "show ip bgp summary")
    ctx.ok(established(s, "100.64.1.2") and established(s, "100.64.2.2"), "HQ-EDGE1 : sessions eBGP établies avec FAI1 et FAI2")
    d = ctx.run("HQ-EDGE1", "show ip bgp 0.0.0.0")
    ctx.ok(re.search(r"100\.64\.1\.2 from 100\.64\.1\.2.*?localpref 200.*?best", d, re.S), "Sortie préférée par FAI1 (local-preference 200)",
           "route-map ISP1-IN (set local-preference 200) en entrée vers 100.64.1.2")
    p2 = ctx.run("ISP2", "show ip bgp 203.0.113.0")
    ctx.ok("65001 65001 65001" in p2, "FAI2 reçoit 203.0.113.0/24 allongé (AS-path prepend)")
    ctx.ok("10.1.101.0" not in ctx.run("ISP1", "show ip bgp"), "Aucun préfixe interne annoncé aux FAI (filtre sortant)")
    ctx.ok(ctx.ping("HQ-PC1", "198.51.100.1"), "HQ-PC1 → Internet (198.51.100.1)")
    ctx.ok(ctx.ping("HQ-PC2", "192.0.2.1"), "HQ-PC2 → Internet (192.0.2.1)")
    ctx.ok("203.0.113.1" in ctx.run("HQ-EDGE1", "show ip nat translations"), "HQ-EDGE1 : traductions PAT vers 203.0.113.1")


def j4_branch(ctx):
    t = ctx.run("HQ-EDGE1", "show interfaces Tunnel0")
    ctx.ok(re.search(r"Tunnel0 is up, line protocol is up", t), "HQ-EDGE1 : Tunnel0 up/up")
    sa = ctx.run("HQ-EDGE1", "show crypto ipsec sa | include pkts encaps")
    ctx.ok(re.search(r"#pkts encaps: [1-9]", sa), "Tunnel chiffré : paquets encapsulés par IPsec")
    ctx.ok(re.search(r"10\.255\.255\.11\s.*FULL.*Tunnel0", ctx.run("HQ-EDGE1", "show ip ospf neighbor")), "OSPF à travers le tunnel avec BR1-RTR")
    ctx.ok(ctx.ping("BR1-PC1", "172.16.10.11"), "BR1-PC1 → HQ-PC1 à travers le tunnel")
    ctx.ok(ctx.ping("BR1-PC1", "198.51.100.1"), "BR1-PC1 → Internet par le siège (NAT sur HQ-EDGE1)")
    r = ctx.run("BR1-RTR", "show ip route 100.64.1.1")
    ctx.ok("100.64.11.1" in r and "Tunnel0" not in r, "BR1-RTR : l'extrémité du tunnel est jointe hors du tunnel (pas de routage récursif)")


def j5_services(ctx):
    ctx.ok(re.search(r"Clock is synchronized", ctx.run("HQ-EDGE1", "show ntp status")), "HQ-EDGE1 : synchronisé sur FAI1",
           "ntp server 100.64.1.2 (la synchronisation prend quelques minutes)")
    ctx.ok("10.255.255.1" in ctx.run("HQ-DSW1", "show ntp associations"), "HQ-DSW1 : serveur NTP 10.255.255.1")
    for r in ("HQ-EDGE1", "BR1-RTR", "HQ-DSW1"):
        ctx.ok(re.search(r"SSH Enabled - version 2\.0", ctx.run(r, "show ip ssh")), f"{r} : SSH version 2")
        ctx.ok("transport input ssh" in ctx.run(r, "show running-config | section line vty"), f"{r} : vty en SSH seulement")


CHECKS = [
    (1, "Journée 1 — campus L2", j1_campus),
    (2, "Journée 2 — passerelles et OSPF", j2_gateways),
    (3, "Journée 3 — Internet (BGP, NAT)", j3_internet),
    (4, "Journée 4 — agence (GRE/IPsec)", j4_branch),
    (5, "Journée 5 — services (NTP, SSH)", j5_services),
]
