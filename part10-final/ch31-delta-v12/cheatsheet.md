# Cheatsheet — Chapitre 31 : module Δ v1.2

## Multicast étendu

| | Arbres | États | RP | Usage |
|---|---|---|---|---|
| PIM-SM (ASM) | partagé + SPT | (*,G) et (S,G) | oui | général |
| SSM (232/8, IGMPv3) | SPT seulement | (S,G) | non | une source connue (IPTV) |
| Bidir-PIM | un partagé bidirectionnel | (*,G) seulement | oui (peut être fantôme), DF par segment | plusieurs-à-plusieurs |
| MSDP | — | SA entre RP | relie les RP | ASM entre domaines, Anycast RP |

```
ip pim bidir-enable
ip access-list standard BIDIR-GROUPS / permit 239.2.0.0 0.0.255.255
ip pim rp-address 10.255.1.1 BIDIR-GROUPS bidir        ! sur tous les routeurs du domaine
show ip mroute 239.2.2.2 (drapeau B) · show ip pim interface df · show ip pim rp mapping

ip msdp peer <Lo0 de l'autre RP> connect-source Loopback0
ip msdp originator-id Loopback0
ip msdp sa-filter out <pair> list <acl>
show ip msdp summary · show ip msdp peer · show ip msdp sa-cache
```
MSDP : TCP 639 ; SA = source, groupe, RP d'origine ; les données suivent ensuite l'arbre PIM (S,G).

## Catalyst Center

Classique : Design, Policy, Provision, Assurance (santé, 360°, Network Time Travel, Path Trace), Intent API.
IA : **AI Network Analytics** (lignes de base apprises, anomalies, comparaisons), **Machine Reasoning Engine** (cause racine, remédiation guidée), **AI-Enhanced RRM**, **AI Endpoint Analytics**, **AI Assistant** (langage naturel). L'IA propose, l'opérateur valide.

## Catalyst SD-WAN

vManage → **Manager** · vSmart → **Controller** · vBond → **Validator** · vAnalytics → **Analytics** · vEdge/cEdge → **WAN Edge**.

## Sécurité des API REST

HTTPS + certificats vérifiés · jetons courts / OAuth 2.0 / clés révocables · RBAC, moindre privilège · rate limiting · validation des entrées · journalisation · réseau de gestion dédié.

## Retiré en v1.2

Sans-fil (→ CCNP Wireless) · comparaison commutation matérielle / logicielle (CEF, CAM, TCAM, FIB, RIB, adjacences).
