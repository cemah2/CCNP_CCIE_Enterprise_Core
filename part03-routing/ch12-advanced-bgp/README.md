# Chapitre 12 — Advanced BGP

| | |
|---|---|
| 📖 **Livre** | Chapitre 12 « Advanced BGP » (p. 288-332) |
| 🎯 **Blueprint ENCOR v1.2** | 3.2.c « Configure and verify eBGP between directly connected neighbors (**best path selection algorithm** and neighbor relationships) » · 3.2.d (policy-based routing, déjà vu au ch. 6) |
| 🏷️ **Tags** | 🎯 sélection du meilleur chemin, filtrage · 📘 communautés, AIGP |
| ⏱️ **Durée** | Lecture ≈ 4 h · Labs ≈ 7 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 5 routeurs IOL ≈ 2,5 Go de RAM |
| ✅ **Prérequis** | Chapitre 11 |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Choisir un scénario de multihoming, et empêcher NetCorp de devenir un AS de transit.
- Sélectionner des routes avec des ACL (standard, étendues pour BGP), des prefix-lists (`ge`, `le`), des regex d'AS_PATH et des listes de communautés.
- Écrire et lire des route-maps (séquences, `match` en ET/OU, `set`, refus implicite, `continue`).
- Filtrer par voisin (distribute-list, prefix-list, filter-list, route-map) et rafraîchir les sessions sans les couper.
- Utiliser les communautés bien connues et privées.
- Dérouler l'algorithme du meilleur chemin, et piloter le trafic sortant (weight, local preference) et entrant (plus long préfixe, AS_PATH prepend).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| BGP Multihoming · Resiliency in Service Providers (4 scénarios) | 291-292 | Lab 1.1 · Ex. E7 |
| Internet Transit Routing · Branch Transit Routing | 292-295 | Lab 1.2 · Ticket T2 |
| Access Control Lists · Standard · Extended · BGP Network Selection | 295-296 | Lab 1.4 · Ex. E2 |
| Prefix Matching · Prefix Lists · IPv6 Prefix Lists | 297-300 | Lab 1.3 · Ex. E1 · Tickets T3, T6 |
| Regular Expressions | 300-301 | Lab 1.2 · Ex. E3 · Défi D3 |
| Route Maps (matching, ET/OU, complex matching, set, `continue`) | 301-306 | Lab 2.1 · Ex. E4 · Défi D1 · Ticket T4 |
| BGP Route Filtering (distribute-list, prefix-list, AS_Path ACL, route-maps) | 306-313 | Lab 1.2 à 1.4, 2.1 · Ticket T6 |
| Clearing BGP Connections (hard, soft, route refresh) | 313 | Lab 1.5 · W3 |
| BGP Communities · Well-Known · Enabling · Matching · Setting | 313-318 | Lab 2.2, 2.5 · Ex. E6 · Ticket T5 |
| Routing Path Selection Using Longest Match | 319-320 | Lab 1.3, 2.4 · Défi D4 |
| BGP Best Path Overview · Weight · Local Preference | 320-323 | Lab 2.1, 2.3 · Ticket T1 |
| Locally Originated · AIGP · Shortest AS Path · Origin · MED | 323-327 | Lab 2.4 · **Lab 2.7** (origine, MED, `always-compare-med`) · Défi D2 · Ex. E5 |
| eBGP over iBGP · Lowest IGP Metric · Oldest eBGP · Router ID · Cluster List · Neighbor Address | 327-329 | Lab 2.6 · Ex. E5 |

## 3. La topologie

![Topologie du chapitre 12](lab/topology.svg)

| Équipement | AS | Rôle | Configuration de départ |
|---|---|---|---|
| R1 | 65001 | NetCorp, sortie FAI 1 (principale) | adressage seulement |
| R2 | 65001 | NetCorp, sortie FAI 2 (secours) | adressage seulement |
| R3 | 64501 | FAI 1 : annonce 192.0.2.0/24 ; marque ses routes vers NetCorp (64501:100 = ses réseaux, 64501:300 = le reste) | **fournie prête** |
| R4 | 64502 | FAI 2 : annonce 100.64.4.0/24 | **fournie prête** |
| R5 | 64503 | « Internet » : 198.51.100.0/24 et 203.0.113.0/24 | **fournie prête** |

Plan d'annonces voulu par NetCorp :

| Préfixe | Vers FAI 1 (R1) | Vers FAI 2 (R2) |
|---|---|---|
| 172.16.0.0/16 (agrégat) | ✅ | ✅ (AS_PATH rallongé) |
| 172.16.10.0/24 (DATA, sur R1) | ✅ | ❌ |
| 172.16.20.0/24 (VOICE, sur R2) | ❌ | ✅ |
| 172.16.30.0/24 (SERVERS, sur R1) | ✅ avec NO_EXPORT | ❌ |
| Routes des FAI et d'Internet | ❌ (pas de transit) | ❌ |

```bash
python3 scripts/lab.py build part03-routing/ch12-advanced-bgp --start
```

## 4. Les concepts en schémas

### 4.1 Les quatre scénarios de multihoming

```mermaid
flowchart LR
    subgraph S1["1 : un FAI, un lien"]
        a1["R1"] --- b1["FAI 1"]
    end
    subgraph S2["2 : un FAI, deux routeurs FAI"]
        a2["R1"] --- b2["FAI 1 (R3)"]
        a2 --- c2["FAI 1 (R4)"]
    end
    subgraph S3["3 : deux FAI, un routeur"]
        a3["R1"] --- b3["FAI 1"]
        a3 --- c3["FAI 2"]
    end
    subgraph S4["4 : deux FAI, deux routeurs (ce lab)"]
        a4["R1"] --- b4["FAI 1"]
        d4["R2"] --- c4["FAI 2"]
        a4 ---|iBGP| d4
    end
```

Seul le scénario 4 survit à la panne d'un routeur, d'un lien **et** d'un FAI.

### 4.2 Évaluer une route-map

```mermaid
flowchart TD
    A["Préfixe"] --> B["Séquence suivante (ordre croissant)"]
    B --> C{"Tous les match<br/>de la séquence vrais ?<br/>(ET entre lignes, OU dans une ligne)"}
    C -- non --> B
    C -- oui --> D{"permit ou deny ?"}
    D -- deny --> X["Rejeté"]
    D -- permit --> E["set … puis fin<br/>(sauf continue)"]
    B -- "plus de séquence" --> Y["Refus implicite"]
```

Une séquence sans `match` correspond à tout. Un `deny` **dans** l'ACL ou la prefix-list appelée signifie seulement « ne correspond pas à cette séquence ».

### 4.3 L'algorithme du meilleur chemin

```mermaid
flowchart TD
    W["1. Weight le plus haut (local, Cisco)"] --> L["2. Local preference la plus haute (dans l'AS)"]
    L --> O["3. Origine locale (network > aggregate > appris)"]
    O --> G["4. AIGP le plus bas"]
    G --> P["5. AS_PATH le plus court"]
    P --> R["6. Origine : IGP > EGP > incomplete"]
    R --> M["7. MED la plus basse (même AS voisin)"]
    M --> E["8. eBGP > iBGP"]
    E --> I["9. Métrique IGP la plus basse vers le next-hop"]
    I --> A["10. Session eBGP la plus ancienne"]
    A --> D["11. Router-id le plus bas"]
    D --> C["12. Cluster list la plus courte"]
    C --> N["13. Adresse de voisin la plus basse"]
```

Moyen mnémotechnique courant : **W**e **L**ove **O**ranges **A**s **O**ranges **M**ean **P**ure **R**efreshment (Weight, LP, Originate, AS_PATH, Origin, MED, Paths eBGP, Router-id), en n'oubliant pas AIGP et la métrique IGP.

### 4.4 Piloter le trafic

| Sens | Outil | Où le configurer | Portée |
|---|---|---|---|
| Sortant, un routeur | Weight | entrant, sur ce routeur | ce routeur |
| Sortant, tout l'AS | Local preference | entrant, sur les bordures | tout l'AS (iBGP) |
| Entrant | Plus long préfixe | annonces sortantes | déterministe, quelles que soient les politiques des FAI |
| Entrant | AS_PATH prepend | sortant, vers le FAI de secours | dépend des politiques des autres AS |
| Entrant, deux liens vers le même AS | MED | sortant | uniquement entre chemins du même AS voisin |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Multihoming et iBGP (📖 BGP Multihoming)

1. R1 : `router bgp 65001`, `bgp router-id 10.255.255.1`, voisins 10.1.2.2 (iBGP) et 10.1.3.3 (AS 64501). R2 : voisins 10.1.2.1 (iBGP) et 10.2.4.4 (AS 64502). R1 annonce 172.16.10.0/24 et 172.16.30.0/24, R2 annonce 172.16.20.0/24.
2. Sur R2 : `show bgp ipv4 unicast 192.0.2.0/24`. Next-hop ? Est-il joignable ? Pourquoi la route n'est-elle pas « best » ?
3. Ajoute `neighbor 10.1.2.2 next-hop-self` sur R1 (et `neighbor 10.1.2.1 next-hop-self` sur R2). Refais l'observation.
4. Quel chemin R1 et R2 prennent-ils chacun vers 198.51.100.0/24 ? Quelle étape de l'algorithme l'explique ?

### Lab 1.2 — Le piège du transit (📖 Internet Transit Routing, Regex, AS_Path ACL)

1. Sur R3 : `show bgp ipv4 unicast neighbors 10.1.3.1 routes`. Que lui annonce NetCorp ? Repère 100.64.4.0/24 et son AS_PATH. Qu'est-ce que cela signifie pour le FAI 1 ?
2. Entraîne-toi aux regex sur R1 (`show bgp ipv4 unicast regexp …`) : `^$`, `^64501_`, `_64502$`, `^64501_64503_`, `_6450[23]_`. Décris ce que sélectionne chacune.
3. Applique la règle « n'annoncer que ce qui vient de NetCorp » sur les deux bordures :
   ```
   ip as-path access-list 1 permit ^$
   router bgp 65001
    address-family ipv4
     neighbor 10.1.3.3 filter-list 1 out
   ```
4. Pourquoi ne fallait-il pas utiliser `^65001$` ?

### Lab 1.3 — Annonces sélectives et plus long préfixe (📖 Prefix Lists, Longest Match)

1. Sur R1 et R2 : `aggregate-address 172.16.0.0 255.255.0.0` (sans `summary-only`).
2. Crée `PL-NETCORP-ISP1` (172.16.0.0/16 et 172.16.10.0/24) et `PL-NETCORP-ISP2` (172.16.0.0/16 et 172.16.20.0/24), puis applique-les : `neighbor 10.1.3.3 prefix-list PL-NETCORP-ISP1 out` (et l'équivalent sur R2).
3. Les filter-list et prefix-list cohabitent-elles sur le même voisin, dans le même sens ?
4. Sur R5 : par quel FAI arrive le trafic vers 172.16.10.1 ? Vers 172.16.20.1 ? Pourquoi les politiques des FAI ne peuvent-elles pas changer ce résultat ?

### Lab 1.4 — ACL étendue et distribute-list (📖 BGP Network Selection, Distribute List)

1. Écris une ACL étendue qui ne laisse passer **que les /24 compris dans 100.64.0.0/16** (rappel : la source = le réseau, la destination = le masque).
2. Applique-la sur R2 : `neighbor 10.2.4.4 distribute-list <ACL> in`, puis `clear bgp ipv4 unicast 10.2.4.4 soft in`. Que reste-t-il dans la table BGP de R2 venant du FAI 2 ?
3. Essaie d'ajouter `neighbor 10.2.4.4 prefix-list … in`. Que répond IOS ?
4. Supprime la distribute-list.

### Lab 1.5 — Rafraîchir sans couper (📖 Clearing BGP Connections)

1. `show bgp ipv4 unicast neighbors 10.1.3.3 | include Route refresh` : la capacité est-elle négociée ?
2. Compare l'effet de `clear bgp ipv4 unicast 10.1.3.3` et de `clear bgp ipv4 unicast 10.1.3.3 soft out` (compteurs Up/Down du `summary`, logs).

Validation : `python3 scripts/lab.py check part03-routing/ch12-advanced-bgp --level 1`

## 6. Lab niveau 2 — autonome

> Après chaque modification de politique : `clear bgp ipv4 unicast * soft` sur le routeur concerné.

### Lab 2.1 — Local preference et route-maps (📖 Route Maps, Local Preference)

Objectif : tout NetCorp sort par le FAI 1.

1. Sur R1 : `route-map ISP1-IN permit 30` avec `set local-preference 200`, appliquée en entrée sur 10.1.3.3. Que choisit R2 pour 198.51.100.0/24, et pourquoi le critère « eBGP > iBGP » ne joue-t-il pas ?
2. Effet de bord : par où R1 et R2 joignent-ils maintenant 100.64.4.0/24 (réseau du FAI 2) ? Est-ce raisonnable ?
3. Corrige avec une séquence 20 : les routes d'origine FAI 2 (`ip as-path access-list 2 permit _64502$`) reçoivent une local preference de 50.
4. Sur une même séquence, que se passe-t-il avec deux `match` sur deux lignes ? Avec deux prefix-lists sur la même ligne `match ip address prefix-list A B` ?

### Lab 2.2 — Lire et utiliser les communautés (📖 BGP Communities)

1. Sur R1, `show bgp ipv4 unicast 192.0.2.0/24` : comment s'affiche la communauté ? Active `ip bgp-community new-format` et compare.
2. `show bgp ipv4 unicast community 64501:100` puis `… community 64501:300`.
3. Crée `ip community-list standard CL-ISP1-OWN permit 64501:100`, et ajoute une séquence 10 à `ISP1-IN` : réseaux propres au FAI 1 → local preference 300.

### Lab 2.3 — Weight (📖 Weight)

1. Sur R2 : `neighbor 10.2.4.4 weight 500`, puis rafraîchis. Par où R2 sort-il maintenant vers 198.51.100.0/24 ? Et R1 ?
2. `show bgp ipv4 unicast 198.51.100.0/24 best-path-reason` sur R2.
3. Supprime le weight.

### Lab 2.4 — Trafic entrant : AS_PATH prepend (📖 Shortest AS Path)

1. Sur R2 : `route-map ISP2-OUT permit 10` avec `match ip address prefix-list PL-NETCORP-ISP2` et `set as-path prepend 65001 65001`. Remplace la prefix-list du voisin par cette route-map.
2. Sur R5 : `show bgp ipv4 unicast 172.16.0.0/16 best-path-reason`. Quel chemin gagne, à quelle étape ?
3. Le LAN 172.16.20.0/24 arrive-t-il toujours par le FAI 2 ? Pourquoi le prepend n'y change rien ?

### Lab 2.5 — NO_EXPORT (📖 Well-Known Communities, Setting Private Communities)

Le LAN SERVERS (172.16.30.0/24) est un service géré par le FAI 1 : le FAI 1 doit le connaître, Internet non.

1. Sur R1 : `route-map ISP1-OUT` — séquence 10 : `match ip address prefix-list PL-SERVERS` + `set community no-export` ; séquence 20 : `match ip address prefix-list PL-NETCORP-ISP1`. Remplace la prefix-list du voisin par cette route-map.
2. Sans `neighbor 10.1.3.3 send-community`, que voit R3 ? Ajoute-la.
3. Vérifie sur R3 (communauté présente) et sur R5 (préfixe absent). Qu'aurait fait `no-advertise` ? Et `set community 65001:30` sans `additive` sur une route qui avait déjà des communautés ?

### Lab 2.6 — Dérouler l'algorithme (📖 Understanding BGP Path Selection)

Pour chacun des cas suivants, **prédis** le gagnant et l'étape décisive, puis vérifie avec `best-path-reason` :

| Routeur | Préfixe |
|---|---|
| R5 | 172.16.0.0/16 |
| R1 | 198.51.100.0/24 |
| R1 | 100.64.4.0/24 |
| R2 | 192.0.2.0/24 |
| R1 | 172.16.0.0/16 |

### Lab 2.7 — Origine et MED : les étapes 5 et 6 en action (📖 Origin Type, Multi-Exit Discriminator)

> Expérience à **défaire** à la fin : la solution du chapitre garde le prepend du Lab 2.4.

**A. L'origine.** Retire temporairement le `set as-path prepend` de `ISP2-OUT` (R2) et rafraîchis. R5 reçoit maintenant 172.16.0.0/16 par deux chemins de **même longueur** (64501 65001 et 64502 65001).
1. `show bgp ipv4 unicast 172.16.0.0/16 best-path-reason` sur R5 : quelle étape départage ? (Elle ne devrait pas être l'origine : les deux sont `i`.)
2. Sur R2, dans `ISP2-OUT` séquence 10 : `set origin incomplete`. Rafraîchis (`clear bgp ipv4 unicast 10.2.4.4 soft out`). Sur R5, la raison devient-elle *Origin* ? Dans quel ordre les origines sont-elles préférées ?
3. Retire `set origin incomplete`.

**B. La MED, entre deux FAI différents.** Sur R1 (`ISP1-OUT`, toutes séquences) : `set metric 10` ; sur R2 (`ISP2-OUT`) : `set metric 500`. Rafraîchis les deux.
1. Sur R5 : `show bgp ipv4 unicast 172.16.0.0/16` — les deux MED sont visibles (colonne *Metric*). Le meilleur chemin a-t-il changé ? Pourquoi la MED n'est-elle **pas** comparée ici ?
2. Sur R5 (📘 hors livre, mais c'est la commande que l'on te demandera de reconnaître) : `bgp always-compare-med` sous `router bgp 64503`, puis `clear bgp ipv4 unicast * soft in`. Et maintenant ? `best-path-reason` doit indiquer *MED*.
3. ❓ Que ferait `bgp bestpath med missing-as-worst` si R1 n'envoyait **pas** de MED ? Et `bgp deterministic-med` ?
4. **Retour arrière** : retire `bgp always-compare-med` de R5, les `set metric`, et remets le prepend sur R2.

<details>
<summary>✅ Réponses</summary>

- **A1** : à longueur d'AS_PATH égale, origines égales, MED non comparables (AS voisins différents), les deux chemins sont eBGP, métriques IGP vers le next-hop égales : c'est l'**ancienneté** (*oldest path*) puis, si l'on force un `clear`, le **router-id** le plus bas (R3 = 10.255.255.3 < R4 = 10.255.255.4) qui tranche. `best-path-reason` affiche *Router ID* ou *Oldest path* selon l'historique.
- **A2** : oui : IGP (`i`) < EGP (`e`) < incomplete (`?`). Le chemin par le FAI 1 (origine `i`) gagne à l'étape « Origin », avant toute considération de MED ou d'ancienneté.
- **B1** : non. Par défaut la MED n'est comparée qu'entre chemins reçus du **même AS voisin** (étape 6 : « from the same neighboring AS »). Ici 64501 ≠ 64502.
- **B2** : avec `bgp always-compare-med`, R5 compare 10 et 500 quel que soit l'AS : le FAI 1 (MED 10) gagne, raison *MED*.
- **B3** : par défaut une MED absente vaut **0** (la meilleure) ; `missing-as-worst` la traite comme la pire (infinie). `deterministic-med` groupe d'abord les chemins par AS voisin pour comparer les MED de façon stable, indépendamment de l'ordre d'arrivée.
</details>

Validation : `python3 scripts/lab.py check part03-routing/ch12-advanced-bgp --level 2`

## 7. Niveau 3 — défis

**D1 — `continue`.** Dans `ISP1-IN`, les réseaux propres au FAI 1 doivent recevoir la local preference 300 **et** la communauté 65001:1 ; tous les autres, la local preference 200 **et** la communauté 65001:2. Écris la route-map avec `continue`, puis sans. Laquelle est la plus lisible ?

**D2 — La MED ne marche pas ici.** Remplace le prepend par `set metric 500` vers le FAI 2 (et `set metric 10` vers le FAI 1). R5 change-t-il d'avis ? Pourquoi ? Dans quel scénario de multihoming la MED aurait-elle un effet ?

**D3 — Regex.** Écris une regex pour : a) les routes reçues directement du FAI 1 et créées par lui ; b) les routes qui ont traversé l'AS 64503 ; c) les routes créées par un client direct du FAI 2 (un AS quelconque juste après 64502, en fin de chemin) ; d) les routes dont l'AS_PATH a été rallongé par 65001.

**D4 — Panne du FAI 1.** `shutdown` de R1 e0/1. Que deviennent le trafic entrant vers 172.16.10.0/24 et le trafic sortant ? Combien de temps la bascule prend-elle (pense au hold time) ?

<details>
<summary>✅ Pistes</summary>

- **D1** : séquence 10 : `match community CL-ISP1-OWN`, `set local-preference 300`, `set community 65001:1 additive`. Séquence 20 : `set local-preference 200`, `set community 65001:2 additive`. Avec `continue`, on peut séparer « poser la communauté » et « fixer la local preference », au prix d'une lecture plus difficile.
- **D2** : non. La MED n'est comparée qu'entre chemins reçus du **même** AS voisin (sauf `bgp always-compare-med`, hors livre). Elle sert au scénario 2 (deux liens vers le même FAI).
- **D3** : a) `^64501$` ; b) `_64503_` ; c) `_64502_[0-9]+$` ; d) `65001_65001`.
- **D4** : le /24 n'est plus annoncé, mais le /16 l'est toujours par le FAI 2 : le trafic entrant bascule. En sortie, les routes de R1 disparaissent et R2 utilise ses chemins eBGP. Avec un `shutdown` local, la bascule est immédiate ; si la panne était distante, il faudrait attendre l'expiration du hold time (180 s par défaut).
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R1 e0/1 | `bgp.update.path_attribute.community_as == 65535` (ou `bgp.community_as`) | `clear bgp ipv4 unicast 10.1.3.3 soft out` | UPDATE pour 172.16.30.0/24 avec l'attribut COMMUNITIES = NO_EXPORT (0xFFFFFF01) ; sans `send-community`, l'attribut est absent |
| W2 | R2 e0/1 | `bgp.type == 2 && bgp.update.path_attribute.as_path` | `clear bgp ipv4 unicast 10.2.4.4 soft out` | UPDATE vers le FAI 2 : AS_PATH **65001 65001 65001** (segment AS_SEQUENCE de longueur 3) |
| W3 | R1 e0/1 | `bgp.type == 5` puis `bgp.type == 2` | `clear bgp ipv4 unicast 10.1.3.3 soft in` | message ROUTE-REFRESH (type 5, AFI 1 / SAFI 1) envoyé par R1, puis les UPDATE du FAI 1 qui rejouent toute sa table ; aucun FIN TCP (contrairement au hard reset) |
| W4 | R1 e0/1 | `bgp.type == 2` ; déplier *Path attributes → COMMUNITIES* | `clear bgp ipv4 unicast 10.1.3.3 soft in` | Les communautés 64501:100 / 64501:300 posées par le FAI 1 (valeurs 32 bits : AS × 65536 + n) |
| W5 | R1 e0/1 pendant le Lab 2.7 B | `bgp.update.path_attribute.multi_exit_disc` | `clear … soft out` | L'attribut MULTI_EXIT_DISC = 10 dans les annonces de R1 vers le FAI 1 ; il ne franchira pas l'AS 64501 (non transitif) |

> **Procédure.** Les changements de politique ne génèrent du trafic qu'au rafraîchissement : lance la capture, puis le `clear … soft`. Pour comparer hard et soft reset (Lab 1.5), filtre `tcp.flags.fin == 1 || bgp.type == 3`.

## 9. Exercices papier

**E1 — Prefix-lists.** Lesquels de ces préfixes correspondent à `10.0.0.0/8 ge 22 le 26` : 10.0.0.0/8, 10.1.0.0/22, 10.200.4.0/24, 10.0.0.0/30, 11.0.0.0/24 ? Et à `0.0.0.0/0` seul ? À `0.0.0.0/0 le 32` ?

**E2 — ACL étendue pour BGP.** Que sélectionne `permit ip 10.0.0.0 0.0.255.0 255.255.255.0 0.0.0.0` ? Et `permit ip 172.16.0.0 0.0.255.255 255.255.255.128 0.0.0.127` ?

**E3 — Regex.** Que sélectionnent `^$`, `^200_`, `_200$`, `_200_`, `^200$`, `^[0-9]+$` ?

**E4 — Route-map.** Prefix-list PL-A : `permit 10.0.0.0/8 le 32`. Route-map RM : séquence 10 `deny`, `match ip address prefix-list PL-A` ; séquence 20 `permit`, `set local-preference 150`. Que deviennent 10.1.1.0/24 et 192.168.1.0/24 ? Et si la séquence 20 n'existait pas ?

**E5 — Meilleur chemin.** Chemin A : weight 0, LP 100, AS_PATH `64501 64503`, origine `?`, eBGP. Chemin B : weight 0, LP 100, AS_PATH `64502 64503`, origine `i`, eBGP. Lequel gagne, à quelle étape ? Et si B avait l'AS_PATH `64502 64502 64503` ?

**E6 — Communautés.** Convertis 64501:100 en notation décimale 32 bits. Quelles sont les valeurs des communautés NO_EXPORT et NO_ADVERTISE ? Que fait chacune ?

**E7 — Multihoming.** Pour chacun des 4 scénarios du livre, quelle panne provoque une coupure totale ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 10.1.0.0/22 et 10.200.4.0/24 ; pas 10.0.0.0/8 (trop court), ni 10.0.0.0/30 (trop long), ni 11.0.0.0/24. `0.0.0.0/0` seul = la route par défaut uniquement ; `0.0.0.0/0 le 32` = tout.
- **E2** : les réseaux 10.0.x.0 en /24 ; les réseaux 172.16.x.x dont le masque est compris entre /25 et /32.
- **E3** : routes locales ; reçues du voisin AS 200 ; créées par l'AS 200 ; ayant traversé l'AS 200 ; reçues de l'AS 200 et créées par lui ; créées par le voisin direct, quel qu'il soit (un seul AS).
- **E4** : 10.1.1.0/24 est rejeté (séquence 10) ; 192.168.1.0/24 ne correspond pas à la séquence 10, et est accepté avec la LP 150 par la séquence 20. Sans séquence 20 : 192.168.1.0/24 est rejeté (refus implicite).
- **E5** : B gagne à l'étape « origine » (IGP > incomplete), les AS_PATH ayant la même longueur. Avec 3 AS pour B : A gagne à l'étape « AS_PATH le plus court ».
- **E6** : 64501 × 65536 + 100 = **4 227 137 636**. NO_EXPORT = 0xFFFFFF01 (4 294 967 041) : pas d'annonce aux voisins eBGP. NO_ADVERTISE = 0xFFFFFF02 (4 294 967 042) : aucune annonce, même en iBGP.
- **E7** : 1 : panne du lien, de R1, de R3 ou du FAI ; 2 : panne de R1 ou du FAI ; 3 : panne de R1 ; 4 : aucune panne unique.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part03-routing/ch12-advanced-bgp solutions
python3 scripts/lab.py break part03-routing/ch12-advanced-bgp T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « R2 sort sur Internet par le FAI 2, alors que la politique impose le FAI 1. Toutes les sessions sont établies. » | ⭐⭐ |
| **T2** | « Le FAI 1 se plaint : NetCorp lui annonce des réseaux du FAI 2. » | ⭐⭐ |
| **T3** | « Le trafic venant d'Internet vers le LAN VOICE (172.16.20.0/24) arrive par le FAI 1 et traverse R1. » | ⭐⭐ |
| **T4** | « R1 ne reçoit plus du FAI 1 que deux préfixes, au lieu de plusieurs. » | ⭐⭐ |
| **T5** | « Le LAN SERVERS (172.16.30.0/24) est visible depuis Internet. » | ⭐⭐⭐ |
| **T6** | « R2 ne reçoit plus rien du FAI 2, et le FAI 2 reçoit des réseaux qu'il ne devrait pas voir, sans AS_PATH rallongé. » | ⭐⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : `next-hop-self` a disparu sur R1 vers R2 : les routes reçues de R1 ont le next-hop 10.1.3.3, inconnu de R2, et sont inutilisables. R2 retombe sur ses chemins eBGP. Correction : `neighbor 10.1.2.2 next-hop-self`.
- **T2** : l'AS_PATH ACL 1 de R1 a été remplacée par `permit .*` : NetCorp redevient un AS de transit. Correction : `ip as-path access-list 1 permit ^$` (après `no ip as-path access-list 1`).
- **T3** : 172.16.20.0/24 a été retiré de `PL-NETCORP-ISP2` : Internet ne voit plus que le /16, préféré par le FAI 1 (prepend vers le FAI 2). Correction : remettre `seq 10 permit 172.16.20.0/24`.
- **T4** : la séquence 30 (tout le reste) de `ISP1-IN` a disparu : seuls les préfixes des séquences 10 (communauté 64501:100) et 20 (`_64502$`) passent, le reste tombe dans le refus implicite. Correction : recréer la séquence 30 avec `set local-preference 200`.
- **T5** : `send-community` a disparu vers le FAI 1 : NO_EXPORT n'est plus transmis, le FAI 1 ré-annonce le préfixe. Correction : `neighbor 10.1.3.3 send-community`.
- **T6** : `ISP2-OUT` est appliquée en **entrée** au lieu de la sortie : en entrée, elle ne laisse passer que 172.16.0.0/16 et 172.16.20.0/24 (que le FAI 2 n'annonce pas) ; en sortie, il ne reste que la filter-list `^$`, sans prefix-list ni prepend. Correction : `no neighbor 10.2.4.4 route-map ISP2-OUT in` et `neighbor 10.2.4.4 route-map ISP2-OUT out`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch12-advanced-bgp
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 12` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Quel scénario de multihoming résiste à la panne d'un routeur de bordure ?
2. Pourquoi une entreprise ne doit-elle pas être un AS de transit, et comment l'éviter ?
3. Comment une ACL étendue sélectionne-t-elle un préfixe BGP ?
4. Que signifient `ge` et `le` dans une prefix-list ? Quelle contrainte IOS impose-t-il ?
5. Quatre méthodes de filtrage par voisin ? Lesquelles sont incompatibles entre elles ?
6. Dans une route-map, logique entre deux `match` sur deux lignes ? Entre deux valeurs sur la même ligne ?
7. Que se passe-t-il pour un préfixe qui ne correspond à aucune séquence ?
8. Hard reset ou soft reset : quelle différence ?
9. Les 4 communautés bien connues du livre ? Que faut-il pour envoyer des communautés ?
10. Les 13 étapes de l'algorithme du meilleur chemin ?
11. Weight ou local preference : laquelle quitte le routeur ?
12. Deux façons d'influencer le trafic entrant ? Laquelle est déterministe ?

<details>
<summary>✅ Réponses</summary>

1. Le scénario 4 (deux routeurs, deux FAI, iBGP entre eux).
2. Elle porterait le trafic des autres. On n'annonce que ses propres préfixes (`^$` en sortie, prefix-lists).
3. Source et masque générique de source = réseau ; destination et masque générique de destination = masque du préfixe.
4. Longueur minimale et maximale du préfixe. Longueur du motif < ge ≤ le.
5. Distribute-list, prefix-list, filter-list (AS_PATH), route-map. Distribute-list et prefix-list ne peuvent pas coexister dans le même sens.
6. ET entre lignes, OU dans une même ligne.
7. Il est rejeté (refus implicite).
8. Le hard reset coupe la session et retire les routes ; le soft reset redemande ou renvoie les routes (route refresh) sans couper.
9. Internet, No_Advertise, Local-AS, No_Export. `neighbor … send-community`.
10. Weight, local preference, origine locale, AIGP, AS_PATH, origine, MED, eBGP > iBGP, métrique IGP, eBGP la plus ancienne, router-id, cluster list, adresse du voisin.
11. Ni l'une ni l'autre ne quitte l'AS ; seule la local preference est transmise aux voisins iBGP. Le weight reste sur le routeur.
12. Le plus long préfixe (déterministe) et l'AS_PATH prepend (dépend des autres AS). La MED dans le cas particulier de deux liens vers le même AS.
</details>

**Checklist** — je sais :

- [ ] empêcher le transit et n'annoncer que mes préfixes ;
- [ ] écrire prefix-lists, regex, ACL étendues pour BGP et listes de communautés ;
- [ ] écrire et déboguer une route-map ;
- [ ] rafraîchir une session sans la couper ;
- [ ] piloter le trafic sortant (weight, local preference) et entrant (plus long préfixe, prepend) ;
- [ ] dérouler l'algorithme du meilleur chemin avec `best-path-reason`.

## 13. Pour aller plus loin

- Le chapitre 13 clôt la partie routage avec le multicast.
- ➡️ [Chapitre 13 — Multicast](../ch13-multicast/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. L'item 3.2.c demande de **décrire** la sélection du meilleur chemin ; à l'examen, cela prend la forme d'une politique à modifier et d'une sortie à interpréter. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch12-advanced-bgp solutions` puis `clear bgp ipv4 unicast * soft` sur R1 et R2 (politique du chapitre : FAI 1 principal).

**Contexte.** Le contrat du FAI 1 est renégocié : pendant la période de transition, le **FAI 2 devient principal** pour le trafic sortant **et** entrant. Les réseaux propres au FAI 1 restent joints en direct, le LAN SERVERS reste connu du FAI 1 seul, et NetCorp ne doit toujours pas être transit.

**Exigences**

1. Sortant : toute destination Internet sort par le FAI 2 (R2). Les réseaux **propres** au FAI 1 (communauté 64501:100) continuent de sortir par R1.
2. Entrant : depuis Internet (R5), 172.16.0.0/16 **et** 172.16.10.0/24 doivent arriver par le FAI 2. Pour cela, le LAN DATA est désormais annoncé **aux deux** FAI, et l'allongement d'AS_PATH change de côté (3 occurrences de 65001 au total).
3. Le LAN VOICE (172.16.20.0/24) n'est annoncé qu'au FAI 2, le LAN SERVERS qu'au FAI 1 avec NO_EXPORT : inchangé.
4. Aucune route d'un FAI ne doit être ré-annoncée à l'autre : inchangé, à **vérifier** après tes modifications.
5. **Prédiction écrite** avant vérification : pour 198.51.100.0/24 sur R1, le chemin gagnant et l'étape décisive (`best-path-reason`) ; idem pour 172.16.0.0/16 sur R5.
6. Aucun hard reset : uniquement `clear … soft in|out`.

**Contraintes**

- C1 : ne pas supprimer les route-maps existantes ; les modifier (séquences, clauses).
- C2 : pas de weight.
- C3 : la local preference des routes 64501:100 reste 300.

**Grille (10 points)** : sortie par FAI 2 avec exception 64501:100 (3) · entrée par FAI 2 pour /16 et DATA /24 (3) · VOICE/SERVERS/no-transit intacts (2) · prédiction (1) · soft reset seulement (1).

```bash
python3 scripts/lab.py check part03-routing/ch12-advanced-bgp --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R1 — sortant : le « reste du monde » reçu du FAI 1 n'est plus préféré
route-map ISP1-IN permit 30
 set local-preference 100            ! au lieu de 200 (la séquence 10, 64501:100 → 300, reste)
! R2 — sortant : le FAI 2 devient préféré
route-map ISP2-IN permit 10
 set local-preference 200
router bgp 65001
 address-family ipv4
  neighbor 10.2.4.4 route-map ISP2-IN in
! R2 — entrant : plus de prepend vers le FAI 2 ; annoncer aussi DATA
ip prefix-list PL-NETCORP-ISP2 seq 15 permit 172.16.10.0/24
route-map ISP2-OUT permit 10
 no set as-path prepend 65001 65001
! R1 — entrant : prepend vers le FAI 1 ; (DATA déjà annoncé au FAI 1)
route-map ISP1-OUT permit 20
 set as-path prepend 65001 65001
! puis : clear bgp ipv4 unicast * soft (R1 et R2)
```

- **Exigence 1** : la séquence 20 de `ISP1-IN` (routes d'origine FAI 2 vues par le FAI 1 → LP 50) reste utile. Après modification : 198.51.100.0/24 sur R1 → `*>i` via 10.1.2.2 avec `localpref 200`, raison **Local Pref** ; 192.0.2.0/24 sur R1 → direct, `localpref 300`.
- **Exigence 2** : R5 voit 172.16.0.0/16 par `64502 65001` (2 AS) et `64501 65001 65001 65001` (4 AS) → raison **AS Path**, best via 10.4.5.4. Pour 172.16.10.0/24, désormais reçu des deux FAI, même raisonnement. Le prepend sur la séquence 20 de `ISP1-OUT` ne touche pas la séquence 10 (SERVERS, NO_EXPORT : il ne sort pas du FAI 1 de toute façon).
- **Exigence 4** : `show bgp ipv4 unicast neighbors 10.1.3.1 routes` sur R3 et `… 10.2.4.2 routes` sur R4 : aucun préfixe de l'autre FAI. La filter-list `^$` n'a pas bougé, mais une prefix-list ou route-map de sortie mal écrite aurait pu laisser passer un `permit` trop large : vérifier, pas supposer.
- **Piège** : oublier d'ajouter 172.16.10.0/24 à `PL-NETCORP-ISP2` (la route-map `ISP2-OUT` filtre sur cette prefix-list) ; ou retirer le prepend de R2 sans le mettre sur R1 (R5 départagerait alors par RID/ancienneté : résultat non maîtrisé).
</details>
