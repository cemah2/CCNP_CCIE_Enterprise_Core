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
    v2 = ctx.run("R1", "show crypto ikev2 sa")
    ctx.ok(re.search(r"100\.64\.4\.4\s+100\.64\.1\.1\s+QM_IDLE|100\.64\.1\.1\s+100\.64\.4\.4\s+QM_IDLE", a)
           or re.search(r"100\.64\.4\.4.*READY", v2),
           "IKE avec R4 : QM_IDLE (IKEv1) ou READY (IKEv2, Lab 2.4)")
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


def l4_exam(ctx):
    """Lab chronométré (§14) : GRE over IPsec (IKEv1, transport, keepalive) et VTI IKEv2."""
    t12 = ctx.run("R1", "show interfaces Tunnel12")
    ctx.ok("line protocol is up" in t12 and "GRE/IP" in t12 and 'profile "' in t12, "Ex. 1 : Tunnel12 GRE up/up, protégé par un profil IPsec")
    ctx.ok(re.search(r"Keepalive set \(10 sec\), retries 3", t12), "Ex. 1 : keepalive GRE 10 s × 3")
    ctx.ok("MTU is 1400" in ctx.run("R1", "show ip interface Tunnel12 | include MTU"), "Ex. 1 : MTU IP 1400 sur Tunnel12")
    s12 = ctx.run("R1", "show crypto ipsec sa peer 100.64.2.2")
    ctx.ok("Transport" in s12 and re.search(r"#pkts encaps: [1-9]", s12), "Ex. 1 : ESP en mode transport, trafic chiffré vers R2")
    ctx.ok(re.search(r"100\.64\.2\.2\s+100\.64\.1\.1\s+QM_IDLE|100\.64\.1\.1\s+100\.64\.2\.2\s+QM_IDLE", ctx.run("R1", "show crypto isakmp sa")), "Ex. 1 : IKEv1 QM_IDLE avec R2")
    t14 = ctx.run("R1", "show interfaces Tunnel14")
    ctx.ok("IPSEC/IP" in t14 and "line protocol is up" in t14, "Ex. 2 : Tunnel14 VTI up/up")
    v2 = ctx.run("R1", "show crypto ikev2 sa")
    ctx.ok(re.search(r"100\.64\.4\.4.*READY", v2), "Ex. 2 : IKEv2 READY avec R4", "crypto ikev2 proposal/policy/keyring/profile + set ikev2-profile dans le profil IPsec")
    ctx.ok("Tunnel" in ctx.run("R1", "show crypto ipsec sa peer 100.64.4.4"), "Ex. 2 : VTI en mode tunnel")
    for r in ("R1", "R2", "R4"):
        ctx.ok("crypto map" not in ctx.run(r, "show running-config | include ^crypto map"), f"C1 : pas de crypto map sur {r}")
        o = ctx.run(r, "show running-config | section router ospf")
        ctx.ok("100.64" not in o, f"Ex. 3 : {r} : l'underlay n'est pas dans OSPF")
        ctx.ok(not re.search(r"^ip route 172\.1[678]", ctx.run(r, "show running-config | include ^ip route"), re.M), f"C2 : {r} sans statique vers les LAN")
    n = ctx.run("R1", "show ip ospf neighbor")
    ctx.ok(re.search(r"Tunnel12", n) and re.search(r"Tunnel14", n), "Ex. 3 : R1 voisin OSPF dans les deux tunnels")
    ctx.ok("Tunnel" not in ctx.run("R1", "show ip route 100.64.2.2"), "Ex. 3 : pas de routage récursif")
    ctx.ok(ctx.ping("R1", "172.17.10.1", source="Loopback1") and ctx.ping("R1", "172.18.10.1", source="Loopback1"), "Ex. 6 : siège → agences 1 et 2")
    ctx.ok(ctx.ping("R2", "172.18.10.1", source="Loopback1"), "Ex. 4/6 : agence 1 → agence 2 via le siège")
    big = ctx.run("R1", "ping 172.17.10.1 source Loopback1 size 1401 df-bit repeat 3", timeout=30)
    ctx.ok("M" in big.split("Sending")[-1] or "Success rate is 0" in big, "Ex. 6 : 1401 octets avec DF refusés (MTU du tunnel)")


CHECKS = [
    (1, "Tunnel GRE et routage overlay", l1_gre),
    (2, "IPsec : GRE over IPsec et VTI", l2_ipsec),
    (4, "Lab chronométré : GRE over IPsec et VTI IKEv2", l4_exam),
]
