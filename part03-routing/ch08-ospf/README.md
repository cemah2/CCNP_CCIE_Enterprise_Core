# Chapitre 8 — OSPF

| | |
|---|---|
| 📖 **Livre** | Chapitre 8 « OSPF » (p. 170-201) |
| 🎯 **Blueprint ENCOR v1.2** | 3.2.a (comparer EIGRP et OSPF) · 3.2.b « Configure and verify simple **OSPFv2/v3** environments, including multiple normal areas, summarization, filtering, neighbor adjacency, **point-to-point and broadcast network type, and passive-interface** » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 2 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 5 routeurs + 1 switch + 1 PC IOL ≈ 5 Go de RAM |
| ✅ **Prérequis** | Chapitres 6 et 7 |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Activer OSPF des **deux** façons (instruction `network`, commande d'interface), et contrôler le router-id.
- Suivre une adjacence état par état, et connaître **par cœur** les conditions d'adjacence.
- Prédire, observer puis **placer** le DR et le BDR d'un segment ; expliquer l'état 2WAY entre DROTHER.
- Utiliser les interfaces passives, annoncer une route par défaut, régler les coûts et la bande passante de référence.
- Choisir le type de réseau (broadcast, point-to-point, loopback) et en mesurer les effets.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| OSPF Fundamentals (LSDB, SPF, 224.0.0.5/6, proto 89, types de paquets) | 172-175 | §4.1 · W1, W2 |
| OSPF Hello Packets · Router ID · Neighbors (états) | 175-176 | Lab 1.1, 1.2 · §4.2 |
| Designated Router and Backup Designated Router | 176-178 | Lab 1.3 · Ex. E3 |
| OSPF Network Statement · Interface-Specific Configuration | 178-180 | Lab 1.1 · Ex. E1 |
| Statically Setting the Router ID | 180 | Lab 1.1 · Ex. E2 |
| Passive Interfaces | 181 | Lab 1.4 · Ticket T5 |
| Requirements for Neighbor Adjacency | 181 | Lab 2.3 · Tickets T1, T2, T3, T6 |
| Confirmation of Interfaces · Neighbors · Routes | 184-187 | Lab 1.1 à 1.6 |
| Default Route Advertisement | 187-188 | Lab 1.5 · Ticket T4 |
| Link Costs (bande passante de référence) | 189 | Lab 2.1 · Ex. E4 |
| Failure Detection · Hello / Dead timers | 189-190 | Lab 2.2 · Ticket T1 |
| DR Placement · Designated Router Elections | 190-194 | Lab 1.3 |
| OSPF Network Types (broadcast, point-to-point, loopback) | 194-197 | Lab 1.6 · Lab 2.2 · Ticket T6 |

## 3. La topologie

![Topologie du chapitre 8](lab/topology.svg)

| Équipement | Interfaces |
|---|---|
| R1 | Lo0 10.255.255.1 · Lo1 172.16.10.1/24 · e0/0 10.100.0.1 (segment) · e0/1 10.1.2.1 (vers R2) |
| R2 | Lo0 10.255.255.2 · Lo1 172.16.20.1/24 · e0/0 10.100.0.2 · e0/1 10.1.2.2 |
| R3 | Lo0 10.255.255.3 · e0/0 10.100.0.3 · e0/1 172.16.30.254/24 (LAN de PC1) |
| R4 | Lo0 10.255.255.4 · e0/0 10.100.0.4 · e0/1 10.4.5.4 (FAI) |
| R5 (FAI) | Lo1 198.51.100.1/24 · e0/0 10.4.5.5 — **hors OSPF, fourni prêt** |
| SW1 | switch L2, VLAN 100 sur e0/0-3 : simule le segment partagé |

**État de départ** : interfaces adressées, aucun routage.

```bash
python3 scripts/lab.py build part03-routing/ch08-ospf --start
```

## 4. Les concepts en schémas

### 4.1 Les 5 paquets OSPF

| Type | Nom | Rôle |
|---|---|---|
| 1 | Hello | découverte, maintien, élection du DR |
| 2 | Database Description (DBD) | résumé de la LSDB pendant l'échange |
| 3 | Link-State Request (LSR) | demande des LSA manquants |
| 4 | Link-State Update (LSU) | envoi des LSA |
| 5 | Link-State Ack (LSAck) | accusé de réception |

Adresses : **224.0.0.5** (AllSPFRouters) et **224.0.0.6** (AllDRouters : vers le DR et le BDR), protocole IP **89**.

### 4.2 Les états d'un voisin

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Down
    Down --> Init : Hello reçu
    Init --> TwoWay : mon RID est dans son Hello
    TwoWay --> ExStart : DR/BDR concerné ou lien p2p
    TwoWay --> TwoWay : deux DROTHER (restent ici)
    ExStart --> Exchange : maître/esclave négociés (DBD)
    Exchange --> Loading : LSR des LSA manquants
    Loading --> Full : LSDB synchronisées
    Exchange --> ExStart : MTU différente (bloqué)
```

### 4.3 Élection du DR (non préemptive)

```mermaid
flowchart TD
    A["Interface broadcast active<br/>attente = Dead (40 s) si aucun DR annoncé"] --> B{"Un DR est-il déjà<br/>annoncé dans les Hello ?"}
    B -- oui --> C["On l'accepte, même si l'on est « meilleur »<br/>(pas de préemption)"]
    B -- non --> D["Priorité la plus haute (0 = jamais)<br/>puis RID le plus haut"]
    D --> E["DR, puis BDR (même logique, DR exclu)"]
    E --> F["DROTHER : FULL avec le DR et le BDR,<br/>2WAY entre eux"]
```

### 4.4 Activer OSPF : deux méthodes

| | `network 10.100.0.0 0.0.0.255 area 0` | `ip ospf 1 area 0` (interface) |
|---|---|---|
| Où | sous `router ospf` | sur l'interface |
| Effet | toute interface dont l'adresse correspond au masque inverse | cette interface seulement |
| Priorité | — | l'emporte sur une instruction `network` |
| Usage | plusieurs interfaces d'un coup (`0.0.0.0 255.255.255.255`) | précision, lisibilité |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Activer OSPF et choisir le router-id (📖 Network Statement, Interface-Specific, Router ID)

1. **R1 et R2 avec `network`** (exemple pour R1) :
   ```
   router ospf 1
    network 10.255.255.1 0.0.0.0 area 0
    network 10.100.0.0 0.0.0.255 area 0
    network 10.1.2.0 0.0.0.255 area 0
    network 172.16.10.0 0.0.0.255 area 0
   ```
2. **R3 et R4 avec la méthode interface** :
   ```
   interface Loopback0
    ip ospf 1 area 0
   interface Ethernet0/0
    ip ospf 1 area 0
   ! R3 : aussi Ethernet0/1 (LAN de PC1)
   ```
3. `show ip ospf | include ID` sur R1 : quel router-id a été choisi automatiquement, et pourquoi ? (règle : configuré > plus haute loopback > plus haute interface active)
4. Fixe `router-id 10.255.255.<n>` partout, puis `clear ip ospf process`.

| Commande | Ce qu'il faut voir |
|---|---|
| `show ip ospf interface brief` | interface, zone, coût, état (DR/BDR/DROTH/P2P/LOOP), voisins F/C |
| `show ip ospf neighbor` | RID, priorité, état/rôle, dead time, adresse, interface |
| `show ip route ospf` | les `O`, avec `[110/coût]` |
| `show ip protocols` | router-id, réseaux, interfaces passives, AD |

### Lab 1.2 — Regarder une adjacence se former (📖 Neighbors)

1. Sur R3 : `debug ip ospf adj`.
2. `shutdown` puis `no shutdown` sur R3 e0/0.
3. Retrouve dans le debug la succession des états du §4.2. Quand a lieu l'élection du maître pour l'échange des DBD ?
4. `undebug all`.

### Lab 1.3 — DR et BDR (📖 DR/BDR, DR Placement)

1. **Prédis**, à partir des RID, qui devrait être DR et BDR sur le segment. Puis observe-le (`show ip ospf neighbor` sur chaque routeur). Le résultat dépend-il de l'ordre de démarrage ? Pourquoi ?
2. Pourquoi R3 voit-il R4 en `2WAY/DROTHER` et non en `FULL` ?
3. **Placement** : R1 doit être DR, R2 BDR, et R3/R4 ne doivent **jamais** l'être.
   ```
   R1(config-if)# ip ospf priority 100
   R2(config-if)# ip ospf priority 50
   R3/R4(config-if)# ip ospf priority 0
   ```
   Que se passe-t-il immédiatement ? Fais `clear ip ospf process` sur les quatre routeurs, puis revérifie.

### Lab 1.4 — Interfaces passives (📖 Passive Interfaces)

1. Avec `debug ip ospf hello` sur R3, constate que R3 envoie des Hello vers PC1 (e0/1). Pourquoi est-ce un risque de sécurité ?
2. Sur R3 : `passive-interface default`, puis `no passive-interface Ethernet0/0`. Le réseau 172.16.30.0/24 est-il **toujours annoncé** ?
3. Rends passives les loopbacks de R1, R2 et R4.

### Lab 1.5 — Route par défaut (📖 Default Route Advertisement)

1. Sur R4 : `ip route 0.0.0.0 0.0.0.0 10.4.5.5`, puis `router ospf 1` → `default-information originate`.
2. Sur R1 : `show ip route 0.0.0.0`. Type (`O*E2`), métrique (1), router-id annonceur. Test : `ping 198.51.100.1` depuis PC1.
3. **Expérience** : supprime la statique de R4. La route par défaut disparaît-elle chez R1 ? Remets-la, puis essaie `default-information originate always` : quel est le risque de `always` ?

### Lab 1.6 — Types de réseau (📖 OSPF Network Types)

1. `show ip ospf interface Ethernet0/1` sur R1 : type, DR, Hello/Dead.
2. Passe le lien R1-R2 en `ip ospf network point-to-point` des deux côtés. Qu'est-ce qui change dans `show ip ospf neighbor` (colonne État) ? L'adjacence se forme-t-elle plus vite après un `shutdown`/`no shutdown` ?
3. Sur R3 : `show ip route 172.16.0.0 255.255.0.0 longer-prefixes`. Le LAN de R1 apparaît en **/32** (172.16.10.1/32). Pourquoi ? Corrige avec `ip ospf network point-to-point` sur R1 Lo1 (et R2 Lo1).

Validation : `python3 scripts/lab.py check part03-routing/ch08-ospf --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Coûts (📖 Link Costs)

1. Coût OSPF d'une interface IOL Ethernet par défaut (`show ip ospf interface brief`) ? D'une loopback ?
2. **Objectif A** : passer la bande passante de référence à **100 Gb/s**, de façon cohérente. Quel message IOS affiche-t-il ? Pourquoi faut-il le faire **partout** ?
3. **Objectif B** : R1 doit joindre le LAN de R2 **uniquement** par le lien direct, et non par le segment, sans toucher à `bandwidth`.

### Lab 2.2 — Temporisateurs et détection de panne (📖 Failure Detection, Hello/Dead)

1. Sur le lien R1-R2 (point-to-point), passe à **Hello 2 s / Dead 8 s** des deux côtés.
2. Change le Hello sur **un seul** côté du segment (R2 e0/0). Que se passe-t-il ? Message ? Compare avec EIGRP (chapitre 7, Lab 1.6). Remets la valeur.
3. ❓ Une panne « invisible » du lien R1-R2 (`shutdown` d'un seul côté sur IOL) est détectée en combien de temps, avant et après le réglage ?

### Lab 2.3 — Les conditions d'adjacence, une par une (📖 Requirements for Neighbor Adjacency)

Remets d'abord le lien R1-R2 en type broadcast des deux côtés (`no ip ospf network`), car en point-to-point le masque n'est pas vérifié. Provoque ensuite chaque erreur sur ce lien, observe (`show ip ospf neighbor`, `debug ip ospf adj`, logs), puis corrige :

| Erreur | Symptôme attendu |
|---|---|
| `ip mtu 1400` sur R1 e0/1 | voisin bloqué en EXSTART/EXCHANGE |
| zone 1 sur R2 e0/1 | message « mismatched area ID » |
| masque /25 sur R2 e0/1 | pas de voisin (« mismatched mask ») |
| `router-id` de R2 = celui de R1 (+ clear) | `%OSPF-4-DUP_RTRID…` |
| pour finir : point-to-point sur R1 seulement | adjacence instable ou routes manquantes |

### Lab 2.4 — Coup d'œil à la LSDB (préparation du chapitre 9)

`show ip ospf database` sur R3. Combien de *Router Link States* ? Combien de *Net Link States*, et qui les génère ? Fais le lien avec le rôle de DR.

Validation : `python3 scripts/lab.py check part03-routing/ch08-ospf --level 2`

> Après un `push … solutions`, fais `clear ip ospf process` sur les quatre routeurs : le router-id et les priorités ne s'appliquent qu'à ce moment.

## 7. Niveau 3 — défis

**D1 — Un segment sans DR.** Sur le segment à 4 routeurs, peut-on se passer de DR en passant toutes les interfaces en point-to-point ? Essaie et explique le résultat.

**D2 — Bande passante de référence future.** NetCorp aura des liens à 100 Gb/s et 400 Gb/s. Quelle référence choisir, et quels coûts obtiendra-t-on pour 1, 10, 100 et 400 Gb/s ?

**D3 — `always` sans risque ?** Comment garder `default-information originate` en ne l'annonçant que si le FAI répond **vraiment** ? (Indice : chapitre 6, défi D1.)

**D4 — Qui gagne ?** Une interface est couverte par `network 10.0.0.0 0.255.255.255 area 0` et porte `ip ospf 1 area 1`. Dans quelle zone est-elle ? Vérifie.

<details>
<summary>✅ Pistes</summary>

- **D1** : en point-to-point, OSPF n'accepte qu'**un** voisin par interface. Sur un segment à 4 routeurs, les adjacences deviennent incohérentes. Le type broadcast (avec DR) est fait pour cela. L'autre option serait point-to-multipoint (hors programme).
- **D2** : par exemple `auto-cost reference-bandwidth 400000` (400 Gb/s) : 400 Gb/s → 1, 100 Gb/s → 4, 10 Gb/s → 40, 1 Gb/s → 400. La valeur doit être identique sur **tous** les routeurs de la zone.
- **D3** : `default-information originate route-map …`, conditionné à une route suivie par IP SLA. Plus simple : une statique avec `track` (sans `always`). La route disparaît si le FAI ne répond plus, et l'annonce OSPF aussi.
- **D4** : la commande d'interface l'emporte : **zone 1**.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW1 e0/0 (segment) | `ospf.msg.hello == 1` | attendre 10 s | Hello vers 224.0.0.5, toutes les 10 s : router-id, area, masque, Hello/Dead, priorité, **DR et BDR** (adresses d'interface), liste des voisins vus (*Active Neighbor*) |
| W2 | R1 e0/1 pendant un `shutdown`/`no shutdown` | `ospf && !(ospf.msg.hello == 1)` ; colonne `ospf.dbd` | couper/remonter le lien | DBD (bits I/M/MS, maître/esclave, **Interface MTU**), LSR, LSU, LSAck. Numérote la séquence : DBD vide → DBD avec en-têtes de LSA → LSR → LSU → LSAck |
| W3 | SW1 e0/2 (R3, DROTHER) après un changement de coût sur R3 | `ospf.msg.lsupdate == 1` + colonne `ip.dst` | `ip ospf cost 777` sur R3 e0/1 | R3 envoie son LSU à **224.0.0.6** (DR/BDR), et le DR le relaie à 224.0.0.5 : deux LSU, deux destinations |
| W4 | R1 e0/1 en mode point-to-point | `ospf.msg.hello == 1` | — | DR = BDR = 0.0.0.0 dans les Hello, et le masque n'est plus vérifié (il reste présent dans le paquet) |
| W5 | SW1 e0/1 pendant le ticket T1 (Hello 5 s sur R2) | `ospf.msg.hello == 1 && ip.src == 10.100.0.2` + colonne `ospf.hello.hello_interval` | — | Les Hello de R2 annoncent 5/20 là où les autres annoncent 10/40 : la cause du `mismatched hello parameters` se lit directement |

> **Procédure.** Sur le segment, capture sur un port de SW1 : tu vois les Hello de tous les routeurs. Pour W2, lance la capture, puis `shutdown`/`no shutdown` **des deux côtés** : l'échange complet dure moins de 5 s.

## 9. Exercices papier

**E1 — Masques inverses.** Quelles interfaces sont activées par : a) `network 10.0.0.0 0.255.255.255 area 0` ; b) `network 10.100.0.4 0.0.0.0 area 0` ; c) `network 0.0.0.0 255.255.255.255 area 0` ?

**E2 — Router-id.** Un routeur sans `router-id` a : Lo0 10.255.255.9, Lo1 172.16.99.1, e0/0 192.168.1.1. Quel RID ? Et sans loopback ?

**E3 — DR.** Sur un segment : RA (priorité 1, RID 10.0.0.9), RB (1, 10.0.0.3), RC (0, 10.0.0.99), RD (5, 10.0.0.1). Tous démarrent ensemble. Qui est DR ? BDR ? RB redémarre : qui est DR ? Puis le DR tombe : qui le remplace ?

**E4 — Coûts.** Avec la référence par défaut (100 Mb/s), quel est le coût d'un lien 10 Mb/s, 100 Mb/s, 1 Gb/s et 10 Gb/s ? Quel problème vois-tu ?

**E5 — Adjacence.** Liste les 8 conditions d'adjacence du livre. Lesquelles ne s'appliquent **pas** sur un lien point-to-point ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) toutes les interfaces en 10.x.x.x ; b) uniquement l'interface 10.100.0.4 ; c) toutes les interfaces.
- **E2** : la plus haute adresse de loopback active, soit 172.16.99.1. Sans loopback : la plus haute adresse d'interface active, soit 192.168.1.1.
- **E3** : DR = RD (priorité 5). BDR = RA (priorité 1, RID 10.0.0.9 > 10.0.0.3). RC ne peut pas être élu (priorité 0). Le redémarrage de RB ne change rien (pas de préemption). Si le DR tombe, le **BDR** RA devient DR, et un nouveau BDR est élu : RB.
- **E4** : 10, 1, 1, 1. Tout ce qui va à 100 Mb/s ou plus coûte 1 : OSPF ne distingue plus 1 et 10 Gb/s. D'où `auto-cost reference-bandwidth`.
- **E5** : RID uniques ; sous-réseau commun (masque identique, sauf en point-to-point) ; MTU ; zone ; activation du DR ; Hello/Dead ; authentification ; type de zone (stub, NSSA). En point-to-point, la condition sur le masque ne s'applique pas, et il n'y a pas de DR.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**, suivie d'un `clear ip ospf process` sur R1 à R4.

```bash
python3 scripts/lab.py push  part03-routing/ch08-ospf solutions
python3 scripts/lab.py break part03-routing/ch08-ospf T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « R2 a perdu ses voisins sur le segment, mais reste voisin de R1 par le lien direct. » | ⭐ |
| **T2** | « Le voisinage R1-R2 sur le lien direct reste bloqué ; les deux routeurs se pinguent pourtant. » | ⭐⭐ |
| **T3** | « R3 n'a plus aucun voisin, et ses logs parlent d'une zone. » | ⭐ |
| **T4** | « Plus aucun accès Internet dans tout le siège. Les voisinages OSPF sont parfaits. » | ⭐ |
| **T5** | « Le LAN de PC1 est toujours annoncé… mais R3 n'a plus de voisin. » | ⭐⭐ |
| **T6** | « R4 est bizarre : voisinages incomplets sur le segment, et la route par défaut n'est plus vue partout. » | ⭐⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : Hello à 5 s sur R2 e0/0 (le Dead passe automatiquement à 20 s) : les temporisateurs ne correspondent plus au reste du segment. Correction : `no ip ospf hello-interval`.
- **T2** : `ip mtu 1400` sur R1 e0/1 : MTU différente, adjacence bloquée en EXSTART/EXCHANGE. Correction : `no ip mtu` (ou aligner les deux côtés ; `ip ospf mtu-ignore` en dernier recours).
- **T3** : R3 e0/0 a été placé en zone 1 par la commande d'interface. Correction : `ip ospf 1 area 0`.
- **T4** : la statique vers le FAI a disparu de R4. Sans `always`, `default-information originate` n'annonce plus rien. Correction : remettre `ip route 0.0.0.0 0.0.0.0 10.4.5.5`.
- **T5** : `passive-interface Ethernet0/0` sur R3 : plus de Hello sur le segment, mais le réseau reste dans la LSDB… de R3 seulement. Correction : `no passive-interface Ethernet0/0`.
- **T6** : R4 e0/0 est en point-to-point sur un segment broadcast : activation du DR différente, et adjacences incohérentes. Correction : `no ip ospf network point-to-point`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch08-ospf
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 8` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Protocole IP et adresses multicast d'OSPF ?
2. Ordre de sélection du router-id ?
3. Les états d'un voisin, dans l'ordre ?
4. Pourquoi deux DROTHER restent-ils en 2WAY ?
5. Le DR est-il préemptif ? Que faut-il faire pour forcer une nouvelle élection ?
6. Que fait une interface passive ? Son réseau est-il annoncé ?
7. Quelle est la différence entre `default-information originate` avec et sans `always` ?
8. Formule du coût OSPF, et bande passante de référence par défaut ?
9. Hello et Dead par défaut en broadcast et en point-to-point ?
10. Pourquoi une loopback est-elle annoncée en /32, et comment changer ce comportement ?

<details>
<summary>✅ Réponses</summary>

1. Protocole 89 ; 224.0.0.5 (tous les routeurs OSPF) et 224.0.0.6 (DR/BDR).
2. `router-id` configuré, sinon la plus haute adresse de loopback active, sinon la plus haute adresse d'interface active.
3. Down, Init, 2-Way, ExStart, Exchange, Loading, Full (et Attempt en NBMA).
4. Un DROTHER ne se synchronise qu'avec le DR et le BDR : c'est tout l'intérêt du DR (moins d'adjacences et d'inondation).
5. Non. `clear ip ospf process` (ou la panne du DR) relance l'élection.
6. Elle n'envoie plus de Hello et ne forme aucune adjacence, mais son réseau **reste** annoncé.
7. Sans `always`, la route par défaut n'est annoncée que si le routeur en possède une dans sa RIB. Avec `always`, elle l'est toujours, au risque d'un trou noir.
8. Coût = bande passante de référence / bande passante de l'interface ; référence par défaut = 100 Mb/s.
9. 10 s / 40 s pour les deux.
10. Le type de réseau « loopback » annonce toujours un /32. On le change avec `ip ospf network point-to-point` sur la loopback.
</details>

**Checklist** — je sais :

- [ ] activer OSPF par `network` ou par interface, et fixer le router-id ;
- [ ] lire `show ip ospf neighbor` et `show ip ospf interface` ;
- [ ] prédire et placer DR et BDR ;
- [ ] configurer passive, route par défaut, coûts et temporisateurs ;
- [ ] choisir et vérifier le type de réseau ;
- [ ] diagnostiquer chaque condition d'adjacence.

## 13. Pour aller plus loin

- Le chapitre 9 (Advanced OSPF) introduit les **zones multiples**, les LSA de types 1, 2 et 3, la sélection de chemin entre zones, le résumé et le filtrage.
- ➡️ [Chapitre 9 — Advanced OSPF](../ch09-advanced-ospf/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. L'item 3.2.b du blueprint est « configure and verify », avec explicitement les types de réseau point-to-point et broadcast et les interfaces passives : c'est exactement ce lab. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch08-ospf initial` (adressage seul, aucun routage ; R5 fourni).

**Contexte.** Mise en service d'OSPF sur le segment du siège. La politique NetCorp impose : activation **par interface** (lisibilité), aucune adjacence vers les LAN, DR sur le routeur de bordure, coûts qui reflètent les débits futurs.

**Exigences**

1. OSPF processus 1, zone 0, router-id 10.255.255.n, activé sur **toutes** les interfaces concernées par la commande d'interface (R5 reste hors OSPF).
2. Aucun Hello ne doit sortir vers PC1 ni sur les loopbacks ; les préfixes correspondants restent annoncés.
3. Sur le segment 10.100.0.0/24 : **R4 est DR, R2 est BDR**, R1 et R3 ne doivent jamais pouvoir le devenir. L'élection doit donner ce résultat **sans** `clear ip ospf process` tardif : prépare les priorités **avant** d'activer OSPF sur e0/0.
4. Le lien R1-R2 est un point à point : pas d'élection de DR dessus. Les LAN Lo1 de R1 et R2 doivent apparaître en **/24** dans les tables.
5. Bande passante de référence : les liens 100 Gb/s doivent coûter 1. R1 doit joindre le LAN de R2 par le **segment** et non par le lien direct, en modifiant un seul coût.
6. R4 injecte une route par défaut **uniquement** tant que sa route statique vers le FAI (10.4.5.5) existe. PC1 doit joindre 198.51.100.1.
7. **Prédiction écrite** avant la vérification : les états que R3 affichera dans `show ip ospf neighbor` pour chacun de ses trois voisins du segment.

**Contraintes**

- C1 : aucune instruction `network` sous `router ospf`.
- C2 : aucune modification de temporisateur.
- C3 : `clear ip ospf process` interdit après l'activation de OSPF sur les interfaces du segment (l'ordre des opérations fait partie de l'épreuve).

**Grille (10 points)** : activation par interface + RID (1) · passives correctes (1) · DR/BDR sans clear (3) · p2p et /24 (1) · référence et coût (2) · défaut conditionnelle + ping PC1 (1) · prédiction (1).

```bash
python3 scripts/lab.py check part03-routing/ch08-ospf --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! Ordre conseillé sur CHAQUE routeur : 1) router ospf + RID + passive default + référence,
! 2) priorités sur e0/0, 3) ip ospf 1 area 0 sur les interfaces (e0/0 en DERNIER sur R1-R3, en PREMIER sur R4).
router ospf 1
 router-id 10.255.255.1
 passive-interface default
 no passive-interface Ethernet0/0
 no passive-interface Ethernet0/1          ! R1, R2 (lien direct) ; R3 : seulement e0/0 (e0/1 = LAN de PC1 reste passive)
 auto-cost reference-bandwidth 100000
! segment
interface Ethernet0/0
 ip ospf priority 0                        ! R1, R3
 ip ospf priority 50                       ! R2
 ip ospf priority 100                      ! R4
 ip ospf 1 area 0
! lien direct R1-R2
interface Ethernet0/1
 ip ospf network point-to-point
 ip ospf 1 area 0
! R1 e0/1 (ou R2 e0/1) : coût supérieur au chemin par le segment (10000 + 1)
 ip ospf cost 20000
! loopbacks
interface Loopback0
 ip ospf 1 area 0
interface Loopback1
 ip ospf network point-to-point
 ip ospf 1 area 0
! R4
ip route 0.0.0.0 0.0.0.0 10.4.5.5
router ospf 1
 default-information originate              ! sans always
```

- **Exigence 3 sans clear** : si R1 active e0/0 avant que R4 ne soit prêt, R1 devient DR (ou BDR) et le reste. L'ordre **R4 puis R2 puis R1/R3** garantit le résultat ; priorité 0 sur R1/R3 est une sécurité en plus. Vérifie : `show ip ospf interface brief` → `DR` sur R4, `BDR` sur R2, `DROTH` sur R1 et R3.
- **Exigence 5** : par le segment, R1 → LAN R2 = 10000 (e0/0) + 1 (Lo1) = 10001 ; par le lien direct, coût par défaut 10000 + 1 = 10001 aussi → ECMP. Il faut rendre le lien direct **plus cher** : `ip ospf cost 20000` sur R1 e0/1 (c'est l'interface de **sortie de R1** qui compte pour R1). Le `check` vérifie que seule 10.100.0.2 apparaît.
- **Prédiction (R3)** : `FULL/DR` pour 10.255.255.4, `FULL/BDR` pour 10.255.255.2, `2WAY/DROTHER` pour 10.255.255.1.
- **Passives** : `passive-interface default` puis `no passive-interface` sur les liens entre routeurs seulement. R3 e0/1 (LAN de PC1) reste passive et le /24 est annoncé.
- Piège chronophage : oublier `ip ospf network point-to-point` sur **les deux** côtés du lien R1-R2 (type différent = adjacence qui ne se forme pas ou Hello rejetés) ; oublier la statique sur R4 (sans `always`, rien n'est annoncé).
</details>
