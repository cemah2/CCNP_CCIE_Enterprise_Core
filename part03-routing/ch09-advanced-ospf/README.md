# Chapitre 9 — Advanced OSPF

| | |
|---|---|
| 📖 **Livre** | Chapitre 9 « Advanced OSPF » (p. 202-229) |
| 🎯 **Blueprint ENCOR v1.2** | 3.2.b « Configure and verify simple OSPFv2/v3 environments, including **multiple normal areas, summarization, filtering** … » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 2 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 6 routeurs IOL ≈ 3 Go de RAM |
| ✅ **Prérequis** | Chapitre 8 |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Découper un domaine OSPF en zones, et savoir ce qui fait (ou ne fait pas) un ABR.
- Lire la LSDB : LSA de types 1, 2 et 3, numéro de séquence, âge, routeur annonceur.
- Recalculer à la main la métrique d'une route inter-zones.
- Expliquer pourquoi une zone 0 coupée en deux casse le routage (réseau discontigu).
- Appliquer les règles de sélection de chemin (intra avant inter) et l'ECMP.
- Résumer à l'ABR (`area range`), et filtrer avec `not-advertise` et `filter-list`.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Areas (backbone, ABR) | 204-207 | Lab 1.1, 1.2 · §4.1 |
| Area ID | 207 | Lab 1.3 |
| OSPF Route Types (O, O IA) | 207-209 | Lab 1.3 |
| Link-State Advertisements · LSA Sequences · LSA Age and Flooding | 209-210 | Lab 1.4 · W2 |
| LSA Type 1 · Type 2 · Type 3 | 210-217 | Lab 1.4, 1.5 · §4.2 · Ex. E1, E2 |
| Discontiguous Networks (règles des LSA de type 3) | 217-218 | Lab 2.3 · §4.3 · Ticket T4 · Ex. E3 |
| OSPF Path Selection · Intra-Area · Inter-Area · ECMP | 218-220 | Lab 2.1, 2.2 · Ex. E4 |
| Summarization of Routes · Fundamentals | 220-222 | §4.4 |
| Inter-Area Summarization · Summarization Metrics · Configuration | 222-224 | Lab 2.4 · Tickets T2, T6 · Ex. E5, E6 |
| Route Filtering · Filtering with Summarization | 224-225 | Lab 2.5 · Ticket T5 |
| Area Filtering | 225-227 | Lab 2.6 · Ticket T3 |

## 3. La topologie

![Topologie du chapitre 9](lab/topology.svg)

| Équipement | Rôle | Interfaces |
|---|---|---|
| R1 | Agence 1 (zone 1) | Lo1-4 172.17.10/20/30/40.1/24 · e0/0 → R2 (secours) · e0/1 → R3 (principal) |
| R2, R3 | ABR 0/1 | liens vers R1 en zone 1 · R2-R3, R2-R4, R3-R4 en zone 0 |
| R4 | Datacenter (zone 0) | Lo1 172.16.30.1/24 |
| R5 | ABR 0/2 | e0/0 → R4 (zone 0) · e0/1 → R6 (zone 2) |
| R6 | Agence 2 (zone 2) | Lo1 172.18.10.1/24 · Lo2 172.18.20.1/24 · Lo99 172.18.99.1/24 (MGMT) |

Router-id : 10.255.255.n (Lo0, dans la zone du routeur, en zone 0 pour les ABR). Coûts : Ethernet IOL = 10, loopback = 1 (référence par défaut).

**État de départ** : interfaces adressées, aucun routage.

```bash
python3 scripts/lab.py build part03-routing/ch09-advanced-ospf --start
```

## 4. Les concepts en schémas

### 4.1 Zones et rôles

```mermaid
flowchart LR
    subgraph Z1["Zone 1"]
        R1["R1<br/>routeur interne"]
    end
    subgraph Z0["Zone 0 — backbone"]
        R2["R2 (ABR)"]
        R3["R3 (ABR)"]
        R4["R4<br/>routeur de backbone"]
        R5["R5 (ABR)"]
    end
    subgraph Z2["Zone 2"]
        R6["R6<br/>routeur interne"]
    end
    R1 --- R2
    R1 --- R3
    R2 --- R4
    R3 --- R4
    R4 --- R5
    R5 --- R6
```

Un **ABR** a des interfaces dans la zone 0 **et** dans au moins une autre zone. Il possède une LSDB par zone, et fait tourner un SPF par zone. Un routeur relié à deux zones sans être en zone 0 ne fait passer **aucune** route de l'une à l'autre.

### 4.2 Les LSA du chapitre

| Type | Nom | Créé par | Portée | Commande |
|---|---|---|---|---|
| 1 | Router | chaque routeur | sa zone | `show ip ospf database router` |
| 2 | Network | le DR d'un segment multi-accès | sa zone | `show ip ospf database network` |
| 3 | Summary | l'ABR | les autres zones | `show ip ospf database summary` |
| 4, 5, 7 | ASBR summary, External, NSSA | — | — | hors programme du livre |

Chaque LSA porte un **numéro de séquence** (le plus grand gagne), un **âge** (rafraîchi par son créateur toutes les 30 min, purgé à 3600 s) et un **routeur annonceur**.

### 4.3 Comment l'ABR crée les LSA de type 3

```mermaid
flowchart TD
    A["LSA reçu par un ABR"] --> B{"Type ?"}
    B -- "1 (ou 2)" --> C["Type 3 créé vers<br/>TOUTES les autres zones"]
    B -- "3" --> D{"Reçu de la zone 0 ?"}
    D -- oui --> E["Type 3 régénéré vers les<br/>zones non-backbone<br/>(métrique = coût jusqu'à l'ABR + métrique reçue)"]
    D -- non --> F["Reste dans la LSDB de la zone d'origine<br/>AUCUN relais vers les autres zones"]
```

C'est cette dernière branche qui casse les réseaux **discontigus**.

### 4.4 Sélection du chemin

```mermaid
flowchart LR
    A["Plusieurs chemins<br/>vers un préfixe"] --> B["1. Intra-zone (O)<br/>toujours préféré"]
    B --> C["2. Inter-zones (O IA)<br/>via la zone 0 uniquement"]
    C --> D["Égalité de coût :<br/>ECMP (4 chemins par défaut,<br/>maximum-paths)"]
```

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Construire les trois zones (📖 Areas)

Avec la méthode `network` (exemple pour R2) :

```
router ospf 1
 router-id 10.255.255.2
 network 10.255.255.2 0.0.0.0 area 0
 network 10.1.2.0 0.0.0.255 area 1
 network 10.2.3.0 0.0.0.255 area 0
 network 10.2.4.0 0.0.0.255 area 0
```

1. Configure R1 (tout en zone 1 : Lo0, liens, `network 172.17.0.0 0.0.255.255 area 1`), R2, R3, R4 (tout en zone 0), R5 (e0/0 et Lo0 en zone 0, e0/1 en zone 2) et R6 (tout en zone 2).
2. Passe les loopbacks LAN (R1 Lo1-4, R4 Lo1, R6 Lo1/2/99) en `ip ospf network point-to-point`, et les loopbacks en passive.
3. Vérifie : `show ip ospf interface brief` (colonne Area) et `show ip ospf | include area|border`. Quels routeurs se déclarent ABR ?

### Lab 1.2 — Deux zones ne font pas un ABR (📖 Areas, Figure 9-1)

1. Passe **temporairement** le lien R4-R5 en zone 3, des deux côtés (`no network … area 0` puis `network … area 3`), et retire Lo0 de R5 de la zone 0 (mets-la en zone 2).
2. R5 a maintenant des interfaces en zones 2 et 3, mais pas en zone 0. Se déclare-t-il ABR ? R4 voit-il les LAN de R6 ? R6 voit-il le datacenter ?
3. Remets la configuration du Lab 1.1. Que se passe-t-il dès que R5 retrouve une interface en zone 0 ?

### Lab 1.3 — Types de routes et format de l'Area ID (📖 Area ID, OSPF Route Types)

1. `show ip route ospf` sur R1, R4 et R6. Classe chaque route en `O` ou `O IA`. Pourquoi R2 voit-il le lien 10.1.3.0/24 en `O` alors que R4 le voit en `O IA` ?
2. Sur R3 uniquement, réécris la zone 1 en notation pointée : `network 10.1.3.0 0.0.0.255 area 0.0.0.1`. L'adjacence avec R1 tient-elle ? Comment l'Area ID apparaît-il dans `show ip ospf interface Ethernet0/0` ?

### Lab 1.4 — Explorer la LSDB (📖 LSA Sequences, Age, Types 1-2-3)

1. `show ip ospf database` sur R1, puis sur R2. Combien de sections « Router Link States (Area …) » sur chacun ? Pourquoi ?
2. **Type 1** : `show ip ospf database router 10.255.255.1` sur R3. Retrouve chaque lien de R1 : type (*Transit*, *Stub*, *Point-to-point*), Link ID, Link Data, métrique.
3. **Type 2** : `show ip ospf database network`. Qui est DR sur chaque lien ? Pourquoi un LSA de type 2 existe-t-il sur un lien entre deux routeurs seulement ?
4. **Type 3** : `show ip ospf database summary 172.17.10.0` sur R4. Combien d'exemplaires, et quels routeurs annonceurs ?
5. **Séquence et âge** : note le *Seq#* et l'*Age* du LSA de type 1 de R1. Fais `shutdown` puis `no shutdown` sur R1 Lo2. Le numéro de séquence a-t-il augmenté ? L'âge est-il revenu à 0 ?
6. Dessine la zone 1 sur papier **uniquement** à partir des LSA de types 1 et 2 de R3.

### Lab 1.5 — Calculer une métrique inter-zones (📖 LSA Type 3)

Pour 172.17.10.0/24 (Lo1 de R1, coût 1) :

1. Quelle métrique R2 et R3 mettent-ils dans leur LSA de type 3 en zone 0 ?
2. Quelle métrique R5 met-il dans le LSA de type 3 qu'il régénère pour la zone 2 ? Vérifie avec `show ip ospf database summary 172.17.10.0` sur R5 (deux zones, deux LSA).
3. Quelle métrique R6 installe-t-il ? Vérifie avec `show ip route 172.17.10.0`.

<details>
<summary>✅ Réponses</summary>

1. 10 (lien vers R1) + 1 (loopback) = **11**.
2. R5 → R4 (10) → R2 ou R3 (10) + 11 = **31**.
3. 10 (R6 → R5) + 31 = **41**. R6 ne connaît que R5 comme ABR, et ignore tout de la topologie au-delà.
</details>

Validation : `python3 scripts/lab.py check part03-routing/ch09-advanced-ospf --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Intra-zone avant inter-zones (📖 Intra-Area Routes)

Le lien R1-R2 devient un lien de **secours** : coût 100 des deux côtés.

1. **Prédis** le chemin et la métrique de R2 vers 172.17.10.0/24. Le chemin par R3 (R2 → R3 → R1) est bien moins cher : pourquoi R2 ne l'utilise-t-il pas ?
2. Vérifie (`show ip route 172.17.10.0` : *type intra area*, métrique).
3. Et R4 ? Explique pourquoi R4 passe désormais uniquement par R3.

### Lab 2.2 — ECMP (📖 Equal-Cost Multipathing)

1. Sur R4, `show ip route 10.2.3.0` : combien de chemins ? Pourquoi ?
2. `maximum-paths 1` sous `router ospf 1` sur R4 : lequel reste ? Remets la valeur par défaut (`no maximum-paths 1` ou `maximum-paths 4`).

### Lab 2.3 — Un réseau discontigu (📖 Discontiguous Networks)

Un intégrateur « réorganise » : le lien R4-R5 passe en **zone 2**, et le lien R5-R6 ainsi que **tout R6** passent en **zone 0**.

1. Applique ce changement (R4, R5, R6). Il y a maintenant deux morceaux de zone 0, séparés par la zone 2.
2. Observe : R2 voit-il les LAN de R6 ? R6 voit-il le datacenter ?
3. Sur R4 : `show ip ospf database summary 172.18.10.0`. Le LSA est-il dans la LSDB ? La route est-elle dans `show ip route` ? Explique avec les règles du §4.3.
4. Remets la configuration d'origine (zone 0 contiguë).

### Lab 2.4 — Résumé inter-zones (📖 Inter-Area Summarization)

1. Plus petit préfixe couvrant les 4 LAN de l'agence 1 ? (Le plan NetCorp réserve de toute façon 172.17.0.0/16 à l'agence 1 : c'est lui qu'on annonce.)
2. Configure `area 1 range 172.17.0.0 255.255.0.0` sur **R2 seulement**. Que voit R4 ? Le résumé sert-il à quelque chose ?
3. Configure-le aussi sur R3. Que voit R4 maintenant ? Quelle métrique a le résumé de R2 ? Celui de R3 ? Quel chemin R4 utilise-t-il ?
4. `show ip route 172.17.0.0 255.255.0.0` sur R2 : à quoi sert la route vers **Null0** ? Quelle AD a-t-elle ?
5. Essaie `area 1 range 172.17.0.0 255.255.0.0 cost 45` sur R3. Effet sur R4 ? Remets la commande sans `cost`.

### Lab 2.5 — Filtrer avec le résumé (📖 Filtering with Summarization)

Le LAN de gestion de l'agence 2 (172.18.99.0/24) ne doit pas quitter la zone 2.

1. Sur quel routeur agir, et avec quelle commande ?
2. Vérifie que R4 ne voit plus 172.18.99.0/24, mais voit toujours 172.18.10.0/24 et 172.18.20.0/24, et que R6 a toujours sa route locale.

### Lab 2.6 — Filtrage de zone (📖 Area Filtering)

L'agence 2 ne doit pas connaître les réseaux de l'agence 1 (172.17.0.0/16), mais le siège doit continuer à les voir.

1. Pourquoi `not-advertise` ne convient-il pas ici ?
2. Crée la prefix-list `PL-AREA2-IN` (refuse 172.17.0.0/16 et tout ce qu'il contient, autorise le reste) et applique-la sur R5 avec `area 2 filter-list prefix PL-AREA2-IN in`.
3. Vérifie sur R6. La route est-elle toujours dans la LSDB de la zone 0 de R5 ? Dans celle de la zone 2 ?
4. Remplace par `area 0 filter-list prefix PL-AREA2-IN out`. Résultat ? Quelle différence s'il existait une zone 3 derrière R5 ? Garde la version `area 2 … in`.

Validation : `python3 scripts/lab.py check part03-routing/ch09-advanced-ospf --level 2`

## 7. Niveau 3 — défis

**D1 — Panne d'un ABR.** R3 tombe (`shutdown` de ses interfaces). Par où passe le trafic du datacenter vers l'agence 1 ? Quelle métrique ? Combien de temps faut-il, et pourquoi le résumé reste-t-il annoncé ?

**D2 — Cacher un LAN au backbone, pas à la zone 1.** Le LAN VOICE de l'agence 2 (172.18.20.0/24) doit être invisible en zone 1, mais visible en zone 0. Où filtrer ? Combien de routeurs faut-il configurer ?

**D3 — Le résumé ne protège pas.** Avec le résumé 172.17.0.0/16, le backbone ne voit plus 172.17.40.0/24 (GUEST). Le trafic vers ce LAN est-il pour autant bloqué ? Que faudrait-il ?

**D4 — Métrique de résumé stable.** Pourquoi le livre conseille-t-il de fixer `cost` sur un résumé ? Construis un cas où la métrique du résumé de R3 change alors qu'un seul /24 de l'agence 1 tombe.

<details>
<summary>✅ Pistes</summary>

- **D1** : seul R2 annonce encore le résumé, avec la métrique 101 (lien de secours) : R4 l'atteint en 111. La convergence dépend du Dead (40 s) si la panne n'est pas vue directement. Le résumé de R2 reste annoncé tant qu'au moins un composant existe dans la zone 1.
- **D2** : sur **les deux** ABR de la zone 1 (R2 et R3) : `area 1 filter-list prefix … in`, avec une prefix-list qui refuse 172.18.20.0/24. Oublier l'un des deux laisse le préfixe entrer par l'autre.
- **D3** : non. Le résumé attire le trafic vers les ABR, qui ont la route précise et la suivent. Le résumé réduit la LSDB, il ne sécurise rien : il faudrait une ACL (ou un filtrage applicatif).
- **D4** : la métrique du résumé est la plus petite de ses composants. Si l'on supprime le composant le moins cher (par exemple en éteignant Lo1 de R1 dans un cas où les coûts des loopbacks diffèrent), elle augmente, et un nouveau LSA de type 3 inonde le backbone. Avec `cost`, la métrique ne bouge plus.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R4 e0/2 (vers R5) | `ospf.msg.lsupdate == 1 && ospf.lsa == 3` (ou `ospf.lsa.id`) | `clear ip ospf process` sur R5 | LSU de R5 contenant des LSA de type 3 : *Link State ID* (préfixe), *Advertising Router* (R5), masque, métrique. Compare avec `show ip ospf database summary` |
| W2 | R1 e0/1 puis R4 e0/2, pendant `shutdown` de R1 Lo2 | `ospf.lsa == 1` sur R1 e0/1 ; `ospf.lsa == 3 && ospf.lsa.age == 3600` sur R4 e0/2 | — | zone 1 : nouveau LSA de type 1 de R1 (séquence +1, un lien de moins) ; zone 0 : LSA de type 3 de 172.17.20.0 retiré (**âge 3600 = MaxAge**) — sauf si le résumé est actif : alors rien ne bouge en zone 0, c'est tout l'intérêt |
| W3 | R2 e0/1 (lien R2-R3) | `ospf.lsa == 2` | `clear ip ospf process` sur R3 | LSA de type 2 créé par le DR du lien (Link State ID = adresse du DR), liste des *Attached Router* |
| W4 | R5 e0/1 (vers R6) après le Lab 2.6 | `ospf.lsa == 3` | `clear ip ospf process` sur R5 | Dans les LSU vers la zone 2 : plus aucun LSA 172.17.x ; la filter-list agit à la **génération** des type 3, pas sur la RIB de R6 |

> **Procédure.** Un `clear ip ospf process` force la ré-inondation complète : lance la capture avant. Les champs de LSA se lisent dans *LS Update Packet → LSA-type N*. Ajoute la colonne `ospf.lsa.seqnum` pour suivre les régénérations (W2).

## 9. Exercices papier

**E1 — Qui voit quoi ?** Dans la topologie du lab (sans résumé ni filtre), indique pour R1, R4 et R6 quels LSA de types 1, 2 et 3 décrivent le LAN 172.18.10.0/24.

**E2 — Métrique de type 3.** ABR X a un coût de 25 vers un réseau de sa zone 5. Le routeur Y du backbone est à 15 de X. L'ABR Z est à 30 de Y, et sert la zone 6. Quelle métrique Z annonce-t-il en zone 6 ? Quelle métrique installe un routeur de zone 6 situé à 8 de Z ?

**E3 — Discontinuité.** Zones : A (zone 0) – B (zone 0 et 23) – C (zone 23 et 0) – D (zone 0). Les LAN de D sont-ils vus par A ? Pourquoi ? Deux corrections possibles ?

**E4 — Intra contre inter.** R1 atteint 10.4.4.0/24 par un chemin intra-zone de coût 111, ou par un chemin inter-zones de coût 21. Lequel est installé ? Et si les deux étaient inter-zones ?

**E5 — Plus petit résumé.** Résume 172.17.10.0/24, 172.17.20.0/24, 172.17.30.0/24 et 172.17.40.0/24 en un seul préfixe, le plus petit possible.

**E6 — Métrique du résumé.** Composants : 172.16.1.0/24 (32), 172.16.2.0/24 (45), 172.16.3.0/24 (16). Quelle métrique a le résumé, sans `cost` ? Et si 172.16.3.0/24 disparaît ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : R6 : LSA de type 1 de R6 (zone 2). R4 : LSA de type 3 de R5 (zone 0). R1 : LSA de type 3 de R2 et de R3 (zone 1). Aucun LSA de type 2 : le LAN est une loopback (stub).
- **E2** : Z annonce 15 + 30 + 25 = **70** ; le routeur de la zone 6 installe 70 + 8 = **78**. (X annonce 25 en zone 0, Z ajoute son coût vers X, soit 45.)
- **E3** : non. C reçoit les LAN de D en type 1 (zone 0 de droite) et crée des LSA de type 3 en zone 23. B les reçoit d'une zone non-backbone : il ne les relaie pas vers sa zone 0. Corrections : rendre la zone 0 contiguë (lien B-C en zone 0), ou un lien virtuel / tunnel GRE (hors programme).
- **E4** : l'intra-zone (111), toujours. Si les deux étaient inter-zones : le plus petit coût total (21).
- **E5** : 10 à 40 tiennent dans 0-63, soit **172.17.0.0/18**.
- **E6** : **16** (plus petit composant, comportement IOS XE). Si 172.16.3.0/24 disparaît : 32, et un nouveau LSA de type 3 est annoncé.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part03-routing/ch09-advanced-ospf solutions
python3 scripts/lab.py break part03-routing/ch09-advanced-ospf T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « L'agence 1 ne passe plus que par le lien de secours ; R1 n'a plus qu'un voisin. » | ⭐ |
| **T2** | « Le datacenter voit de nouveau tous les /24 de l'agence 1. » | ⭐⭐ |
| **T3** | « L'agence 2 voit de nouveau les réseaux de l'agence 1, alors que le filtre est toujours là. » | ⭐⭐ |
| **T4** | « Les LAN de l'agence 2 ont disparu de tout le réseau, sauf de R6. Le voisinage R5-R6 est pourtant FULL. » | ⭐⭐⭐ |
| **T5** | « Plus personne au siège n'atteint l'agence 2. Aucun voisinage n'a bougé. » | ⭐⭐ |
| **T6** | « Tout le trafic du siège vers l'agence 1 emprunte le lien de secours R2-R1. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : sur R3, le lien vers R1 a été placé en zone 0 : désaccord de zone avec R1 (zone 1). Correction : remettre `network 10.1.3.0 0.0.0.255 area 1`.
- **T2** : `area 1 range` a disparu de R3. R3 annonce les quatre /24, R2 le /16 : le plus long préfixe (via R3) l'emporte. Correction : remettre le résumé sur R3.
- **T3** : le filtre est appliqué `out` sur la zone 2 : il ne filtre que ce qui **sort** de la zone 2 (rien ne correspond). Correction : `area 2 filter-list prefix PL-AREA2-IN in`.
- **T4** : sur R6, les LAN ont été placés en zone 0. R6 se déclare ABR (une « zone 0 » isolée) et annonce ses LAN en LSA de type 3 dans la zone 2. R5 ne relaie pas un LSA de type 3 reçu d'une zone non-backbone, et ne l'utilise même pas (il a une adjacence active en zone 0). Correction : remettre `network 172.18.0.0 0.0.255.255 area 2`.
- **T5** : `area 2 range 172.18.0.0 255.255.0.0 not-advertise` sur R5 : tous les LAN de l'agence 2 restent dans la zone 2. Correction : supprimer cette ligne.
- **T6** : `area 1 range … cost 500` sur R3 : son résumé coûte 500, celui de R2 101. Correction : `area 1 range 172.17.0.0 255.255.0.0` sans `cost`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch09-advanced-ospf
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 9` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Qu'est-ce qu'un ABR, selon Cisco (RFC 3509) ?
2. Quels LSA restent dans leur zone ? Lequel la traverse ?
3. À quoi servent le numéro de séquence et l'âge d'un LSA ?
4. Quand un LSA de type 2 existe-t-il ?
5. Les trois règles de création des LSA de type 3 par un ABR ?
6. Pourquoi une zone 0 coupée en deux casse-t-elle le routage ?
7. Ordre de préférence des routes OSPF ?
8. Nombre de chemins ECMP par défaut, et commande pour le changer ?
9. Commande de résumé inter-zones ? Sur quel routeur ? Quelle métrique par défaut ?
10. Différence entre `area X range … not-advertise` et `area X filter-list prefix … in|out` ?

<details>
<summary>✅ Réponses</summary>

1. Un routeur qui a des interfaces dans la zone 0 et dans au moins une autre zone.
2. Types 1 et 2 : dans leur zone. Type 3 : créé par l'ABR pour les autres zones.
3. La séquence identifie la version la plus récente ; l'âge provoque un rafraîchissement à 1800 s et une purge à 3600 s.
4. Sur un segment multi-accès où un DR a été élu ; c'est le DR qui le crée.
5. Type 1 d'une zone → type 3 vers toutes les autres zones ; type 3 venu de la zone 0 → type 3 vers les zones non-backbone ; type 3 venu d'une zone non-backbone → aucun relais.
6. Les préfixes d'un morceau arrivent dans la zone intermédiaire en type 3 ; l'ABR suivant ne les relaie pas vers l'autre morceau.
7. Intra-zone, puis inter-zones (puis externes).
8. 4 ; `maximum-paths n` sous le processus.
9. `area <zone> range <réseau> <masque> [cost n]` sur l'ABR ; la plus petite métrique des composants.
10. `not-advertise` empêche le préfixe de sortir de sa zone d'origine, vers toutes les zones ; `filter-list` filtre la création des LSA de type 3 vers (`in`) ou depuis (`out`) une zone donnée, pour n'importe quel préfixe.
</details>

**Checklist** — je sais :

- [ ] configurer plusieurs zones et vérifier les ABR ;
- [ ] lire les LSA de types 1, 2 et 3 et recalculer une métrique inter-zones ;
- [ ] reconnaître et corriger un réseau discontigu ;
- [ ] prédire le chemin choisi (intra, inter, ECMP) ;
- [ ] résumer sur tous les ABR concernés ;
- [ ] filtrer avec `not-advertise` et `filter-list`.

## 13. Pour aller plus loin

- Les zones stub et NSSA, les LSA de types 4, 5 et 7 et les liens virtuels ne sont pas traités par le livre : ce workbook ne les couvre pas non plus.
- ➡️ [Chapitre 10 — OSPFv3](../ch10-ospfv3/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. « Multiple normal areas, summarization, filtering » : les trois mots de l'item 3.2.b. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch09-advanced-ospf initial` (adressage seul).

**Contexte.** NetCorp déploie OSPF multi-zones : zone 1 = agence 1, zone 2 = agence 2, zone 0 = siège/datacenter. Les tables du cœur doivent rester petites et stables, et l'agence 1 ne doit pas connaître le LAN serveurs.

**Exigences**

1. Zones conformes au tableau de la section 3 (RID 10.255.255.n, Lo0 dans la zone du routeur, en zone 0 pour les ABR). Activation **par interface**. LAN (Lo1-4 de R1, Lo1 de R4, Lo1/2/99 de R6) annoncés avec leur **/24** et sans Hello.
2. Le cœur (zone 0) ne doit voir l'agence 1 que sous la forme **172.17.0.0/16**, avec une métrique **fixe de 50** quel que soit l'état des LAN de R1.
3. Le cœur doit voir les LAN DATA et VOICE de l'agence 2 sous le **plus petit préfixe** qui les couvre tous deux, et **ne doit pas** voir le LAN de gestion 172.18.99.0/24.
4. L'agence 1 (R1) ne doit **pas** apprendre 172.16.30.0/24 (serveurs), mais doit apprendre tout le reste. Le cœur et l'agence 2 continuent de le voir.
5. **Prédiction écrite** : métrique de 172.17.0.0/16 dans la table de R6.
6. Tests : R6 Lo1 → R1 Lo1 réussit ; R1 Lo1 → 172.16.30.1 **échoue** ; R6 → 172.16.30.1 réussit.

**Contraintes**

- C1 : aucune instruction `network`.
- C2 : résumé et filtrage **uniquement** sur les ABR ; aucune ACL, aucune distribute-list.
- C3 : la solution de l'exigence 4 doit rester valable si l'on ajoutait un troisième ABR à la zone 1 (pense « où le filtre est-il défini ? »).

**Grille (10 points)** : zones, RID, passives, /24 (2) · résumé /16 à coût fixe sur les deux ABR (2) · résumé agence 2 juste et 99 masqué (2) · filtre agence 1 sur les deux ABR (2) · prédiction (1) · tests (1).

```bash
python3 scripts/lab.py check part03-routing/ch09-advanced-ospf --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! Exemple R2 (ABR 0/1) ; R3 identique avec ses interfaces
router ospf 1
 router-id 10.255.255.2
 passive-interface default
 no passive-interface Ethernet0/0          ! vers R1
 no passive-interface Ethernet0/1          ! vers R3
 no passive-interface Ethernet0/2          ! vers R4
 area 1 range 172.17.0.0 255.255.0.0 cost 50
 area 1 filter-list prefix PL-NO-SERVERS in
ip prefix-list PL-NO-SERVERS seq 5 deny 172.16.30.0/24
ip prefix-list PL-NO-SERVERS seq 10 permit 0.0.0.0/0 le 32
interface Loopback0
 ip ospf 1 area 0
interface Ethernet0/0
 ip ospf 1 area 1
interface Ethernet0/1
 ip ospf 1 area 0
interface Ethernet0/2
 ip ospf 1 area 0
! R1 : tout en zone 1, Lo1-4 en ip ospf network point-to-point (passives)
! R5 (ABR 0/2)
router ospf 1
 area 2 range 172.18.0.0 255.255.224.0        ! /19 : 172.18.0.0 - 172.18.31.255 couvre .10 et .20, pas .99
 area 2 range 172.18.99.0 255.255.255.0 not-advertise
```

- **Exigence 3** : 172.18.10.0/24 et 172.18.20.0/24 → bits communs jusqu'au /19 (10 = 0000**1**010, 20 = 000**1**0100 : le 4e bit diffère → 3 bits communs dans le 3e octet → /19). Le /16 est accepté par la grille seulement s'il est accompagné du `not-advertise` sur .99 ; le /19 ne l'exige pas mais l'énoncé demande explicitement que .99 ne sorte pas : avec le /19, .99 n'est couvert par aucun range et sortirait **tel quel** → le `not-advertise` reste nécessaire.
- **Exigence 4 / C3** : `area 1 filter-list prefix … in` sur **chaque** ABR de la zone 1 (R2 et R3). Un filtre sur un seul ABR laisse passer le LSA de l'autre. `area 0 … out` sur les ABR marcherait aussi ici mais filtrerait vers toute future zone 3 de ces ABR : la version `area 1 … in` est la réponse attendue.
- **Prédiction** : R2/R3 injectent 172.17.0.0/16 à 50 en zone 0. R5 : 10 (→R4) + 10 (R4→R2 ou R3) + 50 = 70 pour la zone 2. R6 : 10 + 70 = **80**.
- **Test 2** : R1 n'a pas de route vers 172.16.30.0/24 (ni de route par défaut) → `ping` échoue avec `.....` ; R4 lui, peut joindre R1 (le filtre ne concerne que la zone 1 en entrée). Asymétrie volontaire : c'est ce qu'un filtre de LSA produit.
</details>
