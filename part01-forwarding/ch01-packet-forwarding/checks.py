"""
Vérifications automatiques — Chapitre 1 (Packet Forwarding)
Lancement :  python3 scripts/lab.py check part01-forwarding/ch01-packet-forwarding [--level 1|2|3]

Chaque fonction reçoit `ctx` :
  ctx.run(nœud, "commande")   → sortie texte
  ctx.ok(condition, message, indice)
  ctx.ping(nœud, cible)        → True si ≥ 60 % de réussite
"""
import re


def _vlan_ports(show_vlan_brief: str) -> dict:
    """{vlan_id: [ports]} à partir de « show vlan brief » (gère les lignes de continuation)."""
    res, current = {}, None
    for line in show_vlan_brief.splitlines():
        m = re.match(r"^(\d+)\s+\S+\s+(active|act/\S+|suspended)\s*(.*)$", line)
        if m:
            current = int(m.group(1))
            res[current] = [p.strip() for p in m.group(3).split(",") if p.strip()]
        elif current is not None and re.match(r"^\s{20,}\S", line):
            res[current] += [p.strip() for p in line.split(",") if p.strip()]
    return res


def l1_vlans(ctx):
    out = ctx.run("SW2", "show vlan brief")
    vlans = _vlan_ports(out)
    for vid in (10, 20, 30, 100, 999):
        ctx.ok(vid in vlans, f"SW2 : VLAN {vid} existe", "vlan <id> / name <nom> (mode VTP transparent)")
    expected = {10: ["Et0/1", "Et0/3"], 20: ["Et0/2"], 30: ["Et1/1"]}
    for vid, ports in expected.items():
        have = vlans.get(vid, [])
        ctx.ok(all(p in have for p in ports), f"SW2 : ports d'accès VLAN {vid} = {', '.join(ports)}",
               "switchport mode access + switchport access vlan …")
    out1 = ctx.run("SW1", "show vlan brief")
    v1 = _vlan_ports(out1)
    ctx.ok(all(v in v1 for v in (10, 20, 100)), "SW1 : VLAN 10, 20, 100 existent",
           "une SVI ne monte pas si le VLAN n'existe pas localement")


def l1_trunks(ctx):
    out = ctx.run("SW2", "show interfaces trunk")
    for port, native in (("Et0/0", "999"), ("Et1/0", "999")):
        m = re.search(rf"^{re.escape(port)}\s+\S+\s+802\.1q\s+trunking\s+(\d+)", out, re.M)
        ctx.ok(bool(m), f"SW2 {port} : trunk 802.1Q actif", "switchport mode trunk (+ encapsulation dot1q)")
        ctx.ok(bool(m) and m.group(1) == native, f"SW2 {port} : VLAN natif {native}",
               "switchport trunk native vlan 999 — des deux côtés !")
    sec = out.split("Vlans allowed on trunk")[1].split("Vlans allowed and active")[0] if "Vlans allowed on trunk" in out else ""
    ctx.ok(re.search(r"Et0/0\s+10,20,100\s*$", sec, re.M), "SW2 Et0/0 : VLAN autorisés = 10,20,100",
           "switchport trunk allowed vlan 10,20,100")
    ctx.ok(re.search(r"Et1/0\s+30,100\s*$", sec, re.M), "SW2 Et1/0 : VLAN autorisés = 30,100")


def l1_l3(ctx):
    out = ctx.run("SW1", "show ip interface brief")
    for intf, ip in (("Vlan10", "172.16.10.254"), ("Vlan20", "172.16.20.254"),
                     ("Vlan100", "10.1.101.101"), ("Ethernet0/1", "10.2.101.101")):
        ctx.ok(re.search(rf"^{intf}\s+{re.escape(ip)}\s+\S+\s+\S+\s+up\s+up", out, re.M),
               f"SW1 {intf} = {ip} up/up", "no shutdown ? VLAN existant ? port actif dans le VLAN ?")
    out = ctx.run("R1", "show ip interface brief")
    for intf, ip in (("Ethernet0/0.30", "172.16.30.254"), ("Ethernet0/0.100", "10.1.101.1")):
        ctx.ok(re.search(rf"^{re.escape(intf)}\s+{re.escape(ip)}\s+\S+\s+\S+\s+up\s+up", out, re.M),
               f"R1 {intf} = {ip} up/up", "encapsulation dot1Q <vlan> AVANT l'adresse IP")


def l1_reach(ctx):
    tests = [
        ("PC1", "172.16.10.254", "PC1 → sa passerelle (SVI 10)"),
        ("PC1", "172.16.10.13", "PC1 → PC3 (même VLAN, commutation L2)"),
        ("PC1", "172.16.20.12", "PC1 → PC2 (inter-VLAN via SVI)"),
        ("PC1", "172.16.30.14", "PC1 → PC4 (SVI → VLAN de transit → router-on-a-stick)"),
        ("PC4", "198.51.100.1", "PC4 → « Internet » 198.51.100.1"),
        ("PC2", "203.0.113.1", "PC2 → « Internet » 203.0.113.1"),
    ]
    for src, dst, label in tests:
        ctx.ok(ctx.ping(src, dst), label, f"suis le paquet saut par saut depuis {src} (passerelle, ARP, route retour)")
    ctx.ok(ctx.ping("PC1", "2001:DB8:FFFF::2"), "PC1 → R2 Lo0 en IPv6 (SLAAC + routes statiques IPv6)",
           "ipv6 unicast-routing sur SW1/R1 ; PC1 a-t-il une adresse 2001:DB8:16:10:: ? (show ipv6 interface brief)")


def l2_secondary(ctx):
    out = ctx.run("R1", "show ip interface Ethernet0/0.30")
    ctx.ok("172.16.31.254" in out and "Secondary" in out, "R1 e0/0.30 : adresse secondaire 172.16.31.254/24",
           "ip address … secondary")
    ctx.ok(ctx.ping("PC1", "172.16.31.254"), "PC1 → 172.16.31.254 (route statique sur SW1)")
    out = ctx.run("R1", "show ipv6 interface brief")
    ctx.ok("2001:DB8:16:31::254" in out.upper(), "R1 e0/0.30 : 2e préfixe IPv6 2001:DB8:16:31::254/64")


def l2_cef(ctx):
    out = ctx.run("SW1", "show ip cef 203.0.113.1 detail")
    ctx.ok(re.search(r"recursive via 10\.255\.255\.2", out), "SW1 : 203.0.113.0/24 résolu de façon récursive via 10.255.255.2",
           "ip route 203.0.113.0 255.255.255.0 10.255.255.2 + route /32 vers 10.255.255.2")
    ctx.ok("10.2.101.2" in out and "Ethernet0/1" in out, "SW1 : la récursion aboutit à 10.2.101.2 via Ethernet0/1")
    adj = ctx.run("SW1", "show adjacency Ethernet0/1 detail")
    ctx.ok("10.2.101.2" in adj, "SW1 : adjacence complète vers 10.2.101.2 (rewrite MAC)")


def l3_challenges(ctx):
    trunk = ctx.run("SW2", "show interfaces trunk")
    sec = trunk.split("Vlans allowed on trunk")[1].split("Vlans allowed and active")[0] if "Vlans allowed on trunk" in trunk else ""
    ctx.ok("100" not in sec, "D1 : le VLAN de transit 100 a disparu des trunks",
           "switchport trunk allowed vlan remove 100")
    out = ctx.run("SW1", "show ip interface brief")
    ctx.ok(re.search(r"^Ethernet0/2\s+\d+\.\d+\.\d+\.\d+\s+\S+\s+\S+\s+up\s+up", out, re.M),
           "D1 : SW1 e0/2 est un port routé actif vers R1")
    ctx.ok(ctx.ping("PC1", "172.16.30.14"), "D1/D2 : PC1 joint toujours PC4")


def l4_exam(ctx):
    """Lab chronométré (§14) : VLAN 40 GUEST routé par SW1, PC3 invité."""
    v2 = _vlan_ports(ctx.run("SW2", "show vlan brief"))
    v1 = _vlan_ports(ctx.run("SW1", "show vlan brief"))
    ctx.ok(40 in v1 and 40 in v2, "Ex. 1 : VLAN 40 existe sur SW1 et SW2")
    ctx.ok("Et0/3" in v2.get(40, []), "Ex. 2 : SW2 Et0/3 est en accès dans le VLAN 40")
    ctx.ok("Et0/3" not in v2.get(10, []), "Ex. 2 : SW2 Et0/3 n'est plus dans le VLAN 10")
    pc = ctx.run("PC3", "show ip interface brief")
    ctx.ok(re.search(r"Ethernet0/0\s+172\.16\.40\.13", pc), "Ex. 2 : PC3 = 172.16.40.13")
    sw1 = ctx.run("SW1", "show ip interface brief")
    ctx.ok(re.search(r"^Vlan40\s+172\.16\.40\.254\s+\S+\s+\S+\s+up\s+up", sw1, re.M), "Ex. 3 : SVI 40 = 172.16.40.254 up/up",
           "no shutdown ; le VLAN 40 doit exister et avoir un port actif")
    v6 = ctx.run("SW1", "show ipv6 interface brief")
    ctx.ok("2001:DB8:16:40::254" in v6.upper(), "Ex. 3 : SVI 40 = 2001:DB8:16:40::254")
    trunk = ctx.run("SW2", "show interfaces trunk")
    sec = trunk.split("Vlans allowed on trunk")[1].split("Vlans allowed and active")[0] if "Vlans allowed on trunk" in trunk else ""
    m00 = re.search(r"^Et0/0\s+(\S+)", sec, re.M)
    m10 = re.search(r"^Et1/0\s+(\S+)", sec, re.M)
    allowed00 = m00.group(1) if m00 else ""
    allowed10 = m10.group(1) if m10 else ""
    ctx.ok(allowed00 == "10,20,40,100", f"Ex. 4 / C1 : SW2 Et0/0 autorise exactement 10,20,40,100 (lu : {allowed00 or '—'})",
           "switchport trunk allowed vlan add 40 — sans écraser la liste")
    ctx.ok(allowed10 == "30,100", f"Ex. 4 : SW2 Et1/0 autorise toujours 30,100 seulement (lu : {allowed10 or '—'})")
    ctx.ok(ctx.ping("PC3", "203.0.113.1"), "Ex. 5 : PC3 → 203.0.113.1")
    ctx.ok(ctx.ping("PC3", "2001:DB8:FFFF::2"), "Ex. 5 : PC3 → 2001:DB8:FFFF::2 (SLAAC)")
    ctx.ok(ctx.ping("PC1", "172.16.30.14") and ctx.ping("PC2", "203.0.113.1"), "Aucune coupure : PC1 → PC4 et PC2 → Internet fonctionnent toujours",
           "la liste allowed a-t-elle été écrasée ?")
    r1 = ctx.run("R1", "show running-config | include vlan 40|Vlan40")
    ctx.ok("40" not in r1, "C2 : aucune configuration liée au VLAN 40 sur R1")


CHECKS = [
    (1, "VLAN et ports d'accès", l1_vlans),
    (1, "Trunks 802.1Q", l1_trunks),
    (1, "Interfaces L3 (SVI, sous-interfaces, port routé)", l1_l3),
    (1, "Connectivité de bout en bout", l1_reach),
    (2, "Adresses secondaires", l2_secondary),
    (2, "CEF : route récursive et adjacences", l2_cef),
    (3, "Défis (D1/D2)", l3_challenges),
    (4, "Lab chronométré : VLAN invités", l4_exam),
]
