# Partie III — Routing

| Chapitre | Thèmes | Statut |
|---|---|---|
| [6. IP Routing Essentials](ch06-routing-essentials/README.md) | Table de routage, AD, plus long préfixe, ECMP, statiques (flottantes, Null0, IPv6), PBR, VRF | ✅ |
| [7. EIGRP](ch07-eigrp/README.md) | DUAL, FD/RD/successeur/FS, métrique, mode classique et nommé, variance, résumé, stub, temporisateurs | ✅ |
| [8. OSPF](ch08-ospf/README.md) | Adjacences, DR/BDR, network vs interface, passive, route par défaut, coûts, temporisateurs, types de réseau | ✅ |
| [9. Advanced OSPF](ch09-advanced-ospf/README.md) | Zones multiples, LSA 1/2/3, réseaux discontigus, sélection de chemin, résumé, filtrage | ✅ |
| [10. OSPFv3](ch10-ospfv3/README.md) | OSPFv3 IPv6 multi-zones, link-local, LSA v3, résumé IPv6, famille IPv4 | ✅ |
| [11. BGP](ch11-bgp/README.md) | eBGP/iBGP, états, tables, transit, agrégation, MP-BGP IPv6 | ✅ |
| [12. Advanced BGP](ch12-advanced-bgp/README.md) | Multihoming, prefix-lists, regex, route-maps, communautés, meilleur chemin | ✅ |
| [13. Multicast](ch13-multicast/README.md) | IGMPv2/v3, snooping, PIM-DM/SM, RPF, DR, assert, RP, SSM | ✅ |

**Ce que cette partie apporte à NetCorp** : le routage du siège, des agences et de la sortie Internet.

> Rappel : les étiquettes 🎯 désignent le programme ENCOR v1.2, et 📘 ce qui ne relève que du livre (par exemple la configuration EIGRP du chapitre 7).

**Contenu v2 (chaque chapitre)** : `quiz.yaml` (20 QCM format examen : `python3 scripts/quiz.py --chapitre N`), `lab/expected-outputs.md` (sorties `show` annotées), filtres Wireshark dans la section 8, et un **lab chronométré format examen** en section 14 (`check --level 4`).
