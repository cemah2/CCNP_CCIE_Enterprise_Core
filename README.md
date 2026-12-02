# CCNP & CCIE Enterprise Core — Workbook pratique (ENCOR 350-401)

Workbook **orienté pratique**, chapitre par chapitre, à suivre en parallèle du livre
***CCNP and CCIE Enterprise Core ENCOR 350-401 Official Cert Guide*, 2e édition** (Cisco Press).

Chaque chapitre du livre a son pendant ici : labs EVE-NG à trois niveaux (CCNA → CCNP → CCIE), schémas, configurations initiales et solutions, captures Wireshark guidées (avec filtres), exercices papier, tickets de dépannage, validation automatique en Python, flashcards Anki, fiche de commandes, **QCM format examen**, **sorties `show` annotées** et un **lab chronométré format examen** par chapitre (v2 : voir [AMELIORATIONS.md](AMELIORATIONS.md) pour l'état d'avancement).

> ⚠️ **Version de l'examen** : le livre suit le blueprint **v1.1**. Depuis le 19 mars 2026, l'examen est en **v1.2** (sans-fil retiré, multicast étendu, domaine « Automation & AI »). Chaque chapitre indique sa correspondance avec la v1.2 (🎯) et un module « Δ v1.2 » couvrira les ajouts. Détails : [00-setup/06-blueprint-v1.2.md](00-setup/06-blueprint-v1.2.md).

![NetCorp](00-setup/img/netcorp.svg)

---

## Démarrage rapide

1. **Prépare la plateforme** : [00-setup/01-proxmox-eve-ng.md](00-setup/01-proxmox-eve-ng.md) puis [00-setup/03-toolbox-ubuntu.md](00-setup/03-toolbox-ubuntu.md).
2. **Lis la méthode** (10 min) : [00-setup/05-methode.md](00-setup/05-methode.md).
3. **Découvre les conventions NetCorp** : [00-setup/04-netcorp.md](00-setup/04-netcorp.md).
4. **Lance le premier lab** :

```bash
pip install -r scripts/requirements.txt
export EVE_HOST=<ip-eve-ng> EVE_INSECURE=1
python3 scripts/lab.py build part01-forwarding/ch01-packet-forwarding --start
```

5. **Après chaque chapitre** : `python3 scripts/quiz.py --chapitre 1` (QCM), puis le lab chronométré (section 14) et `python3 scripts/lab.py progress` pour suivre ta progression.

## Plan du workbook

| Partie | Chapitre | v1.2 | Statut |
|---|---|---|---|
| **0 — Plateforme** | [Proxmox & EVE-NG](00-setup/01-proxmox-eve-ng.md) · [Images & ressources](00-setup/02-images-ressources.md) · [Toolbox & scripts](00-setup/03-toolbox-ubuntu.md) · [NetCorp](00-setup/04-netcorp.md) · [Méthode](00-setup/05-methode.md) · [Blueprint](00-setup/06-blueprint-v1.2.md) · [Carnet de dépannage](00-setup/07-carnet-depannage.md) · [Glossaire FR↔EN](00-setup/08-glossaire.md) | — | ✅ |
| **I — Forwarding** | [1. Packet Forwarding](part01-forwarding/ch01-packet-forwarding/README.md) | 🎯 3.1.a · 📘 | ✅ |
| **II — Layer 2** | [2. Spanning Tree Protocol](part02-layer2/ch02-stp/README.md) | 🎯 3.1.c | ✅ |
| | [3. Advanced STP Tuning](part02-layer2/ch03-advanced-stp/README.md) | 🎯 3.1.c | ✅ |
| | [4. Multiple Spanning Tree Protocol](part02-layer2/ch04-mst/README.md) | 🎯 3.1.c | ✅ |
| | [5. VLAN Trunks and EtherChannel Bundles](part02-layer2/ch05-trunks-etherchannel/README.md) | 🎯 3.1.a-b | ✅ |
| **III — Routing** | [6. IP Routing Essentials (statique, PBR, VRF)](part03-routing/ch06-routing-essentials/README.md) | 🎯 2.2 · 3.2.d | ✅ |
| | [7. EIGRP](part03-routing/ch07-eigrp/README.md) | 🎯 3.2.a | ✅ |
| | [8. OSPF](part03-routing/ch08-ospf/README.md) | 🎯 3.2.a-b | ✅ |
| | [9. Advanced OSPF](part03-routing/ch09-advanced-ospf/README.md) | 🎯 3.2.b | ✅ |
| | [10. OSPFv3](part03-routing/ch10-ospfv3/README.md) | 🎯 3.2.b | ✅ |
| | [11. BGP](part03-routing/ch11-bgp/README.md) | 🎯 3.2.c | ✅ |
| | [12. Advanced BGP](part03-routing/ch12-advanced-bgp/README.md) | 🎯 3.2.c · 📘 | ✅ |
| | [13. Multicast](part03-routing/ch13-multicast/README.md) | 🎯 3.3.d | ✅ |
| **IV — Services** | [14. Quality of Service](part04-services/ch14-qos/README.md) | 🎯 1.4 | ✅ |
| | [15. IP Services (NTP, PTP, FHRP, NAT)](part04-services/ch15-ip-services/README.md) | 🎯 1.1.b · 3.3.a-c | ✅ |
| **V — Overlay** | [16. Overlay Tunnels (GRE, IPsec, LISP, VXLAN)](part05-overlay/ch16-overlay-tunnels/README.md) | 🎯 2.2-2.3 | ✅ |
| **VI — Wireless** | [17-21. Signaux, infrastructure, roaming, authentification, dépannage](part06-wireless/README.md) (lab vWLC AireOS + ISE) | 📘 hors v1.2 | ✅ |
| **VII — Architecture** | [22. Enterprise Network Architecture](part07-architecture/ch22-enterprise-architecture/README.md) | 🎯 1.1 | ✅ |
| | [23. Fabric Technologies (SD-Access, SD-WAN)](part07-architecture/ch23-fabric/README.md) | 🎯 1.2-1.3 | ✅ |
| | [24. Network Assurance](part07-architecture/ch24-network-assurance/README.md) | 🎯 4.1-4.5 | ✅ |
| **VIII — Security** | [25. Secure Network Access Control](part08-security/ch25-network-access-control/README.md) | 🎯 5.4 · 📘 | ✅ |
| | [26. Device Access Control & Infrastructure Security](part08-security/ch26-device-security/README.md) | 🎯 5.1-5.2 | ✅ |
| **IX — SDN** | [27. Virtualization](part09-sdn/ch27-virtualization/README.md) | 🎯 2.1 | ✅ |
| | [28. Foundational Network Programmability](part09-sdn/ch28-programmability/README.md) | 🎯 4.6 · 5.3 · 6.1-6.5 | ✅ |
| | [29. Introduction to Automation Tools](part09-sdn/ch29-automation-tools/README.md) | 🎯 6.6-6.7 | ✅ |
| **Final** | [30. Lab d'intégration NetCorp + examens blancs chronométrés](part10-final/ch30-integration/README.md) | 🎯 tous domaines | ✅ |
| | [31. Module Δ v1.2 (SSM, bidir, MSDP, sécurité des API, TrustSec/MACsec, Catalyst Center IA)](part10-final/ch31-delta-v12/README.md) | 🎯 3.3.d · 4.5 · 5.3 · 5.4 | ✅ |

## Structure d'un chapitre

```
partXX-…/chYY-…/
├── README.md            ← le workbook du chapitre (objectifs, labs N1/N2/N3, Wireshark, tickets, §14 lab examen)
├── cheatsheet.md        ← fiche de commandes
├── flashcards.csv       ← import direct dans Anki
├── quiz.yaml            ← 20 QCM format examen (python3 scripts/quiz.py --chapitre N)
├── checks.py            ← validation automatique (python3 scripts/lab.py check … [--level 1-4])
├── lab/
│   ├── topology.yaml    ← source unique : schéma + construction EVE-NG
│   ├── topology.svg     ← schéma (généré)
│   ├── topology.drawio  ← schéma modifiable (généré)
│   ├── expected-outputs.md ← sorties « show » de référence, annotées
│   ├── initial-configs/ ← configurations de départ
│   └── solutions/       ← configurations finales
└── tickets/pannes/      ← pannes injectables (encodées pour éviter les spoilers)
```

## Outils

| Script | Rôle |
|---|---|
| [`scripts/topo.py`](scripts/topo.py) | `topology.yaml` → schémas SVG et draw.io |
| [`scripts/lab.py`](scripts/lab.py) | Construit les labs dans EVE-NG (API REST), pousse des configs, injecte des pannes, valide (`check`), suit la progression (`progress`, `ticket`) |
| [`scripts/quiz.py`](scripts/quiz.py) | QCM par chapitre, par partie ou par domaine, et examens blancs chronométrés (banques de chapitres + banque transverse du ch. 30) |
| [`scripts/eve_kinds.yaml`](scripts/eve_kinds.yaml) | Correspondance type de nœud → template et image EVE-NG (tes images) |
| [`scripts/toolbox/setup-toolbox.sh`](scripts/toolbox/setup-toolbox.sh) | Installe la VM toolbox (syslog, SNMP, NetFlow, NTP, Python, Ansible) |

## Avertissements

- Ce dépôt **ne contient pas** le livre, ni aucune image Cisco ou licence : procure-toi le livre auprès de Cisco Press. Le workbook renvoie aux sections du livre, et tout son contenu (texte, schémas, labs, questions) est original.
- Les images IOS/IOS-XE utilisées doivent être obtenues légalement (par exemple via Cisco Modeling Labs).
- Projet personnel d'apprentissage, sans lien avec Cisco Systems.
