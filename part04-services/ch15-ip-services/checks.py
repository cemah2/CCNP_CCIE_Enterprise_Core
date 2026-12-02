"""
Vérifications automatiques — Chapitre 15 (IP Services)
Lancement :  python3 scripts/lab.py check part04-services/ch15-ip-services [--level 1|2]
NTP met plusieurs minutes à se synchroniser : relance les vérifications si besoin.
"""
import re


def l1_fhrp(ctx):
    s1 = ctx.run("R1", "show standby brief")
    ctx.ok(re.search(r"Et0/0\.10\s+10\s+110\s+P\s+Active", s1), "R1 : HSRP actif sur le VLAN 10 (priorité 110, préemption)",
           "standby version 2 · standby 10 ip 172.16.10.254 · priority 110 · preempt")
    s2 = ctx.run("R2", "show standby brief")
    ctx.ok(re.search(r"Et0/0\.10\s+10\s+100\s+P\s+Standby", s2), "R2 : HSRP standby sur le VLAN 10")
    ctx.ok("Track object 1" in ctx.run("R1", "show standby Ethernet0/0.10"), "R1 : HSRP lié à l'objet suivi 1 (uplink)")
    v = ctx.run("R2", "show vrrp brief")
    ctx.ok(re.search(r"Et0/0\.20\s+20\s+IPv4\s+110.*MASTER", v, re.I), "R2 : maître VRRPv3 du VLAN 20 (priorité 110)",
           "fhrp version vrrp v3 · vrrp 20 address-family ipv4 · address 172.16.20.254 primary · priority 110")
    ctx.ok(ctx.ping("PC1", "10.255.255.3"), "PC1 (VLAN 10) joint le cœur via la passerelle virtuelle .254")
    ctx.ok(ctx.ping("PC2", "10.255.255.3"), "PC2 (VLAN 20) joint le cœur via la passerelle virtuelle .254")


def l1_ntp(ctx):
    a3 = ctx.run("R3", "show ntp associations")
    ctx.ok("203.0.113.6" in a3, "R3 : client NTP du FAI (203.0.113.6)")
    a1 = ctx.run("R1", "show ntp associations")
    ctx.ok("10.255.255.3" in a1 and "10.255.255.2" in a1, "R1 : serveur R3 et pair R2 configurés")
    st = ctx.run("R1", "show ntp status")
    ctx.ok(re.search(r"synchronized, stratum 3", st), "R1 synchronisé en strate 3 (R4 = 1, R3 = 2)",
           "la synchronisation NTP prend quelques minutes ; vérifie ntp master 1 sur R4 et la route par défaut de R3")


def l2_nat(ctx):
    t = ctx.run("R3", "show ip nat translations")
    ctx.ok(re.search(r"203\.0\.113\.80\s+172\.16\.10\.11", t), "R3 : NAT statique 172.16.10.11 ↔ 203.0.113.80",
           "ip nat inside source static 172.16.10.11 203.0.113.80 + ip nat inside / outside")
    ctx.ok(ctx.ping("PC2", "198.51.100.1"), "PC2 → Internet (198.51.100.1) grâce au PAT")
    t2 = ctx.run("R3", "show ip nat translations | include 172.16.20.11")
    ctx.ok(re.search(r"203\.0\.113\.1:\d+\s+172\.16\.20\.11:\d+", t2), "R3 : PC2 traduit en 203.0.113.1 avec un port (PAT)")
    ctx.ok(ctx.ping("R4", "203.0.113.80"), "Internet (R4) → serveur publié 203.0.113.80 (PC1)")


CHECKS = [
    (1, "FHRP : HSRP, VRRPv3, suivi d'objet", l1_fhrp),
    (1, "NTP", l1_ntp),
    (2, "NAT statique et PAT", l2_nat),
]
