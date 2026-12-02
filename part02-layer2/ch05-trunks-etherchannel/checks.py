"""
Vérifications automatiques — Chapitre 5 (VTP, DTP, EtherChannel)
Lancement :  python3 scripts/lab.py check part02-layer2/ch05-trunks-etherchannel [--level 1|2]
"""
import re


def ec_summary(out: str) -> dict:
    """{'Po1': {'flags': 'SU', 'proto': 'LACP', 'members': {'Et0/0': 'P', …}}}"""
    res, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^\d+\s+(Po\d+)\(([A-Za-z]+)\)\s+(\S*)\s*(.*)$", line)
        if m:
            cur = m.group(1)
            res[cur] = {"flags": m.group(2), "proto": m.group(3), "members": {}}
            rest = m.group(4)
        elif cur and re.match(r"^\s+\S+\(\w+\)", line):
            rest = line
        else:
            continue
        for intf, flag in re.findall(r"(\S+?)\((\w+)\)", rest):
            res[cur]["members"][intf] = flag
    return res


def vtp(out: str) -> dict:
    get = lambda k: (re.search(rf"{k}\s*:\s*(.+)", out) or [None, ""])[1].strip()
    return {"version": get("VTP version running"), "domain": get("VTP Domain Name"),
            "mode": get("VTP Operating Mode"), "rev": get("Configuration Revision")}


def l1_etherchannel(ctx):
    s1 = ec_summary(ctx.run("SW1", "show etherchannel summary"))
    po1 = s1.get("Po1", {})
    ctx.ok(po1.get("flags") == "SU" and po1.get("proto") == "LACP", "SW1 Po1 : LACP, couche 2, en service (SU)",
           "channel-group 1 mode active / passive des deux côtés")
    ctx.ok(sum(1 for f in po1.get("members", {}).values() if f == "P") >= 2, "SW1 Po1 : au moins 2 membres agrégés (P)")
    po13 = s1.get("Po13", {})
    ctx.ok(po13.get("flags") == "SU" and po13.get("proto") == "PAgP", "SW1 Po13 : PAgP, SU",
           "desirable d'un côté, auto ou desirable de l'autre")
    po10 = s1.get("Po10", {})
    ctx.ok(po10.get("flags") == "RU", "SW1 Po10 : EtherChannel de couche 3 en service (RU)",
           "no switchport sur les membres AVANT channel-group")
    s2 = ec_summary(ctx.run("SW2", "show etherchannel summary"))
    ctx.ok(s2.get("Po24", {}).get("flags") == "SU", "SW2 Po24 : SU")
    tr = ctx.run("SW3", "show interfaces trunk")
    ctx.ok(re.search(r"^Et0/2\s+\S+\s+802\.1q\s+trunking", tr, re.M), "SW3 e0/2 (lien DTP) est un trunk")


def l1_vtp(ctx):
    expect = {"SW1": "Server", "SW2": "Client", "SW3": "Transparent", "SW4": "Client"}
    for sw, mode in expect.items():
        v = vtp(ctx.run(sw, "show vtp status"))
        ctx.ok(v["domain"] == "NETCORP", f"{sw} : domaine VTP NETCORP", "vtp domain NETCORP")
        ctx.ok(mode.lower() in v["mode"].lower(), f"{sw} : mode {mode} (lu : {v['mode'] or '?'})")
    for sw in ("SW2", "SW4"):
        vb = ctx.run(sw, "show vlan brief")
        ctx.ok(all(re.search(rf"^{v}\s", vb, re.M) for v in (10, 20, 30)),
               f"{sw} : VLAN 10, 20, 30 appris par VTP", "client : jamais de création locale")


def l1_reach(ctx):
    ctx.ok(ctx.ping("PC1", "172.16.10.13"), "PC1 → PC3 (VLAN 10 à travers Po13 et Po1 ou le lien DTP)")
    ctx.ok(ctx.ping("PC1", "172.16.20.12"), "PC1 → PC2 (inter-VLAN via SW1)")
    ctx.ok(ctx.ping("PC2", "198.51.100.1"), "PC2 → R1 Lo1 (via le port-channel L3 Po10)")


def l2_vtp3(ctx):
    for sw in ("SW1", "SW2", "SW3", "SW4"):
        v = vtp(ctx.run(sw, "show vtp status"))
        ctx.ok(v["version"].startswith("3"), f"{sw} : VTP version 3", "vtp version 3")
    v1 = vtp(ctx.run("SW1", "show vtp status"))
    ctx.ok("primary" in v1["mode"].lower(), "SW1 : serveur PRIMAIRE", "en mode exec : vtp primary vlan")


def l2_lacp(ctx):
    po1 = ec_summary(ctx.run("SW1", "show etherchannel summary")).get("Po1", {})
    flags = list(po1.get("members", {}).values())
    ctx.ok(flags.count("P") == 2 and flags.count("H") == 2, f"Po1 : 2 membres actifs + 2 hot-standby ({po1.get('members')})",
           "lacp max-bundle 2 sur Port-channel1")
    m = po1.get("members", {})
    ctx.ok(m.get("Et0/2") == "P" and m.get("Et0/3") == "P", "Po1 : Et0/2 et Et0/3 sont les membres actifs",
           "lacp port-priority 1 sur ces ports du switch maître (SW1)")
    ctx.ok(ctx.run("SW1", "show lacp sys-id").strip().startswith("1,"), "SW1 : priorité système LACP = 1 (switch maître)")
    ctx.ok("min-links 2" in ctx.run("SW1", "show running-config interface Port-channel1"), "Po1 : min-links 2")
    lb = ctx.run("SW1", "show etherchannel load-balance")
    ctx.ok("src-dst-ip" in lb, "SW1 : hachage src-dst-ip", "port-channel load-balance src-dst-ip")
    sp = ctx.run("SW3", "show interfaces Ethernet0/2 switchport")
    ctx.ok(re.search(r"Negotiation of Trunking:\s*Off", sp), "SW3 e0/2 : DTP désactivé (nonegotiate)")


CHECKS = [
    (1, "EtherChannel (LACP, PAgP, L3) et DTP", l1_etherchannel),
    (1, "VTP", l1_vtp),
    (1, "Connectivité", l1_reach),
    (2, "VTP version 3", l2_vtp3),
    (2, "LACP avancé, hachage, DTP", l2_lacp),
]
