# Chapitre 18 — Wireless Infrastructure

| | |
|---|---|
| 📖 **Livre** | Chapitre 18 « Wireless Infrastructure » (p. 542-571) |
| 🎯 **Blueprint ENCOR v1.2** | — (domaine Wireless retiré de la v1.2) |
| 🏷️ **Tags** | 📘 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 2 h 30 · Labs ≈ 4 h (dont ≈ 30 min de premier démarrage des vWLC) |
| 🖥️ **Ressources EVE-NG** | 2 vWLC (2 Go chacun) + 1 routeur et 1 switch IOL ≈ 5 Go ; ISE (16 Go) n'est nécessaire qu'au chapitre 20 |
| ✅ **Prérequis** | Chapitre 17 · trunks 802.1Q (chapitre 2) · DHCP sur IOS |

> ⚠️ **Limites du lab.** Le livre montre un **Catalyst 9800** ; ton image est un **vWLC AireOS 8.7**. On configure donc les mêmes fonctions avec la syntaxe AireOS, et le §4.5 donne la correspondance avec le 9800 (profils et tags). Aucun AP ne peut rejoindre un contrôleur dans EVE-NG : la découverte et l'association des AP se travaillent par la configuration (DHCP, DNS), des sorties commentées et des exercices.
>
> Le lab est **partagé** par les chapitres 18 à 21 : tu le construis une fois ici, chaque chapitre suivant part de la solution du précédent.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Comparer les modèles de déploiement : autonome, centralisé, cloud, distribué (EWC) et FlexConnect.
- Décrire le tunnel CAPWAP (contrôle chiffré DTLS, données) et le *split-MAC*.
- Dérouler les états d'un AP léger et ses méthodes de découverte d'un WLC (broadcast, priming, DHCP option 43, DNS).
- Expliquer le choix du WLC et les mécanismes de disponibilité (heartbeat, N+1, SSO).
- Citer les modes d'un AP et leur usage.
- Faire le lien entre profils et tags du 9800 et WLAN, interfaces et groupes d'AP d'AireOS.
- Choisir une antenne : diagramme de rayonnement, gain, ouverture, polarisation, omni ou directionnelle.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Wireless Deployment Models · Autonomous Deployment | 545-547 | §4.1 · Ex. E1 |
| Cisco AP Operation · Centralized WLC · Cloud · Distributed · Embedded | 547-552 | §4.1, §4.2 · Ex. E2 |
| Pairing Lightweight APs and WLCs (états d'un AP) | 552-553 | §4.3 · Ex. E3 |
| WLC Discovery | 553-555 | Lab 1.2, 1.3 · Tickets T1, T2 |
| Selecting a WLC · Maintaining WLC Availability | 555-556 | Lab 2.2 · Ex. E4 |
| Cisco AP Modes | 556-557 | §4.4 · Ex. E5 |
| Segmenting Wireless Configurations (profils et tags) | 557-559 | §4.5 · Lab 2.1, 2.3 · Ticket T6 |
| Leveraging Antennas: Radiation Patterns · Gain · Beamwidth · Polarization | 559-564 | §4.6 · Ex. E6, E7 |
| Omnidirectional Antennas · Directional Antennas | 564-569 | §4.6 · Défi D3 |

## 3. La topologie

![Topologie du lab sans-fil](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| R1 | passerelle .254 de chaque VLAN, DHCP, DNS, NTP (strate 3) | e0/0.30, .40, .50, .99 |
| SW1 | trunks vers R1 (30, 40, 50, 99) et vers les WLC (40, 50, 99) · natif 999 | Vlan99 172.16.99.1 |
| WLC1 | contrôleur principal | management 172.16.99.21 (VLAN 99 tagué) · corp 172.16.50.21 |
| WLC2 | contrôleur de secours, ancre invités (chapitre 19) | management 172.16.99.22 · corp 172.16.50.22 · guest 172.16.40.22 |
| ISE | serveur RADIUS (chapitre 20) | 172.16.30.10 |

**État de départ** : R1 et SW1 configurés (VLAN, trunks, passerelles, `ntp master 3`) ; les vWLC sortent de l'assistant (Lab 1.1). Aucun DHCP, aucun DNS, aucune interface dynamique.

```bash
python3 scripts/lab.py build part06-wireless/ch18-wireless-infrastructure --start
```

Les vWLC (`no_startup_config` dans `eve_kinds.yaml`) ne reçoivent pas de configuration de démarrage : tu fais l'assistant à la console, puis `lab.py push` leur envoie des commandes AireOS (support WLC de `lab.py` **expérimental**).

## 4. Les concepts en schémas

### 4.1 Modèles de déploiement

| Modèle | Où est le contrôle ? | Où sort le trafic des clients ? | Cas typique |
|---|---|---|---|
| Autonome | dans chaque AP | sur le switch de l'AP | petit site, quelques AP |
| Centralisé (WLC) | WLC dans le cœur / data center | au WLC, via CAPWAP | campus |
| Cloud | tableau de bord dans le cloud (Meraki) | localement | multisite géré en SaaS |
| Distribué / EWC | contrôleur intégré à un AP ou un switch | localement | petit site sans WLC dédié |
| FlexConnect | WLC central, AP en agence | **localement** (commutation locale) ou au WLC | agences derrière un WAN |

### 4.2 CAPWAP et split-MAC

```mermaid
flowchart LR
    C(("Client")) -.->|"802.11"| AP["AP léger<br/>temps réel : beacons,<br/>ACK, chiffrement radio"]
    AP ==>|"CAPWAP contrôle UDP 5246<br/>(DTLS)"| WLC["WLC<br/>association, authentification,<br/>RF, itinérance, QoS"]
    AP ==>|"CAPWAP données UDP 5247<br/>(DTLS en option)"| WLC
    WLC --> LAN["VLAN des clients<br/>(interface dynamique)"]
```

### 4.3 La vie d'un AP léger

```mermaid
flowchart LR
    B["Boot"] --> D["Découverte<br/>d'un WLC"] --> T["Tunnel CAPWAP<br/>(DTLS)"] --> J["Join"]
    J --> I{"Image =<br/>celle du WLC ?"}
    I -- non --> DL["Téléchargement<br/>de l'image"] --> R["Reset"] --> B
    I -- oui --> CF["Configuration"] --> RUN["Run"]
    RUN -->|"WLC perdu"| R
```

**Découverte** (dans l'ordre) : WLC déjà connus (*primed* primary / secondary / tertiary, puis ceux appris précédemment) · broadcast sur le sous-réseau local (au-delà : `ip helper-address` + `ip forward-protocol udp 5246`) · option DHCP 43 · DNS `CISCO-CAPWAP-CONTROLLER.<domaine>`.

**Choix du WLC** : contrôleur primed (primary, puis secondary, tertiary) → contrôleur maître (*master*) → le moins chargé. Heartbeat CAPWAP réglable de 1 à 10 s (en cas de perte, l'AP passe au WLC suivant).

### 4.4 Modes d'un AP

| Mode | Rôle |
|---|---|
| Local | mode par défaut : sert les clients, tout passe par le WLC, scanne les autres canaux par instants |
| FlexConnect | agence : commutation locale, continue à servir les clients si le WLC est perdu |
| Monitor | ne sert aucun client : détection (IDS, rogue), localisation |
| Sniffer | capture les trames d'un canal et les envoie vers un analyseur (Wireshark) |
| Rogue detector | écoute sur le filaire (ARP) pour repérer les AP pirates |
| Bridge (mesh) | pont point à point / multipoint, maillage |
| Flex+Bridge | FlexConnect sur un AP mesh |
| SE-Connect | analyse de spectre (Spectrum Expert) |

### 4.5 Segmenter les configurations : 9800 ↔ AireOS

```mermaid
flowchart TB
    subgraph C98 ["Catalyst 9800 (livre)"]
      PT["Policy tag<br/>WLAN profile ↔ Policy profile"]
      ST["Site tag<br/>AP join profile, Flex profile"]
      RT["RF tag<br/>RF profiles 2,4 / 5 / 6 GHz"]
      AP98["AP (tags attribués)"]
      PT --> AP98
      ST --> AP98
      RT --> AP98
    end
    subgraph AOS ["AireOS 8.7 (ton lab)"]
      WL["WLAN<br/>(SSID + sécurité)"]
      IF["Interface dynamique<br/>(VLAN)"]
      APG["AP group<br/>WLAN ↔ interface"]
      RFP["RF profile"]
      APA["AP (membre du groupe)"]
      WL --> APG
      IF --> APG
      RFP --> APG
      APG --> APA
    end
```

| Catalyst 9800 | AireOS (lab) |
|---|---|
| WLAN profile (SSID, sécurité) | WLAN (`config wlan create`, `config wlan security …`) |
| Policy profile (VLAN, QoS, ACL) | interface dynamique et paramètres du WLAN |
| Policy tag (WLAN profile ↔ policy profile) | association WLAN ↔ interface dans un AP group |
| Site tag (AP join profile, local ou Flex) | AP group + mode de l'AP / groupe FlexConnect |
| RF tag (RF profiles) | RF profile attaché à l'AP group |

### 4.6 Antennes

| Notion | À retenir |
|---|---|
| Diagramme de rayonnement | plans E (élévation, vue de côté) et H (azimut, vue de dessus) ; une antenne isotrope rayonne une sphère parfaite |
| Gain (dBi) | concentre l'énergie dans certaines directions ; ne crée pas d'énergie |
| Ouverture (*beamwidth*) | angle entre les points à −3 dB du lobe principal |
| Polarisation | orientation du champ électrique ; émetteur et récepteur doivent avoir la même |
| Omnidirectionnelle | dipôle, intégrée au plafond : couverture en « beignet », gain faible (2-6 dBi) |
| Directionnelle | patch, Yagi, parabole : gain élevé (6 à 20 dBi et plus), faisceau étroit, couloirs et ponts |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Premier démarrage des vWLC

Ouvre la console de WLC1 dès le démarrage (≈ 5 min). Réponds à l'assistant (l'ordre exact des questions peut varier selon la version) :

| Question | WLC1 | WLC2 |
|---|---|---|
| Terminate autoinstall? | `yes` | `yes` |
| System Name | `WLC1` | `WLC2` |
| Administrative User Name / Password | `admin` / `NetCorp123` | idem |
| Service Interface : DHCP ? puis adresse | `no` · 192.168.255.21/24 | `no` · 192.168.255.22/24 |
| Enable Link Aggregation (LAG) | `no` | `no` |
| Management Interface IP / Netmask / Default Router | 172.16.99.21 / 255.255.255.0 / 172.16.99.254 | 172.16.99.22 / … / 172.16.99.254 |
| Management Interface VLAN Identifier | `99` | `99` |
| Management Interface Port Num | `1` | `1` |
| Management Interface DHCP Server | 172.16.99.254 | 172.16.99.254 |
| Virtual Gateway IP Address | 192.0.2.1 | 192.0.2.1 |
| Multicast IP Address (si demandé) | 239.1.1.1 | 239.1.1.1 |
| Mobility/RF Group Name | `NETCORP` | `NETCORP` |
| Network Name (SSID) | `NETCORP-CORP` | `NETCORP-CORP` |
| DHCP Bridging Mode / Allow Static IP | `no` / `yes` | idem |
| Configure a RADIUS Server now? | `no` | `no` |
| Country Code | `FR` | `FR` |
| 802.11b / a / g Network, Auto-RF | `yes` | `yes` |
| Configure NTP / system time now? | `no` (Lab 1.3) | `no` |
| IPv6, puis Configuration correct? | `no`, puis `yes` (le WLC redémarre) | idem |

> Le port de service (1re carte, non câblée) doit être dans un autre sous-réseau que le management. Le SSID saisi crée le WLAN 1. Le mot de passe sert aussi à `lab.py` (variables `WLC_USER` / `WLC_PASS`).

Après le redémarrage, connecte-toi et vérifie : `show sysinfo`, `show interface summary`, `ping 172.16.99.254`.

### Lab 1.2 — DHCP option 43 (📖 WLC Discovery)

Sur R1, crée le pool **AP-MGMT** (172.16.99.0/24, plage .100-.199, passerelle et DNS .254, domaine `netcorp.local`) avec l'option 43 qui annonce WLC1 puis WLC2. Construis la valeur à la main : type `f1`, longueur (4 octets × nombre de WLC), puis chaque adresse en hexadécimal.

<details>
<summary>💡 Solution</summary>

172.16.99.21 = ac.10.63.15, 172.16.99.22 = ac.10.63.16 → `f1` `08` `ac106315` `ac106316`.

```
ip dhcp excluded-address 172.16.99.1 172.16.99.99
ip dhcp excluded-address 172.16.99.200 172.16.99.254
ip dhcp pool AP-MGMT
 network 172.16.99.0 255.255.255.0
 default-router 172.16.99.254
 dns-server 172.16.99.254
 domain-name netcorp.local
 option 43 hex f108ac106315ac106316
```

Ajoute aussi le pool **WIFI-CORP** pour les clients (172.16.50.0/24, plage .100-.199).
</details>

### Lab 1.3 — DNS et NTP

1. R1 : `ip domain name netcorp.local`, `ip dns server`, `ip host CISCO-CAPWAP-CONTROLLER.netcorp.local 172.16.99.21 172.16.99.22`. Vérifie avec `show hosts`.
2. WLC1 et WLC2 : `config time ntp server 1 172.16.99.254`, puis `show time` (quelques minutes pour la synchronisation).

### Lab 1.4 — L'interface dynamique corp

Une interface dynamique relie un WLAN à un VLAN. Sur WLC1 :

```
config interface create corp 50
config interface address dynamic-interface corp 172.16.50.21 255.255.255.0 172.16.50.254
config interface port corp 1
config interface dhcp dynamic-interface corp primary 172.16.50.254
show interface summary
show interface detailed corp
```

Même chose sur WLC2 avec 172.16.50.22. Depuis R1 : `ping 172.16.50.21` et `ping 172.16.50.22`.

## 6. Lab niveau 2 — autonome

### Lab 2.1 — WLAN

Sur les deux WLC : rattache le WLAN 1 à l'interface corp (le WLAN doit être désactivé pendant la modification) ; crée le WLAN 2 **NETCORP-DEVICES** sur corp et active-le. Sa sécurité sera réglée au chapitre 20.

### Lab 2.2 — Disponibilité (📖 Selecting a WLC, Maintaining WLC Availability)

Sur WLC1 : heartbeat des AP à 10 s, fast heartbeat de 3 s pour les AP en mode local, priorité d'AP activée (les AP prioritaires gardent leur place sur un WLC plein), et WLC2 déclaré contrôleur de secours global.

<details>
<summary>💡 Solution</summary>

```
config advanced timers ap-heartbeat-timeout 10
config advanced timers ap-fast-heartbeat local enable 3
config network ap-priority enable
config advanced backup-controller secondary WLC2 172.16.99.22
show advanced timers
show advanced backup-controller
```

Par AP, le priming se ferait avec `config ap primary-base WLC1 <ap> 172.16.99.21` (et `secondary-base`, `tertiary-base`). L'option « master controller » existe aussi sur les anciennes versions d'AireOS (`config network master-base enable`) : teste si ta version l'accepte.
</details>

### Lab 2.3 — Groupe d'AP et profil RF (📖 Segmenting Wireless Configurations)

Sur WLC1 : crée le groupe d'AP **AP-HQ** qui publie les WLAN 1 et 2 sur l'interface corp, et un profil RF 5 GHz **RF-HQ-5G** rattaché à ce groupe. Explique, avec le §4.5, à quels tags du 9800 cela correspond.

<details>
<summary>💡 Solution</summary>

```
config wlan apgroup add AP-HQ
config wlan apgroup interface-mapping add AP-HQ 1 corp
config wlan apgroup interface-mapping add AP-HQ 2 corp
config rf-profile create 802.11a RF-HQ-5G
config wlan apgroup profile-mapping add AP-HQ RF-HQ-5G
show wlan apgroups
show rf-profile summary
```

AP group ≈ policy tag (WLAN ↔ VLAN) + site tag ; RF profile ≈ RF tag.
</details>

Toute la solution est dans [`lab/solutions/`](lab/solutions/) (`WLC1.cfg` et `WLC2.cfg` sont des listes de commandes AireOS).

## 7. Niveau 3 — défis

**D1 — Agence derrière le WAN.** Crée sur WLC1 un groupe FlexConnect **FLEX-BR1** et explique ce qu'il apporte à une agence (commutation locale, survie si le WLC est perdu). Quel VLAN mettrais-tu en natif sur le port de l'AP ?

**D2 — Découverte à travers un routeur.** Les AP d'une agence sont dans 172.17.99.0/24, derrière un routeur, sans DHCP option 43 ni DNS. Quelles commandes, sur quel équipement, permettent la découverte par broadcast ?

**D3 — Le bon aérien.** Choisis l'antenne pour : a) une salle de réunion au plafond ; b) un long couloir d'entrepôt ; c) un pont entre deux bâtiments distants de 800 m.

<details>
<summary>✅ Pistes</summary>

- **D1** : `config flexconnect group FLEX-BR1 add`, puis ajout des AP au groupe. Les clients sortent localement dans le VLAN de l'agence ; l'AP continue à servir les clients déjà authentifiés si le WLAN est en commutation et authentification locales. Le port de l'AP est un trunk, VLAN natif = VLAN de management de l'AP.
- **D2** : sur l'interface du routeur côté AP : `ip helper-address 172.16.99.21` (et .22) et, en global, `ip forward-protocol udp 5246`.
- **D3** : a) omnidirectionnelle (dipôle ou intégrée) ; b) patch ou Yagi selon la longueur ; c) parabole (gain élevé, faisceau étroit) de chaque côté.
</details>

## 8. Wireshark

| # | Point de capture | Ce qu'il faut trouver |
|---|---|---|
| W1 | SW1 e0/1 (WLC1), pendant `ping 172.16.99.254` depuis WLC1 | trames 802.1Q avec le VLAN 99 : le management du WLC est **tagué** |
| W2 | SW1 e0/0 (R1), pendant `ping 172.16.50.21` depuis R1 | la même chose pour le VLAN 50 de l'interface corp |
| W3 | SW1 e0/1, filtre `udp.port == 123` | requêtes NTP du WLC vers R1 |
| W4 | (lecture) fichier d'exemple CAPWAP de wiki.wireshark.org, filtre `capwap` | Discovery Request / Response, puis DTLS sur UDP 5246 |

## 9. Exercices papier

**E1 — Modèles.** Quel modèle pour : a) 3 AP dans une boutique, sans contrôleur ; b) 50 agences gérées depuis le siège, trafic local ; c) un campus de 800 AP ?

**E2 — CAPWAP.** Ports, rôle de chacun, que chiffre DTLS par défaut ?

**E3 — États.** Remets dans l'ordre : Join, Discovery, Image download, Run, DTLS tunnel, Config, Boot.

**E4 — Choix.** Un AP a WLC2 comme *primary*. WLC1 est maître et le moins chargé. Où va l'AP ? Et si WLC2 est injoignable et qu'aucun secondary n'est configuré ?

**E5 — Modes.** Quel mode pour : a) capturer un canal vers Wireshark ; b) un pont entre bâtiments ; c) détecter un AP pirate branché sur le LAN ?

**E6 — Ouverture.** Que mesure l'ouverture d'une antenne, et que devient-elle quand le gain augmente ?

**E7 — Polarisation.** Une antenne verticale parle à une antenne horizontale : conséquence ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) autonome (ou EWC) ; b) FlexConnect (ou cloud) ; c) centralisé avec WLC.
- **E2** : UDP 5246 = contrôle, chiffré par DTLS ; UDP 5247 = données des clients, DTLS facultatif.
- **E3** : Boot → Discovery → DTLS tunnel → Join → Image download (si besoin, puis reset) → Config → Run.
- **E4** : vers WLC2 (le primed passe avant le maître et la charge). Si WLC2 est injoignable : WLC1, le maître.
- **E5** : a) sniffer ; b) bridge ; c) rogue detector.
- **E6** : l'angle entre les points à −3 dB du lobe principal ; plus le gain est élevé, plus l'ouverture est étroite.
- **E7** : forte perte de signal (en théorie totale) : il faut la même polarisation des deux côtés.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part06-wireless/ch18-wireless-infrastructure solutions
python3 scripts/lab.py break part06-wireless/ch18-wireless-infrastructure T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Les nouveaux AP du siège rejoignent tous WLC2, jamais WLC1. Le DNS n'a pas changé. » | ⭐⭐ |
| **T2** | « Un AP installé avec un serveur DHCP tiers (sans option 43) ne trouve aucun contrôleur. » | ⭐⭐ |
| **T3** | « R1 ne joint plus 172.16.50.21, mais 172.16.99.21 répond. WLC2 n'a pas de problème. » | ⭐⭐ |
| **T4** | « Sur WLC1, les clients des WLAN 1 et 2 n'obtiendraient plus d'adresse ; R1 ne joint plus 172.16.50.21. » | ⭐⭐ |
| **T5** | « L'heure de WLC1 dérive ; les journaux ne correspondent plus à ceux de WLC2. » | ⭐ |
| **T6** | « Sur WLC2, les terminaux du WLAN NETCORP-DEVICES recevraient une adresse du VLAN de management. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : l'option 43 de R1 ne contient plus que WLC2 (`f104ac106316`). Correction : `option 43 hex f108ac106315ac106316`.
- **T2** : l'enregistrement DNS pointe vers 172.16.99.12. Correction : `ip host CISCO-CAPWAP-CONTROLLER.netcorp.local 172.16.99.21 172.16.99.22`.
- **T3** : le VLAN 50 a été retiré du trunk SW1 e0/1. Correction : `switchport trunk allowed vlan add 50`.
- **T4** : l'interface corp de WLC1 est passée dans le VLAN 51. Correction : désactiver les WLAN 1 et 2, `config interface vlan corp 50`, les réactiver.
- **T5** : serveur NTP 172.16.99.253 inexistant. Correction : `config time ntp delete 1` puis `config time ntp server 1 172.16.99.254`.
- **T6** : le WLAN 2 de WLC2 est rattaché à l'interface management. Correction : `config wlan disable 2`, `config wlan interface 2 corp`, `config wlan enable 2`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part06-wireless/ch18-wireless-infrastructure
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 18` (20 questions, corrigé immédiat ; `--examen` pour le chrono). Sorties à savoir lire : [`lab/expected-outputs.md`](lab/expected-outputs.md).

1. Différence entre un AP autonome et un AP léger ?
2. Qu'est-ce que le split-MAC ?
3. Ports et rôle des deux tunnels CAPWAP ?
4. Méthodes de découverte d'un WLC ?
5. Ordre de choix d'un WLC par un AP ?
6. Que se passe-t-il si les heartbeats CAPWAP s'arrêtent ?
7. Différence entre N+1 et SSO ?
8. Qu'apporte FlexConnect ?
9. Les trois tags du 9800 et leur contenu ?
10. Qu'est-ce que l'ouverture d'une antenne ?
11. Omni ou directionnelle pour un couloir ?

<details>
<summary>✅ Réponses</summary>

1. L'autonome se gère seul et commute le trafic lui-même ; le léger dépend d'un WLC (configuration, gestion RF, trafic par CAPWAP).
2. Le partage des fonctions 802.11 : l'AP fait le temps réel (beacons, ACK), le WLC le reste (association, authentification, RF, itinérance).
3. UDP 5246 contrôle (DTLS), UDP 5247 données.
4. WLC primed ou déjà connus, broadcast local (relayable), DHCP option 43, DNS CISCO-CAPWAP-CONTROLLER.
5. Primed (primary, secondary, tertiary), maître, moins chargé.
6. L'AP considère le WLC perdu et rejoint le WLC suivant de sa liste.
7. N+1 : un WLC de secours que les AP rejoignent (redémarrage du join) ; SSO : paire active / standby qui partage l'état, bascule sans perte des AP.
8. Commutation locale en agence et survie des clients si le lien vers le WLC tombe.
9. Policy tag (WLAN profile ↔ policy profile), site tag (AP join profile, local ou Flex), RF tag (RF profiles).
10. L'angle entre les points à −3 dB du lobe principal.
11. Directionnelle (patch ou Yagi).
</details>

**Checklist** — je sais :

- [ ] comparer les modèles de déploiement et les modes d'AP ;
- [ ] construire une option 43 et un enregistrement DNS de découverte ;
- [ ] créer une interface dynamique, un WLAN, un groupe d'AP et un profil RF sur AireOS ;
- [ ] expliquer le choix du WLC et les mécanismes de disponibilité ;
- [ ] traduire une configuration AireOS en profils et tags 9800 ;
- [ ] choisir une antenne.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 17 — Wireless Signals and Modulation](../ch17-wireless-signals/README.md)
- ➡️ [Chapitre 19 — Understanding Wireless Roaming and Location Services](../ch19-roaming-location/README.md)
