# Chapitre 2 — Spanning Tree Protocol

| | |
|---|---|
| 📖 **Livre** | Chapitre 2 « Spanning Tree Protocol » (p. 36-57) |
| 🎯 **Blueprint ENCOR v1.2** | 3.1.c « Configure and verify common Spanning Tree Protocols (RSTP, MST) and STP enhancements » (RSTP ici, MST au ch. 4, améliorations au ch. 3) |
| 🏷️ **Tags** | 🎯 RSTP, élection, rôles · 📘 détails 802.1D (états, TCN, temporisateurs) |
| ⏱️ **Durée** | Lecture ≈ 1 h 30 · Labs ≈ 4 h 30 (niveau 1 : 1 h 30, niveau 2 : 2 h, niveau 3 et tickets : 1 h) · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 9 nœuds IOL ≈ 6 Go de RAM, 2 vCPU |
| ✅ **Prérequis** | Chapitre 1 (VLAN, trunks, table MAC) |

---

## Sommaire

1. [Objectifs](#1-objectifs)
2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook)
3. [La topologie](#3-la-topologie)
4. [Les concepts en schémas](#4-les-concepts-en-schémas)
5. [Lab niveau 1 — observer et prédire](#5-lab-niveau-1--observer-et-prédire)
6. [Lab niveau 2 — pannes, convergence, RSTP](#6-lab-niveau-2--pannes-convergence-rstp)
7. [Niveau 3 — défis](#7-niveau-3--défis)
8. [Wireshark](#8-wireshark)
9. [Exercices papier](#9-exercices-papier)
10. [Tickets de dépannage](#10-tickets-de-dépannage)
11. [Validation automatique](#11-validation-automatique)
12. [Auto-évaluation](#12-auto-évaluation)
13. [Pour aller plus loin](#13-pour-aller-plus-loin)
14. [⏱️ Lab chronométré — format examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Prédire **sur papier** le root bridge, les root ports, les designated ports et les ports bloqués d'une topologie, puis le vérifier.
- Lire `show spanning-tree` avec aisance : Bridge ID, *sys-id-ext*, coût, rôle, état, type.
- Expliquer les états 802.1D, les temporisateurs (Hello, Max Age, Forward Delay) et le mécanisme TCN.
- **Mesurer** la convergence en cas de panne directe et indirecte, avec 802.1D puis RSTP, et justifier les écarts (30 s, 50 s, < 1 s, 6 s).
- Expliquer le *handshake* proposal/agreement de RSTP et ses rôles (alternate, backup) et types de ports (edge, point-to-point).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Spanning Tree Protocol Fundamentals · IEEE 802.1D STP | 38 | §4 |
| 802.1D Port States · Port Types · STP Key Terminology | 39-40 | Lab 1.2, Lab 1.4 · Ex. papier E1 |
| Spanning Tree Path Cost (short/long) | 41 | Lab 1.3 · Lab 2.3 · Ticket T5 |
| Building the STP Topology · Root Bridge Election | 41-43 | Lab 1.3 · Ex. papier E2 |
| Locating Root Ports | 44-45 | Lab 1.3 · Lab 2.1 |
| Locating Blocked Designated Switch Ports | 45-47 | Lab 1.3 · Ex. papier E3 |
| Verification of VLANs on Trunk Links | 48 | Lab 1.5 · Ticket T1 |
| STP Topology Changes (TCN) | 49-50 | Lab 2.2 · W3 |
| Converging with Direct Link Failures (3 scénarios) | 50-52 | Lab 2.1 (scénarios A, B, C) |
| Indirect Failures | 52-53 | Lab 2.1 (scénario D) |
| Rapid Spanning Tree Protocol (états, rôles, types) | 53-55 | Lab 2.5 · W2 |
| Building the RSTP Topology (proposal/agreement) · RSTP Convergence | 55 | Lab 2.5 · Défi D2 · W2 |

## 3. La topologie

![Topologie du chapitre 2](lab/topology.svg)

Cinq switchs IOL L2 en double triangle, avec deux liens parallèles SW4-SW5 pour exercer les critères de départage. Tous les liens inter-switchs sont des trunks (VLAN 1, 10 et 20). Chaque switch d'accès porte deux PC.

| Hôte | Switch / port | VLAN | IPv4 |
|---|---|---|---|
| PC1 | SW4 e0/3 | 10 | 172.16.10.11/24 |
| PC3 | SW4 e1/0 | 20 | 172.16.20.13/24 |
| PC2 | SW5 e0/3 | 10 | 172.16.10.12/24 |
| PC4 | SW5 e1/0 | 20 | 172.16.20.14/24 |

```bash
python3 scripts/lab.py build part02-layer2/ch02-stp --start
```

> ℹ️ **Configuration de départ** : la connectivité L2 (VLAN, trunks, ports d'accès) est **fournie**, puisque tu l'as construite au chapitre 1. Tout le chapitre porte sur STP. Les switchs démarrent en `spanning-tree mode pvst` (802.1D par VLAN) avec les valeurs par défaut.

> ⚠️ **Particularité d'IOL à connaître** : un `shutdown` d'un seul côté d'un lien ne fait généralement **pas** tomber l'interface d'en face, car le signal de porteuse n'est pas émulé. Vérifie-le dès le début avec `show interfaces e0/0 | include line protocol` sur le voisin. Le lab exploite cette particularité :
> - **panne directe** = `shutdown` des **deux** extrémités ;
> - **panne indirecte** (le lien reste « up » mais plus aucun BPDU ne passe) = `shutdown` d'**un seul** côté.

## 4. Les concepts en schémas

### 4.1 L'algorithme en trois étapes

```mermaid
flowchart TD
    S([Démarrage : chaque switch se croit root]) --> E1
    subgraph E1["① Élection du root bridge"]
        A1["Comparer les Bridge ID reçus :<br/>1. priorité (+ sys-id-ext = n° de VLAN)<br/>2. adresse MAC la plus basse"]
    end
    E1 --> E2
    subgraph E2["② Un root port par switch non-root"]
        B1["1. plus faible coût vers le root<br/>2. plus faible Bridge ID de l'émetteur<br/>3. plus faible priorité de port de l'émetteur<br/>4. plus faible n° de port de l'émetteur"]
    end
    E2 --> E3
    subgraph E3["③ Un designated port par segment"]
        C1["1. plus faible coût vers le root du switch<br/>2. plus faible Bridge ID<br/>(le perdant bloque : Alternate)"]
    end
    E3 --> F([Topologie sans boucle : N switchs → N−1 liens actifs])
```

### 4.2 États de port 802.1D

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Blocking : port activé (non-edge)
    Blocking --> Listening : élu RP ou DP
    Listening --> Learning : Forward Delay (15 s)
    Learning --> Forwarding : Forward Delay (15 s)
    Listening --> Blocking : perd l'élection
    Forwarding --> Blocking : BPDU supérieur reçu
    Blocking --> Listening : Max Age expiré (20 s) sans BPDU
    Forwarding --> Disabled : shutdown
    Disabled --> Blocking : no shutdown
```

> RSTP fusionne *Disabled + Blocking + Listening* en un seul état **Discarding**. Il ne reste que 3 états : Discarding, Learning, Forwarding.

### 4.3 Notification d'un changement de topologie (802.1D)

```mermaid
sequenceDiagram
    autonumber
    participant SW5 as SW5 (détecte le changement)
    participant SW3 as SW3 (amont)
    participant SW1 as SW1 (root)
    participant ALL as Tous les switchs du VLAN
    SW5->>SW3: TCN BPDU (via son root port)
    SW3-->>SW5: Config BPDU avec flag TCA (accusé)
    SW3->>SW1: TCN BPDU relayé (via son root port)
    SW1-->>SW3: TCA
    SW1->>ALL: Config BPDU avec flag TC (pendant Max Age + Forward Delay)
    ALL->>ALL: aging de la table MAC ramené à Forward Delay (15 s)<br/>→ les MAC inactives sont purgées, inondation temporaire
```

### 4.4 Synchronisation RSTP (proposal / agreement)

```mermaid
sequenceDiagram
    autonumber
    participant SW1 as SW1 (supérieur)
    participant SW2 as SW2 (inférieur)
    participant SW4 as SW4 (aval de SW2)
    Note over SW1,SW2: Lien point-to-point (full duplex) détecté
    SW1->>SW2: BPDU proposal (« mon port doit être DP »)
    SW2->>SW2: Sync : RP = port vers SW1,<br/>tous ses ports non-edge → Discarding
    SW2-->>SW1: BPDU agreement
    SW1->>SW1: DP → Forwarding (immédiat)
    SW2->>SW2: RP → Forwarding (immédiat)
    SW2->>SW4: proposal (la vague se propage vers l'aval)
    SW4-->>SW2: agreement
    Note over SW1,SW4: Aucun temporisateur : convergence en quelques ms par saut
```

### 4.5 Ce que coûtent les temporisateurs 802.1D

| Événement | Temps de convergence (valeurs par défaut) | Composition |
|---|---|---|
| Port d'accès qui monte (non-edge) | 30 s | Listening 15 + Learning 15 |
| Panne directe, alternate local disponible | 30 s | Listening 15 + Learning 15 |
| Panne directe en amont, BPDU inférieurs à expirer | 50 s | Max Age 20 + 15 + 15 |
| Panne indirecte (plus de BPDU, lien up) | 50 s | Max Age 20 + 15 + 15 |
| RSTP : perte de BPDU | ≈ 6 s | 3 × Hello |
| RSTP : panne directe, alternate disponible | < 1 s | bascule immédiate |

## 5. Lab niveau 1 — observer et prédire

### Lab 1.1 — État des lieux (📖 802.1D, STP Key Terminology)

Sur chaque switch :

```
show spanning-tree summary
show spanning-tree root
show spanning-tree bridge
```

Note : le **mode** (pvst), la **méthode de coût** (*Pathcost method used*), et les Bridge ID des VLAN 1, 10 et 20.

❓ *Pourquoi la priorité affichée vaut-elle 32769 pour le VLAN 1, 32778 pour le VLAN 10 et 32788 pour le VLAN 20 ?*

### Lab 1.2 — Remplir la fiche de prédiction (📖 Root Bridge Election, Path Cost)

**Avant** de regarder les rôles des ports, remplis ce tableau pour le **VLAN 10** à l'aide des seules adresses MAC relevées et de `show interfaces e0/0 | include BW` (pour le coût) :

| Switch | Bridge ID (prio.MAC) | Root ? | Coût vers le root | Root port | Ports designated | Ports bloqués |
|---|---|---|---|---|---|---|
| SW1 | | | | | | |
| SW2 | | | | | | |
| SW3 | | | | | | |
| SW4 | | | | | | |
| SW5 | | | | | | |

> 💡 Sur IOL, les interfaces Ethernet émulent en général du 10 Mb/s : coût **100** en méthode *short*, **2 000 000** en *long*. Vérifie la valeur affichée.

### Lab 1.3 — Vérifier (📖 Locating Root Ports, Locating Blocked Designated Switch Ports)

```
show spanning-tree vlan 10
show spanning-tree interface e0/1 detail
```

Compare avec ta fiche. Pour **chaque** port bloqué, écris le critère qui a fait la décision (coût ? Bridge ID ? priorité de port ? n° de port ?).

<details>
<summary>✅ Corrigé si le lab a été construit avec <code>lab.py</code> (SW1 a alors normalement la MAC la plus basse)</summary>

![Arbre STP attendu](img/stp-solution.svg)

- **Root** : SW1, qui a le plus petit Bridge ID. Les priorités sont égales, c'est donc la **MAC** qui départage.
- **SW2/SW3** : coût 100, RP = e0/0 (lien direct vers SW1).
- **SW4/SW5** : coût 200, RP = e0/0. Pour SW5, passer par SW4 coûterait 300.
- **Segment SW2-SW3** : coûts égaux (100), donc on compare les Bridge ID. SW2 l'emporte et **SW3 e0/1** est bloqué.
- **Segments SW4-SW5 (×2)** : coûts égaux (200), SW4 l'emporte sur le Bridge ID, et **SW5 e0/1 et e0/2** sont bloqués. Pas besoin des priorités ni des numéros de port : c'est le Bridge ID qui tranche, comme dans l'exemple du livre.
- 7 liens − (5 switchs − 1) = **3 ports bloqués** par VLAN.

Si ton root n'est pas SW1, refais le raisonnement avec **tes** MAC. Le script `check` vérifie la cohérence quel que soit le root.
</details>

### Lab 1.4 — Observer les états 802.1D (📖 802.1D Port States)

1. Sur SW4 : `debug spanning-tree events`.
2. `shutdown` puis `no shutdown` sur SW4 e0/3 (port de PC1).
3. Grâce aux horodatages en millisecondes, mesure la durée passée en *listening* puis en *learning*.
4. Pendant ce temps, lance depuis PC1 : `ping 172.16.10.12 repeat 100 timeout 1`. Combien de pings sont perdus ?
5. `undebug all`.

❓ *Pourquoi un simple PC paie-t-il 30 s d'attente ? Quelle fonction du chapitre 3 règle ce problème ?*

### Lab 1.5 — VLAN et trunks vus par STP (📖 Verification of VLANs on Trunk Links)

1. `show spanning-tree interface e0/0` sur SW2 : liste les VLAN présents sur ce trunk.
2. `show spanning-tree vlan 10 detail | include occurr|from|executing` : nombre de changements de topologie, et sur quel port est arrivé le dernier.
3. Retrouve le root du VLAN 20 **depuis SW5**, sans regarder les autres switchs, avec `show spanning-tree root` et `show cdp neighbors`, de proche en proche (méthode du livre).

Validation : `python3 scripts/lab.py check part02-layer2/ch02-stp --level 1`

## 6. Lab niveau 2 — pannes, convergence, RSTP

> Pour chaque scénario : 1) **prédis** les ports qui changent de rôle et le temps de convergence, 2) lance un ping continu, 3) provoque la panne, 4) compte les pertes (1 ping/s ≈ 1 s de coupure), 5) rétablis.
> Ping continu type : `ping 172.16.10.12 repeat 1000 timeout 1` depuis PC1 (Ctrl+Shift+6 pour arrêter).

### Lab 2.1 — Les quatre scénarios du livre, en 802.1D (📖 Converging with Direct Link Failures, Indirect Failures)

| Scénario | Panne | Équivalent livre | Ping à lancer | Ta prédiction | Mesure |
|---|---|---|---|---|---|
| **A** | Lien SW2-SW3 (où SW3 bloque) : `shutdown` des 2 côtés | Scénario 1 | PC1 → PC2 | | |
| **B** | Lien SW1-SW3 : `shutdown` des 2 côtés | Scénario 2 | PC2 → PC1 | | |
| **C** | Lien SW1-SW2 : `shutdown` des 2 côtés | Scénario 3 | PC1 → PC2 | | |
| **D** | Lien SW1-SW3 : `shutdown` **côté SW1 seulement** | Indirect failure | PC2 → PC1 | | |

Pour chaque scénario, observe aussi `show spanning-tree vlan 10` sur les switchs concernés, et active `debug spanning-tree events` sur le switch qui doit changer de root port.

<details>
<summary>✅ Résultats attendus</summary>

- **A** : aucune perte. Le port déjà bloqué disparaît, et seuls des TCN sont émis.
- **B** : ≈ **30 s**. SW3 détecte immédiatement la perte de son RP. Son alternate e0/1 passe en listening, puis learning, puis devient RP.
- **C** : ≈ **50 s**. SW2 perd le root et se proclame root. SW3 ignore ces BPDU inférieurs tant que l'information stockée sur e0/1 n'a pas expiré (Max Age 20 s). SW3 e0/1 devient alors DP et relaie les BPDU de SW1, puis SW2 traverse listening et learning (30 s).
- **D** : ≈ **50 s**. SW3 ne reçoit plus rien sur e0/0, mais l'interface reste up. Il attend Max Age (20 s) avant de reconsidérer e0/1, puis listening et learning.
</details>

### Lab 2.2 — Remonter un changement de topologie (📖 STP Topology Changes)

1. Sur SW1 : `show spanning-tree vlan 10 detail | include occurr|from`.
2. Fais `shutdown` / `no shutdown` sur SW5 e0/3 (PC2).
3. Depuis SW1, remonte **switch par switch** jusqu'au port à l'origine du TCN, en suivant le champ *from*.
4. Pendant le TC, observe `show mac address-table dynamic vlan 10` : des entrées disparaissent-elles avant 300 s ?

### Lab 2.3 — Coût court ou long (📖 Spanning Tree Path Cost)

1. Passe **tous** les switchs en `spanning-tree pathcost method long`. Relève les nouveaux coûts. La topologie change-t-elle ?
2. **Expérience** : remets **SW3 seul** en `short`. Prédis le nouvel arbre, vérifie, puis repasse SW3 en `long`.

<details>
<summary>✅ Analyse de l'expérience 2</summary>

SW3 annonce alors des coûts « short » (100) au milieu de coûts « long » (2 000 000). Il devient très attractif : son coût vers le root tombe à 100. Sur le segment SW2-SW3, SW2 annonce 2 000 000 contre 100 pour SW3 : **SW3 devient designated**, et c'est **SW2 e0/1** qui bloque à sa place. L'effet se propage plus loin : SW5 a maintenant un coût de 100 + 2 000 000 = 2 000 100 par SW3, alors que SW4 a 4 000 000. Sur les deux liens SW4-SW5, **SW5 devient designated** et ce sont **SW4 e0/1 et e0/2** qui bloquent. Moralité, celle du livre : la méthode de coût doit être **identique** dans tout le domaine L2 (→ ticket T5).
</details>

### Lab 2.4 — Temporisateurs (📖 STP Key Terminology : Hello, Max Age, Forward Delay)

1. Sur le **root** du VLAN 10 : `spanning-tree vlan 10 hello-time 1`, `forward-time 10`, `max-age 12`.
2. Sur un switch non-root, compare dans `show spanning-tree vlan 10` la ligne *Root ID* (temporisateurs reçus du root) et la ligne *Bridge ID* (temporisateurs configurés localement). Lesquels sont appliqués ?
3. Rejoue le scénario C. Nouveau temps prévu : 12 + 10 + 10 = 32 s. Mesure.
4. Que se passe-t-il si tu configures ces temporisateurs sur un switch **non-root** ?
5. **Remets les valeurs par défaut** (`no spanning-tree vlan 10 hello-time`, etc.).

### Lab 2.5 — Passage en RSTP (📖 Rapid Spanning Tree Protocol, RSTP Convergence)

1. Sur tous les switchs : `spanning-tree mode rapid-pvst`.
2. `show spanning-tree vlan 10` : protocole affiché, rôles (*Altn*), type (*P2p*).
3. Rejoue les scénarios **B**, **C**, **D** et le Lab 1.4 (port PC). Complète :

| Scénario | 802.1D (mesuré) | RSTP (mesuré) | Explication |
|---|---|---|---|
| B | | | |
| C | | | |
| D | | | |
| Port PC up | | | |

<details>
<summary>✅ Ordres de grandeur attendus</summary>

- **B** : < 1 s. L'alternate devient immédiatement root port.
- **C** : ≈ 1 s. SW3 accepte aussitôt les BPDU inférieurs de SW2 et lui répond avec l'information du vrai root, puis le handshake proposal/agreement s'enchaîne.
- **D** : ≈ 6 s, soit 3 Hello sans BPDU au lieu des 20 s de Max Age.
- **Port PC** : toujours ≈ 30 s. Le port n'est pas *edge* et personne ne répond à la proposal. RSTP retombe donc sur les temporisateurs (2 × Forward Delay). C'est la raison d'être de PortFast (chapitre 3).
</details>

Validation : `python3 scripts/lab.py check part02-layer2/ch02-stp --level 2`

## 7. Niveau 3 — défis

**D1 — Interopérabilité.** Repasse **SW5 seul** en `pvst`. Que deviennent le type de port (*Peer(STP)*) et les rôles sur ses voisins ? Rejoue le scénario B : qui convergera vite, et qui lentement ? Remets SW5 en rapid-pvst.

**D2 — Le handshake en direct.** En RSTP, active `debug spanning-tree events` sur SW2 et SW4. Fais `shutdown` puis `no shutdown` (des deux côtés) sur le lien SW1-SW2. Retrouve dans les logs les messages *proposal*, *sync* et *agreement*, et reconstitue la vague de synchronisation de l'amont vers l'aval.

**D3 — Prédiction pure.** Sans le lab : si SW1 tombe entièrement, quel switch devient root du VLAN 10 ? Donne les nouveaux rôles de tous les ports. Vérifie ensuite en éteignant SW1 dans EVE-NG (*Stop node*).

**D4 — Le port backup.** Explique dans quel câblage on verrait un port *Backup* et pourquoi il est rare aujourd'hui. Bonus : peux-tu le provoquer dans EVE-NG en reliant deux ports de SW4 à un même réseau « bridge » EVE-NG ? Le comportement dépend du filtrage des BPDU par le bridge Linux. Observe et conclus.

<details>
<summary>✅ Pistes</summary>

- **D1** : les ports de SW3 et SW4 tournés vers SW5 passent en mode compatible 802.1D : on lit *Peer(STP)* dans le Type, et ces ports reprennent les temporisateurs classiques. Le reste du domaine reste en RSTP. Toute convergence qui implique SW5 coûte à nouveau 30 à 50 s.
- **D2** : la proposal part du switch supérieur. Le switch inférieur bloque (*sync*) ses ports non-edge, renvoie l'agreement, puis propose à son tour vers l'aval.
- **D3** : le switch qui a le plus petit Bridge ID parmi SW2 à SW5. Avec les MAC créées par lab.py, c'est probablement SW2. Les rôles se recalculent avec SW2 comme root.
- **D4** : un port backup apparaît quand deux ports du **même** switch sont reliés au **même** segment partagé (un hub) : le switch reçoit ses propres BPDU. C'est rare dans les réseaux 100 % commutés et full duplex.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW2 e0/0 (mode pvst) | `stp` puis `eth.dst == 01:00:0c:cc:cc:cd` | attendre 10 s | Deux familles de BPDU : **IEEE** vers `01:80:c2:00:00:00` (VLAN 1, non étiqueté) et **PVST+/SSTP** vers `01:00:0c:cc:cc:cd` pour les VLAN 10 et 20, avec étiquette 802.1Q. Champs : Protocol Version = 0, Root ID, Root Path Cost, Bridge ID, Port ID, Message Age, Max Age, Hello, Forward Delay |
| W2 | SW2 e0/0 (après passage en rapid-pvst) | `stp.version == 2` ; flags : `stp.flags.proposal == 1`, `stp.flags.agreement == 1` | `shutdown`/`no shutdown` sur SW1 e0/0 | Protocol Version = **2** (RST). Octet *Flags* : bits Proposal, Port Role, Learning, Forwarding, Agreement, TC. Repère la paire proposal (de SW1) / agreement (de SW2) |
| W3 | SW5 e0/0 en **pvst**, puis `shutdown`/`no shutdown` sur SW5 e0/3 | `stp.type == 0x80` puis `stp.flags.tc == 1 \|\| stp.flags.tcack == 1` | brancher/débrancher PC2 | Un BPDU **TCN** (type 0x80, sans aucun autre champ) part vers SW3, puis des Config BPDU arrivent avec les flags TCA et TC |
| W4 | SW3 e0/1 (port alternate) | `stp && eth.src == <MAC de SW3 e0/1>` | attendre 20 s | Le port bloqué **reçoit** des BPDU mais n'en **émet** pas (en 802.1D) : le filtre sur la MAC source de SW3 ne donne rien |
| W5 | SW4 e0/1 **et** e0/2 (liens parallèles) | `stp.port` (colonne) | — | Même Root ID, même Root Path Cost, même Bridge ID, seul le **Port ID** (128.2 / 128.3) diffère : c'est le 4e critère, celui qui départagerait si SW4 et SW5 étaient le même switch |

> **Procédure.** Capture sur le lien (clic droit → *Capture*) ; les BPDU partent toutes les 2 s, 10 s suffisent. Colonnes utiles à ajouter : `stp.root.hw`, `stp.root.cost`, `stp.bridge.hw`, `stp.port`. Pour comparer 802.1D et RSTP, garde une capture de chaque (`ch02-W1-pvst.pcapng`, `ch02-W2-rstp.pcapng`).

## 9. Exercices papier

**E1 — Bridge ID.** Un switch a la priorité 24576, la MAC 0011.2233.4455, et l'on regarde le VLAN 30. Quelle priorité verra-t-on dans les BPDU ? Pourquoi la priorité ne se règle-t-elle que par pas de 4096 ?

**E2 — Élection.** Quatre switchs, tous en priorité 32768 dans le VLAN 1. MAC : A = 0050.0000.0002, B = 0012.0000.0009, C = 0012.0000.0001, D = 00aa.0000.0000. Qui est root ?

**E3 — Topologie complète.** Un carré A-B-D-C-A (A-B, B-D, D-C, C-A), tous les liens à 1 Gb/s en méthode short, avec A root et les MAC dans l'ordre B < C < D. Indique pour chaque port son rôle et son état.

**E4 — Coûts.** Convertis en coût short et en coût long les vitesses 100 Mb/s, 1 Gb/s, 10 Gb/s et 100 Gb/s.

**E5 — Temporisateurs.** Hello 1 s, Forward Delay 8 s, Max Age 10 s. Combien de temps prendraient les scénarios B et D en 802.1D ? Et le scénario D en RSTP ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 24576 + 30 = **24606**. Les 12 bits de poids faible des 16 bits de priorité servent au *sys-id-ext* (n° de VLAN). Il ne reste que 4 bits configurables, d'où les multiples de 2¹² = 4096.
- **E2** : à priorité égale, la MAC la plus basse gagne : **C** (0012.0000.0001).
- **E3** : A est root, ses deux ports sont DP/FWD. B et C ont un coût de 4 (1 Gb/s en short) et leur RP est le port vers A. D voit un coût de 8 par B comme par C : à coût égal, il compare le Bridge ID des émetteurs, et B < C. Le RP de D est donc le port vers B. Sur le segment D-C : C annonce un coût de 4 et D un coût de 8, donc **C est designated** (FWD) et **le port de D vers C est bloqué** (Alternate/BLK). Le port de B vers D est DP.
- **E4** :

  | Vitesse | Short | Long |
  |---|---|---|
  | 100 Mb/s | 19 | 200 000 |
  | 1 Gb/s | 4 | 20 000 |
  | 10 Gb/s | 2 | 2 000 |
  | 100 Gb/s | 1 | 200 |

  ⚠️ Dans certaines éditions, les en-têtes du tableau 2-2 du livre semblent **inversés** : ce sont bien les valeurs *long* (32 bits) qui se comptent en millions.
- **E5** : B = 2 × 8 = **16 s**. D = 10 + 8 + 8 = **26 s**. RSTP D = 3 × 1 = **3 s**.
</details>

## 10. Tickets de dépannage

État de départ des tickets : la **solution du niveau 2** (RSTP + coûts long).

```bash
python3 scripts/lab.py push  part02-layer2/ch02-stp solutions
python3 scripts/lab.py break part02-layer2/ch02-stp T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Tout fonctionne, mais le trafic VLAN 10 de PC1 fait un détour : la supervision le montre passant par SW5 et SW3. » | ⭐⭐ |
| **T2** | « PC3 et PC4 (VLAN 20) se joignent, mais l'arbre du VLAN 20 ne ressemble plus du tout à celui du VLAN 10. » | ⭐⭐ |
| **T3** | « Quand un PC du VLAN 10 se rebranche, il met plus d'une minute à retrouver le réseau. Le VLAN 20 n'est pas touché. » | ⭐⭐ |
| **T4** | « Depuis le remplacement de SW4, toute panne d'un lien de SW4 coupe le réseau de PC1 pendant 30 à 50 s. » | ⭐⭐ |
| **T5** | « La supervision signale que des ports bloqués ont changé de côté sur les liens SW2-SW3 et SW4-SW5, sans aucune intervention sur ces liens. » | ⭐⭐⭐ |
| **T6** | « Des messages `%SPANTREE-2-RECV_PVID_ERR` défilent et un lien SW4-SW5 est marqué comme incohérent. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : le VLAN 10 a été retiré du trunk SW2 e0/2 (`allowed vlan remove 10`). Dans le VLAN 10, SW4 ne reçoit plus de BPDU par e0/0 : son root port passe par SW5. Diagnostic : `show spanning-tree interface e0/0` sur SW4 (VLAN 10 absent) et `show interfaces trunk`. Correction : `switchport trunk allowed vlan add 10`.
- **T2** : le VLAN 20 a été supprimé sur SW3. SW3 ne participe plus à l'arbre du VLAN 20, qui devient SW1-SW2-SW4-SW5. Rappel : PVST+ calcule **un arbre par VLAN**. Correction : recréer le VLAN 20 sur SW3.
- **T3** : des temporisateurs extrêmes (hello 10, forward 30, max-age 40) ont été posés sur le VLAN 10. Un port non-edge met alors 2 × 30 = 60 s à passer en forwarding. Correction : `no spanning-tree vlan 10 hello-time|forward-time|max-age` sur **tous** les switchs.
- **T4** : SW4 a été repassé en `spanning-tree mode pvst`. Les liens avec SW4 retombent en 802.1D (*Peer(STP)* chez les voisins). Correction : `spanning-tree mode rapid-pvst`.
- **T5** : SW3 est en `pathcost method short` au milieu d'un domaine en long. C'est l'expérience du Lab 2.3. Correction : `spanning-tree pathcost method long`.
- **T6** : VLAN natif différent sur SW5 e0/1 (10 au lieu de 1). PVST+ détecte l'incohérence et bloque le port (*BKN*, type *PVID_Inc*). Correction : aligner le VLAN natif.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part02-layer2/ch02-stp --level 1
python3 scripts/lab.py check part02-layer2/ch02-stp            # niveaux 1 et 2
```

Le contrôle de l'arbre ne suppose **pas** quel switch est root. Il lit les Bridge ID, calcule le root attendu, puis vérifie la cohérence du domaine : un seul root, un root port par switch, N−1 liens actifs. Ouvre [`checks.py`](checks.py) pour voir comment.

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 2` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Quels champs composent un Configuration BPDU ?
2. Le root path cost annoncé dans un BPDU inclut-il le coût du port **émetteur** ?
3. Quelle est la différence entre un port *Alternate* et un port *Backup* ?
4. Pourquoi un TCN ne part-il jamais du root bridge ?
5. Que fait un switch qui reçoit un Config BPDU avec le flag TC ?
6. Quels sont les trois types de ports RSTP, et comment RSTP détecte-t-il un lien point-to-point ?
7. Combien de temps faut-il à RSTP pour déclarer un voisin perdu ? Pourquoi ?
8. Que se passe-t-il quand un switch RSTP ne reçoit pas d'agreement en réponse à sa proposal ?
9. Pourquoi la méthode de coût doit-elle être la même partout ?
10. Avec PVST+, combien d'instances STP tournent sur un switch qui porte 50 VLAN ? Quel problème cela pose-t-il (→ chapitre 4) ?

<details>
<summary>✅ Réponses</summary>

1. Type, root path cost, root bridge ID, bridge ID local, port ID, message age, max age, hello, forward delay et flags (TC/TCA).
2. Non. L'émetteur annonce **son** coût vers le root, et c'est le **récepteur** qui ajoute le coût de son port d'entrée.
3. Un alternate offre un autre chemin vers le root **via un autre switch**. Un backup est une redondance vers un segment **déjà desservi par le même switch** (hub).
4. Le TCN remonte **vers** le root par les root ports. Le root, lui, émet directement des Config BPDU avec le flag TC.
5. Il ramène l'aging de sa table MAC à la valeur de Forward Delay (15 s) le temps du TC, et relaie le flag vers l'aval.
6. Edge (hôte, ≈ PortFast), non-edge (a reçu un BPDU) et point-to-point. Le point-to-point est déduit du **full duplex**.
7. 3 × Hello = 6 s : l'information est considérée comme perdue après trois hello manqués.
8. Il retombe sur le comportement 802.1D, avec les temporisateurs, sur ce port.
9. Sinon, les coûts comparés ne sont pas homogènes et l'arbre devient sous-optimal ou imprévisible (T5).
10. 50 instances : autant de BPDU, de calculs et de charge CPU. MST regroupe les VLAN en quelques instances.
</details>

**Checklist** — je sais :

- [ ] prédire root, RP, DP et ports bloqués, et donner le critère de chaque décision ;
- [ ] calculer une priorité avec le sys-id-ext ;
- [ ] expliquer et mesurer 30 s, 50 s, 6 s et < 1 s ;
- [ ] remonter un TCN jusqu'à son origine ;
- [ ] passer un domaine en RSTP et vérifier les rôles et types de ports ;
- [ ] reconnaître sur Wireshark un BPDU STP, RSTP, SSTP et TCN.

## 13. Pour aller plus loin

- Le **chapitre 3** (Advanced STP Tuning) reprend **la même topologie**, avec un lab dédié qui part de la solution de ce chapitre : placement du root, coûts et priorités de port, PortFast, BPDU Guard, Root Guard, Loop Guard, UDLD.
- 📚 IEEE 802.1D-2004 (qui intègre RSTP) et 802.1Q-2018 (qui intègre MST) sont les normes de référence.
- ➡️ [Chapitre 3 — Advanced STP Tuning](../ch03-advanced-stp/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**, dont 5 de prédiction sur papier **avant** de taper la première commande. Ne lis le corrigé qu'après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part02-layer2/ch02-stp initial` (connectivité L2 fournie, STP en `pvst` par défaut).

**Contexte.** NetCorp exige un spanning tree **déterministe et rapide** sur le campus : plus question que le root dépende d'une adresse MAC. Les VLAN 10 (DATA) et 20 (VOICE) doivent être répartis sur les deux switchs de cœur.

**Exigences**

1. Tous les switchs en Rapid PVST+, méthode de coût *long* partout.
2. VLAN 10 : SW1 root avec la priorité **4096**, SW2 root de secours avec **8192**.
3. VLAN 20 : SW2 root avec la priorité **4096**, SW1 root de secours avec **8192**.
4. **Prédiction écrite** (avant de configurer l'exigence 3) : pour le VLAN 20, quel sera le root port de SW5 et quels ports de SW5 seront *Altn* ? Justifie par le coût puis le Bridge ID.
5. PC1 ↔ PC2 (VLAN 10) et PC3 ↔ PC4 (VLAN 20) doivent se joindre.
6. Test final : `shutdown` des deux côtés du lien SW1-SW2 pendant un ping continu PC1 → PC2 ; la coupure doit rester **inférieure à 3 s**. Remets le lien.

**Contraintes**

- C1 : interdiction des macros `spanning-tree vlan N root primary|secondary` ; les priorités sont saisies explicitement.
- C2 : aucune modification de coût ni de priorité de port (c'est le chapitre 3).
- C3 : aucun `shutdown` d'interface en dehors du test de l'exigence 6.

**Grille (10 points)** : mode et méthode de coût partout (2) · priorités VLAN 10 (2) · priorités VLAN 20 (2) · prédiction correcte et justifiée (2) · connectivité (1) · coupure < 3 s mesurée (1).

```bash
python3 scripts/lab.py check part02-layer2/ch02-stp --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! tous les switchs
spanning-tree mode rapid-pvst
spanning-tree pathcost method long
! SW1
spanning-tree vlan 10 priority 4096
spanning-tree vlan 20 priority 8192
! SW2
spanning-tree vlan 10 priority 8192
spanning-tree vlan 20 priority 4096
```

- **Prédiction VLAN 20** (root = SW2) : SW5 a deux chemins vers SW2 : via SW3 (SW3-SW2 direct, 2 000 000 + 2 000 000 = 4 000 000 depuis SW5) ou via SW4 (SW4-SW2 direct, également 4 000 000). À coût égal, SW5 compare les **Bridge ID des émetteurs** : SW3 et SW4 ont la même priorité (32788), c'est donc la plus petite MAC qui décide. Avec les MAC de `lab.py` (SW3 < SW4), root port = **e0/0** (vers SW3) et **e0/1, e0/2 Altn**. Si tes MAC donnent SW4 < SW3, root port = e0/1 (128.2 < 128.3, 3e critère : priorité de port égale, 4e critère : numéro de port) et **e0/0, e0/2 Altn**. L'examinateur attend le raisonnement, pas un port en particulier.
- **Exigence 6** : SW2 perd son root port du VLAN 10 ; son port vers SW3 (Altn) passe en forwarding immédiatement (RSTP, lien P2p) : coupure ≈ 1 s. En pvst, ce serait ≈ 30 s (le port alternate traverse listening et learning). Si tu mesures 30 s, un switch est resté en `pvst`.
- Vérification rapide : `show spanning-tree root` sur SW5 doit montrer `4106 <MAC SW1>` pour VLAN0010 et `4116 <MAC SW2>` pour VLAN0020 (4096 + numéro de VLAN).
</details>
