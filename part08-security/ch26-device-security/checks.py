"""
Vérifications automatiques — Chapitre 26 (Network Device Access Control and Infrastructure Security)
Lancement :  python3 scripts/lab.py check part08-security/ch26-device-security [--level 1|2]
"""
import re


def l1_acl(ctx):
    ctx.ok(ctx.ping("PC1", "172.16.10.254"), "PC1 → sa passerelle (la PACL laisse passer l'ICMP)")
    ctx.ok("ip access-group PACL-PC1 in" in ctx.run("SW1", "show running-config interface Ethernet0/1"), "SW1 : PACL-PC1 en entrée sur Et0/1",
           "ip access-list extended PACL-PC1 (deny telnet, permit ip) + ip access-group PACL-PC1 in sur le port")
    ctx.ok(not ctx.ping("PC3", "172.16.10.11", repeat=3, min_rate=1), "VACL : PC3 ne joint plus PC1 en ICMP (même VLAN)",
           "vlan access-map VACL-DATA 10 (drop) / 20 (forward) + vlan filter VACL-DATA vlan-list 10")
    ctx.ok(ctx.ping("PC3", "172.16.10.254"), "VACL : PC3 joint toujours sa passerelle")


def l1_lines(ctx):
    run = ctx.run("R1", "show running-config | include ^enable|^username|^service password|^privilege")
    ctx.ok(re.search(r"^enable secret 9 ", run, re.M), "R1 : enable secret de type 9 (scrypt)", "enable algorithm-type scrypt secret …")
    ctx.ok(re.search(r"^username noc privilege 5 secret 9", run, re.M), "R1 : utilisateur noc au niveau de privilège 5")
    ctx.ok("privilege interface level 5 shutdown" in run, "R1 : commandes d'interface déléguées au niveau 5")
    ctx.ok("service password-encryption" in run, "R1 : service password-encryption")
    ctx.ok(re.search(r"SSH Enabled - version 2\.0", ctx.run("R1", "show ip ssh")), "R1 : SSH version 2 actif",
           "ip domain name + crypto key generate rsa modulus 2048 + ip ssh version 2")
    vty = ctx.run("R1", "show running-config | section line vty")
    ctx.ok("access-class VTY-MGMT in" in vty and "transport input ssh" in vty, "R1 : vty 0 4 en SSH seulement, filtrées par VTY-MGMT")
    ctx.ok("172.16.99.0" in ctx.run("R1", "show ip access-lists VTY-MGMT"), "R1 : VTY-MGMT autorise le VLAN de gestion")


def l2_aaa_copp(ctx):
    aaa = ctx.run("R1", "show running-config | include ^aaa")
    ctx.ok("aaa authentication login VTY group ISE-TACACS local" in aaa, "R1 : authentification vty par TACACS+ puis secours local",
           "sans « local », plus personne ne se connecte quand ISE est injoignable")
    ctx.ok("aaa authentication login CONSOLE none" in aaa, "R1 : liste CONSOLE pour la console du lab")
    ctx.ok("172.16.30.10" in ctx.run("R1", "show tacacs"), "R1 : serveur TACACS+ 172.16.30.10 déclaré")
    cp = ctx.run("R1", "show policy-map control-plane")
    ctx.ok("CLASS-CoPP-ICMP" in cp and "CLASS-CoPP-Management" in cp, "R1 : politique CoPP appliquée au plan de contrôle")
    ip = ctx.run("R1", "show ip interface Ethernet0/1")
    ctx.ok("Proxy ARP is disabled" in ip and re.search(r"ICMP redirects are never sent", ip), "R1 : proxy ARP et redirections ICMP désactivés sur e0/1")


def l2_zbfw(ctx):
    zp = ctx.run("R4", "show zone-pair security")
    for name in ("ZP-IN-OUT", "ZP-IN-DMZ", "ZP-OUT-DMZ", "ZP-OUT-SELF"):
        ctx.ok(name in zp, f"R4 : zone-pair {name}")
    z = ctx.run("R4", "show zone security")
    ctx.ok(all(re.search(rf"zone {n}\b.*?GigabitEthernet{i}", z, re.S) for n, i in (("INSIDE", 1), ("OUTSIDE", 2), ("DMZ", 3))),
           "R4 : Gi1, Gi2, Gi3 membres de INSIDE, OUTSIDE, DMZ")
    ctx.ok(ctx.ping("PC1", "198.51.100.1"), "INSIDE → OUTSIDE : PC1 joint Internet (inspection)")
    ctx.ok(ctx.ping("PC1", "172.16.31.11"), "INSIDE → DMZ : PC1 joint le serveur web")
    ctx.ok(not ctx.ping("R5", "172.16.10.11", repeat=3, min_rate=1), "OUTSIDE → INSIDE : R5 ne joint pas PC1")
    ctx.ok(not ctx.ping("R5", "172.16.31.11", repeat=3, min_rate=1), "OUTSIDE → DMZ : l'ICMP est refusé (seul HTTP est permis)")
    ctx.ok(ctx.ping("R5", "10.4.5.4"), "OUTSIDE → self : R5 peut pinguer R4")


CHECKS = [
    (1, "ACL de ports et de VLAN", l1_acl),
    (1, "Mots de passe, privilèges, SSH et vty", l1_lines),
    (2, "AAA, CoPP et durcissement", l2_aaa_copp),
    (2, "Pare-feu par zones", l2_zbfw),
]
