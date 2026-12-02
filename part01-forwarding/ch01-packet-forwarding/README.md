# Chapitre 1 — Packet Forwarding

| | |
|---|---|
| 📖 **Livre** | Chapitre 1 « Packet Forwarding » (p. 2-34) |
| 🎯 **Blueprint ENCOR v1.2** | 3.1.a (trunks 802.1Q, en dépannage). Le reste du chapitre (CAM, ARP, CEF, TCAM, SDM) est un prérequis de tout le blueprint |
| 🏷️ **Tags** | 🎯 trunks · 📘 forwarding architectures, SDM |
| ⏱️ **Durée** | Lecture ≈ 2 h · Labs ≈ 4 h (niveau 1 : 1 h 30, niveau 2 : 1 h 30, niveau 3 et tickets : 1 h) · Lab examen : 25 min |
| 🖥️ **Ressources EVE-NG** | 8 nœuds IOL ≈ 5 Go de RAM, 1 à 2 vCPU |
| ✅ **Prérequis** | Niveau CCNA : modèle OSI, adressage IPv4/IPv6, rôle d'un switch et d'un routeur |

---

## Sommaire

1. [Objectifs](#1-objectifs)
2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook)
3. [La topologie](#3-la-topologie)
4. [Les concepts en schémas](#4-les-concepts-en-schémas)
5. [Lab niveau 1 — guidé](#5-lab-niveau-1--guidé)
6. [Lab niveau 2 — autonome](#6-lab-niveau-2--autonome)
7. [Niveau 3 — défis](#7-niveau-3--défis)
8. [Wireshark](#8-wireshark)
9. [Exercices papier](#9-exercices-papier)
10. [Tickets de dépannage](#10-tickets-de-dépannage)
11. [Validation automatique](#11-validation-automatique)
12. [Auto-évaluation](#12-auto-évaluation)
13. [Pour aller plus loin](#13-pour-aller-plus-loin)
14. [⏱️ Lab chronométré — format examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) (Anki) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties de référence annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

À la fin de ce chapitre, tu sauras :

- expliquer et **observer** l'apprentissage des MAC, l'inondation (*unknown unicast flooding*) et la diffusion (broadcast) ;
- créer des VLAN, des ports d'accès et des trunks 802.1Q, et maîtriser le VLAN natif et les VLAN autorisés (`add`/`remove`) ;
- comparer trois façons de router entre VLAN : **SVI** sur un switch multilayer, **router-on-a-stick** (sous-interfaces) et **port routé** (`no switchport`) ;
- suivre un paquet saut par saut : ARP, réécriture des en-têtes L2, décrément du TTL ;
- lire la **FIB** et la **table d'adjacences** CEF, y compris une route récursive et une adjacence *glean* ;
- expliquer la commutation logicielle (*process switching*), CEF, la TCAM, les architectures centralisées et distribuées, et les templates SDM.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Network Device Communication · Layer 2 Forwarding · Collision Domains | 3-6 | Ex. papier E1 · Lab 2.1 (inondation) · W3 |
| Virtual LANs (802.1Q, plages de VLAN) | 7-11 | Lab 1.1 · Ex. papier E2, E3 · W1 |
| Access Ports | 11 | Lab 1.2 |
| Trunk Ports (native VLAN, allowed VLANs) | 12-15 | Lab 1.3 · Lab 2.3 · Tickets T1, T2, T3 |
| Layer 2 Diagnostic Commands (MAC table, switchport, status) | 15-19 | Lab 1.7 · Lab 2.1 · Lab 2.2 |
| Layer 3 Forwarding · Local Network Forwarding (ARP) | 19-20 | Lab 2.5 · W3 |
| Packet Routing (réécriture L2) | 20-21 | Lab 2.5 · Ex. papier E4 · W4 |
| IP Address Assignment (secondary, IPv6, sous-interfaces, SVI, ports routés) | 21-24 | Lab 1.4 à 1.6 · Lab 2.4 · Défis D1, D2 |
| Verification of IP Addresses | 24-25 | Lab 1.7 |
| Forwarding Architectures : process switching, CEF, TCAM, centralisé/distribué | 26-30 | Lab 2.6 · Ex. papier E5 |
| Software CEF (FIB, adjacences, glean) · Hardware CEF | 29-30 | Lab 2.6 · Défi D3 |
| SDM Templates | 30-32 | Ex. papier E6 · §13 (bonus cat9kv) |

> 💡 **Méthode conseillée** : lis une section du livre, puis fais immédiatement les labs qui lui correspondent. Pour les sections 26-32 (architectures), lis tout d'abord, puis fais le Lab 2.6.

## 3. La topologie

![Topologie du chapitre 1](lab/topology.svg)

> Sources : [`lab/topology.yaml`](lab/topology.yaml) (source unique) · [`lab/topology.drawio`](lab/topology.drawio) (modifiable dans diagrams.net)

**Rôles des équipements**

| Nœud | Image | Rôle dans le lab |
|---|---|---|
| SW1 | IOL L2 (switch multilayer) | Distribution : passerelle des VLAN 10/20 (SVI), port routé vers R2 |
| SW2 | IOL L2 | Accès : ports clients et trunks |
| R1 | IOL L3 | Passerelle du VLAN 30 en *router-on-a-stick* |
| R2 | IOL L3 | Cœur / « Internet » simulé — **fourni déjà configuré** |
| PC1-PC4 | IOL L3 en mode hôte | Clients (`no ip routing` + `ip default-gateway`) — **fournis configurés** |

**Plan d'adressage** (conventions NetCorp : voir [00-setup/04-netcorp.md](../../00-setup/04-netcorp.md))

| VLAN / lien | IPv4 | IPv6 | Passerelle |
|---|---|---|---|
| VLAN 10 DATA | 172.16.10.0/24 | 2001:db8:16:10::/64 | SW1 Vlan10 .254 / ::254 |
| VLAN 20 VOICE | 172.16.20.0/24 | 2001:db8:16:20::/64 | SW1 Vlan20 .254 / ::254 |
| VLAN 30 SERVERS | 172.16.30.0/24 (+ 172.16.31.0/24 au niveau 2) | 2001:db8:16:30::/64 (+ :31::/64) | R1 e0/0.30 .254 / ::254 |
| VLAN 100 TRANSIT-R1 | 10.1.101.0/24 | 2001:db8:1:101::/64 | R1 .1 ↔ SW1 .101 |
| VLAN 999 NATIVE-UNUSED | — (VLAN natif « parking », aucun hôte) | — | — |
| SW1 e0/1 ↔ R2 e0/0 | 10.2.101.0/24 | 2001:db8:2:101::/64 | SW1 .101 ↔ R2 .2 |
| R2 Loopbacks | Lo0 10.255.255.2/32 · Lo1 198.51.100.1/24 · Lo2 203.0.113.1/24 | Lo0 2001:db8:ffff::2/128 | — |

| Hôte | Interface SW2 | VLAN | IPv4 | IPv6 |
|---|---|---|---|---|
| PC1 | e0/1 | 10 | 172.16.10.11 | SLAAC |
| PC2 | e0/2 | 20 | 172.16.20.12 | SLAAC |
| PC3 | e0/3 | 10 | 172.16.10.13 | SLAAC |
| PC4 | e1/1 | 30 | 172.16.30.14 | SLAAC |

### Construire le lab

```bash
# depuis la racine du dépôt (voir 00-setup/03-toolbox-ubuntu.md)
export EVE_HOST=<ip-de-ton-eve>   # + EVE_INSECURE=1 si certificat auto-signé
python3 scripts/lab.py build part01-forwarding/ch01-packet-forwarding --start
```

Sans script : crée les nœuds à la main dans EVE-NG d'après le tableau ci-dessus et le schéma, puis colle le contenu de `lab/initial-configs/<nœud>.cfg` dans chaque console.

> ⚠️ **Configuration de départ** : R2 et les PC sont prêts. SW1, SW2 et R1 n'ont que leur nom d'hôte et la console. Les switchs sont en `vtp mode transparent` : VTP sera vu au chapitre 5, et ce mode fait apparaître les VLAN dans la running-config.

## 4. Les concepts en schémas

### 4.1 Décision de commutation d'un switch (Layer 2 Forwarding)

```mermaid
flowchart TD
    A[Trame reçue sur le port P, VLAN V] --> B[Apprentissage : MAC source → port P, VLAN V<br/>dans la table CAM]
    B --> C{MAC destination ?}
    C -- "FFFF.FFFF.FFFF<br/>(broadcast)" --> F["Diffusion : tous les ports du VLAN V<br/>sauf P"]
    C -- "connue dans la CAM<br/>pour le VLAN V" --> D{Port de sortie = P ?}
    D -- oui --> X["Trame filtrée<br/>(jetée)"]
    D -- non --> E[Transmission sur le seul port associé]
    C -- "inconnue" --> G[Unknown unicast flooding :<br/>tous les ports du VLAN V sauf P]
```

### 4.2 Que devient un paquet routé ? (Packet Routing + réécriture L2)

```mermaid
sequenceDiagram
    autonumber
    participant PC1 as PC1 172.16.10.11
    participant SW2 as SW2 (L2)
    participant SW1 as SW1 (SVI 10 / e0/1)
    participant R2 as R2 203.0.113.1
    PC1->>PC1: 203.0.113.1 hors de mon sous-réseau → passerelle 172.16.10.254
    PC1->>SW2: ARP request (broadcast) « qui a 172.16.10.254 ? »
    SW2->>SW1: diffusé dans le VLAN 10 (tag 10 sur le trunk)
    SW1-->>PC1: ARP reply (unicast) : MAC de Vlan10
    PC1->>SW1: IP src .11 → dst 203.0.113.1, TTL 255<br/>MAC src PC1 → dst MAC Vlan10
    SW1->>SW1: FIB : 203.0.113.0/24 → récursive via 10.255.255.2 → 10.2.101.2 (e0/1)<br/>adjacence : MAC de R2, TTL-1, nouveau checksum
    SW1->>R2: IP inchangée (TTL 254)<br/>MAC src SW1 e0/1 → dst MAC R2 e0/0
    R2-->>PC1: écho-réponse (chemin retour symétrique)
```

### 4.3 Relations RIB → FIB → adjacences (CEF)

```mermaid
flowchart LR
    subgraph CP[Plan de contrôle]
        RIB[(RIB<br/>show ip route)]
        ARP[(Table ARP<br/>show ip arp)]
    end
    subgraph DP["Plan de données (CEF)"]
        FIB[(FIB<br/>show ip cef)]
        ADJ[(Adjacences<br/>show adjacency detail)]
    end
    RIB -- "préfixes + next-hop<br/>(récursion résolue)" --> FIB
    ARP -- "MAC du next-hop<br/>+ réécriture L2" --> ADJ
    FIB -- "pointeur" --> ADJ
    PKT[Paquet entrant] --> FIB
    ADJ -- "adjacence complète" --> OUT[Réécriture + émission]
    ADJ -- "glean / incomplète" --> CPU[Punt vers le CPU<br/>→ résolution ARP]
```

### 4.4 Format de l'étiquette 802.1Q (insérée après la MAC source)

| Champ | Taille | Contenu |
|---|---|---|
| TPID | 16 bits | `0x8100` = « trame étiquetée 802.1Q » |
| PCP | 3 bits | Priorité CoS (0-7), utilisée par la QoS (chapitre 14) |
| DEI | 1 bit | Trame éligible à la suppression en cas de congestion |
| VID | 12 bits | Numéro de VLAN (0-4095, utilisables : 1-4094) |

## 5. Lab niveau 1 — guidé

> Objectif : construire la topologie pas à pas. Les commandes sont données : tape-les **toi-même** (ne colle pas la solution), c'est ainsi qu'on les mémorise.

### Lab 1.1 — Créer les VLAN (📖 Virtual LANs)

Sur **SW2** :

```
configure terminal
vlan 10
 name DATA
vlan 20
 name VOICE
vlan 30
 name SERVERS
vlan 100
 name TRANSIT-R1
vlan 999
 name NATIVE-UNUSED
end
show vlan brief
```

Sur **SW1** : crée seulement 10, 20, 100 et 999. SW1 n'a pas besoin du VLAN 30 : c'est R1 qui le route.

❓ *Observe la sortie de `show vlan brief` sur SW2 : où sont les ports e0/0 à e1/3 ? Pourquoi les VLAN 1002 à 1005 sont-ils là ?*

### Lab 1.2 — Ports d'accès (📖 Access Ports)

Sur **SW2** :

```
interface Ethernet0/1
 description PC1
 switchport mode access
 switchport access vlan 10
interface Ethernet0/2
 description PC2
 switchport mode access
 switchport access vlan 20
interface Ethernet0/3
 description PC3
 switchport mode access
 switchport access vlan name DATA
interface Ethernet1/1
 description PC4
 switchport mode access
 switchport access vlan 30
```

❓ *Le port e0/3 a été configuré avec le **nom** du VLAN. Que montre `show running-config interface e0/3` ?*

> ℹ️ Si ton image refuse `switchport access vlan name …`, utilise le numéro : la syntaxe par nom n'existe pas sur toutes les versions.

### Lab 1.3 — Trunks 802.1Q (📖 Trunk Ports, Native VLANs, Allowed VLANs)

Sur **SW1 e0/0** et **SW2 e0/0** (lien SW1-SW2) :

```
interface Ethernet0/0
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,20,100
```

Sur **SW2 e1/0** (vers R1) : même chose, avec `allowed vlan 30,100`.

> ℹ️ `switchport trunk encapsulation dot1q` est nécessaire sur les plateformes qui gèrent aussi ISL (c'est le cas d'IOL L2). Si ton image la refuse, ignore-la.

Vérifie avec `show interfaces trunk` et repère les **trois sections** de la sortie :
1. le mode, l'encapsulation, l'état et le VLAN natif ;
2. les VLAN autorisés ;
3. les VLAN autorisés **et** actifs, puis ceux en état STP *forwarding* et non élagués (*pruned*).

### Lab 1.4 — Router-on-a-stick sur R1 (📖 Routed Subinterfaces)

```
interface Ethernet0/0
 no shutdown
interface Ethernet0/0.30
 description Passerelle VLAN 30
 encapsulation dot1Q 30
 ip address 172.16.30.254 255.255.255.0
interface Ethernet0/0.100
 description Transit vers SW1
 encapsulation dot1Q 100
 ip address 10.1.101.1 255.255.255.0
interface Ethernet0/0.999
 description Aligne le VLAN natif avec SW2
 encapsulation dot1Q 999 native
```

> ⚠️ L'ordre compte : `encapsulation dot1Q` **avant** `ip address`. Sinon, IOS refuse l'adresse.

### Lab 1.5 — SVI et port routé sur SW1 (📖 Switched Virtual Interfaces, Routed Switch Ports)

```
ip routing
!
interface Vlan10
 ip address 172.16.10.254 255.255.255.0
 no shutdown
interface Vlan20
 ip address 172.16.20.254 255.255.255.0
 no shutdown
interface Vlan100
 ip address 10.1.101.101 255.255.255.0
 no shutdown
!
interface Ethernet0/1
 no switchport
 ip address 10.2.101.101 255.255.255.0
 no shutdown
```

Routage statique minimal (approfondi au chapitre 6) :

```
! SW1
ip route 0.0.0.0 0.0.0.0 10.2.101.2
ip route 172.16.30.0 255.255.255.0 10.1.101.1
! R1
ip route 0.0.0.0 0.0.0.0 10.1.101.101
```

❓ *Pourquoi la SVI Vlan20 resterait-elle `down/down` si SW1 n'avait aucun port actif dans le VLAN 20 ? Quel port porte le VLAN 20 ici ?*

### Lab 1.6 — IPv6 (📖 IP Address Assignment)

```
! SW1
ipv6 unicast-routing
interface Vlan10
 ipv6 address 2001:DB8:16:10::254/64
interface Vlan20
 ipv6 address 2001:DB8:16:20::254/64
interface Vlan100
 ipv6 address 2001:DB8:1:101::101/64
interface Ethernet0/1
 ipv6 address 2001:DB8:2:101::101/64
ipv6 route ::/0 2001:DB8:2:101::2
ipv6 route 2001:DB8:16:30::/64 2001:DB8:1:101::1
! R1
ipv6 unicast-routing
interface Ethernet0/0.30
 ipv6 address 2001:DB8:16:30::254/64
interface Ethernet0/0.100
 ipv6 address 2001:DB8:1:101::1/64
ipv6 route ::/0 2001:DB8:1:101::101
```

Les PC sont en SLAAC (`ipv6 address autoconfig default`). Dès que SW1 et R1 envoient des *Router Advertisements*, les PC obtiennent une adresse et une route par défaut.

### Lab 1.7 — Vérifications (📖 Layer 2 Diagnostic Commands, Verification of IP Addresses)

| Commande | Où | Ce que tu dois constater |
|---|---|---|
| `show vlan brief` / `show vlan summary` / `show vlan id 10` | SW2 | Les ports d'accès dans le bon VLAN ; les trunks n'apparaissent **pas** dans la liste |
| `show interfaces status` | SW2 | VLAN par port, `trunk` pour e0/0 et e1/0 |
| `show interfaces e0/1 switchport` | SW2 | *Administrative/Operational Mode*, *Access Mode VLAN* |
| `show interfaces trunk` | SW1, SW2 | VLAN natif 999, VLAN autorisés |
| `show ip interface brief \| exclude unassigned` | SW1 | Uniquement les interfaces adressées |
| `show ipv6 interface brief` | SW1, R1, PC1 | Adresses link-local `FE80::` + globales |
| `show mac address-table dynamic` | SW1, SW2 | Plusieurs MAC sur e0/0 de SW2 : derrière ce port se trouve un autre switch |
| `ping` depuis PC1 vers PC3, PC2, PC4, 198.51.100.1, 2001:DB8:FFFF::2 | PC1 | Tout répond |

Lance ensuite la validation : `python3 scripts/lab.py check part01-forwarding/ch01-packet-forwarding --level 1`

<details>
<summary>📄 Solution complète du niveau 1 (à n'ouvrir qu'après avoir essayé)</summary>

Voir [`lab/solutions/`](lab/solutions/). Les lignes précédées de `! --- Niveau 2` appartiennent au niveau suivant. Pour charger la solution d'un coup : `python3 scripts/lab.py push part01-forwarding/ch01-packet-forwarding solutions`.
</details>

## 6. Lab niveau 2 — autonome

> Ici, seuls les **objectifs** sont donnés. Cherche les commandes dans le livre, dans [`cheatsheet.md`](cheatsheet.md) ou avec le `?` d'IOS.

### Lab 2.1 — Enquête sur la table MAC (📖 MAC Address Table, Collision Domains)

1. Depuis **SW1 uniquement**, retrouve le port et le switch où est branché PC3. Outils autorisés : `show mac address-table`, `show cdp neighbors`, `show ip arp`.
2. Affiche le temps de vieillissement (*aging time*) de la table MAC. Vide la table de SW2 pour le VLAN 10 seulement, puis regarde-la se reconstruire pendant un ping PC1 → PC3.
3. **Inondation d'unicast inconnu** : lance une capture sur SW2 e0/3 (port de PC3), vide la table MAC de SW2, puis pingue depuis PC1 une adresse **hors** du VLAN (172.16.20.12). Pourquoi PC3 voit-il passer des trames qui ne lui sont pas destinées ?

### Lab 2.2 — Entrées MAC statiques (📖 MAC Address Table)

1. Sur SW2, rends **statique** l'association MAC de la passerelle (SVI Vlan10 de SW1) ↔ e0/0. Refais l'expérience 2.1.3 : l'inondation a-t-elle disparu ?
2. Toujours sur SW2, utilise une entrée statique `drop` pour « blacklister » la MAC de PC3. Constate l'effet, puis supprime l'entrée.

### Lab 2.3 — Manipuler les VLAN autorisés en toute sécurité (📖 Allowed VLANs)

1. Ajoute le VLAN 30 au trunk SW1-SW2 **sans réécrire** la liste existante, vérifie, puis retire-le.
2. Explique pourquoi `switchport trunk allowed vlan 30` serait une **erreur de production** (→ ticket T1).

### Lab 2.4 — Adresses secondaires (📖 IP Address Assignment)

1. Ajoute à R1 e0/0.30 le réseau **172.16.31.254/24** en adresse secondaire et le préfixe **2001:db8:16:31::254/64**.
2. Rends ces réseaux joignables depuis PC1 (routes sur SW1).
3. Que montrent `show ip interface e0/0.30` et `show ip interface brief` sur R1 ? Pourquoi l'adresse secondaire n'apparaît-elle pas dans la seconde ?

### Lab 2.5 — Suivre un paquet saut par saut (📖 Local Network Forwarding, Packet Routing)

1. Vide la table ARP de PC1 (`clear arp-cache`) et de SW1, puis pingue 203.0.113.1 depuis PC1.
2. Remplis le tableau ci-dessous **avant** de capturer, puis vérifie avec Wireshark (W4) :

| Segment | MAC source | MAC destination | Tag 802.1Q | IP source | IP destination | TTL |
|---|---|---|---|---|---|---|
| PC1 → SW2 | | | | | | |
| SW2 → SW1 (trunk) | | | | | | |
| SW1 → R2 | | | | | | |

3. Quelles entrées ARP ont été créées, et sur quels équipements ? Pourquoi PC1 n'a-t-il **pas** d'entrée ARP pour 203.0.113.1 ?

<details>
<summary>✅ Corrigé du tableau</summary>

| Segment | MAC source | MAC destination | Tag | IP source | IP destination | TTL |
|---|---|---|---|---|---|---|
| PC1 → SW2 | MAC de PC1 e0/0 | MAC de SW1 Vlan10 | aucun (port d'accès) | 172.16.10.11 | 203.0.113.1 | 255 (valeur par défaut des pings IOS) |
| SW2 → SW1 | *inchangée* | *inchangée* | VID 10 | *inchangée* | *inchangée* | 255 (un switch L2 ne touche pas au TTL) |
| SW1 → R2 | MAC de SW1 e0/1 | MAC de R2 e0/0 | aucun (port routé) | 172.16.10.11 | 203.0.113.1 | 254 |

PC1 n'a d'entrée ARP que pour sa **passerelle**. Les adresses IP de bout en bout ne changent pas, alors que les adresses MAC changent à chaque saut L3. Il n'y a pas de NAT ici (voir chapitre 15).
</details>

### Lab 2.6 — Lire CEF : FIB, adjacences, récursion, glean (📖 Forwarding Architectures, Software CEF)

1. Sur SW1, ajoute une **route statique récursive** : `203.0.113.0/24` via `10.255.255.2` (Lo0 de R2), et une route /32 vers `10.255.255.2` via `10.2.101.2`.
2. Compare :
   - `show ip route 203.0.113.1` (RIB : next-hop **non résolu**) ;
   - `show ip cef 203.0.113.1 detail` (FIB : récursion **déjà résolue**, interface de sortie) ;
   - `show adjacency Ethernet0/1 detail` (réécriture MAC prête à l'emploi).
3. `show ip cef exact-route 172.16.10.11 203.0.113.1` : quel chemin exact est choisi ?
4. **Glean** : sur SW1, `clear ip arp 172.16.10.13`, puis `show ip cef 172.16.10.13` et `show adjacency Vlan10 detail`. Pingue PC3 depuis SW1, puis recommence. Qu'est-ce qui a changé ?
5. **Punt vers le CPU** : relève les compteurs de `show interfaces Ethernet0/1 stats` sur SW1. Depuis PC1, lance un ping **étendu** vers 203.0.113.1 avec l'option *Record route* (`ping` sans argument puis `Extended commands? y`). Relève à nouveau les compteurs : quel chemin de commutation a augmenté ? Pourquoi ?

> 📝 Sur IOL, tout le « matériel » est émulé par le CPU. Les compteurs illustrent la logique, pas les performances d'un ASIC.

### Lab 2.7 — Réflexion design

Rédige 5 lignes : quels sont les inconvénients du **VLAN de transit 100** (SW1 ↔ R1 à travers SW2) par rapport à un **port routé** ? Pense au domaine de diffusion, au spanning-tree et aux dépendances vis-à-vis de SW2.

Validation : `python3 scripts/lab.py check part01-forwarding/ch01-packet-forwarding --level 2`

## 7. Niveau 3 — défis

> Aucune commande, aucun indice dans l'énoncé. Le corrigé est replié.

**D1 — Supprimer le VLAN de transit.** Un lien de réserve SW1 e0/2 ↔ R1 e0/1 existe (éteint). Migre l'interconnexion SW1 ↔ R1 vers ce lien routé (adresses IPv4/IPv6 de ton choix, conformes aux conventions NetCorp). Retire le VLAN 100 des trunks et supprime la SVI 100. **Contrainte** : un ping continu PC1 → PC4 ne doit pas perdre plus de 5 paquets.

**D2 — Déplacer une passerelle.** La passerelle du VLAN 30 (172.16.30.254) doit migrer de R1 vers une SVI de SW1. Anticipe ce qui va arriver au cache ARP de PC4, observe-le, et propose une méthode de bascule propre.

**D3 — Prédire avant d'exécuter.** Écris sur papier la sortie attendue de `show ip cef 172.16.31.1 detail` sur SW1 (préfixe, next-hop, interface de sortie, adjacence). Exécute ensuite la commande et compare.

**D4 — IPv6 de bout en bout.** Refais le Lab 2.5 en IPv6 (PC1 → 2001:db8:ffff::2). Qu'est-ce qui remplace ARP ? Quelles adresses figurent dans `show ipv6 neighbors` sur SW1 ?

<details>
<summary>✅ Pistes de corrigé</summary>

- **D1** : configure d'abord le nouveau lien (par exemple 10.1.111.0/24 : R1 .1, SW1 .101, avec `no switchport` sur SW1 e0/2). Ajoute ensuite les **nouvelles** routes statiques **avant** de retirer les anciennes. Le *make-before-break* évite la coupure. Pour finir : `switchport trunk allowed vlan remove 100` sur les trunks, puis `no interface vlan 100`.
- **D2** : PC4 garde en cache la MAC de R1 pour .254. Sur IOS, le délai d'expiration ARP par défaut est de **4 heures**. Quand une adresse IP est configurée sur une interface, IOS envoie un **ARP gratuit** qui met à jour les voisins. Sans lui, il faudrait `clear arp` sur PC4. Méthode propre : ajouter VLAN 30 au trunk SW1-SW2 (`add`), créer la SVI 30, retirer l'IP de R1 e0/0.30, puis configurer .254 sur SW1. Corrige ensuite les routes : SW1 n'a plus besoin de la route vers 172.16.30.0/24 via R1.
- **D3** : `172.16.31.0/24` → `nexthop 10.1.101.1 Vlan100` (ou ton nouveau lien après D1). L'adjacence pointe vers la MAC de la sous-interface .100 de R1.
- **D4** : c'est NDP (*Neighbor Solicitation/Advertisement*, ICMPv6 types 135/136) en multicast *solicited-node* (`FF02::1:FFxx:xxxx`) qui remplace ARP. SW1 apprend à la fois les adresses link-local et globales des voisins.
</details>

## 8. Wireshark

> EVE-NG Pro : clic droit sur le nœud → **Capture** → choisis l'interface (Wireshark intégré en HTML5 ou client local).

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW1 e0/0 (trunk) | `icmp && vlan` puis `vlan.id == 10` / `vlan.id == 20` | ping PC1 → PC2 | **Le même paquet passe deux fois** sur le trunk : tag 10 à l'aller vers la SVI, puis tag 20 vers PC2. Les MAC et le TTL changent entre les deux passages (routage « en épingle à cheveux ») |
| W2 | SW2 e1/0 (vers R1) | `vlan.id == 30 \|\| vlan.id == 100` puis `!vlan` | ping PC4 → PC1 | Trames étiquetées 30 et 100. Champs TPID `0x8100`, PCP, DEI, VID. Quelles trames passent **sans** étiquette (VLAN natif) ? (`!vlan` : CDP, et le VLAN 999 s'il avait des hôtes) |
| W3 | SW2 e0/3 (PC3) | `arp` puis `arp.opcode == 1` | `clear arp-cache` sur PC1 + ping PC1 → 172.16.10.254 | La requête ARP en broadcast (`ff:ff:ff:ff:ff:ff`) arrive chez PC3 (même VLAN), mais pas la réponse (unicast, opcode 2) |
| W4 | SW1 e0/0 **et** SW1 e0/1 | `ip.addr == 203.0.113.1` ; colonne `ip.ttl` à ajouter | ping PC1 → 203.0.113.1 | Compare MAC, tag et TTL entre les deux captures pour vérifier ton tableau du Lab 2.5 : TTL 255 → 254 entre e0/0 et e0/1, MAC source = SW1 après routage |
| W5 | SW2 e0/0 | `cdp` | attendre 60 s | Dans le TLV *Native VLAN*, la valeur annoncée par chaque côté : c'est ce qui déclenche `%CDP-4-NATIVE_VLAN_MISMATCH` (ticket T2) |

> **Procédure de capture.** EVE-NG Pro : clic droit sur le nœud → *Capture* → interface. Les étiquettes 802.1Q sont visibles parce que la capture est prise **sur le lien**, pas sur l'hôte. Pour garder une trace : *Fichier → Enregistrer sous* `ch01-W1.pcapng` (les `.pcap*` sont ignorés par Git). Ajoute les colonnes `vlan.id` et `ip.ttl` : clic droit sur le champ → *Appliquer comme colonne*.

## 9. Exercices papier

**E1 — Domaines de collision et de diffusion (📖 Collision Domains).** Un routeur a deux interfaces. Sur la première : un switch avec 4 PC et un hub sur lequel 3 PC sont branchés. Sur la seconde : un hub avec 2 PC. Combien y a-t-il de domaines de collision ? de domaines de diffusion ?

**E2 — Décoder un tag 802.1Q.** On lit les octets `81 00 A0 64` après la MAC source, puis `81 00 30 0A` dans une autre trame. Donne TPID, PCP, DEI et VID pour chacune.

**E3 — Plages de VLAN.** Classe les VLAN 0, 1, 99, 1002, 1500 et 4095 : réservé, par défaut, normal ou étendu ? Lesquels peut-on supprimer ?

**E4 — Trajet IPv4.** Sans le lab, dessine le trajet d'un ping PC4 → PC2 : routeurs traversés, trunks, tags, et nombre d'entrées ARP nécessaires sur chaque équipement.

**E5 — TCAM (format VMR).** Pour l'entrée « permit tcp 10.1.1.0/24 any eq 80 », indique ce qui va dans **Value**, ce qui va dans **Mask** (quels bits sont « don't care ») et ce qui va dans **Result**.

**E6 — Templates SDM.** Un template annonce N entrées de routes indirectes et précise qu'une entrée IPv6 consomme deux fois plus de place qu'une entrée IPv4. Si un switch doit porter 2 000 routes IPv6, combien d'entrées « équivalent IPv4 » faut-il prévoir ? Que se passe-t-il quand la TCAM est pleine ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : le switch a 6 ports actifs (4 PC + le hub + le routeur), donc **6** domaines de collision, dont celui du hub et de ses 3 PC. Il faut en ajouter **1** pour le second hub et ses 2 PC (le port du routeur en fait partie). Total : **7** domaines de collision et **2** domaines de diffusion, un par interface du routeur.
- **E2** : `A0 64` = 1010 0000 0110 0100 → PCP = 101 = **5**, DEI = **0**, VID = 0x064 = **100**. `30 0A` = 0011 0000 0000 1010 → PCP = **1**, DEI = **1**, VID = **10**. Le TPID vaut 0x8100 dans les deux cas.
- **E3** : 0 = réservé (trames 802.1p, priorité seule). 1 = VLAN par défaut, non supprimable. 99 = normal. 1002 = réservé (FDDI/Token Ring), non supprimable. 1500 = étendu. 4095 = réservé, inutilisable.
- **E4** : PC4 → R1 (tag 30 sur e1/0) → SW1 via le VLAN 100 (tag 100 deux fois sur SW2 : e1/0 puis e0/0) → SVI 20 → PC2 (tag 20 sur le trunk SW1-SW2). Entrées ARP : PC4 (passerelle R1), R1 (SW1 Vlan100), SW1 (PC2). Au retour : PC2 (passerelle SW1 Vlan20) et SW1 (R1 .1).
- **E5** : Value = adresse source 10.1.1.0, protocole 6 (TCP), port de destination 80. Mask = 24 premiers bits de la source « care », 8 derniers « don't care », destination entièrement « don't care ». Result = permit. Toute l'entrée est évaluée **en une seule recherche**, quelle que soit la taille de l'ACL.
- **E6** : 2 000 × 2 = **4 000** entrées. Quand une région de la TCAM est pleine, les entrées en excès sont traitées par le **CPU** (commutation logicielle), et les performances s'effondrent. C'est pourquoi on choisit le template selon le rôle du switch (accès, distribution, cœur).
</details>

## 10. Tickets de dépannage

Chaque ticket **injecte une panne** dans un lab qui fonctionne (niveau 1 validé). Tu ne connais que le **symptôme**. Méthode imposée : 1) reproduire, 2) isoler la couche, 3) formuler une hypothèse, 4) la vérifier par une commande `show`, 5) corriger, 6) valider avec `check`.

```bash
python3 scripts/lab.py push  part01-forwarding/ch01-packet-forwarding solutions   # repartir d'un lab sain
python3 scripts/lab.py break part01-forwarding/ch01-packet-forwarding T1          # injecter la panne
```

| Ticket | Symptôme rapporté par l'utilisateur | Difficulté |
|---|---|---|
| **T1** | « Depuis la maintenance de ce matin, PC1 et PC3 ne joignent plus rien, même pas leur passerelle. PC2 fonctionne. » | ⭐ |
| **T2** | « Aucun utilisateur ne se plaint, mais des messages répétitifs apparaissent sur les consoles des switchs. » | ⭐ |
| **T3** | « Le serveur PC4 est injoignable. R1 et ses interfaces sont pourtant `up/up`. » | ⭐⭐ |
| **T4** | « La téléphonie (VLAN 20) est complètement coupée. » | ⭐ |
| **T5** | « PC3 a perdu le réseau alors que son câble est bien branché et que son port est `connected`. » | ⭐ |
| **T6** | « PC1 joint Internet mais pas le serveur PC4. Curieusement, en IPv6, tout marche. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections (après avoir cherché !)</summary>

- **T1** : sur SW2 e0/0, la liste des VLAN autorisés a été **écrasée** (`allowed vlan 20`). Il fallait écrire `allowed vlan add …`. Correction : `switchport trunk allowed vlan 10,20,100`. Diagnostic : `show interfaces trunk` (sections 2 et 3).
- **T2** : **VLAN natif différent** des deux côtés (SW1 e0/0 en natif 1). CDP le signale par `%CDP-4-NATIVE_VLAN_MISMATCH`. Correction : `switchport trunk native vlan 999` sur SW1.
- **T3** : SW2 e1/0 a pour VLAN natif **30**. Les trames du VLAN 30 partent donc **sans étiquette** vers R1, qui les classe dans sa sous-interface native (.999) et non dans .30. Correction : remettre `native vlan 999`. Diagnostic : W2, `show interfaces trunk`, `show cdp neighbors detail`.
- **T4** : le VLAN 20 a été **supprimé** de SW1. Résultat : SVI Vlan20 `down/down`, et VLAN 20 absent de la section 3 de `show interfaces trunk`. Correction : `vlan 20` / `name VOICE`.
- **T5** : SW2 e0/3 a été placé dans le **VLAN 20**. Le port est bien `connected`, mais dans le mauvais domaine de diffusion. Diagnostic : `show interfaces status`, `show vlan brief`.
- **T6** : la route IPv4 **172.16.30.0/24 → 10.1.101.1** a été supprimée sur SW1. La route par défaut envoie le trafic vers R2, qui le renvoie à SW1 : c'est une boucle de routage jusqu'à expiration du TTL (visible avec `traceroute`). La route IPv6 équivalente existe toujours. Correction : remettre la route.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part01-forwarding/ch01-packet-forwarding            # tous niveaux
python3 scripts/lab.py check part01-forwarding/ch01-packet-forwarding --level 1  # niveau 1 seulement
```

Le script se connecte aux consoles, exécute les commandes `show` et les pings, puis affiche ✔/✘ avec un indice pour chaque contrôle. Lis [`checks.py`](checks.py) : c'est un premier exemple d'**automatisation réseau en Python**, le thème des chapitres 28-29.

## 12. Auto-évaluation

Réponds sans regarder, puis déplie la correction. Enchaîne avec le **QCM format examen** : `python3 scripts/quiz.py --chapitre 1` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Pourquoi un switch apprend-il à partir de la MAC **source** et non de la destination ?
2. Une SVI est `up/down`. Cite deux causes possibles.
3. Quelle est la différence entre « VLAN autorisés sur le trunk » et « VLAN autorisés et actifs dans le domaine de gestion » ?
4. Que se passe-t-il pour une trame non étiquetée reçue sur un trunk ?
5. Pourquoi les recommandations de sécurité déconseillent-elles le VLAN 1 comme VLAN natif ?
6. Quelle différence y a-t-il entre la RIB et la FIB ? Laquelle traite les paquets ?
7. Qu'est-ce qu'une adjacence *glean* ?
8. Cite trois types de paquets qui sont « punted » vers le CPU.
9. Quelle est la différence entre CAM et TCAM ? Donne un usage typique de chacune.
10. Dans une architecture distribuée, quel composant prend la décision de commutation ?

<details>
<summary>✅ Réponses</summary>

1. La MAC source indique **où se trouve** l'émetteur. La destination n'apprend rien sur l'emplacement de quiconque.
2. Le VLAN n'existe pas localement, ou aucun port n'est actif ou en état *forwarding* dans ce VLAN (y compris l'absence du VLAN sur les trunks actifs).
3. La première est la liste configurée. La seconde ne garde que les VLAN de cette liste qui **existent** sur le switch.
4. Elle est associée au **VLAN natif** du port.
5. Tout le trafic de contrôle passe par défaut par le VLAN 1, et un VLAN natif « utilisé » permet des attaques de *VLAN hopping* par double étiquetage. On choisit donc un VLAN natif **inutilisé**.
6. La RIB est la table de routage (plan de contrôle). La FIB est construite à partir d'elle, avec la récursion résolue, et c'est elle qui sert à **commuter** les paquets (plan de données).
7. C'est une entrée pour un sous-réseau directement connecté dont la MAC du destinataire n'est pas encore connue. Le paquet est envoyé au CPU, qui déclenche la résolution ARP.
8. Les paquets destinés au routeur lui-même (protocoles de routage, SSH), les paquets avec options IP, et ceux dont l'ARP n'est pas encore résolu (TTL expiré, etc.).
9. La CAM fait une correspondance exacte (0/1) : c'est la table MAC. La TCAM ajoute l'état « X » (*don't care*) et permet de chercher sur plusieurs champs à la fois : ACL, QoS, préfixes les plus longs.
10. Le moteur de transmission de la **carte de ligne** d'entrée, sans passer par le processeur de routage (RP).
</details>

**Checklist** — je sais :

- [ ] créer VLAN, ports d'accès et trunks, et régler le VLAN natif et les VLAN autorisés avec `add`/`remove` ;
- [ ] lire les trois sections de `show interfaces trunk` ;
- [ ] configurer SVI, sous-interfaces et port routé, et justifier le choix entre les trois ;
- [ ] remplir le tableau de réécriture L2/L3 d'un paquet routé ;
- [ ] interpréter `show ip cef … detail` et `show adjacency detail` ;
- [ ] expliquer process switching, CEF logiciel et matériel, TCAM et SDM.

## 13. Pour aller plus loin

- **Bonus cat9kv** (⚠️ ≈ 18 Go de RAM : à faire seul sur le serveur) : remplace SW1 par un `cat9kv`. Explore `show sdm prefer`, `show platform hardware fed switch active fwd-asic resource tcam utilization` et `show platform software fed switch active ip route`. Tu verras la **vraie** programmation matérielle de CEF.
- 📚 Le livre renvoie à *Inside Cisco IOS Software Architecture* et *Cisco Express Forwarding* (Cisco Press) pour approfondir.
- ➡️ **Chapitre suivant** : [Chapitre 2 — Spanning Tree Protocol](../../part02-layer2/ch02-stp/README.md). Les trunks de ce chapitre transportent le BPDU que tu vas maintenant étudier.

## 14. ⏱️ Lab chronométré — format examen

> Les items de lab de l'ENCOR v1.2 arrivent **en début d'examen**. Énoncé fermé, exigences numérotées, pas d'indice. Chronomètre : **25 minutes**. Ne lis le corrigé qu'après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part01-forwarding/ch01-packet-forwarding solutions` (tout fonctionne).

**Contexte.** NetCorp ouvre un espace invités au siège. Le VLAN **40 GUEST** (172.16.40.0/24, 2001:db8:16:40::/64) doit être routé par **SW1**. Le poste **PC3** devient un poste invité. Le serveur PC4 et la téléphonie ne doivent subir **aucune** coupure.

**Exigences**

1. Créer le VLAN 40 nommé `GUEST` sur SW1 et SW2.
2. Placer PC3 (SW2 e0/3) en accès dans le VLAN 40, et lui donner l'adresse 172.16.40.13/24, passerelle 172.16.40.254 (PC3 est un IOL : `ip address` + `ip default-gateway`).
3. Passerelle du VLAN 40 sur SW1 : 172.16.40.254/24 et 2001:db8:16:40::254/64, avec annonce SLAAC pour PC3.
4. Le VLAN 40 doit traverser le trunk SW1 ↔ SW2 mais **ne doit pas** être autorisé sur le trunk SW2 ↔ R1.
5. PC3 doit joindre 203.0.113.1 et 2001:db8:ffff::2.
6. PC3 ne doit **pas** pouvoir joindre PC1 ni PC2 (indice : ce n'est pas une ACL, c'est une route — pense à où le trafic invité doit sortir, puis lis la contrainte C3).

**Contraintes**

- C1 : interdiction d'utiliser `switchport trunk allowed vlan all` ou de retaper la liste complète sans `add`.
- C2 : aucune commande sur R1 ni sur R2.
- C3 : l'exigence 6 est **volontairement impossible** sans ACL (hors programme de ce chapitre) : documente pourquoi en une phrase au lieu de la réaliser. Savoir dire « cette exigence dépasse l'item » fait partie de l'examen.

**Grille de notation (10 points)** : VLAN 40 sur les deux switchs (1) · PC3 en accès 40 avec IP et passerelle (2) · SVI 40 IPv4/IPv6 up/up (2) · `add 40` sur le bon trunk seulement (2) · pings IPv4 et IPv6 réussis (2) · exigence 6 correctement analysée (1).

```bash
python3 scripts/lab.py check part01-forwarding/ch01-packet-forwarding --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! SW1 et SW2
vlan 40
 name GUEST
! SW2
interface Ethernet0/3
 switchport access vlan 40
interface Ethernet0/0
 switchport trunk allowed vlan add 40
! SW1
interface Ethernet0/0
 switchport trunk allowed vlan add 40
interface Vlan40
 ip address 172.16.40.254 255.255.255.0
 ipv6 address 2001:DB8:16:40::254/64
 no shutdown
! PC3
interface Ethernet0/0
 ip address 172.16.40.13 255.255.255.0
no ip default-gateway
ip default-gateway 172.16.40.254
```

- Exigence 4 : rien à faire sur SW2 e1/0 (le VLAN 40 n'y est pas autorisé, et C2 interdit R1). Vérifie avec `show interfaces trunk` : 40 présent sur Et0/0, absent sur Et1/0.
- Exigence 5 : la route par défaut de SW1 vers R2 suffit ; R2 connaît déjà 172.16.0.0/16 vers SW1 (fourni). En IPv6, PC3 obtient 2001:db8:16:40::/64 par SLAAC dès que la SVI est up et `ipv6 unicast-routing` actif (déjà le cas).
- Exigence 6 : les VLAN 10, 20 et 40 sont tous **directement connectés** à SW1, qui route entre eux sans condition. Seule une ACL (chapitre 26) ou une VRF (chapitre 6) isolerait les invités. Réponse attendue : « impossible par le routage seul, nécessite une ACL sur Vlan40 ».
- Pièges chronophages : oublier `no shutdown` sur la SVI (IOL la crée `shutdown` si le VLAN n'existe pas encore), taper `allowed vlan 40` sans `add` (coupe PC1, PC2 et le transit : la grille retire les 2 points de la SVI **et** des pings), changer PC3 avant de créer le VLAN 40 (perte de l'accès console ? non, mais perte de temps à chercher pourquoi le ping échoue).
</details>

