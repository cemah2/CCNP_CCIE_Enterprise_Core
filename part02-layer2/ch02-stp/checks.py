"""
Vérifications automatiques — Chapitre 2 (Spanning Tree Protocol)
Lancement :  python3 scripts/lab.py check part02-layer2/ch02-stp [--level 1|2]

Les contrôles ne supposent PAS quel switch est root : ils relisent les Bridge ID
de chaque switch, calculent le root attendu (priorité puis MAC la plus basse)
et vérifient que tout le domaine est d'accord. C'est exactement ton raisonnement
du niveau 1, mais automatisé.
"""
import re

SWITCHES = ["SW1", "SW2", "SW3", "SW4", "SW5"]
INTERSWITCH_LINKS = 7  # SW1-SW2, SW1-SW3, SW2-SW3, SW2-SW4, SW3-SW5, SW4-SW5 ×2


def parse_stp(out: str) -> dict:
    res = {"ports": []}
    m = re.search(r"Root ID\s+Priority\s+(\d+)\s+Address\s+([0-9a-fA-F.]+)", out, re.S)
    if m:
        res["root"] = (int(m.group(1)), m.group(2).lower())
    m = re.search(r"Bridge ID\s+Priority\s+(\d+).*?Address\s+([0-9a-fA-F.]+)", out, re.S)
    if m:
        res["bridge"] = (int(m.group(1)), m.group(2).lower())
    res["is_root"] = "This bridge is the root" in out
    m = re.search(r"Spanning tree enabled protocol (\S+)", out)
    res["protocol"] = m.group(1) if m else "?"
    for line in out.splitlines():
        m = re.match(r"^(\S+)\s+(Root|Desg|Altn|Back|Mstr|Bound)\s+(\S+)\s+(\d+)\s+([\d.]+)\s*(.*)$", line)
        if m:
            res["ports"].append({"if": m.group(1), "role": m.group(2), "state": m.group(3),
                                 "cost": int(m.group(4)), "type": m.group(6)})
    return res


def mac_key(mac: str) -> int:
    return int(mac.replace(".", ""), 16)


def _stp_domain(ctx, vlan: int):
    data = {sw: parse_stp(ctx.run(sw, f"show spanning-tree vlan {vlan}")) for sw in SWITCHES}
    bridges = {sw: d["bridge"] for sw, d in data.items() if "bridge" in d}
    return data, bridges


def l1_base(ctx):
    for sw in SWITCHES:
        vl = ctx.run(sw, "show vlan brief")
        ctx.ok(re.search(r"^10\s", vl, re.M) and re.search(r"^20\s", vl, re.M), f"{sw} : VLAN 10 et 20 présents")
    tr = ctx.run("SW2", "show interfaces trunk")
    ctx.ok(len(re.findall(r"^Et\d/\d\s+on\s+802\.1q\s+trunking", tr, re.M)) == 3, "SW2 : 3 trunks actifs")


def _check_vlan(ctx, vlan):
    data, bridges = _stp_domain(ctx, vlan)
    if len(bridges) != len(SWITCHES):
        ctx.ok(False, f"VLAN {vlan} : Bridge ID lu sur les 5 switchs", "le VLAN existe-t-il partout ?")
        return
    expected = min(bridges, key=lambda s: (bridges[s][0], mac_key(bridges[s][1])))
    ctx.ok(data[expected]["is_root"], f"VLAN {vlan} : {expected} (plus petit Bridge ID) se déclare root",
           "compare priorité (+ sys-id-ext) puis adresse MAC")
    agree = all(d.get("root") == bridges[expected] for d in data.values())
    ctx.ok(agree, f"VLAN {vlan} : les 5 switchs reconnaissent le même root",
           "un switch qui ne voit pas le même root = VLAN absent d'un trunk ou BPDU filtrés")
    for sw in SWITCHES:
        if sw == expected:
            continue
        roots = [p for p in data[sw]["ports"] if p["role"] == "Root"]
        ctx.ok(len(roots) == 1, f"VLAN {vlan} : {sw} a exactement 1 root port ({roots[0]['if'] if roots else '—'})")
    alt = sum(1 for d in data.values() for p in d["ports"] if p["role"] in ("Altn", "Back"))
    ctx.ok(alt == INTERSWITCH_LINKS - (len(SWITCHES) - 1),
           f"VLAN {vlan} : {alt} port(s) bloqué(s) — attendu {INTERSWITCH_LINKS - (len(SWITCHES) - 1)} (liens − (switchs − 1))",
           "un arbre couvrant de N switchs garde N−1 liens actifs")


def l1_tree(ctx):
    for vlan in (1, 10, 20):
        _check_vlan(ctx, vlan)


def l1_reach(ctx):
    ctx.ok(ctx.ping("PC1", "172.16.10.12"), "PC1 ↔ PC2 (VLAN 10)")
    ctx.ok(ctx.ping("PC3", "172.16.20.14"), "PC3 ↔ PC4 (VLAN 20)")


def l2_rstp(ctx):
    for sw in SWITCHES:
        s = ctx.run(sw, "show spanning-tree summary")
        ctx.ok(re.search(r"Switch is in rapid-pvst mode", s), f"{sw} : mode rapid-pvst",
               "spanning-tree mode rapid-pvst — sur TOUS les switchs")
        ctx.ok(re.search(r"Pathcost method used\s+is long", s), f"{sw} : méthode de coût long",
               "spanning-tree pathcost method long — même réglage partout")


def l2_timers(ctx):
    data, bridges = _stp_domain(ctx, 10)
    root = next((sw for sw, d in data.items() if d["is_root"]), None)
    if not root:
        ctx.ok(False, "VLAN 10 : root trouvé")
        return
    det = ctx.run(root, "show spanning-tree vlan 10 detail")
    ctx.ok(re.search(r"hello 2, max age 20, forward delay 15", det),
           f"VLAN 10 : temporisateurs du root ({root}) revenus aux valeurs par défaut",
           "no spanning-tree vlan 10 hello-time / forward-time / max-age")


def l4_exam(ctx):
    """Lab chronométré (§14) : RSTP + root déterministes (SW1 VLAN 10, SW2 VLAN 20)."""
    for sw in SWITCHES:
        s = ctx.run(sw, "show spanning-tree summary")
        ctx.ok(re.search(r"rapid-pvst mode", s) and re.search(r"Pathcost method used\s+is long", s),
               f"Ex. 1 : {sw} en rapid-pvst, coût long")
    for vlan, root, prio_root, backup, prio_backup in ((10, "SW1", 4096, "SW2", 8192), (20, "SW2", 4096, "SW1", 8192)):
        data, bridges = _stp_domain(ctx, vlan)
        ctx.ok(data[root]["is_root"] and bridges[root][0] == prio_root + vlan,
               f"Ex. 2/3 : VLAN {vlan} : {root} est root avec la priorité {prio_root} (affichée {prio_root + vlan})",
               f"spanning-tree vlan {vlan} priority {prio_root} — sans la macro root primary (C1)")
        ctx.ok(bridges[backup][0] == prio_backup + vlan, f"Ex. 2/3 : VLAN {vlan} : {backup} a la priorité {prio_backup}")
        ctx.ok(all(d.get("root") == bridges[root] for d in data.values()), f"VLAN {vlan} : les 5 switchs voient {root} comme root")
        roots = [p for p in data["SW5"]["ports"] if p["role"] == "Root"]
        alts = [p["if"] for p in data["SW5"]["ports"] if p["role"] == "Altn"]
        ctx.ok(len(roots) == 1 and len(alts) == 2,
               f"Ex. 4 : VLAN {vlan} : SW5 root port {roots[0]['if'] if roots else '—'}, Altn {', '.join(alts) or '—'} (compare à ta prédiction)")
    for sw in SWITCHES:
        run = ctx.run(sw, "show running-config | include spanning-tree")
        ctx.ok(not re.search(r"cost|port-priority", run), f"C2 : {sw} : aucun coût ni priorité de port modifié")
    ctx.ok(ctx.ping("PC1", "172.16.10.12") and ctx.ping("PC3", "172.16.20.14"), "Ex. 5 : PC1 ↔ PC2 et PC3 ↔ PC4")


CHECKS = [
    (1, "VLAN et trunks", l1_base),
    (1, "Arbre STP cohérent (VLAN 1, 10, 20)", l1_tree),
    (1, "Connectivité", l1_reach),
    (2, "RSTP et méthode de coût", l2_rstp),
    (2, "Temporisateurs restaurés", l2_timers),
    (4, "Lab chronométré : STP déterministe", l4_exam),
]
