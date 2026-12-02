# Partie finale — Intégration, examens blancs et module Δ v1.2

| Chapitre | Thèmes | Pratique | Statut |
|---|---|---|---|
| [30. Final Preparation → Lab d'intégration et examens blancs](ch30-integration/README.md) | réseau NetCorp de bout en bout en six journées (L2, HSRP, OSPF, BGP double FAI, PAT, GRE/IPsec, NTP, SSH), 8 tickets multi-domaines, plan de révision | 10 nœuds IOL ; moteur d'examens [`examen.py`](ch30-integration/examens/examen.py) et banque de 100 questions originales | ✅ |
| [31. ENCOR 350-401 Exam Updates → Module Δ v1.2](ch31-delta-v12/README.md) | Bidir-PIM, MSDP, SSM entre domaines, Catalyst Center et workflows AI-powered, noms Catalyst SD-WAN, sécurité des API, TrustSec et MACsec | 4 routeurs + 3 hôtes IOL | ✅ |

**Blueprint v1.2** : tous les domaines (chapitre 30) ; 3.3.d, 4.5, 5.3, 5.4 et vocabulaire SD-WAN (chapitre 31).

**Ce que cette partie apporte à NetCorp** : le réseau entier reconstruit d'un seul tenant, éprouvé par des pannes croisées, et une mesure chiffrée de votre préparation.

> Ordre conseillé : module Δ (ch. 31) d'abord si vous suivez le livre au fil de l'eau, puis le lab d'intégration et les examens blancs dans les dernières semaines (plan au §13 du chapitre 30).

**Contenu v2** : le chapitre 30 pilote la banque transverse (`python3 scripts/quiz.py --banque` ou `examens/examen.py`) ; le chapitre 31 a reçu la grille complète (QCM, sorties annotées, filtres Wireshark, lab chronométré Anycast RP / bidir / filtre SA avec `check --level 4`).
