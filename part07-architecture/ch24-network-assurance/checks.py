"""
Vérifications automatiques — Chapitre 24 (Network Assurance)
Lancement :  python3 scripts/lab.py check part07-architecture/ch24-network-assurance [--level 1|2]
Les vérifications lisent l'état des équipements ; la réception côté toolbox (syslog, traps, nfdump, ERSPAN) se vérifie à la main (§11).
"""
import re


def l1_base(ctx):
    ctx.ok(ctx.ping("PC1", "198.51.100.1"), "PC1 → Internet (198.51.100.1)")
    ctx.ok(ctx.ping("R4", "192.168.250.10", min_rate=60), "R4 → toolbox 192.168.250.10 (Cloud1)",
           "toolbox allumée, relié à Cloud1, route retour vers 10.0.0.0/8 et 172.16.0.0/12 via 192.168.250.1")


def l1_syslog_snmp(ctx):
    for r in ("R1", "R4"):
        lg = ctx.run(r, "show logging")
        ctx.ok(re.search(r"Logging to 192\.168\.250\.10", lg), f"{r} : journaux envoyés à 192.168.250.10", "logging host 192.168.250.10")
        ctx.ok(re.search(r"Trap logging: level informational", lg), f"{r} : niveau syslog distant = informational (6)", "logging trap informational")
        ctx.ok(re.search(r"Buffer logging:\s+level debugging", lg), f"{r} : tampon local au niveau debugging", "logging buffered 64000 debugging")
        acl = ctx.run(r, "show access-lists SNMP-MGMT")
        ctx.ok("192.168.250.10" in acl, f"{r} : ACL SNMP-MGMT autorise la toolbox")
        ctx.ok("NETCORP-RO" in ctx.run(r, "show snmp community"), f"{r} : communauté SNMPv2c NETCORP-RO")
        g = ctx.run(r, "show snmp group")
        ctx.ok(re.search(r"groupname:\s*NETCORP-V3\s+security model:v3 priv", g), f"{r} : groupe SNMPv3 NETCORP-V3 en authPriv")
        ctx.ok(re.search(r"User name:\s*noc", ctx.run(r, "show snmp user")), f"{r} : utilisateur SNMPv3 noc",
               "snmp-server user noc NETCORP-V3 v3 auth sha … priv aes 128 … (absent de la running-config : c'est normal)")
        ctx.ok("192.168.250.10" in ctx.run(r, "show snmp host"), f"{r} : traps vers 192.168.250.10")


def l2_netflow(ctx):
    ctx.ping("PC1", "198.51.100.1", repeat=50)
    ctx.ok(re.search(r"NETCORP-MON.*?direction:\s*Input", ctx.run("R4", "show flow interface GigabitEthernet1"), re.S), "R4 : moniteur NETCORP-MON en entrée sur Gi1",
           "ip flow monitor NETCORP-MON input")
    ex = ctx.run("R4", "show flow exporter NETCORP-EXP")
    ctx.ok("192.168.250.10" in ex and "2055" in ex, "R4 : exporteur vers 192.168.250.10:2055 (NetFlow v9)")
    cache = ctx.run("R4", "show flow monitor NETCORP-MON cache")
    ctx.ok("172.16.10.11" in cache, "R4 : le cache contient les flux de PC1")


def l2_span(ctx):
    s1 = ctx.run("SW1", "show monitor session 1")
    ctx.ok(re.search(r"Both\s*:\s*Et0/1", s1) and re.search(r"Destination Ports\s*:\s*Et0/3", s1),
           "SW1 : SPAN local Et0/1 (both) → Et0/3", "monitor session 1 source interface Ethernet0/1 both")
    s2 = ctx.run("SW1", "show monitor session 2")
    ctx.ok(re.search(r"RX Only\s*:\s*Et0/2", s2) and re.search(r"Dest RSPAN VLAN\s*:\s*900", s2), "SW1 : RSPAN Et0/2 (rx) → VLAN 900")
    tr = ctx.run("SW1", "show interfaces trunk")
    allowed = re.findall(r"^Et0/0\s+(\S+)\s*$", tr, re.M)
    ctx.ok(bool(allowed) and "900" in allowed[0].split(","), "SW1 : VLAN 900 autorisé sur le trunk vers SW2")
    d = ctx.run("SW2", "show monitor session 1")
    ctx.ok(re.search(r"Source RSPAN VLAN\s*:\s*900", d) and re.search(r"Destination Ports\s*:\s*Et0/3", d), "SW2 : RSPAN VLAN 900 → Et0/3")
    e = ctx.run("R4", "show monitor session 1")
    ctx.ok(re.search(r"ERSPAN", e, re.I) and "192.168.250.10" in e, "R4 : session ERSPAN vers 192.168.250.10")


def l2_ipsla(ctx):
    for op in (1, 2, 3):
        st = ctx.run("R4", f"show ip sla statistics {op}")
        ctx.ok(re.search(r"Latest operation return code:\s*OK", st), f"R4 : opération IP SLA {op} en succès",
               "ip sla schedule … life forever start-time now ; R6 : ip sla responder (op. 2) ; R5 : ip http server (op. 3)")
    ctx.ok(re.search(r"Reachability is Up", ctx.run("R4", "show track 1")), "R4 : track 1 (IP SLA 1) Up")
    ctx.ok("10.4.5.5" in ctx.run("R4", "show ip route 0.0.0.0"), "R4 : route par défaut via le FAI primaire (10.4.5.5)")


def l4_exam(ctx):
    """Lab chronométré (§14) : FNF IPFIX, SPAN VLAN, syslog filtré, SNMP, route de secours suivie."""
    fi = ctx.run("R4", "show flow interface GigabitEthernet2")
    ctx.ok(re.search(r"TOPTALK-MON.*?direction:\s*Output", fi, re.S), "Ex. 1 : TOPTALK-MON en SORTIE de Gi2", "ip flow monitor TOPTALK-MON output")
    ex = ctx.run("R4", "show flow exporter TOPTALK-EXP")
    ctx.ok("192.168.250.10" in ex and "9995" in ex and re.search(r"(?i)ipfix", ex), "Ex. 1 : exporteur IPFIX vers 192.168.250.10:9995")
    rec = ctx.run("R4", "show flow record TOPTALK-REC")
    ctx.ok(all(k in rec for k in ("ipv4 source address", "ipv4 destination address", "transport destination-port", "counter bytes long", "counter packets long")),
           "Ex. 1 : record TOPTALK-REC (3 clés, 2 compteurs long)")
    ctx.ok(re.search(r"NETCORP-MON.*?direction:\s*Input", ctx.run("R4", "show flow interface GigabitEthernet1"), re.S), "C1 : NETCORP-MON toujours en place")
    s1 = ctx.run("SW1", "show monitor session 1")
    ctx.ok(re.search(r"Source VLANs\s*:\s*\n?\s*Both\s*:\s*10", s1) and re.search(r"Destination Ports\s*:\s*Et0/3", s1), "Ex. 2 : SW1 session 1 = VLAN 10 (both) → Et0/3",
           "no monitor session 1 source interface … puis monitor session 1 source vlan 10 both")
    ctx.ok(re.search(r"Dest RSPAN VLAN\s*:\s*900", ctx.run("SW1", "show monitor session 2")), "C1 : RSPAN de SW1 intact")
    for sw in ("SW1", "SW2"):
        lg = ctx.run(sw, "show logging")
        ctx.ok(re.search(r"Trap logging: level warnings", lg), f"Ex. 3 : {sw} n'envoie que ≤ warnings (4)", "logging trap warnings")
        ctx.ok(re.search(r"Buffer logging:\s+level debugging", lg), f"Ex. 3 : {sw} tampon local toujours au niveau 7")
        ctx.ok(re.search(r"Logging Source-Interface:.*?\n\s*Vlan99", lg, re.S) or "Vlan99" in ctx.run(sw, "show running-config | include logging source"), f"Ex. 3 : {sw} source Vlan99")
    for r in ("R1", "R4"):
        run = ctx.run(r, "show running-config | include snmp-server")
        ctx.ok("location NetCorp-HQ" in run and "contact noc@netcorp.example" in run, f"Ex. 4 : {r} location/contact")
        ctx.ok("enable traps ospf" in run, f"Ex. 4 : {r} traps OSPF")
        ctx.ok(not re.search(r"community \S+ RW", run), f"C3 : {r} sans communauté RW")
    ctx.ok(re.search(r"Latest operation return code:\s*OK", ctx.run("R4", "show ip sla statistics 10")), "Ex. 5 : opération 10 (ICMP vers R6, source Gi3) en succès")
    ctx.ok(re.search(r"Reachability is Up", ctx.run("R4", "show track 10")), "Ex. 5 : track 10 Up")
    routes = ctx.run("R4", "show running-config | include ^ip route 0.0.0.0")
    ctx.ok(re.search(r"10\.4\.6\.6 250 track 10", routes), "Ex. 5 : route de secours via 10.4.6.6 liée à track 10")
    ctx.ok(re.search(r"10\.4\.5\.5.*track 1\b", routes) and "10.4.5.5" in ctx.run("R4", "show ip route 0.0.0.0"), "C1 : route principale (track 1) inchangée et active")
    ctx.ok("No matching debug flags" in ctx.run("R1", "show debugging") or not re.search(r"debugging is on", ctx.run("R1", "show debugging")), "C2 : aucun debug actif sur R1")


CHECKS = [
    (1, "Connectivité de base et toolbox", l1_base),
    (1, "Syslog et SNMP", l1_syslog_snmp),
    (2, "Flexible NetFlow", l2_netflow),
    (2, "SPAN, RSPAN et ERSPAN", l2_span),
    (2, "IP SLA et suivi", l2_ipsla),
    (4, "Lab chronométré : mesures supplémentaires pour le NOC", l4_exam),
]
