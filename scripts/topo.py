#!/usr/bin/env python3
"""
topo.py — Génère les schémas d'un lab à partir de son fichier topology.yaml.

Une seule source de vérité (topology.yaml) produit :
  * topology.svg    : schéma affiché dans le README (GitHub l'affiche nativement)
  * topology.drawio : même schéma, modifiable dans draw.io / diagrams.net

Usage :
    python3 scripts/topo.py part01-forwarding/ch01-packet-forwarding/lab/topology.yaml
    python3 scripts/topo.py --all          # régénère tous les schémas du dépôt

Dépendance : PyYAML (pip install pyyaml)
"""
from __future__ import annotations

import argparse
import html
import math
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML manquant : pip install pyyaml")

# --------------------------------------------------------------------------- #
# Styles
# --------------------------------------------------------------------------- #
LINK_STYLES = {
    #  nom       couleur     épaisseur  pointillés   libellé légende
    "access": ("#64748b", 2.0, None, "Accès (1 VLAN)"),
    "trunk": ("#2563eb", 4.0, None, "Trunk 802.1Q"),
    "routed": ("#ea580c", 3.0, None, "Lien routé (L3)"),
    "wan": ("#7c3aed", 3.0, "8,5", "WAN / Internet"),
    "tunnel": ("#db2777", 2.5, "3,4", "Tunnel / overlay"),
    "mgmt": ("#059669", 1.5, "2,4", "Management"),
    "portchannel": ("#0891b2", 6.0, None, "EtherChannel"),
    "plain": ("#334155", 2.0, None, "Lien"),
}

ROLE_COLORS = {
    "router": "#1d4ed8",
    "switch": "#0f766e",
    "mlswitch": "#0e7490",
    "host": "#475569",
    "server": "#334155",
    "cloud": "#64748b",
    "firewall": "#b91c1c",
    "controller": "#7c3aed",
    "wlc": "#9333ea",
    "ap": "#a855f7",
}

DRAWIO_SHAPES = {
    "router": "shape=mxgraph.cisco.routers.router;",
    "switch": "shape=mxgraph.cisco.switches.workgroup_switch;",
    "mlswitch": "shape=mxgraph.cisco.switches.layer_3_switch;",
    "host": "shape=mxgraph.cisco.computers_and_peripherals.pc;",
    "server": "shape=mxgraph.cisco.servers.fileserver;",
    "cloud": "shape=cloud;",
    "firewall": "shape=mxgraph.cisco.security.firewall;",
    "controller": "shape=mxgraph.cisco.servers.server_with_router;",
    "wlc": "shape=mxgraph.cisco.wireless.wireless_lan_controller;",
    "ap": "shape=mxgraph.cisco.wireless.access_point;",
}

FONT = "Segoe UI, Helvetica, Arial, sans-serif"


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


# --------------------------------------------------------------------------- #
# Icônes SVG (dessinées à la main, centrées sur 0,0)
# --------------------------------------------------------------------------- #
def icon_svg(role: str, color: str) -> str:
    white = "#ffffff"
    if role == "router":
        return (
            f'<ellipse cx="0" cy="0" rx="30" ry="21" fill="{color}" stroke="#0b1f4d" stroke-width="1.5"/>'
            # 4 flèches stylisées
            f'<path d="M-16,-6 L-4,-6 M-8,-10 L-4,-6 L-8,-2" stroke="{white}" stroke-width="2.4" fill="none"/>'
            f'<path d="M16,6 L4,6 M8,10 L4,6 L8,2" stroke="{white}" stroke-width="2.4" fill="none"/>'
            f'<path d="M4,-6 L16,-6 M12,-10 L16,-6 L12,-2" stroke="{white}" stroke-width="2.4" fill="none" opacity=".75"/>'
            f'<path d="M-4,6 L-16,6 M-12,10 L-16,6 L-12,2" stroke="{white}" stroke-width="2.4" fill="none" opacity=".75"/>'
        )
    if role in ("switch", "mlswitch"):
        badge = ""
        if role == "mlswitch":
            badge = (
                f'<circle cx="24" cy="-16" r="10" fill="#f59e0b" stroke="#78350f" stroke-width="1"/>'
                f'<text x="24" y="-12.5" font-size="10" font-weight="700" text-anchor="middle" '
                f'fill="#1f2937" font-family="{FONT}">L3</text>'
            )
        return (
            f'<rect x="-32" y="-18" width="64" height="36" rx="6" fill="{color}" stroke="#063b37" stroke-width="1.5"/>'
            f'<path d="M-18,-6 L14,-6 M9,-10 L14,-6 L9,-2" stroke="{white}" stroke-width="2.2" fill="none"/>'
            f'<path d="M18,6 L-14,6 M-9,10 L-14,6 L-9,2" stroke="{white}" stroke-width="2.2" fill="none"/>'
            + badge
        )
    if role == "host":
        return (
            f'<rect x="-22" y="-20" width="44" height="30" rx="3" fill="{color}" stroke="#1e293b" stroke-width="1.5"/>'
            f'<rect x="-18" y="-16" width="36" height="22" fill="#e2e8f0"/>'
            f'<rect x="-5" y="10" width="10" height="6" fill="{color}"/>'
            f'<rect x="-14" y="16" width="28" height="4" rx="1" fill="{color}"/>'
        )
    if role == "server":
        return (
            f'<rect x="-18" y="-24" width="36" height="48" rx="3" fill="{color}" stroke="#0f172a" stroke-width="1.5"/>'
            + "".join(
                f'<rect x="-13" y="{y}" width="26" height="6" rx="1" fill="#cbd5e1"/>'
                f'<circle cx="9" cy="{y + 3}" r="1.6" fill="#22c55e"/>'
                for y in (-19, -9, 1, 11)
            )
        )
    if role == "cloud":
        return (
            f'<path d="M-30,10 C-42,10 -42,-8 -28,-8 C-28,-22 -8,-24 -2,-14 C4,-26 26,-22 24,-8 '
            f'C40,-8 40,10 28,10 Z" fill="#e2e8f0" stroke="{color}" stroke-width="2"/>'
        )
    if role == "firewall":
        bricks = "".join(
            f'<line x1="-28" y1="{y}" x2="28" y2="{y}" stroke="#fecaca" stroke-width="1.2"/>'
            for y in (-8, 2, 12)
        )
        return (
            f'<rect x="-28" y="-18" width="56" height="36" rx="3" fill="{color}" stroke="#450a0a" stroke-width="1.5"/>'
            + bricks
        )
    if role in ("controller", "wlc"):
        return (
            f'<rect x="-30" y="-16" width="60" height="32" rx="4" fill="{color}" stroke="#2e1065" stroke-width="1.5"/>'
            f'<circle cx="-16" cy="0" r="5" fill="#ede9fe"/><circle cx="0" cy="0" r="5" fill="#ede9fe"/>'
            f'<circle cx="16" cy="0" r="5" fill="#ede9fe"/>'
        )
    if role == "ap":
        return (
            f'<ellipse cx="0" cy="4" rx="24" ry="10" fill="{color}" stroke="#3b0764" stroke-width="1.5"/>'
            f'<path d="M-10,-8 Q0,-18 10,-8 M-16,-12 Q0,-28 16,-12" stroke="{color}" stroke-width="2" fill="none"/>'
        )
    return f'<circle r="20" fill="{color}"/>'


ICON_HALF = {  # demi-dimensions approximatives (pour placer les libellés)
    "router": (30, 21), "switch": (32, 18), "mlswitch": (32, 18), "host": (22, 20),
    "server": (18, 24), "cloud": (40, 22), "firewall": (28, 18), "controller": (30, 16),
    "wlc": (30, 16), "ap": (24, 14),
}


# --------------------------------------------------------------------------- #
# Chargement
# --------------------------------------------------------------------------- #
def load(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    nodes = data.get("nodes") or {}
    for name, n in nodes.items():
        n.setdefault("role", "router")
        n.setdefault("info", [])
        if isinstance(n["info"], str):
            n["info"] = [n["info"]]
        if "x" not in n or "y" not in n:
            raise ValueError(f"Nœud {name} : x/y manquants")
    for i, link in enumerate(data.get("links") or []):
        for k in ("a", "b"):
            if link.get(k) not in nodes:
                raise ValueError(f"Lien #{i} : nœud inconnu {link.get(k)!r}")
        link.setdefault("style", "plain")
        if link["style"] not in LINK_STYLES:
            raise ValueError(f"Lien #{i} : style inconnu {link['style']!r}")
    return data


def link_geometry(data: dict):
    """Calcule pour chaque lien les extrémités (avec décalage si liens parallèles)."""
    nodes = data["nodes"]
    pairs: dict[tuple, list] = {}
    for link in data.get("links") or []:
        if link.get("draw") is False:
            continue
        key = tuple(sorted((link["a"], link["b"])))
        pairs.setdefault(key, []).append(link)
    geo = []
    for key, links in pairs.items():
        n = len(links)
        for idx, link in enumerate(links):
            a, b = nodes[link["a"]], nodes[link["b"]]
            x1, y1, x2, y2 = a["x"], a["y"], b["x"], b["y"]
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy) or 1
            ux, uy = dx / length, dy / length
            px, py = -uy, ux  # perpendiculaire
            off = (idx - (n - 1) / 2) * (34 if n == 2 else 14)
            link["_label_off"] = (idx - (n - 1) / 2) * 25 - off if n >= 3 else 0
            geo.append((link, x1 + px * off, y1 + py * off, x2 + px * off, y2 + py * off, ux, uy, px, py, length))
    return geo


# --------------------------------------------------------------------------- #
# SVG
# --------------------------------------------------------------------------- #
def render_svg(data: dict) -> str:
    nodes = data["nodes"]
    xs = [n["x"] for n in nodes.values()]
    ys = [n["y"] for n in nodes.values()]
    canvas = data.get("canvas") or {}
    width = canvas.get("width") or int(max(xs) + 180)
    height = canvas.get("height") or int(max(ys) + 170)
    title = data.get("title", "")
    subtitle = data.get("subtitle", "")

    out: list[str] = []
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'font-family="{FONT}">'
    )
    out.append(
        "<style>.halo{paint-order:stroke;stroke:#ffffff;stroke-width:4px;stroke-linejoin:round}</style>"
    )
    out.append(f'<rect width="{width}" height="{height}" fill="#ffffff"/>')
    if title:
        out.append(f'<text x="24" y="34" font-size="20" font-weight="700" fill="#0f172a">{esc(title)}</text>')
    if subtitle:
        out.append(f'<text x="24" y="56" font-size="13" fill="#475569">{esc(subtitle)}</text>')

    # Zones (VLAN, sites, areas…)
    for z in data.get("zones") or []:
        color = z.get("color", "#dbeafe")
        out.append(
            f'<rect x="{z["x"]}" y="{z["y"]}" width="{z["w"]}" height="{z["h"]}" rx="14" fill="{color}" '
            f'fill-opacity="0.45" stroke="{z.get("stroke", "#94a3b8")}" stroke-dasharray="6,4"/>'
        )
        out.append(
            f'<text x="{z["x"] + 12}" y="{z["y"] + 20}" font-size="12.5" font-weight="700" '
            f'fill="{z.get("text", "#334155")}">{esc(z.get("label", ""))}</text>'
        )

    geo = link_geometry(data)
    # Liens
    for link, x1, y1, x2, y2, *_ in geo:
        color, w, dash, _ = LINK_STYLES[link["style"]]
        if link.get("color"):
            color = link["color"]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        extra = ' stroke-opacity="0.55"' if link.get("faded") else ""
        out.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{w}"{d}{extra}/>'
        )
        if link.get("blocked_at") in (link["a"], link["b"]):
            # marqueur "port bloqué" (STP) près de l'extrémité concernée
            at_a = link["blocked_at"] == link["a"]
            dist = 40
            ux, uy = (x2 - x1), (y2 - y1)
            ln = math.hypot(ux, uy) or 1
            ux, uy = ux / ln, uy / ln
            bx = x1 + ux * dist if at_a else x2 - ux * dist
            by = y1 + uy * dist if at_a else y2 - uy * dist
            out.append(
                f'<g transform="translate({bx:.1f},{by:.1f})"><circle r="9" fill="#dc2626"/>'
                f'<line x1="-5" y1="0" x2="5" y2="0" stroke="#fff" stroke-width="3"/></g>'
            )

    # Libellés d'interface + libellés de lien
    for link, x1, y1, x2, y2, ux, uy, px, py, length in geo:
        for end, (ax, ay, sgn, iface) in {
            "a": (x1, y1, 1, link.get("ai")),
            "b": (x2, y2, -1, link.get("bi")),
        }.items():
            if not iface:
                continue
            node = nodes[link[end]]
            hw, hh = ICON_HALF.get(node["role"], (26, 20))
            dist = max(hw, hh) + 22
            dist = min(dist, length / 2 - 8) if length < 2 * dist + 16 else dist
            tx = ax + ux * sgn * dist + px * 9
            ty = ay + uy * sgn * dist + py * 9 + 4
            out.append(
                f'<text class="halo" x="{tx:.1f}" y="{ty:.1f}" font-size="11.5" font-weight="600" '
                f'text-anchor="middle" fill="#1e293b">{esc(iface)}</text>'
            )
        if link.get("label"):
            lo = link.get("_label_off", 0)
            mx, my = (x1 + x2) / 2 + px * lo, (y1 + y2) / 2 + py * lo
            lines = link["label"] if isinstance(link["label"], list) else [link["label"]]
            lw = max(len(s) for s in lines) * 6.4 + 14
            lh = 15 * len(lines) + 6
            color = LINK_STYLES[link["style"]][0]
            out.append(
                f'<rect x="{mx - lw / 2:.1f}" y="{my - lh / 2:.1f}" width="{lw:.1f}" height="{lh}" rx="5" '
                f'fill="#ffffff" stroke="{color}" stroke-width="1"/>'
            )
            for i, s in enumerate(lines):
                yy = my - lh / 2 + 15 + i * 15
                out.append(
                    f'<text x="{mx:.1f}" y="{yy:.1f}" font-size="11" text-anchor="middle" fill="#0f172a">{esc(s)}</text>'
                )

    # Nœuds
    for name, n in nodes.items():
        role = n["role"]
        color = n.get("color") or ROLE_COLORS.get(role, "#475569")
        out.append(f'<g transform="translate({n["x"]},{n["y"]})">{icon_svg(role, color)}</g>')
        hw, hh = ICON_HALF.get(role, (26, 20))
        pos = n.get("label", "below")
        lines = [(name, 14, 700, "#0f172a")] + [(t, 11, 400, "#334155") for t in n["info"]]
        if pos == "below":
            anchor, tx, ty = "middle", n["x"], n["y"] + hh + 16
        elif pos == "above":
            anchor, tx = "middle", n["x"]
            ty = n["y"] - hh - 10 - 13.5 * (len(lines) - 1)
        elif pos == "right":
            anchor, tx = "start", n["x"] + hw + 10
            ty = n["y"] - 6.75 * (len(lines) - 1) + 4
        else:  # left
            anchor, tx = "end", n["x"] - hw - 10
            ty = n["y"] - 6.75 * (len(lines) - 1) + 4
        ty += n.get("label_dy", 0)
        tx += n.get("label_dx", 0)
        for i, (txt, size, weight, fill) in enumerate(lines):
            yy = ty + (0 if i == 0 else 15 + (i - 1) * 13.5)
            out.append(
                f'<text class="halo" x="{tx}" y="{yy:.1f}" font-size="{size}" font-weight="{weight}" '
                f'text-anchor="{anchor}" fill="{fill}">{esc(txt)}</text>'
            )

    # Légende
    used = []
    for link in data.get("links") or []:
        if link.get("draw") is False:
            continue
        if link["style"] not in used:
            used.append(link["style"])
    if any(link.get("blocked_at") for link in data.get("links") or []):
        used.append("_blocked")
    lx, ly = 24, height - 22
    for st in used:
        if st == "_blocked":
            out.append(
                f'<circle cx="{lx + 9}" cy="{ly - 4}" r="7" fill="#dc2626"/>'
                f'<line x1="{lx + 5}" y1="{ly - 4}" x2="{lx + 13}" y2="{ly - 4}" stroke="#fff" stroke-width="2.5"/>'
                f'<text x="{lx + 22}" y="{ly}" font-size="11.5" fill="#334155">Port STP bloqué</text>'
            )
            lx += 130
            continue
        color, w, dash, label = LINK_STYLES[st]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(
            f'<line x1="{lx}" y1="{ly - 4}" x2="{lx + 30}" y2="{ly - 4}" stroke="{color}" stroke-width="{w}"{d}/>'
            f'<text x="{lx + 38}" y="{ly}" font-size="11.5" fill="#334155">{esc(label)}</text>'
        )
        lx += 38 + len(label) * 6.6 + 24
    if data.get("footer"):
        out.append(
            f'<text x="{width - 24}" y="34" font-size="10.5" text-anchor="end" fill="#94a3b8">'
            f'{esc(data["footer"])}</text>'
        )
    out.append("</svg>")
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# draw.io
# --------------------------------------------------------------------------- #
def render_drawio(data: dict) -> str:
    nodes = data["nodes"]
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    ids = {}
    cid = 2
    for z in data.get("zones") or []:
        style = (
            f"rounded=1;whiteSpace=wrap;html=1;dashed=1;fillColor={z.get('color', '#dbeafe')};opacity=45;"
            "verticalAlign=top;align=left;spacingLeft=10;fontStyle=1;"
        )
        cells.append(
            f'<mxCell id="{cid}" value="{esc(z.get("label", ""))}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{z["x"]}" y="{z["y"]}" width="{z["w"]}" height="{z["h"]}" as="geometry"/></mxCell>'
        )
        cid += 1
    for name, n in nodes.items():
        role = n["role"]
        shape = DRAWIO_SHAPES.get(role, "ellipse;")
        color = n.get("color") or ROLE_COLORS.get(role, "#475569")
        w, h = (60, 44) if role not in ("host", "server") else (44, 44)
        label = "<b>" + esc(name) + "</b>" + "".join("<br>" + esc(i) for i in n["info"])
        style = (
            f"{shape}html=1;fillColor={color};strokeColor=#ffffff;fontColor=#0f172a;"
            "verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#ffffff;fontSize=11;"
        )
        cells.append(
            f'<mxCell id="{cid}" value="{esc(label)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{n["x"] - w / 2}" y="{n["y"] - h / 2}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )
        ids[name] = cid
        cid += 1
    for link in data.get("links") or []:
        if link.get("draw") is False:
            continue
        color, w, dash, _ = LINK_STYLES[link["style"]]
        style = f"endArrow=none;html=1;strokeColor={color};strokeWidth={w};" + ("dashed=1;" if dash else "")
        label = link.get("label", "")
        if isinstance(label, list):
            label = "<br>".join(esc(s) for s in label)
        else:
            label = esc(label)
        eid = cid
        cells.append(
            f'<mxCell id="{eid}" value="{esc(label)}" style="{style}labelBackgroundColor=#ffffff;fontSize=10;" '
            f'edge="1" parent="1" source="{ids[link["a"]]}" target="{ids[link["b"]]}">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>'
        )
        cid += 1
        for pos, key in ((-0.7, "ai"), (0.7, "bi")):
            if link.get(key):
                cells.append(
                    f'<mxCell id="{cid}" value="{esc(link[key])}" style="edgeLabel;html=1;align=center;'
                    f'verticalAlign=middle;resizable=0;points=[];fontSize=10;fontStyle=1;" vertex="1" '
                    f'connectable="0" parent="{eid}"><mxGeometry x="{pos}" relative="1" as="geometry">'
                    f'<mxPoint as="offset"/></mxGeometry></mxCell>'
                )
                cid += 1
    body = "".join(cells)
    name = esc(data.get("title", "topology"))
    return (
        '<mxfile host="topo.py">'
        f'<diagram name="{name}"><mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" '
        'tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" math="0" shadow="0">'
        f"<root>{body}</root></mxGraphModel></diagram></mxfile>\n"
    )


def process(path: Path) -> None:
    data = load(path)
    svg_path = path.with_suffix(".svg")
    drawio_path = path.with_suffix(".drawio")
    svg_path.write_text(render_svg(data), encoding="utf-8")
    drawio_path.write_text(render_drawio(data), encoding="utf-8")
    print(f"✔ {svg_path}\n✔ {drawio_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("yaml", nargs="*", type=Path, help="fichier(s) topology.yaml")
    ap.add_argument("--all", action="store_true", help="tous les *.yaml de schéma du dépôt")
    args = ap.parse_args()
    files = list(args.yaml)
    if args.all:
        root = Path(__file__).resolve().parent.parent
        files += sorted(p for p in root.rglob("*.yaml") if p.name == "topology.yaml" or p.parent.name == "img")
    if not files:
        ap.error("aucun fichier fourni")
    for f in files:
        process(f)


if __name__ == "__main__":
    main()
