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


CHECKS = [
    (1, "Underlay IS-IS", l1_underlay),
    (1, "Overlay LISP du VN CORP", l1_overlay_corp),
    (2, "Border, VN GUEST, segmentation et VXLAN", l2_border_vn),
]
