# Chapitre 30 — Lab d'intégration NetCorp et examens blancs

| | |
|---|---|
| 📖 **Livre** | Chapitre 30 « Final Preparation » (p. 926-931) : conseils de préparation, outils, plan de révision |
| 🎯 **Blueprint ENCOR v1.2** | Tous les domaines : le lab mobilise 1.x, 2.x, 3.x, 4.x et 5.x ; les examens blancs couvrent les six domaines selon leur poids |
| 🏷️ **Tags** | 🔁 révision · 🧪 intégration · ⏱️ examen blanc |
| ⏱️ **Durée** | Lab ≈ 6 journées de 2 à 3 h · Examens blancs : 60 min (50 questions) ou 120 min (100 questions) |
| 🖥️ **Ressources EVE-NG** | 10 nœuds IOL (3 L2, 4 L3, 3 hôtes) ≈ 5 Go |
| ✅ **Prérequis** | Parties I à IX du workbook |

> Le livre termine par un chapitre court : des conseils pour le jour de l'examen, l'accès au moteur d'examens de Pearson et un plan de révision en deux étapes. Le workbook le transpose en pratique : un **lab d'intégration** qui reprend en six « journées » ce que vous avez construit chapitre par chapitre, et un **moteur d'examens blancs** chronométrés alimenté par une banque de 100 questions **originales** (aucune question du livre ni de l'examen).

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé-journées-1-et-2) · 6. [Niveau 2](#6-lab-niveau-2--autonome-journées-3-à-5) · 7. [Niveau 3](#7-niveau-3--défis-journée-6) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Examens blancs et auto-évaluation](#12-examens-blancs-et-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`lab/`](lab/) · [`checks.py`](checks.py) · [`examens/examen.py`](examens/examen.py) · [`examens/questions.yaml`](examens/questions.yaml)

---

## 1. Objectifs

- Construire un réseau d'entreprise complet en enchaînant, sans guide pas à pas, les technologies des chapitres 2 à 26.
- Vérifier chaque couche avant de passer à la suivante, et savoir lire les symptômes d'une couche inférieure cassée.
- Dépanner des pannes qui traversent plusieurs domaines (L2, routage, BGP, NAT, VPN).
- Gérer son temps sur un examen blanc chronométré et identifier ses domaines faibles.
- Bâtir un plan de révision final à partir des résultats.

## 2. Correspondance livre ↔ workbook

| Livre (chapitre 30) | Pages | Dans ce chapitre |
|---|---|---|
| Getting Ready | 926-927 | §13 « Le jour J » (conseils reformulés) |
| Tools for Final Preparation | 927-930 | §12 : moteur d'examens blancs du workbook (mode révision ≈ *Study Mode*, mode chronométré ≈ examen simulé) |
| Suggested Plan for Final Review/Study | 930 | §13 « Plan de révision » : sujets clés → flashcards et auto-évaluations des chapitres, puis examens blancs |
| Summary | 930 | — |

Correspondance des journées du lab avec les chapitres du workbook :

| Journée | Thème | Chapitres |
|---|---|---|
| J1 | VLAN, trunks 802.1Q, LACP, Rapid PVST+, protections STP | 1, 2, 3, 5 |
| J2 | SVI, HSRPv2 avec suivi d'objet, OSPF (point à point, passive) | 8, 9, 15 |
| J3 | eBGP double FAI, local preference, AS-path prepend, filtrage, PAT | 11, 12, 15 |
| J4 | GRE over IPsec (profil, mode transport), OSPF dans le tunnel, routage récursif | 16 |
| J5 | NTP hiérarchique, SSH v2, comptes locaux scrypt | 15, 26 |
| J6 | Dépannage multi-domaines, bascules | tous |

## 3. La topologie

![Topologie du chapitre 30](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| HQ-ACC1 | switch d'accès (VLAN 10 DATA, 20 VOICE) | — |
| HQ-DSW1 | distribution L3 : racine STP et HSRP actif du VLAN 10 | Lo0 10.255.255.101 · .252 des VLAN · e0/3 10.1.101.101 |
| HQ-DSW2 | distribution L3 : racine STP et HSRP actif du VLAN 20 | Lo0 10.255.255.102 · .253 des VLAN · e0/3 10.1.102.102 |
| HQ-EDGE1 | routeur de bordure : OSPF, BGP AS 65001, PAT, tunnel vers l'agence, NTP | Lo0 10.255.255.1 · e0/2 100.64.1.1 · e0/3 100.64.2.1 · Tunnel0 172.31.11.1 |
| ISP1 | FAI1 (AS 64501), source NTP · **fourni prêt** | Lo1 198.51.100.1/24 · 100.64.1.2 · 100.64.11.1 |
| ISP2 | FAI2 (AS 64502) · **fourni prêt** | Lo1 192.0.2.1/24 · 100.64.2.2 |
| BR1-RTR | routeur de l'agence 1 | Lo0 10.255.255.11 · e0/0 100.64.11.2 · 172.17.10.254 · Tunnel0 172.31.11.2 |
| HQ-PC1 / HQ-PC2 / BR1-PC1 | postes (IOL sans routage) | 172.16.10.11 · 172.16.20.11 · 172.17.10.11 |

Plage publique de NetCorp : **203.0.113.0/24** (documentation, RFC 5737). Adresse de PAT : 203.0.113.1. Les liens WAN utilisent 100.64.0.0/10 (RFC 6598).

**État de départ** : adressage IP des routeurs et des postes, FAI configurés. Les switchs n'ont que leur nom, `ip routing` et le lien routé vers HQ-EDGE1. Rien d'autre : c'est à vous.

```bash
python3 scripts/lab.py build part10-final/ch30-integration --start
```

> **Méthode.** Une journée = une couche. Terminez chaque journée par sa validation (`check --level N`) avant d'attaquer la suivante : une panne de couche 2 oubliée en J1 ressemble à un problème BGP en J3.

## 4. Les concepts en schémas

### 4.1 Un paquet de HQ-PC1 vers Internet

```mermaid
flowchart LR
    PC1["HQ-PC1<br/>172.16.10.11"] -->|"VLAN 10<br/>accès"| ACC1["HQ-ACC1"]
    ACC1 -->|"trunk 802.1Q<br/>racine VLAN 10"| DSW1["HQ-DSW1<br/>HSRP actif .254"]
    DSW1 -->|"OSPF<br/>route par défaut E2"| EDGE1["HQ-EDGE1<br/>PAT → 203.0.113.1"]
    EDGE1 -->|"BGP<br/>local-pref 200"| ISP1["FAI1"]
    ISP1 --> NET(("Internet"))
    NET -.->|"retour vers 203.0.113.0/24<br/>AS-path le plus court"| ISP1
```

À chaque saut, une technologie et une commande de vérification : `show interfaces trunk` · `show standby brief` · `show ip route 0.0.0.0` · `show ip bgp 0.0.0.0` · `show ip nat translations`.

### 4.2 Contrôler les deux sens du trafic Internet

```mermaid
flowchart TB
    subgraph Sortant["Trafic sortant : choisi par NetCorp"]
        A1["route-map ISP1-IN<br/>local-preference 200"] --> A2["meilleure route par défaut<br/>via FAI1"]
    end
    subgraph Entrant["Trafic entrant : suggéré aux autres AS"]
        B1["route-map ISP2-OUT<br/>prepend 65001 65001"] --> B2["203.0.113.0/24 paraît<br/>plus long via FAI2"]
    end
    subgraph Filtre["Ne jamais devenir AS de transit"]
        C1["prefix-list NETCORP-OUT<br/>203.0.113.0/24 seulement"]
    end
```

### 4.3 L'agence : tunnel chiffré et sortie Internet par le siège

```mermaid
flowchart LR
    BRPC["BR1-PC1"] --> BR1["BR1-RTR"]
    BR1 ==>|"Tunnel0 GRE/IPsec<br/>OSPF area 0"| EDGE1["HQ-EDGE1"]
    BR1 -.->|"route hôte 100.64.1.1/32<br/>vers FAI1 (underlay)"| ISP1["FAI1"]
    EDGE1 -->|"PAT"| NET(("Internet"))
    EDGE1 --> HQ["LAN du siège"]
```

La route par défaut de l'agence arrive **par OSPF dans le tunnel** : tout son trafic Internet passe par le siège (sécurité centralisée). Pour éviter le routage récursif, l'extrémité du tunnel (100.64.1.1) doit rester joignable **hors** du tunnel : d'où la route hôte statique.

### 4.4 Les redondances du siège

```mermaid
flowchart TB
    L1["Lien DSW1 e0/3 coupé"] --> T1["track 1 passe down"]
    T1 --> H1["priorité HSRP 110 − 20 = 90"]
    H1 --> H2["DSW2 (100) préempte :<br/>passerelle du VLAN 10"]
    F1["FAI1 coupé"] --> F2["session BGP perdue"]
    F2 --> F3["route par défaut via FAI2<br/>(local-pref 100)"]
    F3 --> F4["PAT inchangé : 203.0.113.0/24<br/>annoncé aussi à FAI2"]
```

## 5. Lab niveau 1 — guidé (journées 1 et 2)

### Journée 1 — Campus L2

Objectif : HQ-PC1 et HQ-PC2 dans leurs VLAN, trunks propres, Po1 en LACP, racines STP réparties.

1. Sur les trois switchs : `vtp mode transparent`, `spanning-tree mode rapid-pvst`, VLAN 10 (DATA), 20 (VOICE), 999 (NATIVE-UNUSED).
2. Trunks ACC1 ↔ DSW1/DSW2 et membres de Po1 : encapsulation dot1q, VLAN natif 999, VLAN autorisés 10 et 20.
3. Po1 : `channel-group 1 mode active` sur DSW1 e0/1-2 **et** DSW2 e0/1-2, puis la même configuration de trunk sur `interface Port-channel1`.
4. Racines : DSW1 priorité 24576 pour le VLAN 10 et 28672 pour le VLAN 20 ; l'inverse sur DSW2.
5. Ports des postes sur ACC1 : mode access, VLAN, `spanning-tree portfast`, `spanning-tree bpduguard enable`.

Vérifier : `show interfaces trunk`, `show etherchannel summary` (Po1 **SU**, membres **P**), `show spanning-tree vlan 10` (« This bridge is the root » sur DSW1).

Validation : `python3 scripts/lab.py check part10-final/ch30-integration --level 1`

### Journée 2 — Passerelles et OSPF

1. SVI VLAN 10 et 20 sur DSW1 (.252) et DSW2 (.253), `standby version 2`, groupe = numéro de VLAN, IP virtuelle .254.
2. Priorité 110 + `preempt` sur la racine du VLAN (DSW1 pour 10, DSW2 pour 20), 100 sur l'autre.
3. `track 1 interface Ethernet0/3 line-protocol` et `standby <g> track 1 decrement 20` sur toutes les SVI.
4. OSPF processus 1, aire 0 : Lo0, lien vers EDGE1 (type point à point des deux côtés), SVI en `passive-interface`.
5. Sur HQ-EDGE1 : OSPF sur e0/0, e0/1 et Lo0.

Vérifier : `show standby brief`, `show ip ospf neighbor` sur EDGE1 (deux voisins FULL), ping de HQ-PC1 vers 10.255.255.1.

Validation : `--level 2`

## 6. Lab niveau 2 — autonome (journées 3 à 5)

### Journée 3 — Internet

Cahier des charges :

- eBGP vers FAI1 (100.64.1.2, AS 64501) et FAI2 (100.64.2.2, AS 64502) ; les FAI envoient une route par défaut.
- Annoncer **uniquement** 203.0.113.0/24 (route statique vers Null0 + `network`), aux deux FAI.
- Sortie préférée par FAI1 (local preference) ; entrée préférée par FAI1 (AS-path prepend vers FAI2).
- Injecter la route par défaut dans OSPF.
- PAT des réseaux 172.16.0.0/16 et 172.17.0.0/16 vers 203.0.113.1 (pool d'une adresse, `overload`), avec les bons rôles inside/outside.

Vérifier : `show ip bgp summary`, `show ip bgp 0.0.0.0` (meilleur chemin via 100.64.1.2), `show ip bgp 203.0.113.0` **sur ISP2**, ping de HQ-PC2 vers 192.0.2.1, `show ip nat translations`.

### Journée 4 — Agence

- Sur BR1-RTR : route hôte vers 100.64.1.1 via FAI1 (pas de route par défaut statique).
- GRE over IPsec entre 100.64.1.1 et 100.64.11.2 : ISAKMP AES-256, SHA-256, groupe 14, clé prépartagée `NETCORP-VPN` ; transform set ESP AES-256 / SHA-256 en **mode transport** ; profil IPsec appliqué au tunnel.
- Tunnel0 : 172.31.11.0/30, `ip mtu 1400`, `ip tcp adjust-mss 1360`, OSPF point à point.
- OSPF à l'agence : Lo0, LAN (passif), tunnel. Le LAN de l'agence doit pouvoir sortir sur Internet par le siège.

Vérifier : `show crypto isakmp sa` (QM_IDLE), `show crypto ipsec sa` (compteurs encaps/decaps), `show ip route 100.64.1.1` sur BR1-RTR, ping de BR1-PC1 vers 172.16.10.11 et 198.51.100.1.

### Journée 5 — Services

- NTP : HQ-EDGE1 se synchronise sur FAI1 ; DSW1, DSW2 et BR1-RTR sur 10.255.255.1.
- SSH v2 sur EDGE1, DSW1, DSW2, BR1-RTR : domaine `netcorp.local`, clé RSA 2048, compte local `admin` (scrypt), vty en SSH seulement avec `login local`.

Vérifier : `show ntp status`, `show ntp associations`, `show ip ssh`, `ssh -l admin 10.255.255.11` depuis HQ-EDGE1.

Validation : `--level 3`, `--level 4`, `--level 5`.

## 7. Niveau 3 — défis (journée 6)

| Défi | Énoncé | Piste |
|---|---|---|
| D1 | Coupez HQ-DSW1 e0/3. HQ-PC1 doit garder Internet en moins de 10 s. Mesurez. | `ping … repeat 1000 timeout 1` depuis HQ-PC1 ; `show standby` ; réglez les timers HSRP (`standby 10 timers msec …`) |
| D2 | Coupez HQ-EDGE1 e0/2. Combien de temps avant que la route par défaut passe par FAI2 ? Et le tunnel de l'agence ? | Timers BGP ; le tunnel est sourcé sur e0/2 : que faudrait-il pour le garder ? (source loopback annoncée aux deux FAI, ou second tunnel) |
| D3 | Remplacez la route statique de BR1-RTR par un suivi IP SLA de 100.64.11.1. | ch. 24 : `ip sla`, `track … ip sla … reachability`, `ip route … track` |
| D4 | Rendez FAI2 préféré pour le seul trafic de HQ-PC2 vers 192.0.2.0/24, sans toucher au BGP. | PBR sur HQ-EDGE1 (ch. 6), mais pensez au retour et au PAT |
| D5 | Protégez les vty de tous les routeurs : seulement depuis 10.255.255.0/24 et 172.16.10.0/24. | `access-class` ; testez depuis HQ-PC2 |
| D6 | Chronométrez-vous : reconstruisez J1 à J5 depuis l'état de départ en moins de 2 h 30, sans notes. | C'est la meilleure mesure de votre maîtrise de la configuration |

## 8. Wireshark

| Capture | Ce qu'on doit voir |
|---|---|
| HQ-EDGE1 e0/2 pendant un ping BR1-PC1 → HQ-PC1 | uniquement de l'**ESP** (protocole 50) entre 100.64.1.1 et 100.64.11.2 : ni GRE ni ICMP en clair |
| HQ-EDGE1 e0/2 au démarrage du tunnel | ISAKMP (UDP 500) : Main Mode puis Quick Mode |
| HQ-EDGE1 e0/2 pendant un ping HQ-PC1 → 198.51.100.1 | ICMP avec la source **203.0.113.1** (le PAT a traduit 172.16.10.11) |
| HQ-DSW1 e0/1 (membre de Po1) | LACPDU (slow protocols, 01:80:c2:00:00:02) ; HSRPv2 vers 224.0.0.102 UDP 1985 |
| HQ-EDGE1 e0/2 pendant `clear ip bgp 100.64.1.2` | TCP 179 : OPEN, KEEPALIVE, UPDATE avec la route par défaut |

## 9. Exercices papier

**E1 — Budget temps.** Un examen de 100 questions dure 120 minutes. Vous passez 30 s sur 60 questions faciles. Combien de temps reste-t-il en moyenne pour chacune des autres ?

**E2 — BGP.** HQ-EDGE1 reçoit 0.0.0.0/0 de FAI1 (local preference 200, AS-path 64501) et de FAI2 (local preference 100, AS-path 64502). FAI1 tombe. Quelle route est installée et pourquoi ? Que se passe-t-il au retour de FAI1 ?

**E3 — PAT.** HQ-PC1 ouvre trois sessions vers 198.51.100.1. Écrivez la table de traduction attendue (inside local, inside global, outside global) avec des ports plausibles.

**E4 — MTU du tunnel.** GRE (24 octets, en-tête IP externe compris) + ESP en mode transport (≈ 36 à 58 octets selon le chiffrement et le padding). Pourquoi `ip mtu 1400` et `ip tcp adjust-mss 1360` laissent-ils de la marge sur un lien à 1500 ?

**E5 — HSRP.** DSW1 (110, preempt, track −20) et DSW2 (100, preempt). DSW1 e0/3 tombe puis revient. Décrivez la séquence des rôles.

**E6 — Ordre de dépannage.** BR1-PC1 n'atteint pas Internet ; HQ-PC1 si. Dans quel ordre vérifiez-vous BR1-RTR, le tunnel, OSPF et le NAT ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 60 × 30 s = 30 min ; il reste 90 min pour 40 questions, soit 2 min 15 s chacune.
- **E2** : la route via FAI2 (seule restante). Au retour de FAI1, sa route redevient meilleure (local preference 200 > 100) dès que la session est rétablie et la route reçue.
- **E3** : trois lignes `icmp/tcp 203.0.113.1:<port> 172.16.10.11:<port> 198.51.100.1:<port>` : une seule adresse globale, ports distincts.
- **E4** : 1400 + 24 (GRE et IP externe) + 58 (pire cas ESP en mode transport) = 1482, sous 1500 ; le MSS 1360 = 1400 − 40 (en-têtes IP et TCP) évite la fragmentation des sessions TCP.
- **E5** : DSW1 passe à 90 < 100 → DSW2 préempte et devient actif. Au retour, DSW1 remonte à 110 > 100 → il préempte et redevient actif.
- **E6** : de l'agence vers Internet, couche par couche : passerelle de BR1-PC1 → route par défaut de BR1-RTR (OSPF via Tunnel0 ?) → état du tunnel et d'IPsec → retour sur HQ-EDGE1 (route vers 172.17.10.0/24) → ACL NAT-INSIDE (172.17 inclus ?). Comme HQ-PC1 fonctionne, le BGP et le NAT outside sont sains.
</details>

## 10. Tickets de dépannage

État de départ : **solution complète** (journée 5).

```bash
python3 scripts/lab.py push  part10-final/ch30-integration solutions
python3 scripts/lab.py break part10-final/ch30-integration T1
```

| Ticket | Symptôme | Domaines | Difficulté |
|---|---|---|---|
| **T1** | « Le VLAN 20 fonctionne, mais la supervision montre que tout son trafic traverse Po1, et HQ-DSW2 n'est plus racine du VLAN 20. » | L2 | ⭐⭐ |
| **T2** | « Po1 est tombé entre les distributions ; le trafic passe par HQ-ACC1 et la console de DSW1 parle de LACP. » | L2 | ⭐ |
| **T3** | « Depuis ce matin, tout le trafic Internet sort par FAI2, plus cher. Aucun lien n'est tombé. » | BGP | ⭐⭐ |
| **T4** | « L'agence joint le siège mais plus Internet. Le siège n'a aucun problème. » | NAT | ⭐⭐ |
| **T5** | « L'agence est isolée. Tunnel0 est up/up des deux côtés, mais OSPF ne voit plus de voisin. » | VPN | ⭐⭐ |
| **T6** | « Le tunnel de l'agence monte et tombe toutes les minutes ; les logs parlent de routage récursif. » | VPN, routage | ⭐⭐⭐ |
| **T7** | « Le VLAN 10 n'atteint plus rien au-delà de sa passerelle ; le VLAN 20 va bien. HSRP n'a pas basculé. » | OSPF, HSRP | ⭐⭐⭐ |
| **T8** | « Plus personne ne sort sur Internet. BGP est établi avec les deux FAI. Ça remarche si on coupe FAI1. » | NAT | ⭐⭐ |

Chaque ticket peut se résoudre en moins de 15 minutes : chronométrez-vous, c'est l'entraînement aux questions de dépannage de l'examen.

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : HQ-ACC1 e0/1 n'autorise plus le VLAN 20 et DSW1 a reçu la priorité 4096 pour ce VLAN. Correction : `switchport trunk allowed vlan add 20` sur ACC1 e0/1, `spanning-tree vlan 20 priority 28672` sur DSW1.
- **T2** : DSW2 est passé en `channel-group 1 mode on` alors que DSW1 négocie en LACP. Correction : `channel-group 1 mode active` sur DSW2 e0/1-2.
- **T3** : la route-map ISP1-IN fixe la local preference à 50 (< 100 par défaut de FAI2). Correction : `set local-preference 200`, puis `clear ip bgp * soft in`.
- **T4** : l'ACL NAT-INSIDE ne contient plus 172.17.0.0/16. Correction : `permit 172.17.0.0 0.0.255.255`.
- **T5** : la clé ISAKMP de BR1-RTR est fausse (NETCORP-VPX). GRE seul ne surveille rien : l'interface reste up/up même si IPsec échoue. Correction : `crypto isakmp key NETCORP-VPN address 100.64.1.1`.
- **T6** : la route hôte vers 100.64.1.1 a été remplacée par une route par défaut statique de distance 250 : la route par défaut OSPF (110), apprise par le tunnel, gagne → la destination du tunnel est routée dans le tunnel. Correction : supprimer la statique 250, remettre `ip route 100.64.1.1 255.255.255.255 100.64.11.1`.
- **T7** : `passive-interface Ethernet0/3` sur DSW1 (plus d'adjacence avec EDGE1) et le suivi HSRP a été supprimé : DSW1 reste actif sans route vers l'extérieur. Correction : `no passive-interface Ethernet0/3`, recréer `track 1 interface Ethernet0/3 line-protocol`. Leçon : suivre la ligne ne détecte pas une perte d'adjacence ; un suivi de route (`track 2 ip route 0.0.0.0 0.0.0.0 reachability`) serait plus robuste.
- **T8** : `ip nat outside` a disparu de HQ-EDGE1 e0/2 : les paquets sortent par FAI1 avec leur source privée. Correction : `ip nat outside` sur e0/2.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part10-final/ch30-integration            # tout
python3 scripts/lab.py check part10-final/ch30-integration --level 3  # journées 1 à 3
```

Un niveau qui échoue après un `break` vous indique la journée (donc la couche) touchée : c'est un bon point de départ du dépannage.

## 12. Examens blancs et auto-évaluation

### 12.1 Le moteur d'examens

Banque : 100 questions originales, réparties selon le poids des domaines v1.2 (D1 15 · D2 10 · D3 30 · D4 10 · D5 20 · D6 15). Chaque question renvoie au chapitre du workbook à relire.

```bash
cd part10-final/ch30-integration/examens
python3 examen.py                          # 50 questions pondérées, 60 min
python3 examen.py --n 100 --minutes 120    # banque entière
python3 examen.py --domaine 5 --n 20       # un domaine
python3 examen.py --revision               # sans chrono, corrigé immédiat
python3 examen.py --seed 7                 # tirage reproductible
```

Règles du moteur : choix mélangés à chaque tirage, réponses multiples sous la forme `AC`, `?` pour passer une question (on y revient à la fin), pas de retour sur une question répondue. À la fin : score par domaine, score **indicatif** sur 1000 (le barème officiel n'est pas publié), corrigé des erreurs, domaines sous 70 %.

> La banque est un outil de révision, pas une copie de l'examen. Le vrai examen comporte aussi d'autres formats (glisser-déposer, simulations). Ajoutez vos propres questions dans `questions.yaml` en suivant le format existant.

### 12.2 Questions d'auto-évaluation

1. Pourquoi aligner racine STP et HSRP actif ?
2. Quelle différence d'effet entre local preference et AS-path prepend ?
3. Pourquoi le siège ne doit-il annoncer que 203.0.113.0/24 aux FAI ?
4. Pourquoi l'interface Tunnel0 reste-t-elle up/up alors que l'IPsec ne monte pas ?
5. Comment éviter le routage récursif sur un tunnel ?
6. Quel est le rôle du mode transport dans le profil IPsec du tunnel ?
7. Pourquoi HQ-EDGE1 sert-il de serveur NTP interne plutôt que chaque équipement interroge FAI1 ?
8. Quel score viser aux examens blancs avant l'examen réel ?

<details>
<summary>✅ Réponses</summary>

1. Pour que le chemin L2 vers la passerelle active soit direct, sans traverser le lien inter-distribution.
2. La local preference choisit la **sortie** dans l'AS ; le prepend influence l'**entrée** en allongeant l'AS-path vu par les autres AS.
3. Pour ne pas devenir AS de transit (annoncer à un FAI les routes de l'autre) ni divulguer l'adressage interne.
4. GRE n'a pas de keepalive par défaut : l'interface est up dès que la source est up et la destination routable.
5. Joindre la destination du tunnel par une route qui ne passe pas par le tunnel (route hôte statique, filtrage de l'IGP du tunnel, VRF de transport).
6. GRE ajoute déjà un en-tête IP externe : le mode transport évite un second en-tête IP (économie de 20 octets).
7. Hiérarchie : une seule source externe, une strate cohérente, moins de dépendances vers Internet.
8. Le workbook vise 80 % de manière régulière sur des tirages différents, et aucun domaine sous 70 %.
</details>

**Checklist** — je sais :

- [ ] reconstruire J1 à J5 sans notes ;
- [ ] valider chaque journée et interpréter un niveau en échec ;
- [ ] résoudre les huit tickets en moins de 15 minutes chacun ;
- [ ] tenir 50 questions en 60 minutes avec plus de 80 % ;
- [ ] citer mes deux domaines les plus faibles et le plan pour les remonter.

## 13. Pour aller plus loin

### Plan de révision (transposition du plan du livre)

Le livre propose deux étapes : revoir les sujets clés et les quiz de début de chapitre, puis s'entraîner sur le moteur d'examens. Dans le workbook :

| Semaine | Travail |
|---|---|
| S-4 | Examen blanc de diagnostic (`--n 100 --minutes 120`). Noter les domaines sous 70 %. |
| S-3 | Pour chaque domaine faible : relire les cheatsheets, refaire flashcards et auto-évaluations des chapitres concernés, refaire leurs tickets. |
| S-2 | Lab d'intégration J1 à J6 ; examens `--domaine` sur les domaines faibles. |
| S-1 | Trois examens de 50 questions (graines différentes), module Δ v1.2 (ch. 31), tickets chronométrés. |
| J-1 | Cheatsheets seulement, repos. |

### Le jour J (d'après les conseils du livre, reformulés)

- Suivre sa progression avec un tableau des objectifs du blueprint.
- Compter environ une minute par question en moyenne ; les questions simples dégagent du temps pour les autres. Surveiller l'horloge régulièrement.
- Prévoir le trajet et arriver en avance ; dormir plutôt que réviser toute la nuit.
- Le centre garde téléphone et montre ; des bouchons d'oreille peuvent aider.
- Noter les sujets difficiles juste après l'examen, pour les retravailler quel que soit le résultat.

### Liens

- ⬅️ [Chapitre 29 — Outils d'automatisation](../../part09-sdn/ch29-automation-tools/README.md)
- ➡️ [Chapitre 31 — Module Δ v1.2](../ch31-delta-v12/README.md)
- 📚 [Partie finale — vue d'ensemble](../README.md)
