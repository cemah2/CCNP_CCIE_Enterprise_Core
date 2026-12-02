# Chapitre 23 — Fabric Technologies

| | |
|---|---|
| 📖 **Livre** | Chapitre 23 « Fabric Technologies » (p. 642-671) |
| 🎯 **Blueprint ENCOR v1.2** | 1.2 « Explain the working principles of the Cisco Catalyst SD-WAN solution : control and data planes, benefits and limitations » · 1.3 « Explain the working principles of the Cisco SD-Access solution : control and data planes, traditional campus interoperating with SD-Access » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 3 h · Lab A (SD-Access) ≈ 4 h · Lab B (SD-WAN) ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | Lab A : 4 c8000v + 5 IOL ≈ 18 Go · Lab B : contrôleurs SD-WAN 20.9 + 2 cEdge ≈ 40 Go (**à faire seul**) |
| ✅ **Prérequis** | Chapitres 6 (VRF), 8 (IGP), 16 (LISP, VXLAN, IPsec) · 22 (designs) |

> Les deux solutions du chapitre sont pilotées par des contrôleurs. **SD-Access** demande Catalyst Center, ISE et du matériel Catalyst : impossible dans EVE-NG. Le lab A reconstruit donc **à la main** ce que Catalyst Center automatise : underlay IS-IS, plan de contrôle LISP, plan de données VXLAN, réseaux virtuels. **SD-WAN**, lui, existe en machines virtuelles : le lab B monte une vraie fabric Catalyst SD-WAN 20.9 avec tes images ([guide de montage](sdwan/README.md)).

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologies](#3-les-topologies) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py) · [`sdwan/`](sdwan/)

---

## 1. Objectifs

- Décrire l'architecture SD-Access en couches (physique, réseau, contrôleur, gestion) et les plans de contrôle (LISP), de données (VXLAN-GPO) et de politique (TrustSec).
- Citer les rôles d'une fabric (control plane, edge, border, intermediate, WLC de fabric) et les concepts VN, host pool, scalable group, anycast gateway.
- Construire une fabric LISP à la main et la relier au réseau traditionnel par un border.
- Décrire l'architecture Catalyst SD-WAN (Manager, Controller, Validator, cEdge, Analytics) et ses plans (OMP, DTLS / TLS, IPsec, BFD).
- Monter une fabric SD-WAN, lire OMP, TLOC, couleurs et sessions BFD.
- Expliquer Application-Aware Routing et Cloud OnRamp, et les avantages et limites de chaque solution.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Software-Defined Access : What Is SD-Access? · Architecture · Physical Layer | 645-647 | §4.1 · Ex. E1 |
| Network Layer : Underlay Network | 647-649 | Lab 1.1 · Ticket T4 |
| Overlay Network (LISP, VXLAN-GPO, TrustSec) | 649-652 | §4.2 · Lab 1.2, 2.3 · Ex. E2, E3 |
| SD-Access Fabric Roles and Components · Control Plane Node | 652-654 | §4.3 · Lab 1.2 · Tickets T1, T2 |
| Fabric Border Nodes | 654 | Lab 2.1 · Tickets T5, T6 |
| Fabric Wireless Controller (WLC) | 654-655 | §4.3 · Ex. E4 |
| SD-Access Fabric Concepts (VN, host pool, scalable group, anycast gateway) | 655-656 | Lab 2.2 · Défi D1 · Ticket T3 |
| Controller Layer · Management Layer · Design, Policy, Provision, Assurance workflows | 656-661 | §4.4 · Ex. E5 |
| Software-Defined WAN : Architecture · vBond · vManage · vSmart · Edge Devices · vAnalytics | 661-664 | §4.5 · Lab 1.3, 2.4 · [tickets SD-WAN](sdwan/README.md#tickets-de-dépannage-lab-b) |
| Cisco SD-WAN Cloud OnRamp · SD-WAN Policy · Application-Aware Routing | 664-666 | §4.6 · Ex. E7 · Défi D3 |
| Cloud OnRamp for SaaS · Cloud OnRamp for IaaS | 666-669 | §4.6 · Ex. E8 |

## 3. Les topologies

### Lab A — SD-Access reconstruit à la main

![Topologie du lab A](lab/topology.svg)

| Équipement | Rôle SD-Access | Adresses |
|---|---|---|
| CP1 (c8000v) | control plane node = Map-Server / Map-Resolver LISP | RLOC 10.255.255.10 |
| EDGE1, EDGE2 (c8000v) | edge nodes = xTR, passerelles des host pools | RLOC 10.255.255.11 / .12 |
| BORDER1 (c8000v) | border node = PxTR, sortie vers l'extérieur dans la VRF CORP | RLOC 10.255.255.13 · 10.13.30.13 |
| INT1 (IOL) | intermediate node (underlay seulement) | 10.255.255.20 |
| EXT1 (IOL) | réseau traditionnel / Internet | Lo1 198.51.100.1 |
| PC1, PC2, PC3 | terminaux | CORP 172.16.10.11, 172.16.11.11 · GUEST 172.16.40.11 |

**État de départ** : underlay IS-IS complet, VRF CORP et GUEST et passerelles des host pools en place, route par défaut de la VRF CORP vers EXT1 sur le border. **Aucun LISP.**

```bash
python3 scripts/lab.py build part07-architecture/ch23-fabric --start
```

### Lab B — Catalyst SD-WAN 20.9

![Topologie du lab B](sdwan/lab/topology.svg)

Tout le montage est décrit pas à pas dans [`sdwan/README.md`](sdwan/README.md).

## 4. Les concepts en schémas

### 4.1 SD-Access en couches

| Couche | Contenu |
|---|---|
| Physique | Catalyst 9000, routeurs, WLC, APs (matériel compatible) |
| Réseau | **underlay** (L3 routé, IS-IS recommandé, manuel ou *LAN Automation*) + **overlay** (fabric) |
| Contrôleur | Catalyst Center (NCP : automatisation, NDP : assurance) + ISE (identité, politiques) |
| Gestion | interface de Catalyst Center : workflows Design, Policy, Provision, Assurance |

### 4.2 Les trois plans de la fabric

```mermaid
flowchart LR
    subgraph CP ["Plan de contrôle : LISP"]
      E1["Edge (ETR)"] -->|"Map-Register<br/>EID → RLOC"| MS["Control plane node<br/>Map-Server / Resolver"]
      E2["Edge (ITR)"] -->|"Map-Request"| MS
      MS -->|"Map-Reply"| E2
    end
    subgraph DP ["Plan de données : VXLAN-GPO"]
      I["ITR"] ==>|"UDP 4789 · VNI = VN<br/>Group Policy ID = SGT"| O["ETR"]
    end
    subgraph PP ["Plan de politique : TrustSec"]
      SGT["SGT attribué à l'accès<br/>(statique ou ISE)"] --> SGACL["SGACL appliquée<br/>à la sortie de la fabric"]
    end
```

- **EID** = identité (adresse du terminal) ; **RLOC** = localisation (loopback de l'edge). L'instance-id LISP sépare les VN.
- **VXLAN-GPO** ajoute au VXLAN un *Group Policy ID* de 16 bits (le SGT, jusqu'à 64 000 groupes) et des bits G et A.
- Politique par **groupe** (SGT) plutôt que par adresse : elle suit l'utilisateur partout.

### 4.3 Rôles d'une fabric

| Rôle | Fonction |
|---|---|
| Control plane node | base EID → RLOC (Map-Server / Map-Resolver), reçoit les enregistrements des edges |
| Edge node | accès des terminaux, authentification, passerelle *anycast*, enregistre les EID, encapsule (xTR) |
| Border node | relie la fabric à l'extérieur (PxTR), traduit VRF et SGT : **interne** (réseaux connus de l'entreprise), **par défaut** (Internet, inconnu), **interne + défaut** |
| Intermediate node | underlay seulement (routage des RLOC) |
| WLC de fabric | plan de contrôle sans fil centralisé ; données des APs en VXLAN jusqu'à l'edge (plus de CAPWAP pour les données) ; enregistre les clients sans fil |

### 4.4 Les workflows de Catalyst Center

| Workflow | Ce qu'on y fait |
|---|---|
| Design | hiérarchie des sites, paramètres réseau (DHCP, DNS, AAA…), pools d'adresses, images (SWIM), profils sans fil |
| Policy | réseaux virtuels, groupes (SGT) et contrats, politiques de QoS applicative |
| Provision | ajout des équipements aux sites, création de la fabric, rôles, host pools |
| Assurance | santé, problèmes, dépannage (chapitre 24) |

### 4.5 Catalyst SD-WAN

```mermaid
flowchart TB
    M["SD-WAN Manager (vManage)<br/>GUI, configuration, API, supervision"]
    C["SD-WAN Controller (vSmart)<br/>OMP : routes, TLOC, clés, politiques"]
    V["SD-WAN Validator (vBond)<br/>authentification, détection NAT, orientation"]
    E1["cEdge siège"]
    E2["cEdge agence"]
    E1 -. "DTLS (contrôle)" .- V
    E1 -- "DTLS + OMP" --- C
    E1 -- "DTLS / NETCONF" --- M
    E2 -- "DTLS + OMP" --- C
    E1 == "IPsec + BFD (données), par paire de TLOC" ==> E2
```

| Élément | À retenir |
|---|---|
| Validator (vBond) | premier contact de chaque équipement : authentifie (certificats), détecte le NAT (STUN), indique les Controller et Manager, équilibre la charge ; ne doit pas être derrière un NAT (sauf NAT statique 1:1) |
| Manager (vManage) | point unique de gestion : modèles, politiques, logiciels, API |
| Controller (vSmart) | OMP (proche de BGP) avec chaque edge ; applique les politiques de contrôle (topologies, chaînage de services) et pousse les politiques de données |
| Edge (cEdge IOS XE / vEdge) | tunnels IPsec vers les autres edges, BFD sur chaque tunnel, routage local (OSPF, BGP…) |
| vAnalytics | analyses, prévisions, recommandations (optionnel) |
| TLOC | (system-ip, couleur, encapsulation) : point d'attache d'un transport |

**Avantages** : transport indépendant (Internet, MPLS, LTE), plan de contrôle centralisé, segmentation par VPN, politique centralisée, chiffrement de bout en bout, routage selon la performance des applications. **Limites** : dépendance aux contrôleurs (gestion), certificats et licences, recouvrement entre fonctions locales et centralisées, coût et complexité de mise en place.

### 4.6 Politiques et cloud

| Fonction | Principe |
|---|---|
| Application-Aware Routing | BFD mesure perte, latence, gigue sur chaque tunnel ; l'application suit le chemin qui respecte son SLA |
| Cloud OnRamp for SaaS | sondes vers les applications SaaS (Office 365…) depuis chaque site et chaque sortie ; choix de la meilleure sortie (locale ou via un autre site) |
| Cloud OnRamp for IaaS | étend la fabric dans le cloud public (routeurs virtuels dans AWS, Azure…) |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — L'underlay (📖 Underlay Network)

Sur INT1 : `show isis neighbors`, `show ip route isis`. Depuis EDGE1 : `ping 10.255.255.12 source Loopback0`. Pourquoi l'underlay ne transporte-t-il **que** les RLOC, et jamais les adresses des terminaux ?

### Lab 1.2 — Le plan de contrôle LISP du VN CORP (📖 Fabric Roles)

1. CP1 devient Map-Server / Map-Resolver avec un site `NETCORP` (clé `NETCORP-LISP`) qui accepte les préfixes plus spécifiques de 172.16.0.0/16 dans l'instance 4099.
2. EDGE1 et EDGE2 deviennent xTR : locator-set `RLOC` (Loopback0), map-resolver et map-server 10.255.255.10, instance-id 4099 liée à la VRF CORP, avec leur host pool.
3. Vérifie : `show lisp site` sur CP1, `ping 172.16.11.11` depuis PC1, puis `show lisp instance-id 4099 ipv4 map-cache` sur EDGE1.

<details>
<summary>💡 Solution</summary>

CP1 :
```
router lisp
 service ipv4
  map-server
  map-resolver
  exit-service-ipv4
 site NETCORP
  authentication-key NETCORP-LISP
  eid-record instance-id 4099 172.16.0.0/16 accept-more-specifics
  exit-site
```
EDGE1 :
```
router lisp
 locator-set RLOC
  IPv4-interface Loopback0 priority 10 weight 10
  exit-locator-set
 service ipv4
  itr map-resolver 10.255.255.10
  itr
  etr map-server 10.255.255.10 key NETCORP-LISP
  etr
  exit-service-ipv4
 instance-id 4099
  service ipv4
   eid-table vrf CORP
   database-mapping 172.16.10.0/24 locator-set RLOC
   exit-service-ipv4
```
EDGE2 : idem avec 172.16.11.0/24.
</details>

### Lab 1.3 — Les contrôleurs SD-WAN (📖 Cisco SD-WAN Architecture)

Suis les étapes 1 à 6 de [`sdwan/README.md`](sdwan/README.md) : premier démarrage, configuration minimale, Manager, autorité de certification, certificats. Objectif : `show control connections` sur le Controller montre le Validator et le Manager **up**.

Validation : `python3 scripts/lab.py check part07-architecture/ch23-fabric --level 1` (lab A) et `… ch23-fabric/sdwan --level 1` (lab B).

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Le border (📖 Fabric Border Nodes)

PC1 doit joindre 198.51.100.1 (hors fabric). Configure BORDER1 en PxTR pour l'instance 4099 (PETR : sortie, PITR : retour vers les EID), et indique aux edges d'envoyer vers lui ce que le Map-Resolver ne connaît pas. Quel type de border est-ce (interne, par défaut, les deux) ?

<details>
<summary>💡 Solution</summary>

BORDER1 :
```
router lisp
 locator-set RLOC
  IPv4-interface Loopback0 priority 10 weight 10
  exit-locator-set
 service ipv4
  itr map-resolver 10.255.255.10
  etr map-server 10.255.255.10 key NETCORP-LISP
  proxy-etr
  proxy-itr 10.255.255.13
  exit-service-ipv4
 instance-id 4099
  service ipv4
   eid-table vrf CORP
   map-cache 172.16.0.0/16 map-request
```
Edges : `use-petr 10.255.255.13` sous `service ipv4`. C'est un border **par défaut** (route par défaut vers l'extérieur).
</details>

### Lab 2.2 — Un second réseau virtuel (📖 SD-Access Fabric Concepts)

Crée le VN GUEST (instance-id 4100, VRF GUEST) sur EDGE2 pour le host pool 172.16.40.0/24, et autorise-le sur CP1. Vérifie que PC3 est enregistré, puis que PC3 ne joint **pas** PC1. Qu'est-ce qui empêche le passage : le plan de données ou le plan de contrôle ?

### Lab 2.3 — Passer en VXLAN (📖 Overlay Network)

Ajoute `encapsulation vxlan` sous `router lisp` / `service ipv4` sur EDGE1, EDGE2 et BORDER1. Capture le lien EDGE1 – INT1 avant et après (§8). Si ta version de c8000v refuse la commande, note-le : la fabric fonctionne quand même en encapsulation LISP.

### Lab 2.4 — Les cEdge SD-WAN (📖 SD-WAN Edge Devices)

Étape 7 de [`sdwan/README.md`](sdwan/README.md), puis ses exercices : connexions de contrôle, OMP, TLOC, BFD, trafic PC1 → PC2.

Toutes les solutions sont dans [`lab/solutions/`](lab/solutions/) et [`sdwan/lab/solutions/`](sdwan/lab/solutions/).

## 7. Niveau 3 — défis

**D1 — Passerelle anycast.** Mets le **même** sous-réseau CORP (172.16.10.0/24, passerelle .254) sur EDGE1 et EDGE2, comme le ferait SD-Access, et fais en sorte qu'un PC branché sur l'un ou l'autre fonctionne. Indice : LISP doit alors enregistrer des /32 (*dynamic-EID*).

**D2 — Border interne.** Ajoute derrière BORDER1 un « data center » dans la VRF CORP (une loopback 10.99.0.1/24 sur EXT1). Que faut-il changer pour que ce soit un border **interne + par défaut** ?

**D3 — Application-Aware Routing.** Dans le Manager, crée une politique centralisée qui envoie le trafic ICMP du VPN 10 par la couleur mpls tant que la latence est inférieure à 50 ms. Applique-la, puis dégrade le lien MPLS.

<details>
<summary>✅ Pistes</summary>

- **D1** : `dynamic-eid` sous l'instance-id avec `database-mapping 172.16.10.0/24 locator-set RLOC`, et `lisp mobility <nom>` sur l'interface de passerelle ; même adresse (et idéalement même MAC) sur les deux edges. Les edges enregistrent alors chaque hôte en /32.
- **D2** : le border doit enregistrer les préfixes internes connus (10.99.0.0/24) auprès du control plane node (border interne) en plus de servir de PETR (défaut).
- **D3** : Configuration > Policies > Centralized Policy : *SLA Class* (latence 50 ms), liste d'applications ou de préfixes, *Application Aware Routing* avec couleur préférée mpls, application à une liste de sites et au VPN 10. Pour dégrader : ajoute du délai sur MPLS (par exemple une politique QoS de *shaping* très basse).
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | INT1 e0/2 (EDGE1) | `udp.port == 4342` ; colonne `lisp.type` | `clear lisp instance-id 4099 ipv4 map-cache` sur EDGE1 puis ping PC1 → PC2 | Map-Register (type 3) vers 10.255.255.10 avec le préfixe et le RLOC, Map-Request (type 1) encapsulé vers le Map-Resolver, Map-Reply (type 2) renvoyé **directement** par EDGE2 ; instance-id 4099 dans l'en-tête |
| W2 | même lien, **avant** le Lab 2.3 | `udp.port == 4341` | ping PC1 → PC2 | données encapsulées LISP : en-tête externe RLOC → RLOC, en-tête LISP (Instance ID), paquet interne PC1 → PC2 |
| W3 | même lien, **après** le Lab 2.3 | `vxlan` ; colonne `vxlan.vni` | ping PC1 → PC2 | UDP 4789, VNI = 4099, **trame** interne intacte (MAC-in-UDP) ; compare les tailles avec W2 (+ 14 octets d'Ethernet interne) |
| W4 | lab B, INET e0/1 (CE1) | `udp.port == 12346 \|\| udp.port == 12446` puis `dtls` | démarrage de CE1 | DTLS de contrôle : d'abord vers le Validator (12346), puis vers le Controller et le Manager ; *Client Hello* avec le certificat du cEdge |
| W5 | lab B, même lien | `esp` + colonne `frame.len` | ping PC1 → PC2 (lab B) | tunnels IPsec entre CE1 et CE2 (données **et** BFD chiffrés) ; les petits ESP périodiques (≈ 1/s) sont le BFD d'AAR |
| W6 | lab A, EXT1 e0/0 (vers BORDER1) | `icmp` | ping PC1 → 198.51.100.1 | Hors fabric, le trafic est **natif** (pas de VXLAN) : BORDER1 a décapsulé (PETR) ; au retour, il réencapsule (PITR) |

> **Procédure.** Vide le map-cache avant W1 : sans cache miss, aucune signalisation LISP n'est émise. Pour le lab B, la capture sur le « nuage » INET montre tout le plan de contrôle ; le plan de données est illisible (ESP), c'est voulu.

## 9. Exercices papier

**E1 — Couches.** Dans quelle couche SD-Access place-t-on : a) ISE ; b) IS-IS ; c) les workflows Design et Provision ; d) un Catalyst 9300 ?

**E2 — Plans.** Quel protocole pour chaque plan de SD-Access ?

**E3 — VXLAN-GPO.** Combien de bits pour le SGT ? Que signifient les bits G et A ?

**E4 — Sans fil.** En SD-Access, par où passent le contrôle et les données d'un client sans fil ?

**E5 — Workflows.** Dans quel workflow : a) créer un VN ; b) définir les pools d'adresses ; c) attribuer le rôle de border à un switch ?

**E6 — SD-WAN.** Qui fait quoi : a) premier contact d'un nouvel edge ; b) distribution des routes et des clés ; c) création des modèles de configuration ? Quel protocole entre l'edge et le Controller ?

**E7 — AAR.** D'où viennent les mesures de perte, latence et gigue utilisées par Application-Aware Routing ?

**E8 — Cloud OnRamp.** SaaS ou IaaS : a) choisir la meilleure sortie vers Office 365 ; b) étendre la fabric dans un VPC AWS ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) contrôleur ; b) réseau (underlay) ; c) gestion ; d) physique.
- **E2** : contrôle = LISP ; données = VXLAN (VXLAN-GPO) ; politique = TrustSec (SGT, SGACL).
- **E3** : 16 bits (Group Policy ID). G = un SGT est présent dans le champ ; A = la politique a déjà été appliquée.
- **E4** : contrôle centralisé sur le WLC de fabric (CAPWAP) ; données en VXLAN directement de l'AP à l'edge.
- **E5** : a) Policy ; b) Design ; c) Provision.
- **E6** : a) Validator ; b) Controller ; c) Manager. OMP, dans un tunnel DTLS (ou TLS).
- **E7** : des sessions BFD qui tournent en permanence sur chaque tunnel IPsec.
- **E8** : a) SaaS ; b) IaaS.
</details>

## 10. Tickets de dépannage

Lab A. État de départ : **solution du niveau 2**. Les tickets du lab B sont dans [`sdwan/README.md`](sdwan/README.md#tickets-de-dépannage-lab-b).

```bash
python3 scripts/lab.py push  part07-architecture/ch23-fabric solutions
python3 scripts/lab.py break part07-architecture/ch23-fabric T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « PC2 est injoignable depuis PC1 ; l'underlay fonctionne et EDGE2 a bien sa configuration LISP. » | ⭐⭐ |
| **T2** | « Même symptôme que T1 ; EDGE2 n'a pas bougé. » | ⭐⭐⭐ |
| **T3** | « Plus personne ne joint PC1, qui lui-même ne joint plus rien hors de son edge. » | ⭐⭐ |
| **T4** | « Le trafic interne à la fabric fonctionne ; plus rien ne sort vers 198.51.100.1. » | ⭐⭐ |
| **T5** | « Les pings vers 198.51.100.1 partent bien (EXT1 les reçoit), mais aucune réponse n'arrive. » | ⭐⭐⭐ |
| **T6** | « PC2 joint 198.51.100.1, PC1 non ; PC1 et PC2 se joignent. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : clé d'enregistrement fausse sur EDGE2 (`NETCORP-LIPS`) : le Map-Server refuse ses Map-Register. Correction : `etr map-server 10.255.255.10 key NETCORP-LISP`.
- **T2** : sur CP1, l'eid-record de l'instance 4099 n'accepte plus que 172.16.10.0/24 : le /24 d'EDGE2 est rejeté. Correction : `eid-record instance-id 4099 172.16.0.0/16 accept-more-specifics`.
- **T3** : EDGE1 annonce 172.16.100.0/24 au lieu de son host pool. Correction : `database-mapping 172.16.10.0/24 locator-set RLOC`.
- **T4** : IS-IS retiré d'INT1 e0/1 : le RLOC du border est injoignable. Correction : `ip router isis UNDERLAY` sur e0/1.
- **T5** : le border n'est plus PITR : le retour depuis EXT1 n'est pas encapsulé vers l'edge. Correction : `proxy-itr 10.255.255.13`.
- **T6** : EDGE1 n'a plus de `use-petr` : ce que le Map-Resolver ne connaît pas n'a pas de destination. Correction : `use-petr 10.255.255.13`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part07-architecture/ch23-fabric            # lab A
python3 scripts/lab.py check part07-architecture/ch23-fabric/sdwan      # lab B
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 23` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Les quatre couches de SD-Access ?
2. Pourquoi l'underlay recommandé est-il en L3 avec IS-IS ?
3. EID et RLOC ?
4. Rôle de chaque type de nœud de fabric ?
5. Qu'est-ce qu'une passerelle anycast ?
6. VN, host pool, scalable group ?
7. Comment le trafic de la fabric rejoint-il le campus traditionnel ?
8. Les quatre composants de Catalyst SD-WAN et l'option analytique ?
9. Qu'est-ce qu'un TLOC ? une couleur ?
10. Que transporte OMP ?
11. Rôle de BFD dans SD-WAN ?
12. Deux avantages et deux limites de SD-WAN.

<details>
<summary>✅ Réponses</summary>

1. Physique, réseau (underlay + overlay), contrôleur, gestion.
2. Pas de STP ni de boucles, convergence rapide, ECMP ; IS-IS est indépendant d'IP et c'est ce que génère *LAN Automation*.
3. EID : identité (adresse du terminal). RLOC : localisation (adresse de l'edge qui le dessert).
4. Voir §4.3.
5. La même SVI (adresse IP et MAC) sur tous les edges : un sous-réseau étendu à toute la fabric, mobilité sans changement d'adresse.
6. VN : VRF + instance-id (segmentation macro). Host pool : sous-réseau d'un VN, passerelle sur les edges. Scalable group : groupe de terminaux (SGT) pour la micro-segmentation.
7. Par un border node (PxTR) qui traduit VRF et SGT vers le réseau extérieur.
8. Validator, Manager, Controller, edges ; vAnalytics en option.
9. TLOC : (system-ip, couleur, encapsulation) d'un transport. Couleur : étiquette du transport (biz-internet, mpls…) qui détermine avec qui on forme des tunnels.
10. Routes de service, TLOC, clés de chiffrement, politiques.
11. Vérifier chaque tunnel et mesurer perte, latence et gigue (base d'AAR).
12. Avantages : indépendance des transports, gestion centralisée, segmentation, chiffrement, routage selon les applications. Limites : dépendance aux contrôleurs et aux certificats, complexité et coût de mise en place.
</details>

**Checklist** — je sais :

- [ ] décrire l'architecture, les plans et les rôles de SD-Access ;
- [ ] construire une fabric LISP avec un border et deux VN ;
- [ ] expliquer VXLAN-GPO et la politique par groupes ;
- [ ] décrire l'architecture Catalyst SD-WAN et ses plans ;
- [ ] monter et vérifier une fabric SD-WAN (contrôle, OMP, BFD) ;
- [ ] expliquer AAR et Cloud OnRamp, et les avantages et limites des deux solutions.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 22 — Enterprise Network Architecture](../ch22-enterprise-architecture/README.md)
- ➡️ [Chapitre 24 — Network Assurance](../ch24-network-assurance/README.md)
- 🔗 TrustSec et MACsec : chapitre 25 et module Δ v1.2.

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes** (lab A uniquement). Les items 1.2 et 1.3 sont « explain » : la **partie A écrite** compte autant que la configuration. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part07-architecture/ch23-fabric solutions`.

**Partie A — Expliquer (10 min, par écrit)**

1. Décris, étape par étape, ce qui se passe entre le premier paquet de PC1 vers PC2 et son arrivée : nomme les rôles (ITR, Map-Resolver, Map-Server, ETR), les messages LISP et l'encapsulation finale.
2. Donne, pour Catalyst SD-WAN, le rôle de chacun des quatre composants (Validator, Manager, Controller, Edge) et le plan (contrôle / données / gestion) auquel il appartient. Cite une limite de la solution.
3. Qu'est-ce qui distingue la macro-segmentation de la micro-segmentation dans SD-Access, et quel champ de l'en-tête VXLAN-GPO porte chacune ?

**Partie B — Configurer (20 min)**

4. Un nouveau host pool CORP **172.16.12.0/24** est hébergé sur **EDGE1** (passerelle 172.16.12.254 dans la VRF CORP, sur une Loopback12) et doit être enregistré auprès du control plane node dans l'instance 4099.
5. Le VN **GUEST** doit joindre l'extérieur (198.51.100.1) par BORDER1, **sans** pouvoir joindre CORP : BORDER1 devient PxTR aussi pour l'instance 4100 (VRF GUEST, route par défaut vers EXT1 dans cette VRF), et EDGE2 utilise ce PETR pour GUEST.
6. **Prédiction écrite** : ce qu'affichera `show lisp instance-id 4100 ipv4 map-cache 172.16.10.11` sur EDGE2 après un ping de PC3 vers PC1, et pourquoi.
7. Tests : depuis **PC2**, `ping 172.16.12.254` (via la fabric) ; depuis PC3, `ping 198.51.100.1` réussit et `ping 172.16.10.11` échoue.

**Contraintes**

- C1 : aucune route statique entre VRF (pas de « fuite »), aucune ACL.
- C2 : la clé du site LISP ne change pas.
- C3 : rien sur INT1 (nœud intermédiaire : underlay seulement).

**Grille (10 points)** : partie A (4 : 1,5 + 1,5 + 1) · pool 172.16.12.0/24 enregistré et joignable (2) · GUEST vers l'extérieur via le border, CORP toujours isolé (3) · prédiction (1).

```bash
python3 scripts/lab.py check part07-architecture/ch23-fabric --level 4
```

<details>
<summary>✅ Corrigé</summary>

**A1** : PC1 → EDGE1 (passerelle anycast). EDGE1 (ITR) n'a pas 172.16.11.11 dans son map-cache → Map-Request vers le Map-Resolver (CP1) → CP1 consulte sa base (Map-Server, où EDGE2 a envoyé un Map-Register pour 172.16.11.0/24) et transmet la requête à EDGE2 (ETR) → EDGE2 répond Map-Reply directement à EDGE1 (EID 172.16.11.0/24 → RLOC 10.255.255.12) → EDGE1 met en cache et encapsule en VXLAN (VNI 4099) vers 10.255.255.12 à travers l'underlay IS-IS → EDGE2 décapsule et livre à PC2.
**A2** : Validator (vBond) : plan de contrôle/orchestration, authentifie et oriente, IP publique ; Manager (vManage) : plan de gestion, modèles, supervision, API ; Controller (vSmart) : plan de contrôle, OMP (routes, TLOC, politiques, clés) ; Edge : plans de contrôle (vers les contrôleurs) et de données (IPsec + BFD entre edges). Limite : dépendance aux contrôleurs pour tout changement, bande passante physique inchangée, licence/complexité.
**A3** : macro = VN (VRF, instance LISP) → champ **VNI** ; micro = SGT (scalable group) → champ **Group Policy ID** de VXLAN-GPO, appliqué par les SGACL.

```
! EDGE1
interface Loopback12
 vrf forwarding CORP
 ip address 172.16.12.254 255.255.255.0
router lisp
 instance-id 4099
  service ipv4
   database-mapping 172.16.12.0/24 locator-set RLOC
! CP1 : rien à faire (172.16.0.0/16 accept-more-specifics couvre le /24)
! BORDER1 — handoff L3 séparé pour GUEST : sous-interface 802.1Q sur le lien vers EXT1
interface Ethernet0/1.40
 encapsulation dot1Q 40
 vrf forwarding GUEST
 ip address 10.13.40.13 255.255.255.0
ip route vrf GUEST 0.0.0.0 0.0.0.0 10.13.40.30
router lisp
 instance-id 4100
  service ipv4
   eid-table vrf GUEST
   map-cache 172.16.0.0/16 map-request
! EXT1 (réseau traditionnel) : le pendant du handoff
interface Ethernet0/0.40
 encapsulation dot1Q 40
 ip address 10.13.40.30 255.255.255.0
ip route 172.16.40.0 255.255.255.0 10.13.40.13
! EDGE2
router lisp
 instance-id 4100
  service ipv4
   use-petr 10.255.255.13
```

- **Exigence 5** : le PETR/PITR de BORDER1 est déjà activé globalement (`proxy-etr`, `proxy-itr`) ; il manquait l'instance 4100 (table GUEST), un **handoff L3 par VRF** vers le réseau traditionnel (une sous-interface 802.1Q par VN : c'est exactement ce que Catalyst Center provisionne sur un border, en VRF-lite ou en BGP) et la route de retour côté EXT1. Remplace l'interface `Ethernet0/1` par celle de ton BORDER1 vers EXT1 (`show ip interface brief | include 10.13.30`). C1 interdit la solution de facilité (`ip route vrf GUEST … 10.13.30.30 global`), qui ferait fuir GUEST dans la table de CORP.
- **Prédiction (6)** : entrée négative `172.16.10.0/24 … unknown-eid-forward` ou `forward-native` (le Map-Server n'a rien pour ce préfixe dans l'instance 4100) ; si `use-petr` est actif pour GUEST, le paquet part vers le border qui le jette (pas de route pour 172.16.10.0/24 dans la VRF GUEST). Dans tous les cas : **aucune fuite**, et c'est le plan de contrôle qui l'empêche.
</details>
