"""
Vérifications automatiques — Chapitre 23, partie SD-Access (fabric LISP construite à la main)
Lancement :  python3 scripts/lab.py check part07-architecture/ch23-fabric [--level 1|2]
La partie SD-WAN a ses propres vérifications : part07-architecture/ch23-fabric/sdwan
"""
import re


def registered(site, iid, prefix):
    return re.search(rf"yes\S*\s+\S+\s+{iid}\s+{re.escape(prefix)}", site) is not None


def l1_underlay(ctx):
    nb = ctx.run("INT1", "show isis neighbors")
    ctx.ok(len(re.findall(r"\bUP\b", nb)) >= 4, "INT1 : 4 voisins IS-IS UP (CP1, BORDER1, EDGE1, EDGE2)")
    ctx.ok(ctx.ping("EDGE1", "10.255.255.12", source="Loopback0"), "Underlay : RLOC EDGE1 → RLOC EDGE2")
    ctx.ok(ctx.ping("EDGE1", "10.255.255.10", source="Loopback0"), "Underlay : RLOC EDGE1 → control plane node")


def l1_overlay_corp(ctx):
    ctx.ping("PC1", "172.16.11.11")  # déclenche les map-requests
    site = ctx.run("CP1", "show lisp site")
    for prefix, who in (("172.16.10.0/24", "EDGE1"), ("172.16.11.0/24", "EDGE2")):
        ctx.ok(registered(site, 4099, prefix), f"CP1 : {prefix} enregistré dans l'instance 4099 ({who})",
               "router lisp / service ipv4 / etr map-server 10.255.255.10 key … / etr — et le site NETCORP sur CP1 (même clé)")
    ctx.ok(ctx.ping("PC1", "172.16.11.11"), "VN CORP : PC1 (EDGE1) → PC2 (EDGE2) à travers la fabric")
    mc = ctx.run("EDGE1", "show lisp instance-id 4099 ipv4 map-cache")
    ctx.ok("172.16.11.0/24" in mc, "EDGE1 : 172.16.11.0/24 appris par map-request (map-cache)")


def l2_border_vn(ctx):
    ctx.ok(ctx.ping("PC1", "198.51.100.1"), "PC1 → hors fabric via le border (PETR à l'aller, PITR au retour)",
           "edges : use-petr 10.255.255.13 · BORDER1 : proxy-etr, proxy-itr 10.255.255.13, map-cache 172.16.0.0/16 map-request")
    ctx.ok(ctx.ping("PC2", "198.51.100.1"), "PC2 → hors fabric via le border")
    site = ctx.run("CP1", "show lisp site")
    ctx.ok(registered(site, 4100, "172.16.40.0/24"), "CP1 : 172.16.40.0/24 enregistré dans l'instance 4100 (VN GUEST)")
    ctx.ok(not ctx.ping("PC3", "172.16.10.11", repeat=3, min_rate=1), "Segmentation : PC3 (GUEST) ne joint pas PC1 (CORP)")
    vx = ctx.run("EDGE1", "show lisp instance-id 4099 ipv4")
    ctx.ok(re.search(r"vxlan", vx, re.I), "EDGE1 : encapsulation VXLAN (Lab 2.3)",
           "service ipv4 / encapsulation vxlan sur EDGE1, EDGE2 et BORDER1 — si l'image la refuse, ce test reste en échec")


def l4_exam(ctx):
    """Lab chronométré (§14) : nouveau host pool CORP, VN GUEST vers l'extérieur sans fuite."""
    ctx.ping("PC2", "172.16.12.254")
    site = ctx.run("CP1", "show lisp site")
    ctx.ok(registered(site, 4099, "172.16.12.0/24"), "Ex. 4 : 172.16.12.0/24 enregistré dans l'instance 4099 par EDGE1",
           "database-mapping 172.16.12.0/24 locator-set RLOC sous instance-id 4099 d'EDGE1")
    ctx.ok(ctx.ping("PC2", "172.16.12.254"), "Ex. 4/7 : PC2 → passerelle du nouveau pool à travers la fabric")
    ctx.ok("172.16.12.0/24" in ctx.run("EDGE2", "show lisp instance-id 4099 ipv4 map-cache"), "Ex. 4 : EDGE2 a résolu 172.16.12.0/24 → RLOC d'EDGE1")
    b = ctx.run("BORDER1", "show lisp instance-id 4100 ipv4")
    ctx.ok("vrf GUEST" in b and re.search(r"Proxy-ETR Router \(PETR\):\s+enabled", b), "Ex. 5 : BORDER1 PxTR pour l'instance 4100 (VRF GUEST)")
    e2 = ctx.run("EDGE2", "show lisp instance-id 4100 ipv4")
    ctx.ok(re.search(r"Proxy-ETR Router \(PETR\):\s+enabled RLOCs: 10\.255\.255\.13", e2), "Ex. 5 : EDGE2 utilise le PETR 10.255.255.13 pour GUEST", "use-petr 10.255.255.13 sous instance-id 4100 / service ipv4")
    ctx.ok(ctx.ping("PC3", "198.51.100.1"), "Ex. 5/7 : PC3 (GUEST) → extérieur via le border")
    ctx.ok(not ctx.ping("PC3", "172.16.10.11", repeat=3, min_rate=1), "Ex. 5/7 : PC3 (GUEST) ne joint toujours pas PC1 (CORP)")
    for r in ("EDGE1", "EDGE2", "BORDER1"):
        run = ctx.run(r, "show running-config | include ^ip route vrf|access-list")
        ctx.ok(not re.search(r"ip route vrf \S+ 172\.16|access-list", run), f"C1 : {r} sans fuite statique inter-VRF ni ACL")
    ctx.ok("lisp" not in ctx.run("INT1", "show running-config | include router lisp"), "C3 : INT1 reste un nœud intermédiaire (pas de LISP)")
    ctx.ok(ctx.ping("PC1", "172.16.11.11") and ctx.ping("PC1", "198.51.100.1"), "Régression : CORP intra-fabric et vers l'extérieur fonctionnent")


CHECKS = [
    (1, "Underlay IS-IS", l1_underlay),
    (1, "Overlay LISP du VN CORP", l1_overlay_corp),
    (2, "Border, VN GUEST, segmentation et VXLAN", l2_border_vn),
    (4, "Lab chronométré : nouveau pool, GUEST vers l'extérieur", l4_exam),
]
