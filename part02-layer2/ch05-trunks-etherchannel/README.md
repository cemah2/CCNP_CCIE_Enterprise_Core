# Chapitre 5 — VLAN Trunks and EtherChannel Bundles

| | |
|---|---|
| 📖 **Livre** | Chapitre 5 « VLAN Trunks and EtherChannel Bundles » (p. 94-123) |
| 🎯 **Blueprint ENCOR v1.2** | 3.1.a « Troubleshoot static and dynamic 802.1Q trunking protocols » · 3.1.b « Troubleshoot static and dynamic EtherChannels » |
| 🏷️ **Tags** | 🎯 DTP, EtherChannel (LACP, PAgP, on), dépannage · 📘 VTP |
| ⏱️ **Durée** | Lecture ≈ 2 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 8 nœuds IOL ≈ 5 Go de RAM |
| ✅ **Prérequis** | Chapitres 1 à 3 |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Déployer VTP (rôles, versions, mot de passe), **provoquer** la catastrophe du numéro de révision en v2, puis montrer comment le serveur primaire de la v3 l'empêche.
- Remplir **par l'expérience** la matrice DTP, et savoir pourquoi on la désactive.
- Construire des EtherChannel LACP, PAgP et statiques, de couche 2 et de couche 3, et les vérifier sous tous les angles (summary, port, neighbor, counters).
- Maîtriser les options LACP : rate fast, min-links, max-bundle, priorité système, priorité de port.
- Dépanner un bundle : paramètres incohérents, modes incompatibles, mode `on` qui masque une panne.
- Expliquer et modifier le hachage de répartition de charge.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| VLAN Trunking Protocol (rôles, versions) | 96-97 | Lab 1.6 · Lab 2.2, 2.3 |
| VTP Communication (summary, subset, request) | 97 | §4.1 · W1 |
| VTP Configuration · VTP Verification | 98-101 | Lab 1.6 · Ticket T3 |
| Dynamic Trunking Protocol (modes, matrice, nonegotiate) | 101-103 | Lab 1.1 · Lab 2.1 · Ticket T5 |
| EtherChannel Bundle (intérêt, liaison statique et propagation d'état) | 104-106 | Lab 2.5 |
| Dynamic Link Aggregation Protocols (PAgP, LACP) | 106 | Lab 1.2 à 1.4 · Ex. E3 |
| EtherChannel Configuration | 107 | Lab 1.2 à 1.5 |
| Verifying EtherChannel Status · Neighbors · Packets | 108-114 | Lab 1.2 · Lab 2.6 |
| Advanced LACP (fast, min/max links, priorités) | 114-118 | Lab 2.4 · Ticket T6 |
| Troubleshooting EtherChannel Bundles | 118-119 | Lab 2.6 · Tickets T1, T2, T4 |
| Load Balancing Traffic with EtherChannel Bundles | 119-120 | Lab 2.7 · Ex. E5 |

## 3. La topologie

![Topologie du chapitre 5](lab/topology.svg)

| Élément | Rôle |
|---|---|
| SW1 | Distribution, switch multilayer, serveur VTP. SVI 10/20 (.254), Po10 routé vers R1 |
| SW2 | Distribution, client VTP |
| SW3 | Accès, VTP transparent, PC1 |
| SW4 | Accès, client VTP, PC2 et PC3 |
| R1 | « Internet » simulé : Lo1 198.51.100.1, Po10 10.1.101.1 |
| Po1 | SW1 e0/0-3 ↔ SW2 e0/0-3 : 4 liens, LACP, trunk |
| Po13 | SW1 e1/0-1 ↔ SW3 e0/0-1 : PAgP, trunk |
| Po24 | SW2 e1/0-1 ↔ SW4 e0/0-1 : LACP, trunk |
| Po10 | SW1 e1/2-3 ↔ R1 e0/0-1 : LACP, **couche 3** |
| Lien DTP | SW3 e0/2 ↔ SW4 e0/2 : terrain de jeu DTP |

**État de départ** : nom d'hôte, `rapid-pvst` et coûts *long* sur les switchs ; R1 avec ses loopbacks et sa route de retour ; PC configurés. **Aucune** configuration VTP (valeurs d'usine), aucun trunk, aucun VLAN.

```bash
python3 scripts/lab.py build part02-layer2/ch05-trunks-etherchannel --start
```

> ⚠️ **Fonctions dépendant de l'image** : IOL L2 implémente LACP et PAgP, mais certaines options (`lacp rate fast`, `lacp max-bundle`, `port-channel min-links`) peuvent manquer selon la version. Si une commande est refusée, note-le et passe à la suivante : ce sont des notions à **connaître** pour l'examen.

## 4. Les concepts en schémas

### 4.1 VTP : qui fait quoi ?

```mermaid
flowchart LR
    S["SW1 SERVER<br/>(v3 : PRIMARY)<br/>crée / modifie / supprime"] -- "summary toutes les 300 s<br/>+ subset après un changement" --> C["SW2 CLIENT<br/>applique, ne crée rien"]
    S --> T["SW3 TRANSPARENT<br/>relaie sans appliquer<br/>VLAN locaux uniquement"]
    T -- "relais des annonces" --> C2["SW4 CLIENT"]
    O["Switch OFF<br/>n'applique ni ne relaie"]
    C2 -. "client request<br/>(révision plus basse)" .-> S
```

> **Règle d'or** : un switch accepte l'annonce dont le **numéro de révision est le plus élevé** dans son domaine. En v1/v2, n'importe quel **serveur** au numéro plus élevé peut donc écraser la base VLAN de tout le domaine. La v3 réserve les modifications au seul serveur **primaire**.

### 4.2 Matrice DTP (à vérifier toi-même au Lab 1.1)

| Côté A \ Côté B | trunk | dynamic desirable | dynamic auto | access |
|---|---|---|---|---|
| **trunk** | trunk | trunk | trunk | ⚠️ incohérent |
| **dynamic desirable** | trunk | trunk | trunk | access |
| **dynamic auto** | trunk | trunk | **access** | access |
| **access** | ⚠️ incohérent | access | access | access |

`switchport nonegotiate` coupe l'émission des DTP : un `trunk nonegotiate` face à un port dynamique ne forme **plus** de trunk.

### 4.3 Négociation d'un bundle

| | `on` | LACP `active` | LACP `passive` | PAgP `desirable` | PAgP `auto` |
|---|---|---|---|---|---|
| **on** | ✅ (sans contrôle) | ❌ | ❌ | ❌ | ❌ |
| **active** | ❌ | ✅ | ✅ | ❌ | ❌ |
| **passive** | ❌ | ✅ | ❌ | ❌ | ❌ |
| **desirable** | ❌ | ❌ | ❌ | ✅ | ✅ |
| **auto** | ❌ | ❌ | ❌ | ✅ | ❌ |

### 4.4 Qui choisit les membres actifs (max-bundle) ?

```mermaid
flowchart TD
    A["Plus de membres compatibles<br/>que lacp max-bundle"] --> B{"Quel switch décide ?"}
    B --> C["Le plus petit LACP system-id :<br/>1. lacp system-priority (32768 par défaut)<br/>2. MAC système"]
    C --> D{"Quels ports ?"}
    D --> E["Sur le switch maître : la plus petite<br/>lacp port-priority, puis le plus petit n° de port"]
    E --> F["Membres élus : (P) bundled<br/>Les autres : (H) hot-standby"]
```

### 4.5 Le hachage, en image

```mermaid
flowchart LR
    F1["Flux A<br/>10.1.1.1 → 198.51.100.1"] --> H{{"hash(champs choisis)<br/>mod nb de membres"}}
    F2["Flux B<br/>10.1.1.2 → 198.51.100.1"] --> H
    F3["Flux C<br/>10.1.1.3 → 198.51.100.1"] --> H
    H -- "seau 0" --> L1["membre 1"]
    H -- "seau 1" --> L2["membre 2"]
```

Un même flux prend **toujours** le même membre, ce qui préserve l'ordre des paquets. La répartition est équilibrée seulement s'il y a beaucoup de flux, avec des valeurs variées dans les champs hachés, et un nombre de membres en puissance de 2.

## 5. Lab niveau 1 — guidé

### Lab 1.0 — Valeurs d'usine

Sur SW3 : `show vtp status` (mode ? domaine ? révision ?), `show interfaces e0/2 switchport` (*Administrative Mode*), `show dtp interface e0/2`.

### Lab 1.1 — Matrice DTP en vrai (📖 Dynamic Trunking Protocol)

Sur le lien SW3 e0/2 ↔ SW4 e0/2, teste chaque combinaison puis note le résultat avec `show interfaces trunk` et `show interfaces e0/2 switchport | include Mode` :

| SW3 e0/2 | SW4 e0/2 | Résultat attendu | Résultat observé |
|---|---|---|---|
| `dynamic auto` | `dynamic auto` | | |
| `dynamic desirable` | `dynamic auto` | | |
| `trunk` | `dynamic auto` | | |
| `trunk` + `nonegotiate` | `dynamic auto` | | |
| `trunk` + `nonegotiate` | `trunk` + `nonegotiate` | | |

Termine sur la dernière ligne : c'est la bonne pratique, avec des deux côtés un type fixe et DTP coupé.

> Les commandes : `switchport trunk encapsulation dot1q`, puis `switchport mode {trunk | dynamic auto | dynamic desirable}` et `[no] switchport nonegotiate`.

### Lab 1.2 — Po1 en LACP (📖 EtherChannel Configuration, Verifying EtherChannel Status)

D'abord **SW1 seul** :

```
interface range e0/0 - 3
 switchport trunk encapsulation dot1q
 switchport mode trunk
 channel-group 1 mode active
interface port-channel 1
 switchport trunk encapsulation dot1q
 switchport mode trunk
```

Lis les messages : les ports sont suspendus, car le côté distant ne parle pas LACP. Configure ensuite SW2 avec `mode passive`.

| Commande | Ce qu'il faut voir |
|---|---|
| `show etherchannel summary` | `Po1(SU)`, membres `(P)` |
| `show interfaces port-channel 1` | BW = somme des membres (4 × 10 Mb/s émulés), liste des membres |
| `show spanning-tree vlan 1` | **Une seule** interface `Po1` au lieu de 4 ports, avec un coût réduit en conséquence |
| `show lacp neighbor` · `show lacp sys-id` · `show lacp counters` | system-id du voisin, mode A ou P, LACPDU envoyés et reçus |
| `show etherchannel port` | le détail par membre (*Load*, état, partenaire) |

### Lab 1.3 — Po13 en PAgP (📖 PAgP Port Modes)

SW1 e1/0-1 : `channel-group 13 mode desirable non-silent`. SW3 e0/0-1 : `channel-group 13 mode auto non-silent`. Trunk sur les membres et sur Po13. Vérifie avec `show pagp neighbor` et `show pagp counters`.

### Lab 1.4 — Po24 en LACP active/active

SW2 e1/0-1 et SW4 e0/0-1 en `mode active`, avec un trunk.

### Lab 1.5 — Un EtherChannel de couche 3 (📖 EtherChannel Configuration)

```
SW1(config)# ip routing
SW1(config)# interface range e1/2 - 3
SW1(config-if-range)# no switchport
SW1(config-if-range)# channel-group 10 mode active
SW1(config)# interface port-channel 10
SW1(config-if)# no switchport
SW1(config-if)# ip address 10.1.101.101 255.255.255.0
SW1(config)# ip route 0.0.0.0 0.0.0.0 10.1.101.1

R1(config)# interface range e0/0 - 1
R1(config-if-range)# channel-group 10 mode active
R1(config)# interface port-channel 10
R1(config-if)# ip address 10.1.101.1 255.255.255.0
```

❓ *Pourquoi faut-il `no switchport` **avant** `channel-group` sur les membres ?* Vérifie que `show etherchannel summary` affiche `Po10(RU)`.

### Lab 1.6 — VTP v2 (📖 VTP Configuration, VTP Verification)

| Switch | Configuration |
|---|---|
| SW1 | `vtp domain NETCORP` · `vtp version 2` · `vtp mode server` · `vtp password NETCORP-VTP` |
| SW2, SW4 | Idem, mais `vtp mode client` |
| SW3 | Idem, mais `vtp mode transparent` |

1. Sur SW1, crée les VLAN 10 DATA, 20 VOICE et 30 SERVERS. Suis le **numéro de révision** sur SW1, SW2 et SW4 (`show vtp status | include Revision|Mode|Domain`).
2. SW3 a-t-il appris les VLAN ? Pourquoi ? Crée-les **localement** sur SW3.
3. Ports d'accès : SW3 e0/3 → VLAN 10 ; SW4 e0/3 → VLAN 20 ; SW4 e1/0 → VLAN 10 (avec PortFast).
4. Sur SW1 : SVI Vlan10 (172.16.10.254) et Vlan20 (172.16.20.254).
5. Tests : PC1 → PC3, PC1 → PC2, PC2 → 198.51.100.1.

Validation : `python3 scripts/lab.py check part02-layer2/ch05-trunks-etherchannel --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — DTP et domaine VTP (📖 DTP)

Remets le lien SW3-SW4 en `dynamic desirable` / `dynamic auto`, puis change le domaine VTP de SW4. Le trunk se forme-t-il ? Quel message apparaît ? Restaure le domaine, puis la configuration finale (trunk + nonegotiate).

### Lab 2.2 — La bombe du numéro de révision (VTP v2)

> 🧨 Expérience **volontairement destructrice**, mais sans danger dans le lab : tu vas effacer un VLAN de tout le domaine depuis un switch « oublié ».

1. Isole SW4 : `shutdown` sur Po24 côté SW4, et sur e0/2 (le lien vers SW3).
2. Sur SW4 : `vtp mode server`, supprime le VLAN 20, puis crée et supprime des VLAN factices jusqu'à dépasser **nettement** la révision de SW1.
3. Reconnecte SW4 (`no shutdown`).
4. Que devient le VLAN 20 sur SW1 et SW2 ? Et PC2 ?
5. Répare : recrée le VLAN 20 sur SW1, puis remets SW4 en client.

❓ *Quelle procédure le livre recommande-t-il avant de connecter un switch à un domaine VTP ?*

### Lab 2.3 — Migrer en VTP v3 et rejouer l'attaque

1. Passe **tous** les switchs en `vtp version 3`.
2. Sur SW1, en mode exec : `vtp primary vlan` (confirmer). Vérifie *Primary Server* et *Primary ID* dans `show vtp status`.
3. Rejoue le Lab 2.2 avec SW4 en `vtp mode server`, donc serveur **secondaire**. Peut-il modifier les VLAN ? Que dit-il ?
4. Bonus v3 : crée le VLAN étendu 2000 sur SW1. Est-il propagé ?

### Lab 2.4 — LACP avancé sur Po1 (📖 Advanced LACP Configuration Options)

**Objectifs** (sur Po1 uniquement) :

1. Détection de panne en **3 s** au lieu de 90 s.
2. **2 membres actifs maximum**, et ce doivent être e0/2 et e0/3. Les deux autres restent en secours (H).
3. C'est **SW1** qui décide quels membres sont actifs.
4. Si moins de **2** membres sont disponibles, Po1 doit tomber, pour que le trafic bascule par un autre chemin.
5. Teste l'objectif 4 : `shutdown` sur e0/2, puis e0/3, puis e0/1. Observe les flags (P, H, puis `SM`).

### Lab 2.5 — Pourquoi pas le mode `on` ? (📖 EtherChannel Bundle, propagation d'état)

1. Convertis Po24 en `mode on` des deux côtés.
2. Simule la panne d'un équipement intermédiaire (le DWDM de la figure 5-4) : `shutdown` sur **SW4 e0/1 seulement**. Sur IOL, SW2 e1/1 reste up.
3. Lance plusieurs pings depuis PC2 et PC3 vers plusieurs destinations. Certains flux échouent-ils ? Pourquoi seulement certains ?
4. Repasse Po24 en LACP (`active` des deux côtés) et rejoue l'étape 2. En combien de temps SW2 retire-t-il e1/1 du bundle, en rate normal puis en rate fast ?

### Lab 2.6 — Dépannage de bundle (📖 Troubleshooting EtherChannel Bundles)

Provoque chaque erreur, observe le symptôme, puis corrige :

| Erreur provoquée | Où | Symptôme à observer |
|---|---|---|
| `switchport trunk allowed vlan 10` sur **un seul** membre | SW2 e0/0 | membre `(s)` suspendu, message de compatibilité |
| `mode active` face à `mode desirable` | Po24 | pas de bundle, membres `(I)` ou `(s)` |
| `mode passive` des deux côtés | Po24 | aucun LACPDU envoyé (`show lacp counters`) |
| Membre en `switchport mode access` | SW4 e0/1 | incompatibilité de type de port |

### Lab 2.7 — Le hachage (📖 Load Balancing Traffic with EtherChannel Bundles)

1. `show etherchannel load-balance` sur SW1. Quelle méthode est active par défaut ?
2. Génère du trafic depuis PC1, PC3 et SW1 vers 198.51.100.1 et vers les SVI, puis compare les compteurs de sortie des membres actifs de Po1 (`show interfaces e0/2 | include packets output`, idem pour e0/3).
3. Passe en `port-channel load-balance src-dst-ip`, puis recommence.
4. ❓ Sur Po10 (vers un routeur), pourquoi un hachage sur les **MAC** serait-il un mauvais choix ?

Validation : `python3 scripts/lab.py check part02-layer2/ch05-trunks-etherchannel --level 2`

> Après un `push … solutions`, lance en mode exec sur SW1 : `vtp primary vlan force` (ou `python3 scripts/lab.py run part02-layer2/ch05-trunks-etherchannel SW1 "vtp primary vlan force"`). Le statut de serveur primaire n'est **pas** stocké dans la configuration.

## 7. Niveau 3 — défis

**D1 — Politique VTP NetCorp.** Pour le campus NetCorp, choisis entre VTP v3 avec primaire, transparent partout, ou off partout. Justifie selon trois critères : risque, effort d'exploitation, automatisation (chapitres 28-29).

**D2 — Bundle à 3 liens.** Un bundle de 3 membres ne répartit pas la charge équitablement. Montre-le avec un raisonnement sur les « seaux » de hachage (8 seaux sur Catalyst), puis propose deux remèdes.

**D3 — Po L3 ou ECMP ?** SW1 et R1 pourraient aussi être reliés par deux liens routés séparés (ECMP, chapitre 6). Compare avec Po10 : convergence, configuration, voisinages de routage, répartition.

**D4 — Le piège de l'ordre.** Sur SW2, tu ajoutes un 5e lien à Po1 en tapant `channel-group 1 mode passive` sur une interface **déjà configurée en accès, VLAN 30**. Que se passe-t-il ? Quelle est la bonne méthode ?

<details>
<summary>✅ Pistes</summary>

- **D1** : VTP v3 apporte la protection du primaire, les VLAN étendus et la propagation MST, mais reste un point de défaillance logique. En transparent ou off, aucun risque de propagation, et c'est l'automatisation (Ansible, NETCONF) qui garantit la cohérence. C'est la tendance actuelle. Il n'y a pas de réponse unique, mais la justification compte.
- **D2** : avec 8 seaux répartis sur 3 liens, on obtient 3/3/2, donc un lien porte 25 % du trafic et les deux autres 37,5 %. Remèdes : 2 ou 4 membres (`lacp max-bundle`), ou bien accepter le déséquilibre.
- **D3** : un Po L3 donne **une** adjacence et un seul voisin de routage ; la perte d'un membre ne change pas la topologie de routage, et la répartition se fait par hachage. L'ECMP donne deux adjacences, une reconvergence du protocole quand un lien tombe, et une répartition par flux CEF.
- **D4** : le port n'entre pas proprement dans le bundle (suspendu), car sa configuration (accès, VLAN 30) diffère de celle de Po1. Bonne méthode : remettre le membre à zéro (`default interface`), lui appliquer la même configuration L2 que Po1, **puis** `channel-group`. Ensuite, toute modification se fait sur l'interface Port-channel.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW1 Po13 (un membre, e1/0) | `vtp` | Créer un VLAN sur SW1 | Annonces VTP vers `01:00:0c:cc:cc:cc` (SNAP 0x2003) : *Summary Advertisement* (domaine, révision, MD5) puis *Subset Advertisement* (liste des VLAN avec ID, nom, MTU). En v3, repère le *Primary ID* |
| W2 | SW3 e0/2 | `dtp` | Basculer `dynamic desirable` | Trames DTP (SNAP 0x2004) toutes les 30 s : TLV *Domain* (le nom VTP !), *Status* (TOS/TAS), *Type* (802.1Q/ISL), *Sender ID*. Après `nonegotiate`, plus rien |
| W3 | SW1 e0/0 | `lacp` ; colonnes `lacp.actor.state`, `lacp.partner.state` | Créer Po1 | LACPDU vers `01:80:c2:00:00:02` (Slow Protocols, 0x8809) : Actor/Partner *System ID*, *Key*, *Port*, et les 8 bits d'état : Activity, Timeout, Aggregation, Synchronization, Collecting, Distributing, Defaulted, Expired |
| W4 | SW1 e1/0 | `pagp` | Créer Po13 | PAgP vers `01:00:0c:cc:cc:cc` (SNAP 0x0104) : *Flags* (Slow hello, Auto mode), *Local/Partner Device ID*, *Group Capability* |
| W5 | SW1 e0/0 | `lacp` + colonne `frame.time_delta_displayed` | `lacp rate fast` | Les LACPDU passent de toutes les 30 s à toutes les 1 s ; le bit *Timeout* de l'Actor State passe à 1 (*Short Timeout*) |
| W6 | SW1 e0/0 | `lacp && lacp.actor.state.synchronization == 0` | `lacp max-bundle 2` | Sur les membres Hot-standby, l'Actor annonce *Synchronization = 0* : le port est maintenu hors du bundle par LACP, pas par une panne |

> **Procédure.** Les protocoles de contrôle L2 (VTP, DTP, PAgP, CDP) partagent l'adresse `01:00:0c:cc:cc:cc` : filtre par protocole, pas par MAC. Pour W1, capture **avant** de créer le VLAN pour voir la révision passer de N à N+1.

## 9. Exercices papier

**E1 — VTP.** SW-X (révision 12, serveur, domaine NETCORP) est connecté à un domaine NETCORP où le serveur est à la révision 8. VTP v2. Que se passe-t-il ? Et si SW-X était client ? Et avec VTP v3, sans être primaire ?

**E2 — DTP.** Côté A en `dynamic auto`, côté B en `trunk` avec `nonegotiate`. Quel est l'état de chaque côté ? Pourquoi est-ce dangereux ?

**E3 — Négociation.** Pour chaque paire, le bundle se forme-t-il ? `active`/`passive` · `passive`/`passive` · `desirable`/`auto` · `on`/`active` · `auto`/`auto`.

**E4 — LACP.** SW-A (system-priority 32768, MAC 0000.0000.000A) et SW-B (system-priority 100, MAC 0000.0000.0001). 6 liens, `max-bundle 4`. Qui décide ? Sur SW-B, les priorités de port valent 128 partout, sauf Gi1/0/5 et Gi1/0/6 à 10. Quels ports sont actifs ?

**E5 — Hachage.** Un serveur (une IP) envoie des sauvegardes vers un seul NAS (une IP) via un Po de 4 liens, en `src-dst-ip`. Quelle part des liens est utilisée ? Quelle méthode serait meilleure, et sous quelle condition ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : en v2, si le domaine et le mot de passe correspondent, la base de SW-X (révision 12) **remplace** celle du domaine partout. Client à la révision 12 : il peut aussi propager sa base, car un client à révision plus élevée est accepté (d'où la remise à 0 recommandée, en changeant le domaine ou en passant en transparent). En v3 : seul le primaire peut modifier, et SW-X est ignoré.
- **E2** : A reste en **access** et B est en **trunk**. Le trafic étiqueté de B est mal interprété par A, et le VLAN natif de B se retrouve dans le VLAN d'accès de A. C'est une incohérence silencieuse.
- **E3** : oui · non · oui · non · non.
- **E4** : SW-B décide, car sa priorité système (100) est la plus basse. Actifs : Gi1/0/5 et Gi1/0/6 (priorité 10), puis Gi1/0/1 et Gi1/0/2 (plus petits numéros parmi les ports à 128). Les ports 3 et 4 sont en hot-standby.
- **E5** : un seul lien, puisqu'il n'y a qu'un couple d'IP. Une méthode incluant les ports L4 (`src-dst-mixed-ip-port`) serait meilleure, à condition que l'application ouvre **plusieurs** sessions TCP.
</details>

## 10. Tickets de dépannage

État de départ : **solution du chapitre 5** (pense à `vtp primary vlan force` sur SW1 après le push).

```bash
python3 scripts/lab.py push  part02-layer2/ch05-trunks-etherchannel solutions
python3 scripts/lab.py run   part02-layer2/ch05-trunks-etherchannel SW1 "vtp primary vlan force"
python3 scripts/lab.py break part02-layer2/ch05-trunks-etherchannel T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Sur Po1, un membre apparaît avec le flag `s` sur SW2, et un des ports de secours est passé actif. » | ⭐ |
| **T2** | « Po24 est down. SW4 reste joignable, mais tout son trafic passe par SW3. » | ⭐ |
| **T3** | « Le VLAN 40 (invités) créé ce matin sur SW1 existe sur SW2 mais pas sur SW4. » | ⭐⭐ |
| **T4** | « Plus d'accès à Internet (198.51.100.1) depuis le campus. Les deux liens SW1-R1 sont up/up. » | ⭐⭐ |
| **T5** | « Le lien de secours SW3-SW4 ne transporte plus que le VLAN 1. » | ⭐ |
| **T6** | « Po1 est down alors que ses 4 liens physiques sont up. » | ⭐⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : `switchport trunk allowed vlan 10` a été appliqué au membre SW2 e0/3 seul. Sa configuration diffère donc de celle de Po1, et il est suspendu ; LACP active un port de secours à sa place. Correction : `default interface e0/3`, puis réappliquer la configuration de membre (trunk + `channel-group 1 mode passive` + `lacp rate fast`).
- **T2** : SW2 et SW4 sont tous deux en `mode passive` : personne n'initie. Correction : `active` d'au moins un côté.
- **T3** : SW4 a changé de domaine VTP (`NETCORP-LAB`) et n'accepte plus les annonces de NETCORP. Correction : `vtp domain NETCORP` (avec le mot de passe).
- **T4** : R1 est passé en `mode on` alors que SW1 est en LACP `active`. Le bundle ne se forme pas, et Po10 tombe. Correction : `no channel-group` puis `channel-group 10 mode active` sur R1.
- **T5** : les deux côtés sont en `dynamic auto` : personne ne propose de trunk. Correction : `switchport mode trunk` + `switchport nonegotiate` des deux côtés.
- **T6** : `port-channel min-links 4` alors que `lacp max-bundle 2` limite le bundle à 2 membres actifs. La condition ne peut jamais être remplie (flag `M`). Correction : `port-channel min-links 2`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part02-layer2/ch05-trunks-etherchannel
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 5` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Les 4 rôles VTP et ce que chacun fait des annonces ?
2. Les 3 types d'annonces VTP ?
3. Pourquoi faut-il remettre la révision à 0 avant de connecter un switch, et comment ?
4. Qu'apporte VTP v3 (au moins 3 éléments) ?
5. Quel est le mode DTP par défaut sur Catalyst ? Quelle combinaison ne forme jamais de trunk ?
6. Quelle condition VTP DTP exige-t-il ?
7. Les MAC de destination de LACP et de PAgP ?
8. Que signifient les flags `SU`, `RU`, `SM`, `P`, `H`, `s`, `I` ?
9. Quels paramètres doivent être identiques entre les membres d'un bundle ?
10. Pourquoi préférer LACP à `on`, même entre deux switchs Cisco ?

<details>
<summary>✅ Réponses</summary>

1. Server : crée et propage. Client : applique, ne crée rien. Transparent : relaie sans appliquer, VLAN locaux. Off : n'applique ni ne relaie.
2. Summary (toutes les 300 s et après un changement), subset (après un changement), client request.
3. Un switch à révision plus élevée peut écraser la base VLAN du domaine. On change le domaine, ou on passe en transparent puis on revient, pour remettre la révision à 0.
4. Le serveur primaire (seul autorisé à modifier), les VLAN étendus 1006-4094, la propagation de la configuration MST, et un mot de passe caché.
5. Dynamic auto (selon le livre). Auto/auto ne forme jamais de trunk.
6. Le même domaine VTP des deux côtés.
7. LACP `01:80:C2:00:00:02` · PAgP `01:00:0C:CC:CC:CC`.
8. S couche 2, R couche 3, U en service, M min-links non atteint, P agrégé, H hot-standby, s suspendu, I individuel (aucun partenaire de négociation).
9. Type de port (L2/L3), mode (accès/trunk), VLAN natif, VLAN autorisés, vitesse, duplex, MTU (L3), load-interval, storm-control.
10. LACP vérifie que les deux bouts sont bien reliés **entre eux** et détecte la perte d'un membre même si le lien physique reste up. `on` n'offre aucun contrôle.
</details>

**Checklist** — je sais :

- [ ] configurer, vérifier et sécuriser VTP (v2 et v3), et expliquer le risque de la révision ;
- [ ] prédire et vérifier le résultat de chaque combinaison DTP ;
- [ ] construire des bundles LACP, PAgP et L3, et les vérifier ;
- [ ] appliquer min-links, max-bundle, les priorités et rate fast ;
- [ ] dépanner un bundle à partir de ses flags et de ses compteurs ;
- [ ] choisir une méthode de hachage adaptée.

## 13. Pour aller plus loin

- **Intégration de la partie II** : le campus NetCorp complet avec des pannes croisées est la journée 1 du [chapitre 30](../../part10-final/ch30-integration/README.md).
- ➡️ [Partie III — Chapitre 6 : IP Routing Essentials](../../part03-routing/ch06-routing-essentials/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. Les items 3.1.a et 3.1.b du blueprint sont des items de **dépannage** : ici tu construis, puis tu casses et répares toi-même en aveugle (étape 8). Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part02-layer2/ch05-trunks-etherchannel initial` (rien de configuré : ni VLAN, ni trunk, ni VTP).

**Contexte.** Politique NetCorp pour ce bâtiment : **pas de VTP** (VLAN créés localement), **pas de DTP**, EtherChannels négociés, VLAN natif 999 inutilisé.

**Exigences**

1. VTP désactivé sur les 4 switchs (`off` si l'image l'accepte, sinon `transparent`). VLAN 10 DATA, 20 VOICE, 30 SERVERS et 999 NATIVE-UNUSED créés **localement** partout.
2. **Po1** SW1 ↔ SW2 (e0/0-3) en LACP : SW1 **initie** la négociation, SW2 ne fait que répondre. Détection de panne en 3 s. Si moins de 2 membres sont actifs, Po1 doit tomber.
3. **Po13** SW1 ↔ SW3 (SW1 e1/0-1, SW3 e0/0-1) en PAgP : SW1 initie, SW3 répond, et chaque côté exige des trames PAgP de l'autre.
4. **Po24** SW2 ↔ SW4 (SW2 e1/0-1, SW4 e0/0-1) en LACP, les deux côtés initient.
5. Tous les trunks (Po1, Po13, Po24 et le lien SW3 e0/2 ↔ SW4 e0/2) : 802.1Q, natif 999, VLAN autorisés **10, 20, 30 uniquement**, DTP désactivé.
6. **Po10** SW1 ↔ R1 (SW1 e1/2-3, R1 e0/0-1) en LACP, **couche 3** : SW1 10.1.101.101/24, R1 10.1.101.1/24 ; route par défaut de SW1 vers R1.
7. SVI 10 et 20 sur SW1 (.254) ; ports d'accès : SW3 e0/3 → 10, SW4 e0/3 → 20, SW4 e1/0 → 10. PC1 → PC3, PC1 → PC2, PC2 → 198.51.100.1 doivent fonctionner.
8. **Dépannage en aveugle** (5 min) : fais exécuter `python3 scripts/lab.py break part02-layer2/ch05-trunks-etherchannel T6` par quelqu'un d'autre, ou sans lire le ticket. Répare, et note la commande décisive.

**Contraintes**

- C1 : la configuration L2 des trunks se tape sur les interfaces **Port-channel**, pas sur les membres (sauf ce que l'agrégation exige).
- C2 : aucune commande `switchport mode dynamic …`.
- C3 : pas de `vtp domain` ni de `vtp password`.

**Grille (10 points)** : VTP/VLAN (1) · Po1 avec modes, rate fast et min-links (2) · Po13 PAgP non-silent (1) · Po24 (1) · trunks conformes partout, DTP off (2) · Po10 L3 + route (1) · SVI/accès/connectivité (1) · ticket réparé avec commande décisive notée (1).

```bash
python3 scripts/lab.py check part02-layer2/ch05-trunks-etherchannel --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! Tous les switchs
vtp mode off                         ! ou : vtp mode transparent
vlan 10
 name DATA
vlan 20
 name VOICE
vlan 30
 name SERVERS
vlan 999
 name NATIVE-UNUSED
! SW1
interface range Ethernet0/0 - 3
 channel-group 1 mode active
 lacp rate fast
interface Port-channel1
 switchport trunk encapsulation dot1q
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,20,30
 switchport mode trunk
 switchport nonegotiate
 port-channel min-links 2
interface range Ethernet1/0 - 1
 channel-group 13 mode desirable non-silent
interface Port-channel13
 (même bloc trunk)
ip routing
interface range Ethernet1/2 - 3
 no switchport
 channel-group 10 mode active
interface Port-channel10
 no switchport
 ip address 10.1.101.101 255.255.255.0
ip route 0.0.0.0 0.0.0.0 10.1.101.1
interface Vlan10
 ip address 172.16.10.254 255.255.255.0
interface Vlan20
 ip address 172.16.20.254 255.255.255.0
! SW2 : e0/0-3 mode passive + lacp rate fast ; Po1 même bloc trunk ; e1/0-1 mode active ; Po24 même bloc trunk
! SW3 : e0/0-1 mode auto non-silent ; Po13 bloc trunk ; e0/2 bloc trunk (sans Po) ; e0/3 access 10
! SW4 : e0/0-1 mode active ; Po24 bloc trunk ; e0/2 bloc trunk ; e0/3 access 20 ; e1/0 access 10 (+ portfast)
! R1 : e0/0-1 channel-group 10 mode active ; Po10 ip address 10.1.101.1 255.255.255.0
```

- **« SW1 initie, SW2 répond »** = active / passive (LACP), desirable / auto (PAgP). « Les deux initient » = active / active. Le `check` lit les flags dans `show lacp internal` (A/P) et `show pagp neighbor`.
- **`lacp rate fast`** se configure sur les **membres**, et des deux côtés pour une détection symétrique ; `port-channel min-links` sur le Po.
- **Trunks** : avec `switchport mode trunk` + `switchport nonegotiate` sur le Po, les membres héritent. Sur IOL, `switchport trunk encapsulation dot1q` reste nécessaire avant `mode trunk`.
- **Pièges** : créer les Po en LACP avant d'avoir mis `no switchport` sur les membres de Po10 (il faut alors supprimer le Po et recommencer) ; oublier le lien SW3-SW4 (exigence 5 le compte) ; `allowed vlan 10,20,30` sans le natif 999 : correct ici, le natif n'a pas besoin d'être autorisé pour que les BPDU et CDP passent, et aucun hôte n'y est.
- **Étape 8 (T6)** : Po1 est down alors que les 4 liens sont up ; `show etherchannel summary` → `SM` ; `show running-config interface Port-channel1` → `min-links` trop élevé ou membres suspendus ; commande décisive : `show etherchannel summary` + `show lacp internal`.
</details>
