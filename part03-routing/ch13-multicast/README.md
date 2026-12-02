# Chapitre 13 — Multicast

| | |
|---|---|
| 📖 **Livre** | Chapitre 13 « Multicast » (p. 334-369) |
| 🎯 **Blueprint ENCOR v1.2** | 3.3.d « Describe multicast protocols, such as **RPF check, PIM SM, IGMP v2/v3, SSM, Bidir, and MSDP** » |
| 🏷️ **Tags** | 🎯 IGMP, PIM-SM, RPF, SSM · 📘 PIM-DM, Auto-RP · 🔁 Bidir et MSDP : ajoutés par la v1.2, hors livre → module Δ (chapitre 31) |
| ⏱️ **Durée** | Lecture ≈ 2 h 30 · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 4 routeurs + 1 switch + 4 hôtes IOL ≈ 4 Go de RAM |
| ✅ **Prérequis** | Chapitres 2 (switching) et 8 (OSPF) |

> Le livre décrit le multicast sans configuration. Les commandes IOS de ce chapitre sont donc 📘 (nécessaires au lab), mais **l'examen porte sur les concepts** : « describe ».

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Comparer unicast, broadcast et multicast, et connaître les plages d'adresses multicast.
- Convertir une adresse de groupe en adresse MAC, et expliquer le recouvrement 32:1.
- Décrire IGMPv2 (messages, querier, temporisateurs), IGMPv3 (filtrage des sources) et IGMP snooping.
- Décrire PIM : arbres source (S,G) et partagé (*,G), vocabulaire (RPF, IIF, OIL, FHR, LHR), modes dense et sparse.
- Suivre l'inscription d'une source, le basculement vers le SPT, le rôle du DR, la vérification RPF et l'assert.
- Choisir un mécanisme de RP (statique, Auto-RP, BSR) et faire fonctionner SSM.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Multicast Fundamentals | 337-340 | §4.1 |
| Multicast Addressing · Layer 2 Multicast Addresses | 340-343 | Lab 1.5 · Ex. E1, E2 |
| Internet Group Management Protocol · IGMPv2 | 343-346 | Lab 1.5 · W1 · Ex. E3 |
| IGMPv3 | 346 | Lab 2.5 · W2 · Ticket T3 |
| IGMP Snooping | 346-349 | Lab 1.5 |
| PIM Distribution Trees (source, shared) | 349-352 | Lab 1.4 · §4.3 · Ex. E6 |
| PIM Terminology · messages PIM | 352-354 | Lab 1.4 · W3 |
| PIM Dense Mode | 354-356 | Lab 1.2 · Ex. E7 |
| PIM Sparse Mode · Shared Tree Join · Source Registration · SPT Switchover | 357-359 | Lab 1.3, 1.4, 2.6 |
| Designated Routers | 359-360 | Lab 1.1, 2.2 · Ticket T4 |
| Reverse Path Forwarding | 360-361 | Lab 2.1 · Ex. E4 · Tickets T1, T6 |
| PIM Forwarder (assert) | 361-363 | Lab 1.2 · Ex. E5 |
| Rendezvous Points · Static RP · Auto-RP · BSR | 363-367 | Lab 1.3, 2.3, 2.4 · Ticket T2 |

## 3. La topologie

![Topologie du chapitre 13](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| SRC1 | source (envoie des pings vers les groupes) | 172.16.30.50, passerelle R1 .254 |
| R1 | FHR, futur BSR | Lo0 10.255.255.1 · 10.1.2.1 · 10.1.3.1 · 172.16.30.254 |
| R2 | RP | Lo0 10.255.255.2 · 10.1.2.2 · 10.2.3.2 · 10.2.4.2 |
| R3, R4 | LHR sur le LAN des récepteurs | 172.16.10.3 et 172.16.10.4 |
| SW1 | switch L2, IGMP snooping | VLAN 10 |
| PC1 · PC2 · PC3 | récepteurs | .11 (239.1.1.1) · .12 (239.1.1.1 et SSM 232.1.1.1 depuis 172.16.30.50) · .13 (aucun groupe) |

**État de départ** : adressage et OSPF en place (le LAN des récepteurs est passif dans OSPF) ; les PC sont déjà abonnés (`ip igmp join-group`) ; **aucun routage multicast**.

```bash
python3 scripts/lab.py build part03-routing/ch13-multicast --start
```

Pour générer du trafic : sur SRC1, `ping 239.1.1.1 repeat 100`. Chaque récepteur abonné répond en unicast (« Reply to request … from 172.16.10.x »).

## 4. Les concepts en schémas

### 4.1 Qui parle quoi ?

```mermaid
flowchart LR
    S["Source<br/>SRC1"] -->|données UDP/ICMP<br/>vers le groupe| FHR["R1 (FHR)"]
    FHR <-->|PIM| RP["R2 (RP)"]
    FHR <-->|PIM| LHR["R3 (LHR, DR)"]
    RP <-->|PIM| LHR
    LHR <-->|IGMP| SW["SW1<br/>(snooping)"]
    SW <-->|IGMP| R["Récepteurs"]
```

**IGMP** entre récepteurs et routeur du LAN ; **PIM** entre routeurs ; **IGMP snooping** sur le switch pour ne pas inonder tout le VLAN.

### 4.2 Adresses

| Plage | Usage |
|---|---|
| 224.0.0.0/24 | contrôle local, TTL 1 (224.0.0.1 hôtes, .2 routeurs, .5/.6 OSPF, .10 EIGRP, .13 PIM, .22 IGMPv3) |
| 224.0.1.0/24 | contrôle inter-réseaux (224.0.1.1 NTP, .39/.40 Auto-RP) |
| 232.0.0.0/8 | SSM |
| 233.0.0.0/8 | GLOP (233.X.Y.0/24 pour l'AS 16 bits X.Y) |
| 239.0.0.0/8 | portée organisation (l'équivalent du RFC 1918) |

MAC : `01:00:5E` + 1 bit à 0 + les **23 bits de poids faible** du groupe → 32 groupes par adresse MAC.

### 4.3 Arbres PIM-SM

```mermaid
flowchart TD
    subgraph RPT["1. Arbre partagé (*,G), racine = RP"]
        L1["LHR reçoit un IGMP join"] --> L2["PIM (*,G) join, saut par saut vers le RP"]
    end
    subgraph REG["2. Inscription de la source"]
        F1["FHR : données encapsulées dans des Register (unicast vers le RP)"] --> F2["RP : (S,G) join vers la source, puis Register-Stop"]
    end
    subgraph SPT["3. Basculement vers le SPT (par défaut, au 1er paquet)"]
        T1["LHR : (S,G) join vers la source (RPF unicast)"] --> T2["LHR : (S,G) prune vers le RP"]
    end
    RPT --> REG --> SPT
```

### 4.4 Le contrôle RPF

```mermaid
flowchart LR
    A["Paquet multicast<br/>de S reçu sur l'interface X"] --> B{"X est-elle l'interface<br/>de la meilleure route unicast vers S<br/>(ou vers le RP en (*,G)) ?"}
    B -- oui --> C["Recopié vers l'OIL"]
    B -- non --> D["Jeté (évite les boucles)"]
```

### 4.5 RP : trois mécanismes

| | Statique | Auto-RP | BSR |
|---|---|---|---|
| Norme | — | Cisco | RFC 5059 (PIMv2) |
| Annonce des candidats | — | C-RP → 224.0.1.39 | C-RP → BSR (unicast) |
| Distribution | configuration de chaque routeur | Mapping Agent → 224.0.1.40 | BSR → 224.0.0.13, saut par saut |
| Élection du RP | — | plus haute adresse de C-RP | (voir RFC 5059) |
| Secours | aucun | oui | oui |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Activer le routage multicast, PIM dense (📖 PIM Dense Mode, Designated Routers)

1. Sur R1 à R4 : `ip multicast-routing`, puis `ip pim dense-mode` sur **toutes** les interfaces (loopbacks comprises).
2. `show ip pim neighbor` et `show ip pim interface` sur R2, R3 et R4. Qui est DR sur le LAN 172.16.10.0/24 ? Selon quel critère ?
3. `show ip igmp interface Ethernet0/2` sur R3 : version IGMP, intervalle de requête, **querier**. Qui est querier ? Selon quel critère ? Note la différence avec le DR.

### Lab 1.2 — Inonder et élaguer, puis assert (📖 PIM Dense Mode, PIM Forwarder)

1. Sur SRC1 : `ping 239.1.1.1 repeat 100`. Qui répond ?
2. Pendant le ping : `show ip mroute 239.1.1.1` sur R2 et R4. Repère les flags (`D` dense, `P` pruned, `T` SPT) et les interfaces en *Prune*.
3. R3 et R4 reçoivent tous deux le flux et peuvent le recopier sur le LAN : `show ip mroute 239.1.1.1` sur les deux, cherche le flag `A` (assert winner). Lequel gagne ? Justifie avec les critères (AD, métrique vers la source, adresse).
4. Attends 3 minutes et observe : que se passe-t-il quand les prunes expirent ?

### Lab 1.3 — PIM sparse et RP statique (📖 PIM Sparse Mode, Static RP)

1. Remplace `ip pim dense-mode` par `ip pim sparse-mode` partout.
2. Sur R1 à R4 : `ip pim rp-address 10.255.255.2`. Vérifie avec `show ip pim rp mapping`.
3. Sur R3 e0/2 : `ip pim dr-priority 100`. Qui est DR maintenant ?

### Lab 1.4 — Suivre la construction des arbres (📖 Shared Tree Join, Source Registration, SPT Switchover)

1. **Avant tout trafic** : `show ip mroute 239.1.1.1` sur R3 et R2. Quel état (*,G) ? Vers quel RPF neighbor R3 envoie-t-il son join ?
2. Lance `ping 239.1.1.1 repeat 100` sur SRC1, et pendant ce temps :
   - R1 : `show ip pim tunnel` (tunnel de Register vers le RP) ;
   - R2 : état (S,G) créé par le Register ;
   - R3 : nouvelle entrée (S,G), flag `T`, *Incoming interface* et *RPF nbr*.
3. Par où le trafic arrive-t-il finalement chez R3 ? Pourquoi R3 a-t-il quitté l'arbre partagé ? Que voit-on sur R2 pour (S,G) après le basculement ?

### Lab 1.5 — IGMP et snooping (📖 IGMP, Layer 2 Multicast Addresses, IGMP Snooping)

1. `show ip igmp groups` sur R3 : groupes, interface, *Last Reporter*.
2. Calcule à la main l'adresse MAC de 239.1.1.1, puis compare avec `show ip igmp snooping groups` (ou `show mac address-table multicast`) sur SW1. Quels ports y figurent ?
3. Pourquoi PC3 ne répond-il pas au ping ? Le reçoit-il seulement ?
4. Sur PC1 : `no ip igmp join-group 239.1.1.1`. Avec `debug ip igmp` sur R3, observe le Leave et la requête spécifique au groupe. Remets ensuite l'abonnement.

Validation : `python3 scripts/lab.py check part03-routing/ch13-multicast --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — RPF en pratique (📖 Reverse Path Forwarding)

1. `show ip rpf 172.16.30.50` sur R3 et R4. Interface RPF, voisin RPF, source de la route ?
2. Sur R3, augmente le coût OSPF de e0/0 à 100. Que devient l'interface RPF ? Relance le ping et regarde le (S,G) de R3. Remets le coût par défaut.

### Lab 2.2 — DR et querier (📖 Designated Routers)

1. Retire `ip pim dr-priority 100` de R3. Qui devient DR ? Le querier change-t-il ?
2. Quel chemin suit maintenant le flux vers le LAN ? Pourquoi ?
3. Remets la priorité.

### Lab 2.3 — Auto-RP (📖 Auto-RP)

1. Supprime `ip pim rp-address` partout.
2. R2, candidat RP : `ip pim send-rp-announce Loopback0 scope 16`. R1, mapping agent : `ip pim send-rp-discovery Loopback0 scope 16`.
3. En mode sparse, les groupes 224.0.1.39 et 224.0.1.40 n'ont pas de RP pour être transportés : ajoute `ip pim autorp listener` sur R1 à R4.
4. `show ip pim rp mapping` sur R4 : *Info source* ? `show ip mroute 224.0.1.40` ?

### Lab 2.4 — BSR (📖 PIM Bootstrap Router)

1. Supprime la configuration Auto-RP (les deux commandes `send-rp-…` et `autorp listener`).
2. R1 : `ip pim bsr-candidate Loopback0`. R2 : `ip pim rp-candidate Loopback0`.
3. `show ip pim bsr-router` et `show ip pim rp mapping` sur R4. Pourquoi BSR n'a-t-il pas besoin de l'astuce `autorp listener` ?

### Lab 2.5 — SSM et IGMPv3 (📖 IGMPv3, adresses SSM)

1. Sur R1 à R4 : `ip pim ssm default`. Sur les interfaces LAN de R3 et R4 : `ip igmp version 3`.
2. PC2 est abonné à 232.1.1.1 **pour la source 172.16.30.50** (mode *include*). `show ip igmp groups 232.1.1.1 detail` sur R3.
3. Sur SRC1 : `ping 232.1.1.1 repeat 20`. Qui répond ? `show ip mroute 232.1.1.1` sur R3 : y a-t-il une entrée (*,G) ? Le RP intervient-il ?

### Lab 2.6 — Rester sur l'arbre partagé (📖 PIM SPT Switchover)

1. Sur R3 : `ip pim spt-threshold infinity`. Relance un ping vers 239.1.1.1 (après `clear ip mroute 239.1.1.1` sur R3). Par où arrive le trafic ? Y a-t-il une entrée (S,G) avec flag `T` ?
2. Supprime la commande.

Validation : `python3 scripts/lab.py check part03-routing/ch13-multicast --level 2`

## 7. Niveau 3 — défis

**D1 — Plusieurs RP.** Avec BSR, fais de R2 le RP de 239.1.0.0/16 et de R1 le RP de 239.2.0.0/16 (`ip pim rp-candidate … group-list`). Vérifie avec `show ip pim rp-hash 239.2.1.1`.

**D2 — Une source indésirable.** En ASM, n'importe quelle source peut émettre vers 239.1.1.1. Ajoute une seconde source (sur R4 : `ping 239.1.1.1 source Loopback0`). Qui la reçoit ? Pourquoi SSM règle-t-il ce problème ?

**D3 — Snooping coupé.** Sur SW1 : `no ip igmp snooping`. PC3 reçoit-il désormais les paquets ? Comment le prouver sans Wireshark (compteurs d'interface) ? Remets le snooping.

**D4 — Dense ou sparse ?** Dans quel cas réel PIM-DM serait-il acceptable ? Pourquoi est-il déconseillé en production ?

<details>
<summary>✅ Pistes</summary>

- **D1** : `ip pim rp-candidate Loopback0 group-list <ACL>` sur R1 et R2, chacun avec une ACL standard de ses groupes. `show ip pim rp mapping` liste deux plages ; `rp-hash` indique le RP choisi pour un groupe.
- **D2** : tous les récepteurs de 239.1.1.1 la reçoivent (arbre partagé : tout ce qui arrive au RP descend). En SSM, le récepteur choisit la source (S,G) : une autre source n'est pas transmise.
- **D3** : sans snooping, la trame multicast est inondée sur tout le VLAN : le compteur d'entrée « multicast » de PC3 (`show interfaces e0/0`) augmente, mais PC3 la jette (pas abonné). Avec snooping, seuls les ports d'abonnés et de routeurs la reçoivent.
- **D4** : petit réseau où presque chaque sous-réseau a des récepteurs. Sinon, l'inondation toutes les 3 minutes et l'état (S,G) sur tous les routeurs gaspillent bande passante et mémoire.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW1 e0/2 (PC1) | `igmp` ; colonnes `igmp.type`, `igmp.maddr` | attendre 60 s | IGMPv2 Membership Report (type 0x16) vers 239.1.1.1, **TTL 1**, option IP *Router Alert* ; General Query (0x11) vers 224.0.0.1, *Max Resp Time* 10 s, émise par le querier (plus basse adresse) |
| W2 | SW1 e0/3 (PC2), après le Lab 2.5 | `igmp.version == 3` | `clear ip igmp group` sur R3 puis attendre la requête | IGMPv3 Membership Report (type 0x22) vers **224.0.0.22**, enregistrement de type *MODE_IS_INCLUDE* / *ALLOW_NEW_SOURCES* pour 232.1.1.1 avec la source 172.16.30.50 |
| W3 | R1 e0/0 au début d'un ping de SRC1 | `pim` ; puis `pim.type == 1` (Register) et `pim.type == 2` (Register-Stop) | `ping 239.1.1.1 repeat 20` sur SRC1 | PIM (proto 103) : Hello vers 224.0.0.13 toutes les 30 s ; **Register unicast** vers 10.255.255.2 contenant le paquet ICMP d'origine (déplie-le !) ; Register-Stop en retour du RP |
| W4 | R3 e0/0 et e0/1 pendant le basculement | `pim.type == 3` (Join/Prune) | nouveau flux après `clear ip mroute *` sur R3 | Join (S,G) vers R1 sur e0/0 ; Prune (S,G) avec le **bit RP** (RPT-bit) vers R2 sur e0/1 : les deux messages du SPT switchover |
| W5 | R1 e0/0 | `pim.type == 4` (Bootstrap) ; `pim.type == 8` (Candidate-RP-Adv) | Lab 2.4 | Bootstrap de R1 vers 224.0.0.13 (TTL 1, relayé saut par saut), Candidate-RP-Advertisement unicast de R2 vers le BSR |
| W6 | SW1 e0/0 (R3) en mode dense, Lab 1.2 | `pim.type == 5` (Assert) | `ping 239.1.1.1` | Assert de R3 et R4 sur le LAN : métrique et préférence (AD) vers la source ; le gagnant continue, le perdant élague |

> **Procédure.** Le trafic multicast de contrôle est périodique (Hello 30 s, Query 60 s) : capture au moins 70 s pour W1. Pour W3, lance la capture **avant** le premier ping : le Register n'existe qu'au démarrage d'un flux (ensuite le RP a joint le SPT).

## 9. Exercices papier

**E1 — Plages.** À quoi servent 224.0.0.13, 224.0.0.22, 224.0.1.39, 232.10.10.10, 239.1.1.1 ? Quelle plage GLOP correspond à l'AS 3356 ?

**E2 — MAC.** Adresse MAC de 239.1.1.1 ? De 224.0.0.5 ? De 239.129.1.1 ? Conclusion ?

**E3 — IGMP.** Sur un LAN : R3 (172.16.10.3, priorité DR 1) et R4 (172.16.10.4, priorité DR 1). Qui est querier IGMPv2 ? Qui est DR PIM ? Combien de temps un non-querier attend-il avant de prendre la main ?

**E4 — RPF.** R3 a deux routes vers 172.16.30.0/24 : via e0/0 (OSPF, coût 20) et via e0/1 (OSPF, coût 30). Un paquet de 172.16.30.50 arrive sur e0/1. Que fait R3 ? Et si une route statique via e0/1 était ajoutée ?

**E5 — Assert.** R3 et R4 envoient tous deux le flux sur le même LAN. R3 : OSPF, métrique 20. R4 : OSPF, métrique 30. Qui devient forwarder ? Et si R4 avait une route statique (AD 1) vers la source ?

**E6 — Nombre d'états.** 10 sources émettent vers 239.1.1.1. Combien d'entrées un LHR possède-t-il sur l'arbre partagé seul ? Après le basculement SPT (toutes les sources) ?

**E7 — DM ou SM.** Classe : inondation puis élagage ; join explicite ; RP obligatoire ; ré-inondation toutes les 3 minutes ; adapté aux récepteurs épars.

<details>
<summary>✅ Corrigés</summary>

- **E1** : tous les routeurs PIM ; rapports IGMPv3 ; Auto-RP announce ; SSM ; portée organisation. 3356 = 0x0D1C → 13.28 → **233.13.28.0/24**.
- **E2** : 01:00:5E:01:01:01 · 01:00:5E:00:00:05 · 239.129.1.1 : le 2e octet 129 = 1000 0001, son bit de poids fort est perdu → 01:00:5E:01:01:01 aussi. Deux groupes différents partagent la même MAC (recouvrement 32:1).
- **E3** : querier = plus petite adresse : R3. DR = plus haute priorité, puis plus haute adresse : R4. Le non-querier attend deux fois l'intervalle de requête (2 × 60 = 120 s).
- **E4** : échec RPF (l'interface RPF est e0/0) : le paquet est jeté. Avec la statique (AD 1) via e0/1, l'interface RPF devient e0/1 et le paquet passe.
- **E5** : même AD : la métrique la plus basse gagne → R3. Avec la statique sur R4 : AD 1 < 110 → R4.
- **E6** : une seule (*,G). Après basculement : (*,G) + 10 (S,G) = 11.
- **E7** : DM : inondation/élagage, ré-inondation. SM : join explicite, RP obligatoire, récepteurs épars.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2** (BSR, SSM, DR = R3).

```bash
python3 scripts/lab.py push  part03-routing/ch13-multicast solutions
python3 scripts/lab.py break part03-routing/ch13-multicast T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Plus aucun flux multicast sur le LAN des récepteurs (ni 239.1.1.1 ni 232.1.1.1). R3 ne voit plus R1 parmi ses voisins PIM. L'unicast fonctionne. » | ⭐⭐⭐ |
| **T2** | « 239.1.1.1 ne fonctionne plus, mais le flux SSM 232.1.1.1 passe toujours. » | ⭐⭐ |
| **T3** | « Le flux SSM 232.1.1.1 n'arrive plus à PC2 ; 239.1.1.1 fonctionne. » | ⭐⭐ |
| **T4** | « Le multicast fonctionne, mais l'équipe réseau constate que le flux vers le LAN passe désormais par R2 et R4. » | ⭐⭐ |
| **T5** | « Plus aucun voisin PIM sur R1, et plus aucun flux. » | ⭐ |
| **T6** | « Tous les voisinages PIM sont là, le RP est connu, mais aucun flux ne sort du LAN SERVERS. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : PIM a été retiré de R1 e0/2. La meilleure route unicast de R3 vers la source passe toujours par ce lien : l'interface RPF de R3 pour (172.16.30.50, G) est e0/0, mais aucun voisin PIM n'y répond. Le join (S,G) ne peut pas partir, et les paquets reçus par R2 (e0/1) échouent au contrôle RPF. Correction : `ip pim sparse-mode` sur R1 e0/2 (le multicast doit suivre le chemin unicast, ou il faut une route RPF dédiée).
- **T2** : R2 n'est plus candidat RP : aucun RP pour 239.1.1.1, donc pas d'arbre partagé. SSM n'a pas besoin de RP. Correction : `ip pim rp-candidate Loopback0` sur R2.
- **T3** : R3 (le DR) est repassé en IGMPv2 sur le LAN : il ignore le rapport IGMPv3 *include* de PC2. Correction : `ip igmp version 3` sur R3 e0/2.
- **T4** : R4 a reçu `ip pim dr-priority 200` : il devient DR et envoie les joins, via R2. Correction : `no ip pim dr-priority 200` sur R4 e0/1.
- **T5** : `no ip multicast-routing` sur R1 : plus de PIM ni de routage multicast. Correction : `ip multicast-routing`.
- **T6** : PIM a été retiré de R1 e0/1 (côté source) : R1 ne traite plus le trafic de la source comme du multicast à router (pas de Register, pas de (S,G)). Correction : `ip pim sparse-mode` sur R1 e0/1.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch13-multicast
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 13` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Pourquoi le multicast plutôt que l'unicast ou le broadcast pour un flux vidéo ?
2. Plage multicast IPv4 ? Plage SSM ? Plage « privée » ?
3. Comment une adresse de groupe devient-elle une adresse MAC ? Combien de groupes par MAC ?
4. Les messages IGMPv2 et leurs destinations ?
5. Élection du querier IGMP ? Élection du DR PIM ?
6. Apport d'IGMPv3 ? Modes *include* et *exclude* ?
7. Que fait l'IGMP snooping ?
8. Différence entre (S,G) et (*,G) ?
9. Protocole et adresse des messages PIM ? Intervalle des Hello ?
10. Comment fonctionne PIM-DM ? Pourquoi est-il peu utilisé ?
11. Décris l'inscription d'une source en PIM-SM.
12. Quand un LHR Cisco bascule-t-il vers le SPT ?
13. Qu'est-ce que le contrôle RPF ?
14. Critères de l'élection du forwarder (assert) ?
15. Auto-RP : rôles, adresses ? BSR : rôles ?

<details>
<summary>✅ Réponses</summary>

1. Un seul flux par lien, une seule session côté serveur, et seuls les abonnés traitent le trafic.
2. 224.0.0.0/4 · 232.0.0.0/8 · 239.0.0.0/8.
3. 01:00:5E + bit à 0 + les 23 bits de poids faible du groupe ; 32 groupes par MAC.
4. Membership report (0x16, vers le groupe), Leave (0x17, vers 224.0.0.2), General query (0x11, vers 224.0.0.1), Group-specific query (vers le groupe), rapport v1 (0x12).
5. Querier : plus petite adresse IP. DR : plus haute priorité, puis plus haute adresse.
6. Le filtrage des sources ; *include* = liste des sources voulues, *exclude* = liste des sources refusées (exclude vide = comportement IGMPv2).
7. Le switch écoute les rapports IGMP et ne transmet un groupe que sur les ports concernés.
8. (S,G) : arbre de la source S, état par source. (*,G) : arbre partagé enraciné au RP, toutes sources confondues.
9. Protocole IP 103 ; 224.0.0.13 (sauf Register et Register-Stop, en unicast) ; Hello toutes les 30 s.
10. Inondation vers tous les routeurs, puis élagage ; ré-inondation toutes les 3 minutes ; état (S,G) partout.
11. Le FHR encapsule les données dans des Register unicast vers le RP. Le RP envoie un join (S,G) vers la source, puis un Register-Stop quand le trafic arrive nativement.
12. Dès le premier paquet reçu par l'arbre partagé (comportement par défaut).
13. Un paquet n'est accepté que s'il arrive par l'interface de la meilleure route unicast vers la source (ou vers le RP pour un état (*,G)).
14. AD la plus basse vers la source, puis métrique la plus basse, puis adresse IP la plus haute.
15. Auto-RP : C-RP vers 224.0.1.39, Mapping Agent vers 224.0.1.40. BSR : C-RP (unicast vers le BSR), C-BSR (élu BSR, qui diffuse l'ensemble des RP).
</details>

**Checklist** — je sais :

- [ ] lire et classer une adresse multicast, et la convertir en MAC ;
- [ ] décrire IGMPv2/v3, le querier et le snooping ;
- [ ] expliquer PIM-DM et PIM-SM, les arbres (S,G) et (*,G) ;
- [ ] suivre Register, SPT switchover, RPF, DR et assert dans `show ip mroute` ;
- [ ] configurer un RP statique, Auto-RP ou BSR, et SSM.

## 13. Pour aller plus loin

- La v1.2 du blueprint ajoute **Bidir-PIM** et **MSDP** (non traités dans le livre) : ils seront couverts par le module Δ (chapitre 31).
- Fin de la partie III. ➡️ [Chapitre 14 — Quality of Service](../../part04-services/ch14-qos/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. L'item 3.3.d (étendu en v1.2) demande de **décrire** RPF, PIM-SM, IGMPv2/v3, SSM. L'énoncé ci-dessous ressemble aux questions « Refer to the exhibit » : chaque exigence a une sortie `show` à produire. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch13-multicast initial` (OSPF, PC abonnés, aucun multicast).

**Contexte.** Diffusion vidéo interne chez NetCorp. Politique : PIM-SM, RP **statique** limité aux groupes privés, SSM pour les flux « premium », et le routeur **R4** comme point d'entrée du LAN des récepteurs (R3 est réservé à la voix).

**Exigences**

1. Routage multicast et PIM-SM sur toutes les interfaces de R1 à R4 (loopbacks comprises).
2. RP = Loopback0 de R2, configuré statiquement sur les quatre routeurs, **uniquement** pour 239.0.0.0/8.
3. R4 est DR du LAN des récepteurs. **Prédiction écrite** : qui est querier IGMP sur ce LAN après ce changement, et pourquoi ne peux-tu pas le modifier avec la même commande ?
4. Le LAN doit recevoir 239.1.1.1 **par l'arbre partagé** (via le RP), jamais par l'arbre de source : configure R4 en conséquence. Prédiction : interface entrante et voisin RPF de l'entrée (*, 239.1.1.1) sur R4.
5. SSM : plage par défaut 232/8 sur les quatre routeurs, IGMPv3 sur les interfaces LAN de R3 et R4. PC2 doit recevoir 232.1.1.1 depuis 172.16.30.50 ; R4 ne doit avoir **aucune** entrée (*, 232.1.1.1).
6. Tests : `ping 239.1.1.1 repeat 5` depuis SRC1 → PC1 et PC2 répondent, PC3 non ; `ping 232.1.1.1 repeat 5` → PC2 seul.
7. Sorties à présenter : `show ip pim rp mapping` (R4), `show ip igmp interface e0/1` (R4), `show ip mroute 239.1.1.1` (R4), `show ip igmp groups 232.1.1.1 detail` (R4).

**Contraintes**

- C1 : aucun mode dense, aucun Auto-RP, aucun BSR.
- C2 : aucune modification d'OSPF ni de `ip mroute` statique.
- C3 : la priorité DR est la seule commande autorisée pour l'exigence 3.

**Grille (10 points)** : PIM-SM complet (1) · RP statique limité à 239/8 (2) · DR R4 et prédiction querier (2) · arbre partagé forcé et prédiction RPF (2) · SSM fonctionnel sans (*,G) (2) · tests et sorties (1).

```bash
python3 scripts/lab.py check part03-routing/ch13-multicast --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R1 à R4
ip multicast-routing
ip pim ssm default
access-list 10 permit 239.0.0.0 0.255.255.255
ip pim rp-address 10.255.255.2 10
interface <chacune>
 ip pim sparse-mode
! R3 e0/2 et R4 e0/1
 ip igmp version 3
! R4 e0/1
 ip pim dr-priority 200
! R4
ip pim spt-threshold infinity
```

- **Exigence 3** : querier IGMP = **R3** (172.16.10.3, plus **basse** adresse). La priorité DR est un paramètre PIM ; l'élection du querier IGMP n'a pas de priorité : seule une adresse plus basse (ou `ip igmp querier-timeout` / retrait de R3) la changerait. `show ip igmp interface e0/1` sur R4 : `Multicast designated router (DR) is 172.16.10.4 (this system)` et `IGMP querying router is 172.16.10.3`.
- **Exigence 4** : `spt-threshold infinity` sur le LHR (R4, qui envoie les Join car il est DR). (*, 239.1.1.1) sur R4 : `Incoming interface: Ethernet0/0, RPF nbr 10.2.4.2` (vers le RP), OIL `Ethernet0/1`. Aucune entrée (S,G) avec le flag `T`. Le flux fait SRC1 → R1 → R2 (RP) → R4 → LAN. Si tu avais mis la commande sur R3 (non-DR), rien ne changerait.
- **Exigence 2** : `show ip pim rp mapping` → `Group(s): 239.0.0.0/8, Static / RP: 10.255.255.2 (?)`. Un ping vers 238.1.1.1 ne trouverait aucun RP (« no RP ») : voulu.
- **Exigence 5** : `show ip mroute 232.1.1.1` sur R4 → une seule entrée `(172.16.30.50, 232.1.1.1), flags: sTI`, incoming `Ethernet0/0` (RPF vers la **source**, via R2 : 10.2.4.2). Pas de (*,G), pas de RP, et `spt-threshold infinity` ne s'applique pas à SSM (il n'y a pas d'arbre partagé à quitter).
- **Piège** : oublier `sparse-mode` sur les loopbacks (le RP 10.255.255.2 doit être une interface PIM) ; RP sans ACL (le `check` exige 239/8) ; IGMPv3 sur R3 seulement (R4, DR, doit comprendre le rapport INCLUDE de PC2).
</details>
