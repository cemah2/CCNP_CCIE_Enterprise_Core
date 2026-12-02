# Chapitre 7 — EIGRP

| | |
|---|---|
| 📖 **Livre** | Chapitre 7 « EIGRP » (p. 154-169) |
| 🎯 **Blueprint ENCOR v1.2** | 3.2.a « Compare routing concepts of **EIGRP and OSPF** (advanced distance vector vs. link state, load balancing, path selection, path operations, metrics, and area types) » |
| 🏷️ **Tags** | 🎯 DUAL, métriques, partage de charge, opérations · 📘 configuration (hors livre, fournie pour pratiquer) |
| ⏱️ **Durée** | Lecture ≈ 1 h · Labs ≈ 4 h 30 · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 5 nœuds IOL ≈ 4 Go de RAM |
| ✅ **Prérequis** | Chapitre 6 |

> ℹ️ **Important** : la 2e édition du livre traite EIGRP **conceptuellement**. Elle ne contient plus la section de configuration, car le blueprint ne demande plus que de *comparer* EIGRP et OSPF. Ce workbook fournit malgré tout les commandes (modes classique et nommé), parce que **voir** DUAL fonctionner est le meilleur moyen de le comprendre. Les commandes de configuration sont marquées 📘.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé-mode-classique-) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Calculer **à la main** une métrique EIGRP classique, puis la retrouver dans `show ip eigrp topology`.
- Identifier successeur, FD, RD, condition de faisabilité et successeur faisable, puis **prédire** la convergence (avec ou sans requêtes).
- Mettre en œuvre le partage de charge inégal (`variance`) et en comprendre la limite.
- Comparer métriques classiques et *wide metrics*, mode classique et mode nommé, et vérifier leur interopérabilité.
- Résumer des routes, observer la route vers Null0 et la frontière de requêtes.
- Dépanner une adjacence : AS, K-values, interface passive, temporisateurs.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| EIGRP Fundamentals · Autonomous Systems | 156-157 | Lab 1.1 · Lab 2.5 · Ticket T2 |
| EIGRP Terminology (successeur, FD, RD, faisabilité) | 157-158 | Lab 1.2, 1.3 · Ex. E2 |
| Topology Table | 159-160 | Lab 1.3 |
| EIGRP Neighbors (5 types de paquets, 224.0.0.10, proto 88) | 160 | Lab 1.1 · W1, W2 |
| Path Metric Calculation (formule, K-values, table 7-4) | 160-162 | Lab 1.2 · Ex. E1 · Ticket T1 |
| Wide Metrics · Metric Backward Compatibility | 162-163 | Lab 2.3 · Ex. E4 |
| Load Balancing (ECMP, variance) | 163-164 | Lab 2.1 · Ex. E3 |
| Failure Detection and Timers | 164 | Lab 1.6 · Ticket T5 |
| Convergence (FS, requêtes, état active, frontière de requêtes) | 164-166 | Lab 1.4, 1.5 · W3 · Ex. E5 |
| Route Summarization | 166-167 | Lab 2.4 · Ex. E6 |

## 3. La topologie

![Topologie du chapitre 7](lab/topology.svg)

Pour retrouver **les mêmes chiffres que le livre** (2816, 3328…), toutes les interfaces sont réglées à `bandwidth 1000000` (1 Gb/s) et `delay 1` (10 µs), loopbacks comprises. Deux exceptions :

| Interface | Délai | Rôle |
|---|---|---|
| R1 e0/2 ↔ R4 e0/2 | `delay 4` (40 µs) | lien direct « lent » : futur successeur faisable |
| R3 e0/1 ↔ R4 e0/1 | `delay 10` (100 µs) | chemin par R3 trop coûteux pour être faisable |

| Réseau | Où |
|---|---|
| 172.16.10.0/24 (DATA siège) | R1 Lo1 |
| 172.16.30.0/24 (SERVERS) | R4 Lo1 — **la destination étudiée** |
| 172.17.10/20/30/40.0/24 (agence 1) | R5 Lo1-Lo4 |
| Liens | 10.X.Y.0/24 · Loopback0 = 10.255.255.n/32 |

**État de départ** : interfaces, bandes passantes et délais configurés. Pas d'EIGRP.

```bash
python3 scripts/lab.py build part03-routing/ch07-eigrp --start
```

## 4. Les concepts en schémas

### 4.1 Le vocabulaire de DUAL, appliqué à notre lab

```mermaid
flowchart LR
    R1(("R1")) -- "via R2<br/>FD 3328 (RD 3072)" --> S["SUCCESSEUR<br/>plus petite métrique"]
    R1 -- "direct R4<br/>3840 (RD 2816)" --> FS["SUCCESSEUR FAISABLE<br/>RD 2816 < FD 3328 ✔"]
    R1 -- "via R3<br/>5632 (RD 5376)" --> X["ni l'un ni l'autre<br/>RD 5376 ≥ FD 3328 ✘"]
```

> **Condition de faisabilité** : RD du voisin < FD locale. Si le voisin est plus proche de la destination que moi par mon meilleur chemin, il ne peut pas passer par moi : son chemin est donc **sans boucle**.

### 4.2 La métrique classique

```
métrique = 256 × ( 10^7 / bande passante minimale en kb/s  +  somme des délais en dizaines de µs )
         (K1 = K3 = 1, K2 = K4 = K5 = 0)
```

| Chemin R1 → 172.16.30.0/24 | Délais (×10 µs) | Calcul | Métrique |
|---|---|---|---|
| via R2 | 1 (R1 e0/0) + 1 (R2 e0/1) + 1 (R4 Lo1) = 3 | 256 × (10 + 3) | **3328** (FD) |
| direct R4 | 4 (R1 e0/2) + 1 (R4 Lo1) = 5 | 256 × (10 + 5) | 3840 |
| via R3 | 1 (R1 e0/1) + 10 (R3 e0/1) + 1 (R4 Lo1) = 12 | 256 × (10 + 12) | 5632 |

### 4.3 Quand le successeur disparaît

```mermaid
flowchart TD
    A["Perte du successeur"] --> B{"Successeur faisable ?"}
    B -- oui --> C["Bascule IMMÉDIATE (route reste Passive)<br/>+ Update aux voisins"]
    B -- non --> D["Route → ACTIVE<br/>Query (délai = infini) à tous les voisins"]
    D --> E{"Chaque voisin"}
    E -- "pas de route" --> F["Reply : inaccessible"]
    E -- "Query reçue d'un NON-successeur" --> G["Reply avec sa métrique<br/>(frontière de requêtes)"]
    E -- "Query reçue de SON successeur, sans FS" --> H["devient Active à son tour<br/>et propage la Query"]
    F --> I["Toutes les Replies reçues →<br/>nouveau calcul, route Passive"]
    G --> I
    H --> I
```

### 4.4 Classique ou wide

| | Classique | Wide |
|---|---|---|
| Facteur d'échelle | 256 | 65 536 |
| Unité de délai | dizaines de µs | picosecondes |
| Distingue 11 et 50 Gb/s ? | non | oui (jusqu'à ≈ 655 Tb/s) |
| K6 (attributs étendus) | — | oui |
| Mode de configuration | `router eigrp 100` | `router eigrp NOM` (mode nommé) |

## 5. Lab niveau 1 — guidé (mode classique 📘)

### Lab 1.1 — Monter EIGRP (📖 Fundamentals, Neighbors)

Sur **chaque** routeur (exemple pour R1) :

```
router eigrp 100
 eigrp router-id 10.255.255.1
 passive-interface default
 no passive-interface Ethernet0/0
 no passive-interface Ethernet0/1
 no passive-interface Ethernet0/2
 network 10.0.0.0
 network 172.16.0.0           ! R1, R4 ; R5 : network 172.17.0.0
```

| Commande | Ce qu'il faut repérer |
|---|---|
| `show ip eigrp neighbors` | Hold (décompte depuis 15), Uptime, SRTT/RTO, file Q (0 en régime stable), numéro de séquence |
| `show ip eigrp interfaces [detail]` | interfaces actives, pairs, Hello 5 s / Hold 15 s |
| `show ip protocols` | AS, **K-values**, réseaux annoncés, interfaces passives, AD 90/170 |
| `show ip route eigrp` | les `D`, avec `[90/métrique]` |

❓ *Pourquoi `network 10.0.0.0` (sans masque inverse) suffit-il ? Quel en est le risque en production ?*

### Lab 1.2 — Calculer avant de regarder (📖 Path Metric Calculation)

Remplis ce tableau **sans** routeur, puis vérifie avec `show ip eigrp topology 172.16.30.0/24` sur R1.

| Chemin | Métrique totale (FD si meilleur) | RD annoncée par le voisin | Faisable ? |
|---|---|---|---|
| via R2 (10.1.2.2) | | | |
| direct R4 (10.1.4.4) | | | |
| via R3 (10.1.3.3) | | | |

<details>
<summary>✅ Corrigé</summary>

| Chemin | Métrique | RD | Faisable ? |
|---|---|---|---|
| via R2 | 256 × (10 + 3) = **3328** (successeur, FD) | 256 × (10 + 2) = 3072 | (successeur) |
| direct R4 | 256 × (10 + 5) = 3840 | 256 × (10 + 1) = 2816 | ✔ 2816 < 3328 : **successeur faisable** |
| via R3 | 256 × (10 + 12) = 5632 | 256 × (10 + 11) = 5376 | ✘ 5376 ≥ 3328 |
</details>

### Lab 1.3 — Lire la table topologique (📖 Topology Table)

1. `show ip eigrp topology` : combien d'entrées pour 172.16.30.0/24 ? Que signifient `P`, `1 successors`, `FD is` ?
2. `show ip eigrp topology all-links` : quel chemin apparaît en plus ? Pourquoi est-il masqué par défaut ?
3. `show ip eigrp topology 172.16.30.0/24` : repère *Total delay*, *Minimum bandwidth*, *Hop count* pour chaque chemin.

### Lab 1.4 — Convergence avec un successeur faisable (📖 Convergence)

1. Sur R1 : `debug eigrp fsm` (et `terminal monitor` si tu es en SSH).
2. Ping continu depuis R1 : `ping 172.16.30.1 source lo1 repeat 1000 timeout 1`.
3. Coupe le lien R1-R2 **des deux côtés** (R1 e0/0 et R2 e0/0).
4. Lis le debug : la route est-elle passée **Active** ? Combien de pings perdus ? Nouvelle FD ?
5. `no shutdown` des deux côtés.

### Lab 1.5 — Convergence SANS successeur faisable (📖 Convergence, Query)

1. Relève `show ip eigrp traffic` sur R1 et R3 (compteurs *Queries* et *Replies*).
2. Coupe R1-R2 **et** R1-R4 (les deux côtés de chaque lien). Il ne reste que le chemin par R3, qui n'était pas faisable.
3. Compare les compteurs. La route est-elle passée par l'état **Active** ? Qui a envoyé des requêtes, à qui ?
4. Rétablis tout.

### Lab 1.6 — Temporisateurs (📖 Failure Detection and Timers)

1. `show ip eigrp interfaces detail Ethernet0/0` sur R1 : Hello et Hold.
2. Sur R1 e0/0 : `ip hello-interval eigrp 100 10`. L'adjacence avec R2 tombe-t-elle ? Que vaut la colonne *Hold* sur R2 ?
3. ❓ Contrairement à OSPF (chapitre 8), des Hello différents n'empêchent pas l'adjacence EIGRP. Pourquoi ? Quel réglage, en revanche, peut faire « flapper » un voisin ? (→ T5)
4. Remets la valeur par défaut.

Validation : `python3 scripts/lab.py check part03-routing/ch07-eigrp --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Partage de charge inégal (📖 Load Balancing)

**Objectif** : R1 doit répartir le trafic vers 172.16.30.0/24 entre R2 et le lien direct, **avec la plus petite variance possible**.

1. Calcule la variance minimale, configure-la, puis vérifie avec `show ip route 172.16.30.0` (*traffic share count*).
2. Monte la variance à 5. Le chemin par R3 (5632 < 5 × 3328) est-il installé ? Pourquoi ?

### Lab 2.2 — Jouer sur le délai, pas sur la bande passante (📖 Path Metric Calculation)

**Objectif** : rendre le chemin par R3 **faisable** (sans qu'il devienne successeur), en ne modifiant **qu'un délai**.
❓ *Pourquoi le livre recommande-t-il le délai plutôt que la bande passante pour influencer EIGRP ?* Remets ensuite la valeur d'origine.

### Lab 2.3 — Mode nommé et wide metrics (📖 Wide Metrics, Backward Compatibility)

1. Sur R1 à R4, passe en **mode nommé** `NETCORP` (AS 100). Astuce IOS-XE : `router eigrp 100` → `eigrp upgrade-cli NETCORP` convertit automatiquement la configuration. R5 reste en mode **classique**.
2. Compare `show ip eigrp topology 172.16.30.0/24` avant et après. Quel est le rapport entre les anciennes et les nouvelles valeurs ? Pourquoi la métrique de `show ip route` est-elle différente de celle de la topologie ? (`show eigrp protocols` : *Metric rib-scale*)
3. R4 (nommé) et R5 (classique) sont-ils toujours voisins ? À quelle condition ?

### Lab 2.4 — Résumé (📖 Route Summarization)

**Objectif** : le cœur (R1, R2, R3) ne doit connaître l'agence 1 que sous la forme **172.17.0.0/16**, annoncée par R4.

1. Configure le résumé **par interface** sur R4 (`summary-address` dans `af-interface`).
2. Vérifie : la table de R1, la route `Null0` sur R4 (quelle AD ?), la métrique du résumé (égale à celle de quel composant ?).
3. **Frontière de requêtes** : relève `show ip eigrp traffic` sur R1, puis `shutdown` de R5 Lo1. R1 a-t-il reçu une requête ? Pourquoi ?

### Lab 2.5 — Casser l'adjacence (📖 Autonomous Systems, K-values)

Provoque, observe le message, puis corrige :
1. R5 en AS 200 (mode classique).
2. Sur R5 : `metric weights 0 1 1 1 0 0` (K2 activé).

Validation : `python3 scripts/lab.py check part03-routing/ch07-eigrp --level 2`

## 7. Niveau 3 — défis

**D1 — Répartition calibrée.** Trouve des délais qui font que R1 envoie vers 172.16.30.0/24 environ **2 paquets par R2 pour 1 par le lien direct** (*traffic share count* 2:1), sans toucher à R3.

**D2 — Bande passante ou délai ?** Que se passerait-il si l'on réglait `bandwidth 10000` sur R2 e0/1 pour ralentir le chemin par R2 ? Sur EIGRP, et sur un OSPF qui tournerait en parallèle ?

**D3 — Résumer le siège.** Propose un résumé du siège (172.16.0.0/16) annoncé par R1 vers R2 et R3. Quels effets de bord crains-tu, en lien avec la route Null0 de R1 et avec les LAN situés ailleurs dans 172.16.0.0/16 (le 172.16.30.0/24 de R4) ?

**D4 — Bonnes pratiques.** Explique pourquoi `af-interface default` + `passive-interface`, puis `no passive-interface` lien par lien, est plus sûr que l'inverse.

<details>
<summary>✅ Pistes</summary>

- **D1** : la part de trafic est inversement proportionnelle à la métrique. Il faut une métrique du lien direct ≈ 2 × 3328 = 6656, soit 256 × (10 + d + 1) = 6656 → d = 15 (150 µs) sur R1 e0/2. Le chemin reste faisable (RD 2816), avec une variance ≥ 2. Vérifie le ratio dans `show ip route`.
- **D2** : EIGRP prendrait la bande passante **minimale** du chemin (10 Mb/s, soit 10^7/10^4 = 1000), d'où une métrique énorme : bascule vers le lien direct. Effet de bord : OSPF calcule son coût à partir de la bande passante, et changerait aussi. QoS, SNMP et la supervision lisent la même valeur. Le délai n'est utilisé que par EIGRP.
- **D3** : R1 annoncerait 172.16.0.0/16 et créerait 172.16.0.0/16 → Null0. Or 172.16.30.0/24 est au datacenter : R1 le connaît en /24 (plus spécifique), donc pas de trou noir chez R1. Mais R2 et R3 recevraient un /16 de R1 **et** un /24 de R4 : selon les cas, le trafic pour d'autres sous-réseaux du /16 irait vers R1. Un résumé n'a de sens que si le bloc est **contigu derrière** le routeur qui résume.
- **D4** : par défaut, aucune adjacence ne se forme. Activer les interfaces une à une évite qu'un `network` trop large ouvre EIGRP sur un LAN utilisateur (adjacence pirate, injection de routes).
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R1 e0/0 | `eigrp && eigrp.opcode == 5` | attendre 10 s | Hello vers **224.0.0.10**, protocole IP **88**, toutes les 5 s. TLV *Parameters* (K1-K5, Hold Time 15), *Software Version* (IOS et TLV version : 2.0 classique, 3.0 wide) |
| W2 | R1 e0/0 au démarrage de l'adjacence | `eigrp && !(eigrp.opcode == 5)` | `clear ip eigrp neighbors` | Updates en **unicast** (flag Init = 1) avec accusés (ACK = Hello vide avec un numéro d'acquittement ≠ 0), puis passage en multicast. Suis les numéros de séquence |
| W3 | R1 e0/1 pendant le Lab 1.5 | `eigrp.opcode == 3 \|\| eigrp.opcode == 4` | couper R1-R2 et R1-R4 | **Query** (opcode 3) de R1 avec délai = 0xFFFFFFFF (infini), puis **Reply** (opcode 4) de R3 avec sa métrique |
| W4 | R4 e0/3 (vers R5 classique) puis e0/0 (vers R2 nommé) après le Lab 2.3 | `eigrp.opcode == 1` ; comparer `eigrp.tlv_type` | `clear ip eigrp neighbors` sur R4 | TLV *IPv4 Internal Route* (0x0102, métrique classique) vers R5, TLV *Multi-Protocol Internal* (0x0602, wide metric, délai en ps) vers R2 : le même routeur parle deux dialectes |
| W5 | R4 e0/0 après le résumé (Lab 2.4) | `eigrp.opcode == 1 && ip.dst == 224.0.0.10` | `clear ip eigrp neighbors` | Une seule entrée 172.17.0.0/16 dans l'Update, plus aucun /24 de l'agence |

> **Procédure.** Les paquets de contrôle EIGRP sont petits ; capture 30 s. Pour W2, `clear ip eigrp neighbors` provoque un redémarrage propre de l'adjacence ; pour W3, déclenche la panne **après** avoir lancé la capture sur le lien R1-R3 (le seul qui reste).

## 9. Exercices papier

**E1 — Métriques classiques.** Calcule la métrique d'un réseau situé à 2 sauts FastEthernet (100 Mb/s, 100 µs chacun), plus le réseau de destination en FastEthernet. Puis à 1 saut en Ethernet 10 Mb/s (1000 µs), plus la destination en GigabitEthernet.

**E2 — Faisabilité.** R1 a quatre chemins vers 10.9.9.0/24, avec (métrique totale ; RD) = A (5000 ; 3000), B (4500 ; 4000), C (6000 ; 4400), D (8000 ; 5000). Quel est le successeur ? La FD ? Les successeurs faisables ?

**E3 — Variance.** Avec l'exercice E2, quelle variance minimale installe tous les successeurs faisables ? Le chemin D peut-il être installé ?

**E4 — Wide.** Pourquoi deux liens à 11 Gb/s et à 50 Gb/s ont-ils la même métrique classique ?

**E5 — Requêtes.** Topologie R1 - R2 - R3 - R4 (en ligne), avec en plus R2 - R5 - R4. La destination est derrière R1. Le lien R1-R2 tombe et R2 n'a pas de FS. Qui reçoit une requête ? Où s'arrête-t-elle ?

**E6 — Résumé.** R4 résume 172.17.10.0/24 (métrique 3072), 172.17.20.0/24 (2816) et 172.17.30.0/24 (3328) en 172.17.0.0/16. Quelle métrique a le résumé ? Quelle route R4 installe-t-il localement, et avec quelle AD ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 256 × (10^7/100 000 + 3 × 10) = 256 × (100 + 30) = **33 280**. Puis min BW = 10 Mb/s, d'où 10^7/10 000 = 1000 ; délai = 100 + 1 = 101 ; 256 × 1101 = **281 856**.
- **E2** : le successeur est B (4500), donc FD = 4500. Successeurs faisables : les RD < 4500, c'est-à-dire A (3000), B étant déjà successeur, et C (4400). D est exclu (5000 ≥ 4500).
- **E3** : le pire FS installable est C (6000), et 6000/4500 = 1,33 → **variance 2**. D ne sera **jamais** installé, quelle que soit la variance : il n'est pas faisable.
- **E4** : la métrique classique utilise 10^7/BW en kb/s. Pour 11 Gb/s comme pour 50 Gb/s, le résultat est < 1, arrondi à 1 : on ne les distingue plus. Les wide metrics changent l'échelle.
- **E5** : R2 interroge R3 et R5. R2 était leur successeur et ils n'ont pas de FS : ils deviennent actifs et interrogent R4. Tous les chemins de R4 passent par R2 : il finit par répondre qu'il n'a plus de route, puis les réponses remontent jusqu'à R2. Aucun routeur n'ayant d'autre chemin, la destination est perdue, et la requête a parcouru **tout** le domaine. Un résumé (ou une frontière de requêtes) limite cette propagation.
- **E6** : le résumé prend la **plus petite** métrique des composants, soit **2816**. R4 installe 172.17.0.0/16 → Null0 avec une **AD de 5**.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2** (R1-R4 en mode nommé, R5 classique, variance 2, résumé sur R4).

```bash
python3 scripts/lab.py push  part03-routing/ch07-eigrp solutions
python3 scripts/lab.py break part03-routing/ch07-eigrp T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « L'agence 1 a disparu du réseau. Sur R4, un message parle de K-value. » | ⭐ |
| **T2** | « R3 n'a plus aucun voisin EIGRP. Sa configuration "contient pourtant bien EIGRP". » | ⭐ |
| **T3** | « Le siège n'utilise plus que le lien direct lent pour joindre les serveurs. R1-R2 est up/up et se pingue. » | ⭐⭐ |
| **T4** | « Depuis une intervention sur R2, les serveurs sont joints par le lien direct ; R2 est pourtant voisin de R1 et de R4. » | ⭐⭐ |
| **T5** | « L'adjacence R1-R2 tombe et remonte en permanence (logs `%DUAL-5-NBRCHANGE` toutes les quelques secondes). » | ⭐⭐⭐ |
| **T6** | « R5 est bien voisin de R4, mais les réseaux de l'agence n'existent plus nulle part. » | ⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : R5 a activé K2 (`metric weights 0 1 1 1 0 0`). Ses K-values diffèrent de celles de R4, d'où le message `K-value mismatch` et l'adjacence refusée. Correction : `no metric weights` (retour à K1 = K3 = 1). Diagnostic : compare la ligne *metric weight* de `show ip protocols` des deux côtés.
- **T2** : R3 tourne en AS **200**. Correction : supprimer `router eigrp 200` et reconfigurer `NETCORP`, AS 100 (voir la solution).
- **T3** : `passive-interface` sur l'af-interface e0/0 de R1 : plus de Hello, donc plus d'adjacence avec R2. Le lien direct, ex-FS, devient successeur. Correction : `no passive-interface`.
- **T4** : `delay 1000` sur R2 e0/1. Le chemin par R2 coûte alors 256 × (10 + 1002) et le lien direct devient successeur. Correction : `delay 1`.
- **T5** : sur R1 e0/0, `hello-interval 30` et `hold-time 10`. R1 annonce à R2 qu'il doit le déclarer mort après 10 s… mais n'envoie un Hello que toutes les 30 s. Correction : supprimer les deux réglages, ou garder un hold-time ≥ 3 × hello.
- **T6** : `no network 172.17.0.0` sur R5. Les loopbacks de l'agence ne sont plus annoncées. Correction : remettre le `network`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch07-eigrp
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 7` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Protocole IP et adresse multicast d'EIGRP ?
2. Les 5 types de paquets EIGRP ?
3. Définis successeur, FD, RD et successeur faisable.
4. Quelles sont les K-values par défaut, et que deviennent-elles dans la formule ?
5. Quelle est la bande passante de référence de la métrique classique ?
6. Hello et Hold par défaut, sur un lien rapide et sur un lien lent (T1 ou moins) ?
7. Que signifient *Passive* et *Active* ?
8. Que contient une Query, et quand un routeur devient-il actif à son tour ?
9. Pourquoi la variance n'installe-t-elle jamais un chemin non faisable ?
10. Le résumé EIGRP se configure-t-il sous le processus ou sur l'interface ? Quelle AD a la route Null0 ?

<details>
<summary>✅ Réponses</summary>

1. Protocole 88, adresse 224.0.0.10.
2. Update, Request, Query, Reply, Hello (opcodes 1 à 5).
3. Le successeur est le premier saut du meilleur chemin. La FD est la métrique de ce meilleur chemin. La RD est la métrique annoncée par le voisin (sa propre FD). Un successeur faisable est un voisin dont la RD est inférieure à la FD locale.
4. K1 = K3 = 1, K2 = K4 = K5 = 0 : la formule se réduit à 256 × (10^7/BW + délai).
5. 10 Gb/s (10^7 kb/s).
6. 5 s / 15 s ; 60 s / 180 s.
7. Passive : la route est stable. Active : un calcul DUAL est en cours (requêtes envoyées).
8. Le préfixe, avec un délai infini. Un routeur devient actif si la requête vient de **son successeur** et qu'il n'a pas de FS.
9. Parce que la condition de faisabilité est la seule garantie d'absence de boucle. La variance ne fait qu'élargir le choix **parmi** les FS.
10. Sur l'interface. AD 5.
</details>

**Checklist** — je sais :

- [ ] calculer une métrique classique et la retrouver dans la table topologique ;
- [ ] désigner successeur et FS, et prédire si une panne provoquera des requêtes ;
- [ ] configurer la variance et expliquer sa limite ;
- [ ] passer en mode nommé et expliquer les wide metrics ;
- [ ] résumer et expliquer la route Null0 et la frontière de requêtes ;
- [ ] dépanner AS, K-values, passive et temporisateurs.

## 13. Pour aller plus loin

- Le chapitre 8 aborde OSPF, l'autre moitié de l'item 3.2.a. Garde sous la main la comparaison des temporisateurs, des métriques et du partage de charge.
- ➡️ [Chapitre 8 — OSPF](../ch08-ospf/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. EIGRP est « describe/compare » en v1.2, mais la lecture d'une table topologique et la prédiction d'un changement de métrique restent des questions classiques : ce lab les entraîne à la vitesse de l'examen. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch07-eigrp solutions` (mode nommé sur R1-R4, R5 classique, variance 2, résumé 172.17.0.0/16).

**Contexte.** NetCorp finalise le routage interne : l'agence 1 passe en mode nommé, le cœur doit répartir le trafic vers les serveurs à parts **égales** entre R2 et R3, et l'agence ne doit recevoir que des résumés.

**Exigences**

1. R5 en mode nommé `NETCORP` (AS 100), sans perte d'adjacence durable avec R4.
2. R1 → 172.16.30.0/24 : **deux** chemins à coût **égal**, via R2 et via R3, et **aucun** autre. Une seule modification de délai est autorisée, et ni le lien R1-R2 ni le lien R1-R3 ne doivent être touchés. La variance doit revenir à 1.
3. **Prédiction écrite** avant l'exigence 2 : nouvelles FD et RD de chaque chemin (en métrique **classique**, comme le livre, puis en wide), et statut (successeur / FS / non faisable) du lien direct R1-R4 après le changement.
4. Sur le lien R4 ↔ R5 : Hello 10 s, Hold 30 s des deux côtés.
5. R5 ne doit recevoir de R4 que **deux** préfixes au-delà de ses connectés : `10.0.0.0/8` et `172.16.0.0/16`. Le cœur continue de ne voir que `172.17.0.0/16` pour l'agence.
6. Vérifications à noter : `show ip eigrp topology 172.16.30.0/24` sur R1 (les deux successeurs, FD), `show ip route eigrp` sur R5.

**Contraintes**

- C1 : aucune commande `bandwidth`.
- C2 : aucune route statique.
- C3 : pas de `metric weights`.

**Grille (10 points)** : R5 nommé (1) · ECMP exact R2/R3 sans le lien direct, variance 1 (3) · prédiction juste (2) · temporisateurs (1) · résumés vers R5 et vers le cœur (2) · vérifications présentées (1).

```bash
python3 scripts/lab.py check part03-routing/ch07-eigrp --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R5
no router eigrp 100
router eigrp NETCORP
 address-family ipv4 unicast autonomous-system 100
  af-interface default
   passive-interface
  exit-af-interface
  af-interface Ethernet0/0
   no passive-interface
   hello-interval 10
   hold-time 30
  exit-af-interface
  network 10.0.0.0
  network 172.17.0.0
  eigrp router-id 10.255.255.5
 exit-address-family
! R3 (ou R4) — exigence 2 : le lien R3-R4 passe de delay 10 à delay 1
interface Ethernet0/1      ! R3 e0/1 ↔ R4 e0/1
 delay 1
! R1 — variance
router eigrp NETCORP
 address-family ipv4 unicast autonomous-system 100
  topology base
   no variance
! R4 — exigences 4 et 5
router eigrp NETCORP
 address-family ipv4 unicast autonomous-system 100
  af-interface Ethernet0/3
   hello-interval 10
   hold-time 30
   summary-address 10.0.0.0 255.0.0.0
   summary-address 172.16.0.0 255.255.0.0
```

- **Prédiction (classique)** : via R2 = 256 × (10 + 1 + 1 + 1) = **3328** ; via R3 avec R3-R4 à `delay 1` = 256 × (10 + 1 + 1 + 1) = **3328** (RD de R3 = 256 × (10 + 2) = 3072) ; direct = 256 × (10 + 4 + 1) = **3840**, RD 2816 < FD 3328 : le lien direct **reste successeur faisable** (installé seulement si variance ≥ 2, d'où `no variance`). En wide : 65536 × (10 + 30) = 2 621 440 pour les deux successeurs, 65536 × (10 + 50) = 3 932 160 pour le direct. Pourquoi R3-R4 et pas un autre lien ? Baisser R1-R3 est interdit ; baisser R3-R4 à 1 donne exactement l'égalité ; `delay 2` donnerait 3584 > 3328, pas d'ECMP.
- **Exigence 5** : les deux `summary-address` sur l'af-interface **vers R5** ; le résumé 172.17.0.0/16 reste sur les af-interface vers le cœur. R4 installe deux routes Null0 supplémentaires (AD 5). Sur R5 : `D 10.0.0.0/8` et `D 172.16.0.0/16`, plus aucun /24 ni /32 du cœur.
- **Piège** : `10.0.0.0/8` englobe le lien R4-R5 lui-même (10.4.5.0/24) et la Lo0 de R5 ; R5 garde ses connectés (plus long préfixe), tout fonctionne. Mais si un jour R4 perd toutes ses routes 10.x sauf ce lien, le résumé reste annoncé (un seul composant suffit) : c'est le sens du défi D3.
</details>
