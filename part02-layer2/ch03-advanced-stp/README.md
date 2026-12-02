# Chapitre 3 — Advanced STP Tuning

| | |
|---|---|
| 📖 **Livre** | Chapitre 3 « Advanced STP Tuning » (p. 58-79) |
| 🎯 **Blueprint ENCOR v1.2** | 3.1.c « RSTP, MST et améliorations STP : **Root Guard, BPDU Guard** ». PortFast, BPDU Filter, Loop Guard et UDLD complètent le sujet (📘) |
| 🏷️ **Tags** | 🎯 placement du root, Root Guard, BPDU Guard · 📘 BPDU Filter, Loop Guard, UDLD |
| ⏱️ **Durée** | Lecture ≈ 1 h 30 · Labs ≈ 4 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 9 nœuds IOL ≈ 6 Go de RAM (topologie du chapitre 2) |
| ✅ **Prérequis** | Chapitre 2 : élection, rôles, RSTP |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- **Placer** le root et son secours de façon déterministe, et comprendre la logique de la macro `root primary/secondary`.
- **Déplacer** un port bloqué avec le coût, et choisir un lien parmi des liens parallèles avec la priorité de port, en sachant **de quel côté** configurer chaque réglage.
- Faire du **partage de charge par VLAN** avec PVST+.
- Configurer et **déclencher volontairement** PortFast, BPDU Guard, BPDU Filter, Root Guard et Loop Guard, puis lire leurs symptômes : `err-disabled`, `*ROOT_Inc`, `*LOOP_Inc`.
- Expliquer le problème des liens unidirectionnels et les deux remèdes (Loop Guard, UDLD).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| STP Topology Tuning · Placing the Root Bridge | 59-63 | Lab 1.1 · Défi D1 · Ex. E1 |
| Modifying STP Root Port and Blocked Switch Port Locations | 63-65 | Lab 1.2 · Lab 2.1 · Ticket T5 |
| Modifying STP Port Priority | 66-67 | Lab 1.3 · Ticket T6 · Ex. E3 |
| Additional STP Protection Mechanisms (boucles, MAC flapping) | 67-68 | Ex. E5 |
| Root Guard | 68 | Lab 2.2 · Tickets T2, T3 |
| STP Portfast | 68-69 | Lab 1.4 · Ticket T4 · W1, W2 |
| BPDU Guard (+ Error Recovery) | 70-72 | Lab 1.5 · Ticket T1 |
| BPDU Filter | 72-73 | Lab 2.3 · W1 |
| Problems with Unidirectional Links · STP Loop Guard | 73-74 | Lab 2.4 |
| Unidirectional Link Detection | 75-76 | Lab 2.5 · Ex. E6 |

## 3. La topologie

![Topologie du chapitre 3](lab/topology.svg)

C'est **exactement la topologie du chapitre 2**, comme dans le livre. L'état de départ est la **solution du chapitre 2** : `rapid-pvst`, coûts `long`, aucune priorité réglée.

```bash
python3 scripts/lab.py build part02-layer2/ch03-advanced-stp --start
```

Pense à arrêter (*Stop*) le lab du chapitre 2 dans EVE-NG pour libérer la RAM : les deux labs portent les mêmes noms de nœuds, mais ce sont deux labs distincts.

Rappel des coûts : en méthode *long*, un lien IOL (10 Mb/s émulé) coûte **2 000 000**.

## 4. Les concepts en schémas

### 4.1 Ce que fait chaque protection

```mermaid
flowchart TD
    P["Événement sur un port protégé"] --> Q{"Quoi ?"}
    Q -- "BPDU reçu sur un port<br/>PortFast + BPDU Guard" --> BG["Port err-disabled<br/>(shutdown logique)"]
    Q -- "BPDU reçu sur un port<br/>PortFast (sans garde)" --> PF["Le port perd PortFast<br/>→ STP normal"]
    Q -- "BPDU SUPÉRIEUR reçu<br/>sur un port Root Guard" --> RG["*ROOT_Inc : bloqué<br/>tant que les BPDU supérieurs arrivent"]
    Q -- "PLUS de BPDU sur un<br/>root/alternate + Loop Guard" --> LG["*LOOP_Inc : bloqué<br/>au lieu de devenir designated"]
    Q -- "BPDU Filter (interface)" --> BF["Ni envoyés ni traités<br/>⚠️ STP aveugle sur ce port"]
    Q -- "Écho UDLD absent<br/>(mode aggressive)" --> UD["Port err-disabled"]
    BG --> R1["Récupération : errdisable recovery<br/>ou shutdown / no shutdown"]
    RG --> R2["Récupération automatique"]
    LG --> R2
```

### 4.2 Pourquoi un lien unidirectionnel crée une boucle

```mermaid
sequenceDiagram
    autonumber
    participant SW3 as SW3 (designated)
    participant SW5 as SW5 (e0/0 = root port)
    Note over SW3,SW5: Une fibre se casse : SW3 → SW5 ne passe plus, SW5 → SW3 passe encore
    SW3--xSW5: BPDU perdus
    SW5->>SW5: plus de BPDU sur e0/0 pendant 3 × Hello (RSTP)
    alt Sans protection
        SW5->>SW5: e0/0 devient DESIGNATED → forwarding
        SW5->>SW3: trames transmises sur le brin encore valide
        Note over SW3,SW5: SW3 et SW5 transmettent tous les deux : BOUCLE
    else Avec Loop Guard
        SW5->>SW5: e0/0 → *LOOP_Inc (bloqué)
    else Avec UDLD aggressive
        SW5->>SW5: écho UDLD absent → err-disabled
    end
```

### 4.3 Qui contrôle quoi ?

| Réglage | Influence | Se configure sur… |
|---|---|---|
| Priorité du switch | Élection du **root** | Le switch à promouvoir |
| Coût de port | Root port et designated port | Le switch qui **reçoit** les BPDU (le coût s'ajoute à la réception) |
| Priorité de port | Choix entre liens **parallèles** | Le switch **amont** (émetteur des BPDU) |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Placer le root (📖 Placing the Root Bridge)

```
SW1(config)# spanning-tree vlan 1,10,20 root primary
SW2(config)# spanning-tree vlan 1,10,20 root secondary
```

1. Relève la priorité de SW1 et de SW2 avec `show spanning-tree vlan 10`.
2. ❓ La macro `root primary` n'est **pas** une commande stockée telle quelle. Que contient la running-config de SW1 ?
3. **Expérience** : sur SW3, `spanning-tree vlan 10 priority 20480`. Puis, sur SW1, relance `spanning-tree vlan 10 root primary`. Quelle priorité la macro choisit-elle maintenant ? Remets ensuite SW3 par défaut (`no spanning-tree vlan 10 priority`).

### Lab 1.2 — Déplacer un port bloqué avec le coût (📖 Modifying Root Port and Blocked Port Locations)

Rappel du chapitre 2 : sur le segment SW2-SW3, c'est **SW3 e0/1** qui bloque.

```
SW3(config)# interface e0/0
SW3(config-if)# spanning-tree cost 1000
```

1. Nouveau coût vers le root de SW3 ? Quel port du segment SW2-SW3 bloque maintenant ?
2. Vérifie sur SW2 et sur SW3, puis reviens en arrière (`no spanning-tree cost`).

### Lab 1.3 — Choisir un lien parallèle avec la priorité de port (📖 Modifying STP Port Priority)

1. Coupe le lien SW3-SW5 **des deux côtés** (SW3 e0/2 et SW5 e0/0). SW5 doit choisir son root port parmi e0/1 et e0/2 vers SW4.
2. Note le root port de SW5 et le critère qui l'a désigné.
3. Sur **SW4** : `interface e0/2` → `spanning-tree port-priority 64`. Que devient le root port de SW5 ?
4. ❓ Pourquoi faut-il configurer la priorité sur SW4 et non sur SW5 ? (→ ticket T6)
5. Remets tout en ordre : `no spanning-tree port-priority`, puis `no shutdown` des deux côtés.

### Lab 1.4 — PortFast (📖 STP Portfast)

1. Sur SW4 : `interface e0/3` → `spanning-tree portfast` (l'IOS récent écrit `spanning-tree portfast edge`).
2. Refais le test du Lab 1.4 du chapitre 2 : `shutdown`/`no shutdown` du port de PC1 avec un ping continu. Combien de pertes ?
3. Le compteur de changements de topologie (`show spanning-tree vlan 10 detail | include occurr`) a-t-il augmenté ?
4. Généralise sur SW4 et SW5 avec `spanning-tree portfast default`. Vérifie que les trunks ne sont **pas** devenus *Edge*.

### Lab 1.5 — BPDU Guard et Error Recovery (📖 BPDU Guard)

```
SW4(config)# spanning-tree portfast bpduguard default
SW5(config)# spanning-tree portfast bpduguard default
```

**Provoquer le déclenchement** : sur SW4, simule un switch « pirate » branché sur un port d'accès en appliquant PortFast et BPDU Guard au **trunk** e0/1 (vers SW5) :

```
SW4(config)# interface e0/1
SW4(config-if)# spanning-tree portfast
SW4(config-if)# spanning-tree bpduguard enable
```

1. Lis les messages `%SPANTREE-2-BLOCK_BPDUGUARD` et `%PM-4-ERR_DISABLE`, puis `show interfaces status err-disabled`.
2. Active la récupération automatique : `errdisable recovery cause bpduguard` et `errdisable recovery interval 30`. Observe le cycle « récupéré → re-désactivé ».
3. Nettoie : retire les deux lignes de e0/1, puis `shutdown`/`no shutdown`. Garde la récupération automatique.

Validation : `python3 scripts/lab.py check part02-layer2/ch03-advanced-stp --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Partage de charge par VLAN (📖 Modifying Root Port and Blocked Port Locations)

**Objectif** : le root reste SW1 pour tous les VLAN. Sur le segment SW2-SW3, le VLAN 10 doit bloquer **côté SW3** (comme aujourd'hui) et le VLAN 20 **côté SW2**.
**Contrainte** : une seule commande, sur une seule interface.

Prédis d'abord : ce changement a-t-il un **effet en cascade** sur les liens SW4-SW5 dans le VLAN 20 ?

<details>
<summary>✅ Solution et analyse</summary>

`SW3(config-if)# spanning-tree vlan 20 cost 1000000` sur **e0/0**. Le coût de SW3 vers le root dans le VLAN 20 tombe à 1 000 000, contre 2 000 000 pour SW2 : SW3 devient designated sur le segment, et SW2 e0/1 passe en alternate.

Cascade : dans le VLAN 20, SW5 atteint le root pour 1 000 000 + 2 000 000 = 3 000 000, contre 4 000 000 pour SW4. **SW5 devient donc designated** sur les deux liens SW4-SW5, et ce sont **SW4 e0/1 et e0/2** qui bloquent. Un réglage local peut modifier l'arbre bien au-delà du lien visé.
</details>

### Lab 2.2 — Root Guard (📖 Root Guard)

1. Place Root Guard sur les **designated ports tournés vers l'accès** : SW2 e0/2 et SW3 e0/2.
2. **Attaque** : sur SW4, `spanning-tree vlan 10 priority 0`.
3. Observe : messages `%SPANTREE-2-ROOTGUARD_BLOCK`, `show spanning-tree inconsistentports` et le type `*ROOT_Inc`. Pourquoi SW3 e0/2 se bloque-t-il aussi ?
4. PC1 et PC2 se joignent-ils encore ? Pourquoi ? (Indice : qui est root, et pour quels switchs ?)
5. Retire la priorité de SW4 et vérifie que la récupération est **automatique**.

### Lab 2.3 — BPDU Filter (📖 BPDU Filter)

1. Sur SW5 e0/3 (PC2) : `spanning-tree bpdufilter enable`. Compare les compteurs *BPDU: sent* avant et après (`show spanning-tree interface e0/3 detail | include BPDU|Bpdu`).
2. Retire-le. Sur SW4, active le filtre **global** `spanning-tree portfast bpdufilter default`, fais `shutdown`/`no shutdown` sur e0/3, et compte les BPDU envoyés au démarrage du port.
3. ❓ En quoi les deux modes se comportent-ils différemment si un switch est branché plus tard sur le port ?

> ⚠️ **Ne mets jamais `bpdufilter enable` sur un trunk de ce lab** : STP deviendrait aveugle sur ce lien, une boucle se formerait, et le CPU d'EVE-NG saturerait.

### Lab 2.4 — Loop Guard (📖 Problems with Unidirectional Links, STP Loop Guard)

1. Sur SW4 et SW5 : `spanning-tree loopguard default`.
2. **Panne unidirectionnelle simulée** : sur IOL, un `shutdown` d'**un seul** côté laisse l'autre côté up. Fais `shutdown` sur **SW3 e0/2 seulement**.
3. Que devient SW5 e0/0 ? (`show spanning-tree vlan 10`, `show spanning-tree inconsistentports`)
4. `no shutdown` sur SW3 e0/2 : la récupération est-elle automatique ?
5. **Comparaison** : retire Loop Guard de SW5 et refais l'étape 2. Quel rôle prend SW5 e0/0 ? Explique pourquoi, sur une vraie fibre où un brin fonctionne encore, ce comportement créerait une boucle (§4.2).
6. Remets Loop Guard.

### Lab 2.5 — UDLD (📖 Unidirectional Link Detection)

1. Active UDLD sur le lien SW2 e0/2 ↔ SW4 e0/0 : `udld port aggressive` des deux côtés.
2. `show udld neighbors` et `show udld e0/2`.
3. Si ton image IOL refuse UDLD (fonction pensée pour la fibre), passe à l'exercice papier E6 : c'est une notion à **expliquer** pour l'examen.

Validation : `python3 scripts/lab.py check part02-layer2/ch03-advanced-stp --level 2`

## 7. Niveau 3 — défis

**D1 — Durcir le campus.** Écris la configuration **minimale** qui :
- rend SW1 root et SW2 secours de façon **imprenable** ;
- empêche tout switch de la couche accès de devenir root ;
- met en err-disable tout port hôte qui reçoit un BPDU, avec récupération en 30 s ;
- protège les uplinks d'accès contre les pannes unidirectionnelles.

Applique-la et vérifie avec `check --level 3`.

**D2 — Gardes incompatibles.** Configure Root Guard **puis** Loop Guard sur SW2 e0/2. Que montre la running-config ? Pourquoi ces deux gardes ne peuvent-elles pas coexister sur un même port ?

**D3 — Ingénierie sans toucher SW5.** Fais passer le trafic VLAN 10 de SW5 par SW4 (et non par SW3) **sans modifier aucune commande sur SW5**.

**D4 — PortFast sur un trunk.** Dans quel cas `spanning-tree portfast trunk` est-il légitime ? Quel risque prend-on ?

<details>
<summary>✅ Corrigés</summary>

**D1**

![Protections](img/protections.svg)

```
SW1: spanning-tree vlan 1,10,20 priority 0
SW2: spanning-tree vlan 1,10,20 priority 4096
SW2/SW3: interface e0/2 → spanning-tree guard root
SW4/SW5: spanning-tree portfast default
         spanning-tree portfast bpduguard default
         spanning-tree loopguard default
         errdisable recovery cause bpduguard
         errdisable recovery interval 30
```

- **D2** : il n'y a qu'**une** commande `spanning-tree guard {root | loop | none}` par port, et la seconde remplace la première. Root Guard agit sur un port qui doit rester **designated**, Loop Guard sur un port root ou alternate : leurs logiques s'excluent.
- **D3** : il faut que SW3 annonce à SW5 un coût **plus élevé** que celui de SW4 (4 000 000). Piège : augmenter seulement SW3 e0/0 (par exemple 5 000 000) ne suffit pas. SW3 recalcule et passe par SW2 (2 M + 2 M = 4 M), donc il annonce 4 M, SW5 compare 6 M par SW3 contre 6 M par SW4, et l'égalité est tranchée par le Bridge ID… souvent en faveur de SW3. Solution : sur **SW3**, `spanning-tree vlan 10 cost 5000000` sur **e0/0 et e0/1**. SW3 annonce alors 5 M, SW5 compare 7 M par SW3 contre 6 M par SW4, et bascule. Autre piège : régler un coût sur SW1, qui est root, ne change rien, puisque le coût ne s'ajoute qu'aux BPDU **reçus**.
- **D4** : un serveur hyperviseur avec une seule carte réseau et plusieurs VLAN (trunk vers des VM), qui ne fait pas de pont entre ses ports. Le risque : un vSwitch mal configuré qui relie deux cartes physiques crée une boucle, puisque le port passe immédiatement en forwarding. Ajoute toujours BPDU Guard.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW4 e0/3 (PC1, PortFast) | `stp` | Laisser tourner 30 s, puis activer `bpdufilter enable` | Un port Edge **émet quand même** des BPDU, toutes les 2 s (flag *Port Role* = Designated). Après le filtre, plus aucun |
| W2 | SW4 e0/0 (uplink) | `stp.flags.tc == 1` | `shutdown`/`no shutdown` de SW4 e0/3, avec puis sans PortFast | Sans PortFast, des BPDU RSTP avec le **flag TC** partent vers l'amont. Avec PortFast, aucun (le port Edge ne génère pas de TC) |
| W3 | SW2 e0/2 (si UDLD est supporté) | `udld` (ou `llc.pid == 0x0111`) | — | Trames UDLD vers `01:00:0c:cc:cc:cc` (SNAP, PID 0x0111) : *Device ID*, *Port ID*, et dans l'écho la liste des voisins vus. Mode (normal/aggressive) et intervalles dans les TLV |
| W4 | SW2 e0/2 pendant le Lab 2.2 | `stp.root.prio == 10` (priorité 0 + VLAN 10) | Priorité 0 sur SW4 | BPDU **supérieurs** venant de SW4 (Root ID = SW4, priorité 10) : c'est ce que Root Guard rejette. Note que SW2 continue d'émettre ses propres BPDU (Root ID = SW1) : le port est BKN, pas down |
| W5 | SW5 e0/0 pendant le Lab 2.4 | `stp` + colonne `frame.time_delta_displayed` | `shutdown` de SW3 e0/2 seulement | Les BPDU s'arrêtent net alors que l'interface reste up ; 6 s plus tard (3 Hello), `%SPANTREE-2-LOOPGUARD_BLOCK` apparaît sur SW5 |

> **Procédure.** Mêmes réglages qu'au chapitre 2. Pour W1 et W2, deux captures « avant/après » côte à côte valent mieux qu'une seule longue : `ch03-W2-sans-portfast.pcapng` et `ch03-W2-avec-portfast.pcapng`.

## 9. Exercices papier

**E1 — Macro root primary.** Le root actuel du VLAN 30 a la priorité 24576. Tu lances `spanning-tree vlan 30 root primary` sur un autre switch. Quelle priorité la macro va-t-elle probablement configurer ? Pourquoi est-il préférable de fixer 0 et 4096 explicitement ?

**E2 — Coût.** SW4 a un coût de 4 000 000 vers le root par SW2. Quel coût faut-il configurer sur SW4 e0/0 pour que son root port passe par SW5 (coût annoncé 4 000 000, lien de 2 000 000) ?

**E3 — Côté de la priorité de port.** SW-A (amont) et SW-B (aval) sont reliés par deux liens, Gi1 ↔ Gi1 et Gi2 ↔ Gi2. Pour que SW-B utilise Gi2 comme root port, sur quel switch et quelle interface régler la priorité, et à quelle valeur ?

**E4 — Associer.** Relie chaque symptôme à sa protection : a) port `err-disabled` après le branchement d'un switch de bureau ; b) `*ROOT_Inc` sur un port de distribution ; c) `*LOOP_Inc` sur un uplink d'accès ; d) port `err-disabled` sur un lien fibre sans BPDU en cause.

**E5 — MAC flapping.** Tu lis `%SW_MATM-4-MACFLAP_NOTIF: Host aabb.cc00.0500 in vlan 10 is flapping between port Et0/1 and port Et0/0`. Que suspectes-tu, et quelles sont tes trois premières vérifications ?

**E6 — UDLD.** Compare les modes normal et aggressive : comportement quand l'écho manque, état final du port, délai indicatif.

<details>
<summary>✅ Corrigés</summary>

- **E1** : une valeur **inférieure** à 24576, typiquement 20480 (un pas de 4096 en dessous), pour passer devant le root actuel. Une macro calcule sa valeur **une seule fois**, à l'exécution : si un autre switch descend ensuite plus bas, le root change. Avec 0 et 4096 fixés explicitement, le placement ne dépend plus de rien.
- **E2** : il faut que le coût local de e0/0 + 2 000 000 (coût de SW2) dépasse 4 000 000 + 2 000 000 = 6 000 000. Donc un coût **strictement supérieur à 4 000 000**, par exemple 4 000 001. À égalité (exactement 4 000 000), on départagerait sur le Bridge ID de l'émetteur.
- **E3** : sur **SW-A** (amont), interface **Gi2**, priorité **inférieure à 128** (par exemple 64). Le Port ID comparé par SW-B est celui de l'**émetteur**.
- **E4** : a) BPDU Guard · b) Root Guard · c) Loop Guard · d) UDLD aggressive.
- **E5** : une boucle L2 (STP désactivé, BPDU filtrés, vSwitch qui fait pont…) ou un équipement double attaché mal configuré. Vérifications : 1) `show spanning-tree vlan 10` sur les switchs concernés (l'arbre est-il cohérent ? STP est-il activé ?) ; 2) `show spanning-tree interface … detail` (BPDU filter ? BPDU envoyés et reçus ?) ; 3) la charge CPU et les compteurs d'interfaces (tempête de broadcast).
- **E6** : en **normal**, un écho absent rend le lien « indéterminé » et le port reste actif : UDLD se contente de journaliser. En **aggressive**, le switch envoie 8 trames à 1 s d'intervalle, puis passe le port en **err-disabled**, soit environ une dizaine de secondes après la détection. Il faut activer UDLD des deux côtés.
</details>

## 10. Tickets de dépannage

État de départ : **solution du chapitre 3** (`lab.py push … solutions`).

```bash
python3 scripts/lab.py push  part02-layer2/ch03-advanced-stp solutions
python3 scripts/lab.py break part02-layer2/ch03-advanced-stp T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Un des liens SW4-SW5 tombe et remonte toutes les 30 secondes. Les logs parlent de BPDU Guard. » | ⭐ |
| **T2** | « SW2 joint le cœur en passant par SW3, et des messages ROOTGUARD apparaissent sur SW2. » | ⭐⭐ |
| **T3** | « Des messages ROOTGUARD_BLOCK pour le VLAN 20 apparaissent sur SW2 **et** SW3. PC3 et PC4 se parlent toujours. » | ⭐⭐⭐ |
| **T4** | « Chaque fois qu'il redémarre, le poste PC2 met 30 secondes à obtenir le réseau. Les autres postes sont instantanés. » | ⭐ |
| **T5** | « Tout le trafic de SW4, tous VLAN confondus, sort maintenant par SW5. » | ⭐⭐ |
| **T6** | « Le lien SW3-SW5 est en panne. Un collègue a voulu faire passer SW5 par son **2e** lien vers SW4 en baissant la priorité de port… sans effet. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : PortFast et BPDU Guard ont été appliqués au **trunk** SW4 e0/1. SW5 y envoie des BPDU, d'où l'err-disable, puis la récupération toutes les 30 s, puis un nouvel err-disable. Correction : retirer les deux commandes de e0/1.
- **T2** : Root Guard a été placé sur le **root port** de SW2 (e0/0, vers SW1). Les BPDU de SW1 sont supérieurs, par définition, et le port passe en `*ROOT_Inc`. Correction : retirer Root Guard de e0/0. Il ne se place que sur des ports qui doivent rester **designated**.
- **T3** : SW5 a reçu la priorité 0 dans le VLAN 20. SW3 e0/2 bloque ses BPDU (`*ROOT_Inc`). SW4 suit SW5 comme root et propage ses BPDU vers SW2, dont e0/2 bloque aussi. Résultat dans le VLAN 20 : un îlot SW4 + SW5, isolé du cœur, mais à l'intérieur duquel PC3 et PC4 se parlent. Correction : `no spanning-tree vlan 20 priority` sur SW5. Root Guard a fait son travail : il a protégé le cœur.
- **T4** : `spanning-tree portfast disable` sur SW5 e0/3. Il annule le PortFast global pour ce port. Correction : retirer la commande.
- **T5** : `spanning-tree cost 10000000` sur SW4 e0/0, tous VLAN. Le chemin par SW2 coûte alors 12 M, contre 6 M par SW5. Correction : `no spanning-tree cost`.
- **T6** : la priorité de port a été baissée sur **SW5 e0/2**, alors que c'est le Port ID de l'**émetteur** (SW4) qui départage. Correction : `spanning-tree port-priority 16` (ou 64) sur **SW4 e0/2**, et retirer celle de SW5. Pense ensuite à rétablir le lien SW3-SW5 (`no shutdown` des deux côtés).
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part02-layer2/ch03-advanced-stp --level 1
python3 scripts/lab.py check part02-layer2/ch03-advanced-stp            # niveaux 1 à 3
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 3` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Quelles priorités configurent `root primary` et `root secondary` (cas général) ?
2. Le coût annoncé dans un BPDU inclut-il celui du port émetteur ?
3. Pourquoi la priorité de port se règle-t-elle en amont ?
4. Que fait un port PortFast qui reçoit un BPDU **sans** BPDU Guard ?
5. Quels sont les deux bénéfices de PortFast ?
6. Différence entre BPDU Filter global et BPDU Filter d'interface ?
7. Dans quel état Root Guard met-il un port, et comment en sort-il ?
8. Sur quels ports place-t-on Root Guard ? Loop Guard ?
9. Pourquoi Loop Guard ne doit-il pas être activé sur un port PortFast ?
10. Quelle est la période par défaut d'Error Recovery, et sa plage configurable ?

<details>
<summary>✅ Réponses</summary>

1. 24576 et 28672. La macro descend plus bas si un autre switch est déjà en 24576 ou moins.
2. Non : c'est le récepteur qui ajoute le coût de son port d'entrée.
3. Parce que le récepteur compare le Port ID **de l'émetteur** lorsque coût et Bridge ID sont à égalité.
4. Il perd son statut PortFast (Edge) et repasse par le traitement STP normal.
5. Il passe immédiatement en forwarding (DHCP, PXE…) et ne génère pas de TCN.
6. Global : quelques BPDU (10 à 12) au démarrage du port, puis le filtre ne s'applique que tant que le port reste Edge ; un BPDU reçu lui fait perdre PortFast. Interface : aucun BPDU envoyé ni traité, jamais.
7. *Root inconsistent* (`*ROOT_Inc`, équivalent de listening). Il en sort automatiquement dès que les BPDU supérieurs cessent.
8. Root Guard : sur les designated ports vers les switchs qui ne doivent jamais devenir root (vers l'accès). Loop Guard : sur les ports root et alternate (uplinks), ou globalement.
9. Un port PortFast est un port hôte, qui ne reçoit pas de BPDU. Loop Guard le bloquerait en `*LOOP_Inc`.
10. 300 s par défaut, configurable de 30 à 86 400 s (`errdisable recovery interval`).
</details>

**Checklist** — je sais :

- [ ] placer root et secours de façon déterministe, et expliquer la macro ;
- [ ] déplacer un port bloqué avec le coût et choisir un lien parallèle avec la priorité, du bon côté ;
- [ ] faire du partage de charge par VLAN et en prévoir les effets en cascade ;
- [ ] déclencher et lire BPDU Guard, Root Guard et Loop Guard, et rétablir la situation ;
- [ ] expliquer BPDU Filter (global et interface) et UDLD (normal et aggressive).

## 13. Pour aller plus loin

- Avec PVST+, chaque VLAN est un arbre à régler : 50 VLAN = 50 arbres. Le **chapitre 4 (MST)** regroupe les VLAN en instances.
- ➡️ [Chapitre 4 — Multiple Spanning Tree Protocol](../ch04-mst/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. Énoncé fermé ; relis chaque exigence avant de la déclarer faite. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part02-layer2/ch03-advanced-stp initial` (solution du chapitre 2 : rapid-pvst, coût long, aucune priorité).

**Contexte.** Audit de sécurité chez NetCorp : le spanning tree du campus doit être **placé, orienté et protégé**. SW1 et SW2 sont les switchs de cœur, SW3 un switch de distribution, SW4 et SW5 des switchs d'accès.

**Exigences**

1. SW1 root de tous les VLAN (1, 10, 20) et SW2 root de secours, via les macros `root primary` / `root secondary`.
2. VLAN 10 : SW5 doit utiliser **e0/1** (vers SW4) comme root port, en ne modifiant **qu'un seul paramètre, sur SW5**.
3. VLAN 20 : SW5 garde e0/0 (vers SW3) comme root port ; mais si ce lien tombe, SW5 doit préférer **e0/2** à e0/1 vers SW4. Configure cela **sur le bon switch**, sans toucher aux coûts.
4. Sur SW4 et SW5 : tous les ports d'accès (actuels et futurs) en PortFast + BPDU Guard, par une configuration globale ; récupération automatique des ports err-disabled pour la cause BPDU Guard, intervalle **60 s**.
5. Root Guard sur les ports de SW2 et SW3 qui font face aux switchs d'accès.
6. Loop Guard par défaut sur SW4 et SW5.
7. **Test d'intrusion** : donne à SW4 la priorité 0 sur le VLAN 10 pendant 30 s. Note quels ports passent en *ROOT_Inc* et vérifie que PC1 ↔ PC2 fonctionne toujours. Retire ensuite la priorité et vérifie qu'il ne reste **aucun** port incohérent.

**Contraintes**

- C1 : aucun `shutdown` d'interface.
- C2 : exigence 2 = une seule commande d'interface ; exigence 3 = une seule commande d'interface.
- C3 : aucune commande `bpdufilter`.

**Grille (10 points)** : root/secondaire (1) · exigence 2 (2) · exigence 3 sur le bon switch (2) · PortFast + BPDU Guard + recovery 60 s (2) · Root Guard aux bons endroits (1) · Loop Guard (1) · test d'intrusion documenté et nettoyé (1).

```bash
python3 scripts/lab.py check part02-layer2/ch03-advanced-stp --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! SW1 / SW2
spanning-tree vlan 1,10,20 root primary        ! SW1
spanning-tree vlan 1,10,20 root secondary      ! SW2
! SW5 — exigence 2 : une seule commande… sur e0/0, pas sur e0/1 (voir le calcul)
interface Ethernet0/0
 spanning-tree vlan 10 cost 5000000
! SW4 — exigence 3 : la priorité de port se règle sur l'ÉMETTEUR des BPDU
interface Ethernet0/2
 spanning-tree vlan 20 port-priority 64
! SW4 et SW5
spanning-tree portfast default
spanning-tree portfast bpduguard default
spanning-tree loopguard default
errdisable recovery cause bpduguard
errdisable recovery interval 60
! SW2 et SW3
interface Ethernet0/2
 spanning-tree guard root
```

- **Exigence 2, le calcul avant la commande.** SW3 annonce un coût de 2 000 000 vers SW1, SW4 en annonce 4 000 000 (il passe par SW2). Depuis SW5 : e0/0 = 2 000 000 + 2 000 000 = **4 000 000** ; e0/1 = 4 000 000 + 2 000 000 = **6 000 000**. Baisser le coût de e0/1 ne peut pas suffire : même à 1, on obtient 4 000 001 > 4 000 000. La seule commande possible **augmente** le coût de e0/0 au-delà de 4 000 000 (ici 5 000 000 → 7 000 000 au total). Entre e0/1 et e0/2 (égalité de coût et de Bridge ID émetteur, priorités de port égales), le **numéro de port de l'émetteur** tranche : SW4 e0/1 (128.2) < SW4 e0/2 (128.3), donc root port = **e0/1**. L'énoncé ne dit pas quel port modifier : c'est le piège, et c'est pourquoi on calcule avant de taper.
- **Exigence 3** : SW5 départage e0/1 et e0/2 par la priorité de port **de l'émetteur**. On la baisse sur SW4 e0/2 pour le VLAN 20 ; configurer SW5 serait sans effet (ticket T6). Vérification : `show spanning-tree vlan 20` sur SW4 affiche `64.3` pour Et0/2. Sur SW5, e0/1 et e0/2 restent `Altn`, mais si e0/0 tombe c'est e0/2 qui devient root port.
- **Exigence 7** : *ROOT_Inc* sur SW2 e0/2 **et** SW3 e0/2 (le BPDU supérieur arrive aussi via SW5). PC1 et PC2 sont tous deux sous SW4-SW5 : isolés du cœur, mais joignables entre eux. Après `no spanning-tree vlan 10 priority` sur SW4 : `%SPANTREE-2-ROOTGUARD_UNBLOCK`, et `show spanning-tree inconsistentports` → 0.
</details>
