# Chapitre 15 — IP Services

| | |
|---|---|
| 📖 **Livre** | Chapitre 15 « IP Services » (p. 418-465) |
| 🎯 **Blueprint ENCOR v1.2** | 3.3.a « Interpret network time protocol configurations such as **NTP and PTP** » · 3.3.b « Configure **NAT/PAT** » · 3.3.c « Configure first hop redundancy protocols, such as **HSRP, VRRP** » |
| 🏷️ **Tags** | 🎯 NTP, PTP (lecture), NAT/PAT, HSRP, VRRP · 📘 GLBP |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 4 routeurs + 1 switch + 2 hôtes IOL ≈ 3 Go de RAM |
| ✅ **Prérequis** | Chapitres 1 (router-on-a-stick) et 8 (OSPF) |

> PTP se configure sur des switches industriels (IE) : aucune image IOL ne le fait tourner. Le workbook le traite en concepts et en lecture de configuration (§4.2, Ex. E7), comme le demande le blueprint (« interpret »).

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Construire une hiérarchie NTP (strates, serveurs, pairs) et la vérifier.
- Décrire PTP (IEEE 1588) : horloges, messages, modes, et lire une configuration.
- Suivre des objets (interface, route) et les relier à un FHRP.
- Configurer HSRP (v1/v2), VRRP (v2/v3) et GLBP, et comparer leurs comportements.
- Maîtriser les quatre adresses NAT, et configurer le NAT statique (inside et outside), le NAT dynamique par pool et le PAT.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Time Synchronization · Network Time Protocol | 420-421 | §4.1 · W1 |
| NTP Configuration · Stratum Preference · NTP Peers | 421-425 | Lab 1.1, 1.2 · **Lab 1.6** (authentification, contrôle d'accès) · Ex. E1 · Ticket T6 |
| Precision Time Protocol · PTP Configuration | 425-429 | §4.2 · Ex. E7 |
| First-Hop Redundancy Protocol · Object Tracking | 429-432 | Lab 1.3 · Ex. E4 · Ticket T3 |
| Hot Standby Router Protocol (versions, préemption, suivi) | 432-438 | Lab 1.4 · Tickets T1, T2 |
| Virtual Router Redundancy Protocol · VRRPv2 · VRRPv3 | 438-441 | Lab 1.5 · Lab 2.1 |
| Gateway Load Balancing Protocol | 441-446 | Lab 2.2 |
| Network Address Translation (termes, types) | 446-449 | §4.4 · Ex. E5, E6 |
| Static NAT (inside, outside) | 449-455 | Lab 2.3, 2.6 · Ticket T5 |
| Pooled NAT | 455-458 | Lab 2.4 |
| Port Address Translation | 458-461 | Lab 2.5 · Ticket T4 |

## 3. La topologie

![Topologie du chapitre 15](lab/topology.svg)

| Équipement | Adresses |
|---|---|
| PC1 | 172.16.10.11/24 (VLAN 10), passerelle 172.16.10.254 |
| PC2 | 172.16.20.11/24 (VLAN 20), passerelle 172.16.20.254 |
| R1 | Lo0 10.255.255.1 · e0/0.10 172.16.10.2 · e0/0.20 172.16.20.2 · e0/1 10.1.3.1 |
| R2 | Lo0 10.255.255.2 · e0/0.10 172.16.10.3 · e0/0.20 172.16.20.3 · e0/1 10.2.3.2 |
| R3 | Lo0 10.255.255.3 · e0/0 10.1.3.3 · e0/1 10.2.3.3 · e0/2 203.0.113.1/29 (outside) |
| R4 (FAI) | e0/0 203.0.113.6/29 · Lo1 198.51.100.1/24 · `ntp master 1` · route 203.0.113.0/24 → R3 |

Plan public de NetCorp : 203.0.113.0/24 (le FAI le route vers R3). **État de départ** : VLAN, sous-interfaces, OSPF (R3 annonce la route par défaut) ; ni FHRP, ni NTP (sauf R4), ni NAT. Les PC pointent déjà vers une passerelle .254 qui n'existe pas encore.

```bash
python3 scripts/lab.py build part04-services/ch15-ip-services --start
```

## 4. Les concepts en schémas

### 4.1 Hiérarchie NTP du lab

```mermaid
flowchart TD
    R4["R4 — ntp master 1<br/>strate 1 (simule l'horloge de référence)"] -->|UDP 123| R3["R3 — strate 2"]
    R3 --> R1["R1 — strate 3"]
    R3 --> R2["R2 — strate 3"]
    R1 <-->|ntp peer| R2
```

Le client retient le serveur de **plus petite strate**. Un pair est à la fois client et serveur : les deux horloges se rapprochent.

### 4.2 PTP (IEEE 1588) en bref

| Élément | Rôle |
|---|---|
| Grand maître (Grand Server) | horloge de référence la plus précise du domaine (élue par les messages Announce) |
| Horloge ordinaire | client (ou source) en bout de chaîne |
| Horloge frontière (boundary) | client d'un côté, serveur de l'autre ; requise pour PTP par port |
| Horloge transparente (end-to-end) | corrige le temps passé dans le switch, sans être client |
| Messages Event (horodatés) | Sync, Delay_Request, Pdelay_Request, Pdelay_Response |
| Messages General | Announce, Follow_Up, Delay_Response, Pdelay_Response_Follow_Up, Management, Signaling |

PTPv2 (IEEE 1588-2008) n'est **pas** compatible avec la première version. Exemple de lecture : `ptp mode boundary` sur un switch IE → `show ptp clock` affiche *Boundary clock*, Priority1/2 = 128 ; un voisin en mode transparent affiche *End to End transparent clock*.

### 4.3 Les trois FHRP

| | HSRP | VRRP | GLBP |
|---|---|---|---|
| Norme | Cisco | RFC (v2 IPv4 ; v3 IPv4 + IPv6) | Cisco |
| Rôles | active / standby | master / backup | AVG + jusqu'à 4 AVF |
| Multicast | v1 224.0.0.2 · v2 224.0.0.102 | 224.0.0.18 | 224.0.0.102 |
| MAC virtuelle | v1 0000.0C07.ACxx · v2 0000.0C9F.Fxxx | 0000.5E00.01xx | une par AVF |
| Préemption par défaut | non | **oui** | non (AVG) |
| Priorité / élection | 100 par défaut, puis IP la plus haute | idem | idem pour l'AVG |
| Partage de charge | par groupes multiples | par groupes multiples | **natif** (round-robin, weighted, host-dependent) |

```mermaid
flowchart LR
    T["track 1 interface Ethernet0/1 line-protocol"] -->|Down| D["priorité 110 − 20 = 90"]
    D --> P{"Pair à 100<br/>avec préemption ?"}
    P -- oui --> F["Bascule : le pair devient actif"]
    P -- non --> S["Pas de bascule"]
```

### 4.4 Les quatre adresses NAT

```mermaid
flowchart LR
    subgraph IN["Inside"]
        IL["Inside local<br/>172.16.10.11<br/>(adresse réelle de PC1)"]
    end
    subgraph NAT["R3"]
        X["Traduction"]
    end
    subgraph OUT["Outside"]
        OG["Outside global<br/>198.51.100.1<br/>(adresse réelle du serveur)"]
    end
    IL --> X --> OG
    X -. "vu de l'extérieur :<br/>inside global 203.0.113.80" .- OUT
    X -. "vu de l'intérieur :<br/>outside local (= outside global<br/>sauf NAT outside)" .- IN
```

| Type | Correspondance | Commande |
|---|---|---|
| Statique inside | 1 ↔ 1 fixe | `ip nat inside source static IL IG` |
| Statique outside | 1 ↔ 1 fixe, cache l'extérieur | `ip nat outside source static OG OL [add-route]` |
| Dynamique (pool) | 1 ↔ 1 à la demande | `ip nat inside source list ACL pool P` |
| PAT (overload) | N ↔ 1 avec ports | `ip nat inside source list ACL {interface X \| pool P} overload` |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Hiérarchie NTP (📖 NTP Configuration)

1. R4 est déjà `ntp master 1`. Sur R3 : `ntp server 203.0.113.6`. Sur R1 et R2 : `ntp server 10.255.255.3 source Loopback0 prefer`.
2. Attends quelques minutes, puis `show ntp associations` (signification de `*`, `~`, `st`, `reach`) et `show ntp status` sur R3 et R1. Strates obtenues ?
3. Pourquoi l'option `source Loopback0` ?

### Lab 1.2 — Préférence de strate et pairs (📖 Stratum Preference, NTP Peers)

1. Sur R1 : ajoute `ntp server 203.0.113.6`. Quel serveur R1 choisit-il ? Quelle strate devient la sienne ? Retire cette ligne.
2. Configure R1 et R2 en pairs (`ntp peer <loopback de l'autre> source Loopback0`). `show ntp associations` : comment un pair apparaît-il ?
3. Différence entre un serveur et un pair, du point de vue de qui ajuste son horloge ?

### Lab 1.3 — Suivi d'objets (📖 Object Tracking)

1. Sur R1 : `track 1 interface Ethernet0/1 line-protocol` et `track 2 ip route 0.0.0.0/0 reachability`. `show track`.
2. `shutdown` sur R1 e0/1 : messages `%TRACK-6-STATE` ? Que devient l'objet 2, et pourquoi (d'où vient la route par défaut) ? `no shutdown`.
3. Fais de même sur R2 (objet 1 = son uplink e0/1).

### Lab 1.4 — HSRP sur le VLAN 10 (📖 Hot Standby Router Protocol)

```
interface Ethernet0/0.10
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 priority 110          ! R1 seulement
 standby 10 preempt
 standby 10 track 1 decrement 20  ! R1 seulement
```

1. `show standby brief` et `show standby` sur R1 et R2 : rôles, priorités, MAC virtuelle. Calcule cette MAC pour le groupe 10 en v1 et en v2.
2. Sur PC1 : `ping 10.255.255.3`, puis `show arp` : à quelle MAC correspond 172.16.10.254 ?
3. **Bascule** : `shutdown` sur R1 e0/1. Priorité de R1 ? Qui devient actif ? PC1 joint-il toujours le cœur ? Puis `no shutdown` : R1 reprend-il la main ? Pourquoi ?
4. Que se passerait-il avec `decrement 5` ?

### Lab 1.5 — VRRPv3 sur le VLAN 20 (📖 VRRPv3 Configuration)

Sur R1 et R2 : `fhrp version vrrp v3`, puis sous e0/0.20 :

```
vrrp 20 address-family ipv4
 address 172.16.20.254 primary
 priority 110             ! R2 seulement
 track 1 decrement 20     ! R2 seulement
```

1. `show vrrp brief` : qui est maître ? A-t-il fallu configurer la préemption ?
2. Pourquoi R2 maître du VLAN 20 alors que R1 est actif HSRP du VLAN 10 ?
3. Bascule : `shutdown` sur R2 e0/1, observe, puis `no shutdown`.

### Lab 1.6 — NTP authentifié et contrôlé (📖 NTP Configuration)

> Un serveur NTP non authentifié accepte n'importe quelle source ; un client non authentifié suit n'importe quel serveur. À l'examen, la configuration d'authentification NTP est à **reconnaître** ligne par ligne.

1. Sur R3 (serveur de NetCorp) puis sur R1 et R2 (clients) :
   ```
   ntp authentication-key 1 md5 NetCorpNTP
   ntp trusted-key 1
   ntp authenticate
   ```
   et sur R1/R2 : `ntp server 10.255.255.3 key 1 source Loopback0 prefer` (remplace la ligne du Lab 1.1).
2. `show ntp associations detail | include authenticated|configured` sur R1. Quel mot indique que la réponse de R3 porte une signature valide ?
3. **Expérience** : change la clé sur R2 seulement (`ntp authentication-key 1 md5 Mauvaise`). Au bout de quelques minutes : `show ntp associations` (le `*` disparaît, `reach` tombe) et `show ntp status` (*unsynchronized*). Remets la bonne clé.
4. ❓ Pourquoi R3 continue-t-il de se synchroniser sur R4, qui n'authentifie rien ? (Indice : qui vérifie quoi ? `ntp authenticate` sur un **client** n'exige une signature que des serveurs déclarés avec `key`.)
5. Contrôle d'accès : sur R3, `access-list 20 permit 10.255.255.0 0.0.0.255` puis `ntp access-group serve-only 20`. R1 et R2 restent-ils synchronisés ? Qu'obtiendrait un client en 172.16.10.11 ? Quelle différence entre `serve-only`, `serve`, `peer` et `query-only` ?

<details>
<summary>✅ Réponses</summary>

- 2 : `authenticated` sur la ligne de l'association (et `our_master` quand c'est la source retenue).
- 3 : avec une clé différente, les réponses sont rejetées silencieusement : l'association reste `configured` mais plus `authenticated`, `reach` décroît (377 → 0) et l'horloge dérive. C'est la cause classique du ticket « l'heure a dévié après un changement de clé ».
- 4 : l'authentification NTP protège le **client** contre un faux serveur ; elle ne force pas le serveur à authentifier ses clients. R3 ↔ R4 n'a pas de `key` : aucune vérification.
- 5 : `serve-only` répond aux requêtes de temps (mode serveur) des adresses de l'ACL, sans accepter de synchronisation ni de requêtes de contrôle ; `peer` autorise tout (y compris se synchroniser sur eux) ; `serve` = serveur + requêtes de contrôle ; `query-only` = requêtes de contrôle seulement. Un client hors de l'ACL n'obtient aucune réponse.
</details>

Validation : `python3 scripts/lab.py check part04-services/ch15-ip-services --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — HSRP et VRRP côte à côte

1. Compare `show standby Ethernet0/0.10` et `show vrrp Ethernet0/0.20` : intervalles d'annonce, préemption, MAC virtuelle (VRRP groupe 20 = 0000.5E00.0114).
2. Passe les timers HSRP en millisecondes (`standby 10 timers msec 250 msec 750`). Quel intérêt ? Quel risque ?

### Lab 2.2 — GLBP (📖 Gateway Load Balancing Protocol)

1. Remplace **temporairement** HSRP par GLBP sur le VLAN 10 : `no standby 10`, puis `glbp 10 ip 172.16.10.254`, `glbp 10 preempt` et `glbp 10 priority 110` sur R1.
2. `show glbp brief` : qui est AVG ? Combien d'AVF, et quelles MAC virtuelles ?
3. Sur PC1 : `clear arp`, `ping 10.255.255.3`, `show arp` — répète plusieurs fois. La MAC de la passerelle change-t-elle (round-robin) ?
4. Passe en `glbp 10 load-balancing weighted` avec `glbp 10 weighting 20` (R1) et `80` (R2). Signification ?
5. Remets la configuration HSRP du Lab 1.4.

### Lab 2.3 — NAT statique inside (📖 Inside Static NAT)

1. Sur R3 : `ip nat inside` sur e0/0 et e0/1, `ip nat outside` sur e0/2, puis `ip nat inside source static 172.16.10.11 203.0.113.80`.
2. Depuis R4 : `ping 203.0.113.80`. Depuis PC1 : `ping 198.51.100.1`. `show ip nat translations` : identifie les quatre colonnes.
3. L'adresse 203.0.113.80 n'est configurée sur aucune interface. Pourquoi cela fonctionne-t-il quand même ?

### Lab 2.4 — NAT dynamique par pool (📖 Pooled NAT)

1. `ip access-list standard ACL-NAT` avec `permit 172.16.0.0 0.0.255.255` et, pour le test, `permit 10.255.255.0 0.0.0.255`.
2. `ip nat pool POOL-2 203.0.113.2 203.0.113.3 prefix-length 29` puis `ip nat inside source list ACL-NAT pool POOL-2`.
3. Génère trois sources différentes : PC2, puis `ping 198.51.100.1 source Loopback0` sur R1, puis sur R2. Avec `debug ip nat` sur R3, que se passe-t-il pour la troisième ? `clear ip nat translation *` puis recommence.
4. Délai d'expiration par défaut des traductions dynamiques ? Commande pour le changer ?

### Lab 2.5 — PAT (📖 Port Address Translation)

1. Supprime la règle du pool (et la ligne 10.255.255.0 de l'ACL), puis `ip nat inside source list ACL-NAT interface Ethernet0/2 overload`.
2. Pings depuis PC2, R1 Lo0… : `show ip nat translations`. Comment R3 distingue-t-il les flux qui partagent 203.0.113.1 ?
3. Le NAT statique de PC1 est-il toujours prioritaire ?

### Lab 2.6 — NAT statique outside (📖 Outside Static NAT)

1. Sur R3 : `ip nat outside source static 198.51.100.1 172.16.99.1 add-route`. Que fait `add-route` ?
2. Depuis PC2 : `ping 172.16.99.1`. Que voit R4 comme destination ? Quelles adresses figurent dans la traduction (outside local / outside global) ?
3. Dans quel cas réel utilise-t-on le NAT outside ? Supprime ensuite cette règle.

Validation : `python3 scripts/lab.py check part04-services/ch15-ip-services --level 2`

## 7. Niveau 3 — défis

**D1 — Suivi d'une route plutôt que d'une interface.** Sur R1, remplace le suivi de l'interface par le suivi de la route par défaut. Quelle panne en amont détecte-t-on ainsi, que le suivi d'interface aurait manquée ?

**D2 — Partage de charge avec HSRP.** Sans GLBP, comment répartir les hôtes du VLAN 10 entre R1 et R2 ? Quels inconvénients ?

**D3 — NAT et FHRP.** Pourquoi le NAT est-il fait sur R3 plutôt que sur R1 et R2 ? Que faudrait-il prévoir si R1 et R2 faisaient chacun du NAT avec des adresses différentes ?

**D4 — Épuisement du PAT.** Combien de flux simultanés une seule adresse PAT peut-elle porter en théorie ? Que prévoir pour un site de 5 000 utilisateurs ?

<details>
<summary>✅ Pistes</summary>

- **D1** : le suivi de route détecte la perte de la route par défaut même si l'interface reste up (panne plus loin, chez R3 ou au FAI, via OSPF). Le suivi d'interface ne voit que l'état de la ligne.
- **D2** : deux groupes HSRP sur le VLAN (VIP .254 actif sur R1, VIP .253 actif sur R2), et la moitié des hôtes sur chaque passerelle (DHCP). Inconvénient : configuration double et répartition statique.
- **D3** : un point de NAT unique garde des traductions cohérentes et symétriques. Avec deux routeurs NAT, un flux sortant par R1 et revenant par R2 casserait (traduction inconnue), sauf synchronisation de l'état.
- **D4** : de l'ordre de 64 000 ports par protocole et par adresse. Pour 5 000 utilisateurs : un pool de plusieurs adresses en `overload`.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R3 e0/2 | `ntp` ; colonnes `ntp.stratum`, `ntp.flags.mode` | attendre un cycle de poll (64 s) | NTP (UDP 123) : requête en mode **client (3)**, réponse en mode **serveur (4)**, champ *Stratum* de la réponse = 1 (R4), *Reference ID*, horodatages T1-T4 |
| W2 | SW1 e0/0 (trunk vers R1) | `hsrp` puis `vrrp` ; colonne `vlan.id` | — | hellos HSRPv2 vers 224.0.0.102 (UDP 1985), VLAN 10, *State Active*, priorité, *Virtual IP* ; annonces VRRP vers 224.0.0.18 (proto IP 112), VLAN 20, priorité 110, intervalle 1 s (centisecondes en v3) |
| W3 | R3 e0/1 puis R3 e0/2, ping de PC2 vers 198.51.100.1 | `icmp` + colonne `icmp.ident` | — | même paquet : source 172.16.20.11 avant, 203.0.113.1 après ; identifiant ICMP éventuellement modifié (PAT) |
| W4 | SW1 e0/0 pendant le Lab 2.2 | `glbp` | — | GLBP (UDP 3222) vers 224.0.0.102 : TLV *Hello* (AVG, priorité) et *Request/Response* (MAC virtuelles des AVF) ; puis `arp` : la réponse ARP de l'AVG donne une MAC 0007.b400.0a0x différente à chaque client |
| W5 | SW1 e0/0 pendant une bascule HSRP | `hsrp.state == 16 \|\| arp.isgratuitous == 1` | `shutdown` de R1 e0/1 | Coup d'État du standby (*Coup*), passage *Active*, puis **ARP gratuit** avec la MAC virtuelle pour mettre à jour les tables MAC des switchs |
| W6 | R1 e0/1 (Lab 1.6) | `ntp.flags.mode == 3` ; déplier *Authenticator* | — | Les requêtes NTP de R1 portent un *Key ID* 1 et un condensé MD5 ; sans `key`, le paquet s'arrête après *Transmit Timestamp* (48 octets) |

> **Procédure.** HSRP/VRRP sont étiquetés sur le trunk : capture sur SW1 e0/0 et ajoute la colonne `vlan.id`. Pour W5, lance la capture, puis `shutdown`/`no shutdown` de l'uplink de R1 et retrouve les trois phases : coup, bascule, ARP gratuit.

## 9. Exercices papier

**E1 — Strates.** R4 strate 1, R3 client de R4, R1 client de R3 et de R2 (strate 3), R5 client de R1. Strates de R3 et R5 ? Si R3 tombe, que devient la strate de R1 (R2 restant synchronisé via un autre chemin en strate 3) ?

**E2 — Tableau FHRP.** De mémoire : norme, multicast, MAC virtuelle, préemption par défaut, rôles, pour HSRPv1, HSRPv2, VRRP, GLBP.

**E3 — MAC virtuelles.** HSRPv1 groupe 10 ? HSRPv2 groupe 10 ? VRRP groupe 20 ? HSRPv1 groupe 255 ?

**E4 — Suivi.** R1 priorité 120, suit deux objets avec `decrement 15` chacun ; R2 priorité 100, préemption activée. Qui est actif quand un objet tombe ? Quand les deux tombent ?

**E5 — Adresses NAT.** Un PC 10.1.1.1 navigue vers 93.184.216.34 via un routeur qui le traduit en 198.51.100.10. Donne les quatre adresses.

**E6 — Type de NAT.** Choisis : a) publier un serveur web ; b) 300 postes avec une seule adresse publique ; c) deux entreprises fusionnées avec des plans qui se chevauchent ; d) 20 adresses publiques partagées à la demande, un poste à la fois.

**E7 — PTP.** Classe en Event ou General : Sync, Announce, Follow_Up, Delay_Request, Delay_Response, Pdelay_Request. Quelle horloge faut-il pour activer PTP port par port ? Valeur par défaut de Priority1 ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : R3 strate 2, R5 strate 4. Si R3 tombe, R1 se synchronise sur R2 (strate 3) et passe en strate 4.
- **E2** : voir §4.3 (HSRPv1 224.0.0.2 et 0000.0C07.ACxx ; HSRPv2 224.0.0.102 et 0000.0C9F.Fxxx ; VRRP 224.0.0.18, 0000.5E00.01xx, préemption par défaut ; GLBP 224.0.0.102, AVG/AVF).
- **E3** : 0000.0C07.AC0A · 0000.0C9F.F00A · 0000.5E00.0114 · 0000.0C07.ACFF.
- **E4** : un objet : 120 − 15 = 105 > 100 → R1 reste actif. Deux objets : 90 < 100 → R2 prend la main (préemption).
- **E5** : inside local 10.1.1.1 · inside global 198.51.100.10 · outside local = outside global = 93.184.216.34 (pas de NAT outside).
- **E6** : a) statique inside ; b) PAT ; c) NAT outside (avec inside) ; d) dynamique par pool.
- **E7** : Event : Sync, Delay_Request, Pdelay_Request. General : Announce, Follow_Up, Delay_Response. Le mode boundary est requis pour le PTP par port. Priority1 = 128.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2** (attends la synchronisation NTP avant les tickets T6).

```bash
python3 scripts/lab.py push  part04-services/ch15-ip-services solutions
python3 scripts/lab.py break part04-services/ch15-ip-services T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Après une courte coupure de R1, le VLAN 10 sort par R2, alors que R1 est revenu et en bonne santé. » | ⭐⭐ |
| **T2** | « Les logs de R1 et R2 signalent une incohérence HSRP sur le VLAN 10. » | ⭐ |
| **T3** | « Le lien R1-R3 est coupé (travaux prévus) : le VLAN 10 n'a plus accès au cœur, alors que R2 est disponible. » | ⭐⭐⭐ |
| **T4** | « Le VLAN VOICE n'a plus Internet ; le VLAN DATA, si. » | ⭐⭐ |
| **T5** | « Le portail publié en 203.0.113.80 ne répond plus depuis Internet. Les utilisateurs naviguent normalement. » | ⭐ |
| **T6** | « R1 est passé en strate 4 alors que R3 est en strate 2. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : la préemption HSRP a été retirée sur R1 : après son retour, il reste standby malgré sa priorité 110. Correction : `standby 10 preempt` sur R1 e0/0.10.
- **T2** : R2 annonce une autre adresse virtuelle (172.16.10.253) pour le même groupe. Correction : `standby 10 ip 172.16.10.254` sur R2.
- **T3** : le décrément du suivi est passé à 5 : R1 tombe à 105, toujours au-dessus de R2 (100), et reste actif sans uplink. Correction : `standby 10 track 1 decrement 20` (puis `no shutdown` sur R1 e0/1 à la fin des « travaux »).
- **T4** : `ip nat inside` a disparu de R3 e0/1 : le trafic qui arrive par R2 (maître VRRP du VLAN 20) n'est plus traduit, et le FAI ne sait pas router 172.16.20.0/24. Correction : `ip nat inside` sur R3 e0/1.
- **T5** : la traduction statique a été supprimée : les postes sortent toujours (PAT), mais 203.0.113.80 n'existe plus. Correction : `ip nat inside source static 172.16.10.11 203.0.113.80`.
- **T6** : R1 interroge un serveur inexistant (10.255.255.33) : il se synchronise sur son pair R2 (strate 3) et passe en strate 4. Correction : `ntp server 10.255.255.3 source Loopback0 prefer`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part04-services/ch15-ip-services
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 15` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Pourquoi synchroniser l'heure des équipements ? Port de NTP ?
2. Que représente la strate ? Comment un client choisit-il entre plusieurs serveurs ?
3. Différence entre un serveur NTP et un pair NTP ?
4. Quel problème PTP résout-il mieux que NTP ? Les types d'horloges PTP ?
5. Deux types d'objets suivis vus dans le livre ?
6. Élection HSRP ? Préemption par défaut ? Plage de priorité ?
7. Différences HSRPv1 / HSRPv2 ?
8. Quatre différences entre HSRP et VRRP ?
9. Commandes clés de VRRPv3 ?
10. Rôles GLBP et méthodes de partage de charge ?
11. Les quatre adresses NAT ?
12. Différence entre NAT dynamique et PAT ? Commande pour vider les traductions ?

<details>
<summary>✅ Réponses</summary>

1. Mots de passe et clés à durée de vie, certificats, corrélation des journaux et des événements de sécurité. UDP 123.
2. La distance à l'horloge de référence (1 = directement reliée). Le client choisit le serveur de plus petite strate (`prefer` en cas d'égalité).
3. Le client ajuste son horloge sur le serveur ; deux pairs se rapprochent mutuellement.
4. Une précision bien plus fine (réseaux industriels, énergie). Grand maître, ordinaire, frontière, transparente.
5. L'état de ligne d'une interface, et la présence d'une route dans la table de routage.
6. Priorité la plus haute (défaut 100, 0-255), puis IP la plus haute. Pas de préemption par défaut.
7. v2 : timers en millisecondes, multicast 224.0.0.102, MAC 0000.0C9F.F000-FFFF, plus de groupes (v1 : 224.0.0.2, 0000.0C07.ACxx).
8. Norme (Cisco/IETF), vocabulaire (active/master), préemption (non/oui), multicast et MAC différents.
9. `fhrp version vrrp v3`, `vrrp N address-family ipv4`, `address X primary`, `priority`, `track N decrement D`.
10. Une AVG (répond aux ARP) et jusqu'à 4 AVF (transmettent). Round-robin (défaut), weighted, host-dependent.
11. Inside local, inside global, outside local, outside global.
12. Le dynamique attribue une adresse publique par hôte ; le PAT partage une adresse grâce aux ports. `clear ip nat translation *`.
</details>

**Checklist** — je sais :

- [ ] construire et vérifier une hiérarchie NTP, avec pairs ;
- [ ] expliquer PTP et lire sa configuration ;
- [ ] suivre un objet et le relier à HSRP ou VRRP ;
- [ ] configurer HSRP, VRRPv3 et GLBP, et faire basculer ;
- [ ] configurer NAT statique (inside, outside), dynamique et PAT, et lire la table de traduction.

## 13. Pour aller plus loin

- Fin de la partie IV. La partie V aborde les tunnels (GRE, IPsec, LISP, VXLAN).
- ➡️ [Chapitre 16 — Overlay Tunnels](../../part05-overlay/ch16-overlay-tunnels/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. Trois items du blueprint en un : 3.3.a (NTP, interpréter), 3.3.b (NAT/PAT, configurer), 3.3.c (HSRP/VRRP, configurer). Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part04-services/ch15-ip-services initial` (OSPF, VLAN, R4 `ntp master 1`).

**Contexte.** Mise en service des services du siège, **rôles inversés** par rapport au chapitre : R2 porte le VLAN 10, R1 le VLAN 20.

**Exigences**

1. **NTP** : R3 client du FAI (203.0.113.6). R1 et R2 clients **authentifiés** de R3 (clé n° 5, MD5 `NetCorp-Time`), source Loopback0. R3 ne doit **servir** que les loopbacks 10.255.255.0/24 (pas de synchronisation sur eux, pas de requêtes de contrôle).
2. **VLAN 10 — HSRPv2**, groupe 10, VIP 172.16.10.254 : R2 actif (priorité 120), préemption avec un délai minimum de **30 s**, et suivi de la **joignabilité de la route par défaut** (pas de l'interface) avec un décrément de **30**. R1 standby avec préemption.
3. **VLAN 20 — VRRPv3**, groupe 20, VIP 172.16.20.254 : R1 maître (priorité 120), suivi de son uplink e0/1, décrément 30.
4. **NAT** sur R3 : PAT de 172.16.0.0/16 sur l'adresse de e0/2 ; publication de **PC2** (172.16.20.11) en 203.0.113.90.
5. **Prédictions écrites** : (a) la MAC virtuelle du groupe HSRP 10 ; (b) ce qui se passe si R2 perd sa route par défaut alors que R1 est à 100 ; (c) pourquoi la préemption n'a pas à être configurée en VRRP.
6. Tests : PC1 → 198.51.100.1 (PAT), R4 → 203.0.113.90 (statique), `show ntp status` sur R1 synchronisé.

**Contraintes**

- C1 : HSRP version 2 obligatoire ; `track` par **route**, pas par interface, pour le VLAN 10.
- C2 : aucune adresse 203.0.113.x ajoutée sur une interface de R3.
- C3 : `ntp master` interdit sur R1-R3.

**Grille (10 points)** : NTP authentifié + serve-only (2) · HSRP complet (preempt delay, track route, decrement) (3) · VRRPv3 (1) · PAT + statique (2) · prédictions (1) · tests (1).

```bash
python3 scripts/lab.py check part04-services/ch15-ip-services --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R3
ntp server 203.0.113.6
ntp authentication-key 5 md5 NetCorp-Time
ntp trusted-key 5
ntp authenticate
access-list 20 permit 10.255.255.0 0.0.0.255
ntp access-group serve-only 20
ip nat inside                      ! e0/0, e0/1
ip nat outside                     ! e0/2
ip access-list standard ACL-NAT
 permit 172.16.0.0 0.0.255.255
ip nat inside source list ACL-NAT interface Ethernet0/2 overload
ip nat inside source static 172.16.20.11 203.0.113.90
! R1 et R2
ntp authentication-key 5 md5 NetCorp-Time
ntp trusted-key 5
ntp authenticate
ntp server 10.255.255.3 key 5 source Loopback0 prefer
! R2
track 2 ip route 0.0.0.0/0 reachability
interface Ethernet0/0.10
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 priority 120
 standby 10 preempt delay minimum 30
 standby 10 track 2 decrement 30
! R1
interface Ethernet0/0.10
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 preempt
track 1 interface Ethernet0/1 line-protocol
fhrp version vrrp v3
interface Ethernet0/0.20
 vrrp 20 address-family ipv4
  address 172.16.20.254 primary
  priority 120
  track 1 decrement 30
! R2 : fhrp version vrrp v3 + vrrp 20 address-family ipv4 / address 172.16.20.254 primary
```

- **5a** : HSRPv2, groupe 10 → `0000.0C9F.F00A` (v1 aurait donné `0000.0C07.AC0A`).
- **5b** : R2 passe à 120 − 30 = 90 < 100 : R1 (preempt) devient actif. Suivre la **route** plutôt que l'interface détecte aussi une panne au-delà de l'uplink (R3 qui n'annonce plus la défaut) : c'est le défi D1 du chapitre.
- **5c** : VRRP préempte par défaut (`Pre Y` dans `show vrrp brief`) ; HSRP non.
- **NTP** : `serve-only` répond aux requêtes de temps des loopbacks seulement ; R3 reste client de R4 (l'ACL ne concerne pas ses propres requêtes sortantes). Compte 5 à 10 minutes pour la synchronisation ; `show ntp associations detail | include authenticated`.
- **Pièges** : `standby 10 track 2 decrement 30` **avant** d'avoir créé l'objet 2 (accepté mais inopérant) ; oublier `ip nat inside` sur **les deux** sous-interfaces de R3 ; `preempt delay minimum 30` : le délai ne s'applique qu'à la **reprise** du rôle, pas à la perte.
</details>
