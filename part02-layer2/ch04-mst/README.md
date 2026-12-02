# Chapitre 4 — Multiple Spanning Tree Protocol

| | |
|---|---|
| 📖 **Livre** | Chapitre 4 « Multiple Spanning Tree Protocol » (p. 80-93) |
| 🎯 **Blueprint ENCOR v1.2** | 3.1.c « Configure and verify common STP protocols (RSTP, **MST**) » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 1 h · Labs ≈ 4 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 11 nœuds IOL ≈ 7 Go de RAM |
| ✅ **Prérequis** | Chapitres 2 et 3 |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Expliquer CST, PVST+ et MST, et pourquoi MST existe (passage à l'échelle).
- Configurer une **région** (nom, révision, mapping) et des **instances**, puis placer le root de chaque instance pour partager la charge.
- Lire `show spanning-tree mst …` et retrouver l'arbre de chaque instance.
- Reproduire et corriger les deux erreurs classiques du livre : un **VLAN dans l'IST** et un **élagage de trunk** dans une même instance.
- Faire cohabiter une région MST et un switch PVST+ : **frontière**, **PVST simulation**, *PVST_Inc*.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Multiple Spanning Tree Protocol (CST, PVST, MST, région) | 81-83 | Lab 1.1 · §4.1 |
| MST Instances (MSTIs) · IST | 83 | Lab 1.5 · §4.2 |
| MST Configuration | 84-85 | Lab 1.2, 1.3 |
| MST Verification | 85-87 | Lab 1.4, 1.6 |
| MST Tuning (coût, priorité par instance) | 87-89 | Lab 2.1 · Ticket T6 |
| VLAN Assignment to the IST | 89-90 | Lab 2.2 |
| Trunk Link Pruning | 90 | Lab 2.3 · Ticket T4 |
| MST Region Boundary · PVST simulation | 90-91 | Lab 2.4 · Ticket T5 |
| MST Region as the Root Bridge / Not a Root Bridge | 91-92 | Lab 2.4 |

## 3. La topologie

![Topologie du chapitre 4](lab/topology.svg)

On reprend le campus des chapitres 2 et 3, avec trois ajouts :

- les VLAN 30 (SERVERS), 40 (GUEST) et 99 (MGMT) ;
- des SVI de gestion `Vlan99` sur SW4, SW5 et SW6, pour tester la connectivité dans l'IST ;
- **SW6**, qui reste en `rapid-pvst` hors de la région, avec son poste PC5.

**État de départ** : tous les switchs en `rapid-pvst`, ports PC en PortFast, aucune priorité.

**Plan MST NetCorp**

| Instance | VLAN | Root | Secours |
|---|---|---|---|
| MST0 (IST) | tous les autres (1, 99…) | SW1 (0) | SW2 (4096) |
| MST1 | 10, 30 | SW2 (0) | SW3 (4096) |
| MST2 | 20, 40 | SW3 (0) | SW2 (4096) |

```bash
python3 scripts/lab.py build part02-layer2/ch04-mst --start
```

## 4. Les concepts en schémas

### 4.1 Combien d'arbres ?

```mermaid
flowchart LR
    subgraph CST["CST (802.1D)"]
        c1["1 arbre<br/>pour tous les VLAN"]
    end
    subgraph PVST["PVST+ / Rapid PVST+"]
        p1["1 arbre PAR VLAN<br/>(100 VLAN = 100 arbres)"]
    end
    subgraph MST["MST (802.1s)"]
        m0["IST (MST0)<br/>tous les ports, tous les BPDU"]
        m1["MSTI 1 : VLAN 10,30"]
        m2["MSTI 2 : VLAN 20,40"]
        m0 --- m1
        m0 --- m2
    end
    CST -- "pas de partage de charge" --> PVST
    PVST -- "charge CPU, BPDU par VLAN" --> MST
```

### 4.2 Ce qui fait une région

```mermaid
flowchart TD
    A["Switch A"] --> C{"Nom identique ?<br/>(sensible à la casse)"}
    C -- non --> B["Régions différentes<br/>→ ports de frontière"]
    C -- oui --> D{"Révision identique ?"}
    D -- non --> B
    D -- oui --> E{"Mapping VLAN → instance identique ?<br/>(comparé par un DIGEST, pas transmis en clair)"}
    E -- non --> B
    E -- oui --> F["Même région :<br/>IST + MSTI partagées"]
```

> Le mapping n'est **jamais annoncé** dans les BPDU. Seul un condensé (digest) est comparé. Une erreur de mapping ne se propage donc pas : elle **coupe** la région en deux.

### 4.3 Frontière avec PVST+ : les deux cas valides

| Cas | Condition | Comportement |
|---|---|---|
| **Région root** de tous les VLAN | La CIST est meilleure que tout ce qu'envoie PVST+, quel que soit le VLAN | La région envoie la même information IST pour chaque VLAN (PVST simulation). Le switch PVST+ bloque lui-même un de ses liens |
| **Région root d'aucun VLAN** | Le root du VLAN 1 est côté PVST+, et les autres VLAN sont cohérents avec lui | La frontière bloque ou transmet pour **tous** les VLAN à la fois : aucun partage de charge possible |
| ❌ Cas mixte | PVST+ est meilleur pour **certains** VLAN seulement | Échec de la *PVST simulation check* : le port de frontière passe en `*PVST_Inc` (root inconsistent) |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Point de départ (📖 Multiple Spanning Tree Protocol)

Sur SW1 : `show spanning-tree summary`. Combien d'instances STP tournent, et combien de BPDU par seconde SW1 envoie-t-il sur un trunk (Hello 2 s) ?

### Lab 1.2 — Définir la région (📖 MST Configuration)

Sur **SW1 à SW5** (pas SW6), configure d'abord la région, **puis** le mode :

```
spanning-tree mst configuration
 name NETCORP
 revision 1
 instance 1 vlan 10,30
 instance 2 vlan 20,40
 show pending          ! vérifie avant de quitter le sous-mode
 exit
spanning-tree mode mst
```

> 💡 Les modifications du sous-mode `mst configuration` ne s'appliquent **qu'en sortant** du sous-mode (`exit`/`end`), et `abort` les annule. En préparant la région avant de changer de mode, chaque switch rejoint directement la bonne région : on évite une série de reconvergences.

### Lab 1.3 — Placer les roots (📖 MST Configuration, étape 2)

```
SW1: spanning-tree mst 0 priority 0
SW2: spanning-tree mst 0 priority 4096
     spanning-tree mst 1 priority 0
     spanning-tree mst 2 priority 4096
SW3: spanning-tree mst 1 priority 4096
     spanning-tree mst 2 priority 0
```

### Lab 1.4 — Vérifier (📖 MST Verification)

| Commande | Ce que tu dois constater |
|---|---|
| `show spanning-tree mst configuration` | Nom, révision, et l'instance 0 qui contient « tout le reste » (1-9,11-19,…) |
| `show spanning-tree mst configuration digest` | Le **même** digest sur les 5 switchs |
| `show spanning-tree` | Des blocs `MST0`, `MST1`, `MST2`, et non plus des `VLAN00xx`. Priorité affichée = priorité + n° d'instance |
| `show spanning-tree mst` | Les VLAN mappés **à côté** de chaque instance |
| `show spanning-tree mst interface e0/0` | Une ligne par instance pour ce port, plus *Edge/Link type/Boundary* |

### Lab 1.5 — Prédire l'arbre de chaque instance (📖 MST Instances)

Avant tout `show`, remplis ce tableau pour **MST1** et **MST2** (coûts égaux à 2 000 000 par lien). SW4 a une MAC plus basse que SW5.

| Instance | Root | Root port de SW1 | de SW4 | de SW5 | Ports bloqués |
|---|---|---|---|---|---|
| MST1 | | | | | |
| MST2 | | | | | |

<details>
<summary>✅ Corrigé</summary>

| Instance | Root | Root port de SW1 | de SW4 | de SW5 | Ports bloqués |
|---|---|---|---|---|---|
| MST1 | SW2 | e0/0 | e0/0 | e0/0 (vers SW3 : à coût égal, le Bridge ID de SW3, en 4096, bat celui de SW4) | SW1 e0/1, SW5 e0/1, SW5 e0/2 |
| MST2 | SW3 | e0/1 | e0/0 (vers SW2, en 4096, plutôt que SW5) | e0/0 | SW1 e0/0, SW4 e0/1, SW4 e0/2 |

![MST1](img/mst1-solution.svg)
![MST2](img/mst2-solution.svg)

Le lien SW1-SW3 est bloqué pour MST1, le lien SW1-SW2 pour MST2, et les liens SW4-SW5 bloquent côté SW5 pour l'un et côté SW4 pour l'autre : c'est bien un **partage de charge**. Pour l'IST, l'arbre est celui du chapitre 2 : SW3 e0/1, SW5 e0/1 et SW5 e0/2 bloqués.
</details>

### Lab 1.6 — La frontière avec SW6 (📖 MST Region Boundary)

1. `show spanning-tree mst interface e1/1` sur SW4 et SW5 : que vaut le champ *Boundary* ? Et le type, dans `show spanning-tree mst 0` ?
2. Sur SW6 : `show spanning-tree vlan 10` et `vlan 20`. Quel est le root ? Lequel de ses deux uplinks bloque-t-il ?
3. ❓ Pourquoi SW6 voit-il **le même** root pour tous ses VLAN ?

Validation : `python3 scripts/lab.py check part02-layer2/ch04-mst --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Réglage par instance (📖 MST Tuning)

1. Dans **MST0 uniquement**, fais en sorte que le port bloqué du segment SW2-SW3 passe côté SW2, avec un coût d'instance sur une seule interface.
2. Dans **MST1 uniquement**, si le lien SW3-SW5 tombe, SW5 doit utiliser e0/2 vers SW4 plutôt que e0/1. Configure-le à l'avance, du bon côté.
3. Vérifie que MST2 n'a pas bougé, puis annule les deux réglages.

### Lab 2.2 — Le piège de l'IST (📖 VLAN Assignment to the IST)

**Mise en scène**, inspirée de la figure 4-5 du livre :

1. Coupe SW3-SW5 (des deux côtés).
2. Transforme les deux liens SW4-SW5 en **ports d'accès** : e0/1 en VLAN 10 (MST1) et e0/2 en VLAN 99 (IST), des deux côtés.
3. Ping de SW4 (172.16.99.104) vers SW5 (172.16.99.105) : **échec** ! Pourtant un lien direct en VLAN 99 existe.
4. Explique avec `show spanning-tree mst 0` sur SW5 : quel port l'IST a-t-il bloqué, et pourquoi ?
5. Propose **deux** corrections (celles du livre), applique-en une, et vérifie.
6. Remets les trunks et le lien SW3-SW5.

<details>
<summary>✅ Explication</summary>

L'IST tourne sur **tous** les ports, quel que soit le VLAN d'accès. SW5 doit choisir son root port IST entre e0/1 et e0/2, et c'est le Port ID de l'émetteur (SW4 e0/1 < e0/2) qui tranche : **e0/1** devient root port, **e0/2 est bloqué dans l'IST**. Or e0/2 est justement le seul lien qui transporte le VLAN 99… qui appartient à l'IST.

Corrections : 1) mettre le VLAN 99 dans une MSTI dont la topologie suit les liens qui le portent ; 2) porter les VLAN de l'IST sur **tous** les liens inter-switchs (des trunks partout), ce qui est la bonne pratique.
</details>

### Lab 2.3 — Le piège de l'élagage (📖 Trunk Link Pruning)

1. Sur SW2 e0/2 **et** SW4 e0/0, retire le VLAN 10 du trunk (`allowed vlan remove 10`).
2. Ping PC1 → PC2 (VLAN 10) et PC1 → … dans le VLAN 30 (crée une SVI 30 sur SW4 et SW5 si tu veux tester). Que constates-tu ?
3. Pourquoi l'arbre de MST1 ne s'est-il pas adapté ?
4. Règle à retenir, puis restauration.

<details>
<summary>✅ Explication</summary>

Les BPDU MST ne voyagent pas par VLAN mais dans l'IST, sur tous les trunks. MST1 considère donc toujours SW4 e0/0 comme son root port. Le VLAN 10 n'y passe plus, et les autres ports de SW4 sont bloqués dans MST1 : SW4 est **isolé pour le VLAN 10**, alors que le VLAN 30, de la même instance, fonctionne. Règle : **on n'élague pas un VLAN** d'un lien utilisé par son instance. Pour déplacer du trafic, on agit sur le coût ou la priorité **de l'instance**, et l'on traite ensemble tous les VLAN d'une même instance.
</details>

### Lab 2.4 — Frontière de région et PVST simulation (📖 Region as the Root / Not a Root)

1. **Cas valide 1 (état actuel)** : la région est root de tout. Note qui bloque côté SW6.
2. **Cas invalide** : sur SW1, `no spanning-tree mst 0 priority` (SW2, en 4096, devient root de l'IST). Sur SW6, `spanning-tree vlan 20 priority 0`. Observe `%SPANTREE-2-PVSTSIM_FAIL`, `*PVST_Inc` et `show spanning-tree inconsistentports` sur SW4 et SW5. PC5 joint-il encore PC1 ?
3. **Cas valide 2** : sur SW6, `spanning-tree vlan 1-4094 priority 0`. SW6 devient root de **tous** les VLAN. Si les ports passent malgré tout en `*PVST_Inc`, compare le root reçu pour le VLAN 1 et pour les autres VLAN : la règle exige que les autres VLAN soient **au moins aussi bons** que le VLAN 1. Trouve un réglage qui la respecte. Que deviennent les ports de frontière de SW4 et SW5 ? Quel switch de la région devient *CIST regional root* (`show spanning-tree mst 0`) ?
4. Remets SW6 par défaut et SW1 en priorité 0.

### Lab 2.5 — Casser la région (📖 MST Region Boundary)

1. Sur SW5, passe la révision à 2. Que deviennent les ports SW5 ↔ SW3 et SW5 ↔ SW4 ? Les arbres de MST1 et MST2 incluent-ils encore SW5 ?
2. Remets la révision 1. Recommence en changeant seulement la **casse** du nom (`Netcorp`).

Validation : `python3 scripts/lab.py check part02-layer2/ch04-mst --level 2`

## 7. Niveau 3 — défis

**D1 — Mapping évolutif.** NetCorp prévoit des VLAN 11-19 (données), 21-29 (voix) et 31-39 (serveurs). Propose un mapping qui ne demandera **aucune** modification de région quand ces VLAN seront créés, et justifie-le.

**D2 — Migration sans coupure.** Écris le plan de migration d'un campus de 50 switchs en rapid-pvst vers MST : ordre des switchs, moment où l'on configure la région, risques pendant la transition, retour arrière.

**D3 — Panne de SW2.** Sans lab : SW2 s'arrête. Donne pour **MST1** le nouveau root et les nouveaux ports bloqués. Vérifie ensuite (*Stop node* sur SW2).

**D4 — Pourquoi un digest ?** Pourquoi le mapping n'est-il pas propagé comme VTP propage les VLAN ? Quel avantage, quel inconvénient ?

<details>
<summary>✅ Pistes</summary>

- **D1** : mapper des **plages entières** dès le départ (`instance 1 vlan 10-19,30-39` et `instance 2 vlan 20-29,40-49`). Un VLAN mappé n'a pas besoin d'exister, et créer un VLAN plus tard ne touche pas à la région, ni au digest, ni aux reconvergences.
- **D2** : 1) préparer la région (nom, révision, mapping) sur **tous** les switchs sans changer de mode : c'est sans effet tant qu'on reste en PVST+ ; 2) basculer en `mode mst` en commençant par le cœur et la distribution, et s'assurer que le root de l'IST est dans la région dès le début (cas « région root ») ; 3) descendre vers l'accès par petits lots ; 4) retour arrière : `spanning-tree mode rapid-pvst` sur le lot en cours.
- **D3** : SW3 (4096) devient root de MST1. SW1 passe par e0/1, et SW4 par SW5 (e0/1 : coût égal, puis Port ID de l'émetteur SW5). Il reste 3 liens inter-switchs pour 4 switchs : la topologie est déjà un arbre et rien n'est bloqué, sauf le second lien parallèle SW4-SW5 (SW4 e0/2).
- **D4** : un digest évite qu'un switch mal configuré **impose** son mapping à tout le campus. C'est le danger de VTP, vu au chapitre 5. L'inconvénient : il faut configurer chaque switch à l'identique (automatisation recommandée, chapitres 28-29).
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW2 e0/0 (dans la région) | `stp.version == 3` | attendre 10 s | **Un seul** BPDU MST toutes les 2 s, quel que soit le nombre de VLAN. Le *MST Extension* contient le *Configuration Name*, la *Revision*, le **Digest**, puis un enregistrement **M-record** par MSTI (root, coût interne, priorité du pont, *remaining hops*) |
| W2 | SW4 e1/1 (frontière) | `stp` puis `eth.dst == 01:00:0c:cc:cc:cd` | — | Côté région : le BPDU MST (non étiqueté, adresse IEEE) **et** des BPDU PVST+ simulés (un par VLAN, étiquetés, vers `01:00:0c:cc:cc:cd`) qui répètent tous le même root (CIST). Côté SW6 : des BPDU RSTP/PVST+ ordinaires |
| W3 | SW2 e0/0 pendant le Lab 2.5 | `stp.version == 3` + colonne `mstp.config_digest` (ou lecture du champ *MST Config digest*) | révision 2 sur SW5 | Le digest annoncé par SW5 change dès que sa révision ou son nom change ; SW2 continue d'annoncer l'ancien : deux régions |
| W4 | SW5 e0/1 pendant le Lab 2.2 | `stp.version == 3` | ports d'accès VLAN 10 et 99 | Des BPDU MST circulent sur un **port d'accès** : l'IST tourne partout, c'est la clé du piège de l'IST |

> **Procédure.** Même méthode qu'aux chapitres 2 et 3. Dans le BPDU MST, déplie *MST Extension* → *MSTID n* pour lire chaque M-record ; compare les coûts internes avec `show spanning-tree mst N` sur le switch récepteur.

## 9. Exercices papier

**E1 — Instances.** Un campus a 200 VLAN, découpés en 3 groupes de trafic. Combien d'instances STP calcule chaque switch avec PVST+ ? Avec MST bien conçu ?

**E2 — Priorité affichée.** `spanning-tree mst 2 priority 4096` : quelle priorité affiche `show spanning-tree` pour MST2 ?

**E3 — Mapping.** `instance 1 vlan 10,20` et `instance 2 vlan 99`. Que contient l'instance 0 ? Le VLAN 30, s'il est créé plus tard, ira dans quelle instance ?

**E4 — Même région ?** SW-A : `NETCORP`, révision 3, `instance 1 vlan 10-20`. SW-B : `NETCORP`, révision 3, `instance 1 vlan 10-19,20`. SW-C : `netcorp`, révision 3, même mapping que A. Qui est dans la même région ?

**E5 — Frontière.** Une région MST (root de l'IST en priorité 24576) est reliée à un switch PVST+ dont le VLAN 1 est en 32768 et le VLAN 50 en 8192. Que se passe-t-il, et pourquoi ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : PVST+ : 200 arbres. MST : 3 MSTI + l'IST = 4.
- **E2** : 4096 + 2 = **4098**.
- **E3** : tous les VLAN sauf 10, 20 et 99, soit `1-9,11-19,21-98,100-4094`. Le VLAN 30 ira donc dans l'**instance 0**.
- **E4** : A et B sont dans la même région : `10-19,20` et `10-20` désignent le même ensemble, donc le même digest. C est dans une autre région, car le nom est sensible à la casse.
- **E5** : la région est meilleure pour le VLAN 1 (24576 < 32768) mais moins bonne pour le VLAN 50 (8192 < 24576). C'est le cas mixte : la *PVST simulation check* échoue, et le port de frontière passe en `*PVST_Inc`. Il faut que PVST+ soit soit moins bon pour **tous** les VLAN, soit meilleur pour tous, de façon cohérente avec le VLAN 1.
</details>

## 10. Tickets de dépannage

État de départ : **solution du chapitre 4**.

```bash
python3 scripts/lab.py push  part02-layer2/ch04-mst solutions
python3 scripts/lab.py break part02-layer2/ch04-mst T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Après une maintenance sur SW5, ses liens vers SW3 et SW4 sont marqués comme frontière de région. » | ⭐ |
| **T2** | « SW3 n'est plus root de MST2, et la configuration MST "a l'air" identique partout. » | ⭐⭐ |
| **T3** | « On a ajouté le VLAN invités (40) à "la bonne instance" sur SW4 : depuis, SW4 semble ne plus faire partie de la région. » | ⭐⭐ |
| **T4** | « PC1 ne joint plus PC2 (VLAN 10), alors que le VLAN 30, de la même instance, fonctionne. » | ⭐⭐ |
| **T5** | « PC5 (derrière SW6) est isolé. Les logs de SW4 et SW5 mentionnent PVSTSIM. » | ⭐⭐⭐ |
| **T6** | « Les VLAN 10 et 30 passent maintenant par SW3 et non plus par SW2. » | ⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : révision 2 sur SW5. Diagnostic : `show spanning-tree mst configuration` et le digest. Correction : `revision 1`.
- **T2** : SW3 a pour nom `Netcorp`, sensible à la casse : SW3 forme sa propre région. Correction : `name NETCORP`.
- **T3** : sur SW4, `instance 1 vlan 10,30,40` a **déplacé** le VLAN 40 de MST2 vers MST1. Le mapping, donc le digest, diffère. Correction : `instance 1 vlan 10,30` (ou `no instance 1 vlan 40`) et `instance 2 vlan 20,40`.
- **T4** : le VLAN 10 a été élagué de SW2 e0/2, alors que MST1 utilise ce lien (Lab 2.3). Correction : `allowed vlan add 10`.
- **T5** : SW1 n'a plus sa priorité 0 (l'IST a pour root SW2, en 4096), et SW6 est en priorité 0 pour le VLAN 20 : SW6 est meilleur pour le VLAN 20 seulement, d'où l'échec de la PVST simulation et des ports `*PVST_Inc`. Correction : retirer la priorité de SW6 et remettre SW1 en 0.
- **T6** : SW2 a été passé en priorité 61440 pour MST1, et SW3 (4096) devient root. Correction : `spanning-tree mst 1 priority 0` sur SW2.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part02-layer2/ch04-mst
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 4` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Que signifient CST, IST, CIST et MSTI ?
2. Les trois paramètres qui définissent une région ?
3. Le root de l'IST annonce-t-il le mapping VLAN → instance ?
4. Où va un VLAN non mappé ?
5. Combien d'instances un switch Catalyst gère-t-il au minimum, d'après le livre ?
6. Commande pour régler le coût d'un port dans l'instance 2 ?
7. Pourquoi ne faut-il pas élaguer un VLAN sur un lien utilisé par son instance ?
8. Qu'est-ce que la PVST simulation ?
9. Quel VLAN PVST+ la frontière associe-t-elle à l'IST ?
10. Dans quel cas un port de frontière passe-t-il en *PVST_Inc* ?

<details>
<summary>✅ Réponses</summary>

1. CST : un arbre unique (802.1D). IST : l'instance 0 d'une région. CIST : l'arbre commun qui relie les régions et les ponts STP/RSTP. MSTI : les instances 1 et suivantes.
2. Le nom (sensible à la casse), la révision et le mapping VLAN → instance.
3. Non. Seul un digest du mapping est comparé : chaque switch doit être configuré à l'identique, révision comprise (elle n'a rien de local).
4. Dans l'instance 0 (IST).
5. Au moins 16 : l'IST plus les instances 1 à 15.
6. `spanning-tree mst 2 cost <coût>` sur l'interface.
7. Les BPDU, donc la topologie de l'instance, ne dépendent pas des VLAN autorisés : un VLAN élagué sur un lien forwarding de son instance est coupé.
8. Le mécanisme qui envoie aux voisins PVST+ un BPDU par VLAN, construit à partir de l'IST.
9. Le VLAN 1.
10. Quand le côté PVST+ annonce un root meilleur pour **certains** VLAN seulement (cas mixte).
</details>

**Checklist** — je sais :

- [ ] configurer une région et des instances, et vérifier la configuration et le digest ;
- [ ] placer un root par instance et prédire chaque arbre ;
- [ ] reconnaître et corriger les erreurs IST et élagage ;
- [ ] expliquer les cas valides et invalides de la frontière avec PVST+.

## 13. Pour aller plus loin

- MST et VTP v3 : VTP v3 sait propager la configuration MST (*Feature MST* dans `show vtp status`), un sujet abordé au chapitre 5.
- ➡️ [Chapitre 5 — VLAN Trunks and EtherChannel Bundles](../ch05-trunks-etherchannel/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. L'énoncé impose un plan **différent** de celui du niveau 1 : ne recopie pas la solution, applique la méthode. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part02-layer2/ch04-mst initial` (rapid-pvst partout, VLAN 10/20/30/40/99, SVI de gestion sur SW4-SW5-SW6).

**Contexte.** NetCorp migre le campus (SW1 à SW5) en MST. SW6 est un switch d'un prestataire qui **reste en Rapid PVST+** et ne doit subir aucune incohérence. Le plan d'adressage VLAN prévoit des créations futures : 11-19 (données), 21-29 (voix), 31-39 (serveurs), 41-49 (invités).

**Exigences**

1. Région `NETCORP-HQ`, révision **10**, sur SW1 à SW5. Mapping : instance 1 = VLAN de données et de voix, instance 2 = VLAN serveurs et invités, en tenant compte des plages **futures** sans qu'aucune modification de région ne soit nécessaire plus tard.
2. Le VLAN de gestion 99 doit être placé de sorte que la connectivité SW4 ↔ SW5 en VLAN 99 **ne dépende jamais** du piège de l'IST : mets-le dans l'instance 1.
3. Roots : instance 1 → SW1 (priorité **4096**) avec SW2 en secours (**8192**) ; instance 2 → SW2 (**4096**) avec SW1 en secours (**8192**) ; IST → SW1 (**4096**).
4. Aucun port de SW4, SW5 ou SW6 ne doit être incohérent (*PVST_Inc*), et SW6 doit voir le **même root** pour les VLAN 10, 20, 30 et 40.
5. **Prédiction écrite** avant vérification : dans l'instance 2, quels ports internes de la région sont bloqués ? (SW4 a une MAC plus basse que SW5.)
6. PC1 ↔ PC2, PC3 ↔ PC4, PC5 ↔ PC1 et SW4 ↔ SW5 (172.16.99.104 ↔ .105) doivent fonctionner.

**Contraintes**

- C1 : prépare la région **avant** de changer de mode sur chaque switch ; utilise `show pending` avant de sortir du sous-mode.
- C2 : aucune commande sur SW6.
- C3 : aucune modification des trunks (pas d'`allowed vlan`).

**Grille (10 points)** : région identique sur 5 switchs, nom/révision exacts (2) · mapping avec plages futures (2) · VLAN 99 dans l'instance 1 (1) · roots et secours (2) · aucun port incohérent, SW6 cohérent (1) · prédiction (1) · connectivité (1).

```bash
python3 scripts/lab.py check part02-layer2/ch04-mst --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! SW1 à SW5, dans cet ordre : région puis mode
spanning-tree mst configuration
 name NETCORP-HQ
 revision 10
 instance 1 vlan 10-29,99
 instance 2 vlan 30-49
 show pending
 exit
spanning-tree mode mst
! SW1
spanning-tree mst 0 priority 4096
spanning-tree mst 1 priority 4096
spanning-tree mst 2 priority 8192
! SW2
spanning-tree mst 1 priority 8192
spanning-tree mst 2 priority 4096
```

- **Mapping** : `10-29` couvre 10, 20 et les futurs 11-19 / 21-29 ; `30-49` couvre 30, 40 et 31-39 / 41-49. Le digest ne bougera pas quand les VLAN seront créés (défi D1 du chapitre).
- **VLAN 99 dans l'instance 1** : l'arbre de MST1 est celui qu'empruntent les VLAN de données, présents sur tous les trunks ; le VLAN 99 le suit. Le laisser dans l'IST n'est pas faux ici (tous les liens sont des trunks), mais l'énoncé l'exige : lis les exigences, pas tes habitudes.
- **Prédiction instance 2** (root SW2, SW1 en 8192) : SW1, SW3 et SW4 sont tous à 2 000 000 de SW2 (liens directs). Segment SW1-SW3 : coûts égaux, **Bridge ID** : SW1 (8192) bat SW3 (32768) → **SW3 e0/0 bloqué**. SW5 : via SW3 (2 000 000 + 2 000 000) ou via SW4 (2 000 000 + 2 000 000), égalité ; Bridge ID de l'émetteur, priorités égales (32768), donc la **MAC** : avec les MAC de `lab.py` (SW3 < SW4), root port = e0/0 vers SW3, et **SW5 e0/1 et e0/2 bloqués**. Si chez toi SW4 < SW3, le root port est e0/1 (Port ID 128.2 < 128.3 de SW4) et ce sont **SW5 e0/0 et e0/2** qui bloquent ; le `check` accepte les deux, mais ta justification doit citer le bon critère à chaque étape.
- **SW6** : la région est root de tout (SW1 en 4096 pour l'IST, SW6 en 32768) → cas valide 1, aucun *PVST_Inc*. `show spanning-tree root` sur SW6 : même adresse (SW1) pour tous les VLAN.
- Pièges : taper `spanning-tree mode mst` avant la région (chaque switch forme sa propre région, reconvergences en série) ; oublier `exit` du sous-mode ; `instance 1 vlan 10,20,99` sans les plages (fonctionne aujourd'hui, mais la grille retire 2 points).
</details>
