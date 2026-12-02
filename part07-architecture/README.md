# Partie VII — Architecture et assurance

| Chapitre | Thèmes | Lab | Statut |
|---|---|---|---|
| [22. Enterprise Network Architecture](ch22-enterprise-architecture/README.md) | couches, deux et trois niveaux, accès L2 / routé / simplifié, SSO, NSF, GR, NSR, BFD | 11 IOL ≈ 6 Go | ✅ |
| [23. Fabric Technologies](ch23-fabric/README.md) | SD-Access (LISP, VXLAN-GPO, TrustSec, rôles, workflows) · Catalyst SD-WAN (Manager, Controller, Validator, OMP, TLOC, BFD, AAR, Cloud OnRamp) | A : fabric LISP ≈ 18 Go · B : [SD-WAN 20.9](ch23-fabric/sdwan/README.md) ≈ 40 Go | ✅ |
| [24. Network Assurance](ch24-network-assurance/README.md) | ping, traceroute, debug conditionnel, syslog, SNMP, Flexible NetFlow, SPAN/RSPAN/ERSPAN, IP SLA, Catalyst Center Assurance | c8000v + IOL + toolbox ≈ 10 Go | ✅ |

**Blueprint v1.2** : domaine 1.0 Architecture (15 %) et domaine 4.0 Assurance (10 %).

**Ce que cette partie apporte à NetCorp** : un campus dessiné pour durer, une fabric d'accès et un WAN pilotés par des contrôleurs, et les outils pour savoir à tout moment comment va le réseau.

> ⚠️ Nouveautés de `lab.py` utilisées ici, **expérimentales** : nuages EVE-NG (`cloud0`, `cloud1`) dans `topology.yaml`, et consoles SD-WAN (CLI Viptela et cEdge en mode contrôleur, `config-transaction` / `commit`).

**Contenu v2 (chaque chapitre)** : `quiz.yaml` (20 QCM format examen : `python3 scripts/quiz.py --chapitre N`), `lab/expected-outputs.md` (sorties `show` annotées), filtres Wireshark dans la section 8, et un **lab chronométré format examen** en section 14 (`check --level 4`).
