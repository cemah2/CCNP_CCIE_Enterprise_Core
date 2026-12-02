"""
Vérifications automatiques — Chapitre 16 (Overlay Tunnels)
Lancement :  python3 scripts/lab.py check part05-overlay/ch16-overlay-tunnels [--level 1|2]
"""
import re


def l1_gre(ctx):
    t = ctx.run("R1", "show interfaces Tunnel12")
    ctx.ok("line protocol is up" in t, "R1 Tunnel12 : up/up",
           "tunnel source Ethernet0/0 · tunnel destination 100.64.2.2 · adresse 172.31.12.1/24")
    ctx.ok(re.search(r"Tunnel protocol/transport (GRE|IPSEC)/IP", t), "R1 Tunnel12 : tunnel GRE (ou GRE protégé par IPsec)")
    n = ctx.run("R1", "show ip ospf neighbor")
    ctx.ok(re.search(r"10\.255\.255\.2\s.*Tunnel12", n), "R1 ↔ R2 : voisins OSPF à travers le tunnel")
    r = ctx.run("R1", "show ip route 172.17.10.0")
    ctx.ok("Tunnel12" in r, "R1 : le LAN de l'agence 1 est routé par Tunnel12")
    u = ctx.run("R1", "show ip route 100.64.2.2")
    ctx.ok("Tunnel" not in u, "R1 : la destination du tunnel n'est pas apprise par le tunnel (pas de routage récursif)",
           "ne jamais annoncer l'adresse underlay (100.64.x.x) dans l'IGP de l'overlay")
    ctx.ok(ctx.ping("R1", "172.17.10.1", source="Loopback1"), "Siège (172.16.10.1) → agence 1 (172.17.10.1)")


def l2_ipsec(ctx):
    a = ctx.run("R1", "show crypto isakmp sa")
    ctx.ok(re.search(r"100\.64\.2\.2\s+100\.64\.1\.1\s+QM_IDLE|100\.64\.1\.1\s+100\.64\.2\.2\s+QM_IDLE", a),
           "IKE phase 1 avec R2 : QM_IDLE",
           "crypto isakmp policy (aes 256, sha256, pre-share, group 14) + même clé des deux côtés")
    ctx.ok(re.search(r"100\.64\.4\.4\s+100\.64\.1\.1\s+QM_IDLE|100\.64\.1\.1\s+100\.64\.4\.4\s+QM_IDLE", a),
           "IKE phase 1 avec R4 : QM_IDLE")
    ctx.ok(ctx.ping("R1", "172.17.10.1", source="Loopback1", repeat=10), "Trafic siège → agence 1")
    s = ctx.run("R1", "show crypto ipsec sa peer 100.64.2.2")
    m = re.search(r"#pkts encaps: (\d+)", s)
    ctx.ok(m and int(m.group(1)) > 0, f"Tunnel12 chiffré : {m.group(1) if m else 0} paquets encapsulés par ESP",
           "tunnel protection ipsec profile PROF-GRE sur Tunnel12 (des deux côtés)")
    ctx.ok("Transport" in s, "Tunnel12 : ESP en mode transport (GRE over IPsec sans double en-tête)")
    t14 = ctx.run("R1", "show interfaces Tunnel14")
    ctx.ok("IPSEC/IP" in t14 and "line protocol is up" in t14, "R1 Tunnel14 : VTI (IPSEC/IP) up/up",
           "tunnel mode ipsec ipv4 + profil en mode tunnel")
    ctx.ok(ctx.ping("R1", "172.18.10.1", source="Loopback1"), "Siège (172.16.10.1) → agence 2 (172.18.10.1) par la VTI")


CHECKS = [
    (1, "Tunnel GRE et routage overlay", l1_gre),
    (2, "IPsec : GRE over IPsec et VTI", l2_ipsec),
]
