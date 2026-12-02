# Partie II — Layer 2

| Chapitre | Thèmes | Statut |
|---|---|---|
| [2. Spanning Tree Protocol](ch02-stp/README.md) | 802.1D/PVST+, élection, rôles, TCN, convergence, RSTP | ✅ |
| [3. Advanced STP Tuning](ch03-advanced-stp/README.md) | Placement du root, coûts et priorités de port, PortFast, BPDU/Root/Loop Guard, UDLD | ✅ |
| [4. Multiple Spanning Tree Protocol](ch04-mst/README.md) | Régions, instances, IST/CIST, erreurs classiques, frontière PVST+ | ✅ |
| [5. VLAN Trunks and EtherChannel Bundles](ch05-trunks-etherchannel/README.md) | VTP v2/v3, DTP, LACP/PAgP/on, L3, options LACP, hachage, dépannage | ✅ |
| [Intégration L2](../part10-final/ch30-integration/README.md#journée-1--campus-l2) | Campus NetCorp complet, avec pannes croisées : journée 1 et tickets T1-T2 du chapitre 30 | ✅ |

**Ce que cette partie apporte à NetCorp** : le campus L2 du siège, redondant et sans boucle, à convergence rapide.

**Contenu v2 (chaque chapitre)** : `quiz.yaml` (20 QCM format examen : `python3 scripts/quiz.py --chapitre N`), `lab/expected-outputs.md` (sorties `show` annotées), filtres Wireshark dans la section 8, et un **lab chronométré format examen** en section 14 (`check --level 4`).
