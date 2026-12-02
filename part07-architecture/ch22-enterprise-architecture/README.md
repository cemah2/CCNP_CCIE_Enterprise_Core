# Chapitre 22 — Enterprise Network Architecture

| | |
|---|---|
| 📖 **Livre** | Chapitre 22 « Enterprise Network Architecture » (p. 622-641) |
| 🎯 **Blueprint ENCOR v1.2** | 1.1.a « High-level enterprise network design such as 2-tier, 3-tier, fabric, and cloud » · 1.1.b « High availability techniques such as redundancy, FHRP, and SSO » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 1 h 30 · Labs ≈ 4 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 3 routeurs, 5 switchs et 3 PC IOL ≈ 6 Go |
| ✅ **Prérequis** | Chapitres 2 et 5 (STP, trunks) · 8 et 9 (OSPF multi-area, résumé) · 15 (HSRP, suivi d'objets) |

> C'est un chapitre de **conception**. Le lab compare, derrière un même cœur, les deux façons de construire un bloc d'accès : un bloc A en accès L2 classique (STP + HSRP) et un bloc B en accès routé (OSPF jusqu'au switch d'accès). Tu mesures toi-même ce que le livre affirme : liens bloqués, temps de bascule, taille des tables de routage. SSO ne peut pas être démontré (un IOL n'a qu'un seul processeur de routage) : il se travaille sur papier.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Décrire le rôle des couches accès, distribution et cœur, et savoir quand le cœur devient nécessaire.
- Choisir entre un design à deux niveaux (cœur replié) et à trois niveaux, et placer les blocs du campus (WAN, Internet, data center, services).
- Comparer accès L2 (en boucle ou sans boucle), accès routé, campus simplifié (VSS, StackWise Virtual, StackWise) et SD-Access.
- Configurer les deux blocs d'accès et mesurer leurs différences.
- Expliquer SSO, NSF, Graceful Restart et NSR, et les combiner correctement.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Hierarchical LAN Design Model · Access · Distribution · Core | 624-629 | §4.1 · Lab 1.1, 1.3 · Ex. E1, E2 |
| High Availability Network Design | 629-630 | §4.4 · Lab 2.3 |
| SSO and NSF · SSO/NSF with GR · with NSR · with NSR and GR | 630-631 | §4.5 · Lab 2.4 · Ex. E5, E6 |
| Two-Tier Design (Collapsed Core) · Three-Tier Design | 632-634 | §4.2 · Ex. E3 · Défi D1 |
| Layer 2 Access Layer (STP Based) | 634-636 | Lab 1.1, 1.2 · Tickets T1, T2, T3 |
| Layer 3 Access Layer (Routed Access) | 636-637 | Lab 2.1, 2.2 · Tickets T4, T5, T6 |
| Simplified Campus Design | 637-640 | §4.3 · Ex. E4 · Défi D2 |
| Software-Defined Access (SD-Access) Design | 640-641 | §4.3 · chapitre 23 |

## 3. La topologie

![Topologie du chapitre 22](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| R1 | cœur | Lo0 10.255.255.1 · Lo1 198.51.100.1/24 (« services ») · liens 10.1.x.0/24 |
| SW1 / SW2 | distribution du bloc A (switchs L3) | uplinks routés 10.1.101.101 / 10.1.102.102 · SVI .252 / .253, VIP .254 |
| SW3 / SW4 | accès du bloc A (L2) | trunks vers SW1 et SW2 · VLAN 10 sur les deux |
| R2 / R3 | distribution du bloc B, ABR area 0 / area 1 | 10.1.2.2, 10.1.3.3 · R2-R3 10.2.3.0/24 |
| SW5 | accès routé du bloc B | uplinks 10.2.105.105, 10.3.105.105 · SVI 172.16.112.254, 172.16.113.254 |
| PC1, PC2, PC3 | postes | 172.16.10.11, 172.16.10.12, 172.16.112.11 |

**État de départ** : adresses des liens routés et des loopbacks, VLAN créés, trunks côté accès du bloc A et ports d'accès des PC en place. Ni trunk côté distribution, ni SVI, ni HSRP, ni OSPF.

```bash
python3 scripts/lab.py build part07-architecture/ch22-enterprise-architecture --start
```

## 4. Les concepts en schémas

### 4.1 Les trois couches

| Couche | Rôle | Ce qu'on y configure |
|---|---|---|
| Accès (*edge*) | connecter les terminaux (filaire, Wi-Fi, téléphones, caméras) | VLAN, PoE, sécurité de port, 802.1X, frontière de confiance QoS |
| Distribution | agréger l'accès d'un bâtiment, frontière L2/L3 | passerelles (FHRP), racine STP, **résumé** des routes vers le cœur ; déployée par paires |
| Cœur | dorsale entre les blocs | transport rapide, redondance, convergence ; pas de politique lourde |

Sans cœur, relier N paires de distribution demande N × (N − 1) liens ; avec un cœur, N.

### 4.2 Deux ou trois niveaux

```mermaid
flowchart TB
    subgraph T2 ["Deux niveaux : cœur replié"]
      CD["Cœur / distribution<br/>(une paire)"]
      CD --- WAN1["WAN"] & INET1["Internet"] & DC1["Salle serveurs"] & SVC1["Services<br/>(WLC, ISE…)"]
      CD --- ACC1["Accès"]
    end
    subgraph T3 ["Trois niveaux"]
      CORE["Cœur"]
      CORE --- D1["Distribution<br/>bâtiment 1"] --- A1["Accès"]
      CORE --- D2["Distribution<br/>bâtiment 2"] --- A2["Accès"]
      CORE --- DWAN["Distribution<br/>WAN / Internet / services"]
      CORE --- DC["Data center<br/>(leaf–spine)"]
    end
```

Trois niveaux quand il faut plus de deux paires de distribution : plusieurs bâtiments, trop de blocs à raccorder, ou trop de fibres à tirer vers un cœur replié. Le data center moderne passe en **leaf–spine** (trafic est–ouest) ; le campus reste hiérarchique (trafic nord–sud). Les blocs WAN et Internet sont aussi le point d'accès au **cloud** (interconnexions dédiées ou Internet, Cloud OnRamp au chapitre 23).

### 4.3 Les options de bloc d'accès

```mermaid
flowchart LR
    subgraph L2 ["Accès L2"]
      direction TB
      d1["Dist. (passerelle FHRP)"] --- a1["Accès"]
      d2["Dist."] -.-|"bloqué par STP<br/>si le VLAN s'étend"| a1
    end
    subgraph L3 ["Accès routé"]
      direction TB
      r1["Dist."] ===|"routé (ECMP)"| s1["Accès = passerelle"]
      r2["Dist."] ===|"routé (ECMP)"| s1
    end
    subgraph SC ["Campus simplifié"]
      direction TB
      v["VSS / StackWise Virtual<br/>(1 switch logique)"] ===|"MEC"| st["StackWise"]
    end
```

| Option | STP | FHRP | Uplinks utilisés | VLAN sur plusieurs switchs d'accès |
|---|---|---|---|---|
| Accès L2 sans boucle (un VLAN par switch) | présent, rien à bloquer | oui | tous (VLAN pairs / impairs) | non |
| Accès L2 en boucle | **bloque** des liens | oui | la moitié | oui |
| Accès routé | inutile | **non** (passerelle sur l'accès) | **tous** (ECMP) | non |
| Campus simplifié (VSS, SWV, StackWise + MEC) | filet de sécurité seulement | non (passerelle unique) | tous (EtherChannel) | **oui**, sans blocage |
| SD-Access | non | non (passerelle *anycast* sur chaque edge) | tous | oui (overlay) |

GLBP partage la charge des passerelles, mais seulement en topologie sans boucle.

### 4.4 La haute disponibilité

| Niveau réseau | Niveau système |
|---|---|
| équipements et liens redondants à chaque couche | alimentations, ventilateurs, cartes, RP / superviseurs doublés |
| aucun point unique de défaillance | composants remplaçables à chaud (OIR) |
| clustering (VSS, StackWise Virtual) | SSO / NSF avec GR ou NSR |
| supervision | détection de pannes de lien : **BFD**, UDLD · FHRP |

### 4.5 SSO, NSF, GR, NSR

```mermaid
flowchart LR
    SSO["SSO<br/>RP actif → standby :<br/>config, état L2, cartes"] --> NSF["NSF<br/>FIB recopiée :<br/>le trafic continue"]
    NSF --> GR["+ GR (RFC 4724)<br/>les voisins GR-aware<br/>gardent leurs routes"]
    NSF --> NSR["+ NSR<br/>adjacences et sessions TCP<br/>recopiées : voisins non informés"]
```

| Combinaison | Pendant la bascule de RP |
|---|---|
| SSO/NSF seul | le plan de données continue, mais les adjacences tombent et les voisins retirent leurs routes |
| SSO/NSF + GR | les voisins **GR-aware** (*helpers*) continuent d'envoyer le trafic ; GR interagit avec eux |
| SSO/NSF + NSR | tout est interne au routeur : les voisins ne voient rien, même GR-unaware ; plus de charge CPU |
| SSO/NSF + NSR + GR | GR vers les voisins GR-aware, NSR vers les autres (recommandé à grande échelle) |

NSF n'est pas configurable : il est activé avec SSO. Dans la CLI, `nsf` désigne en fait Graceful Restart.

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Le bloc A en accès L2 (📖 Layer 2 Access Layer)

1. Sur SW1 et SW2 : trunks e0/1 à e0/3 (natif 999, VLAN 10 et 20).
2. Aligne STP et passerelle : SW1 racine du VLAN 10 (priorité 24576) et secondaire du VLAN 20 (28672) ; l'inverse sur SW2.
3. SVI : SW1 en .252, SW2 en .253, HSRPv2 avec VIP .254. SW1 actif pour le VLAN 10, SW2 pour le VLAN 20 (priorité 110, préemption).

<details>
<summary>💡 Solution (SW1)</summary>

```
interface range Ethernet0/1 - 3
 switchport trunk encapsulation dot1q
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,20
 switchport mode trunk
spanning-tree vlan 10 priority 24576
spanning-tree vlan 20 priority 28672
interface Vlan10
 ip address 172.16.10.252 255.255.255.0
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 priority 110
 standby 10 preempt
interface Vlan20
 ip address 172.16.20.252 255.255.255.0
 standby version 2
 standby 20 ip 172.16.20.254
 standby 20 preempt
```
</details>

### Lab 1.2 — Le prix d'un VLAN étendu

1. Sur SW3 et SW4 : `show spanning-tree vlan 10`. Quels uplinks sont bloqués ?
2. Pourquoi faut-il que la racine STP et le HSRP actif soient sur le **même** switch ? Que se passerait-il sinon ? (C'est l'objet des tickets T1 et T2.)
3. Que changerait le fait de ne mettre le VLAN 10 que sur SW3 ?

### Lab 1.3 — Le cœur (📖 Core Layer)

OSPF area 0 entre R1, SW1 et SW2 : liens en `point-to-point`, SVI passives, loopbacks annoncées. PC1 et PC2 doivent joindre 198.51.100.1.

Validation : `python3 scripts/lab.py check part07-architecture/ch22-enterprise-architecture --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Le bloc B en accès routé (📖 Layer 3 Access Layer)

SW5 devient routeur : SVI VLAN 10 (172.16.112.254) et VLAN 20 (172.16.113.254), OSPF area 1 sur ses deux uplinks. R2 et R3 sont ABR (liens vers R1 et entre eux en area 0). Vérifie que SW5 a **deux** routes à coût égal vers 198.51.100.1, et qu'aucun lien n'est bloqué.

### Lab 2.2 — Résumer à la distribution (📖 Distribution Layer)

R1 ne doit voir que 172.16.112.0/23 pour le bloc B. Configure le résumé sur **les deux** ABR. Pourquoi les deux ?

<details>
<summary>💡 Solution</summary>

Sur R2 et R3 : `router ospf 1` puis `area 1 range 172.16.112.0 255.255.254.0`. Avec un seul ABR, l'autre continuerait d'annoncer les /24 : le cœur préférerait les routes les plus spécifiques et tout passerait par lui.
</details>

### Lab 2.3 — Détecter vite, basculer vite

1. **BFD** entre R1 et les distributions du bloc B : `bfd interval 100 min_rx 100 multiplier 3` et `ip ospf bfd` sur R1 e0/2, e0/3, R2 e0/0, R3 e0/0. Vérifie avec `show bfd neighbors`.
2. **HSRP** du VLAN 10 : timers 250/750 ms, suivi de l'uplink (`track 1 interface Ethernet0/0 line-protocol`, décrément 20) sur SW1 et SW2.
3. **Mesure** : lance depuis PC1 `ping 198.51.100.1 repeat 2000 timeout 1`, puis coupe l'uplink de SW1 (`shutdown` sur SW1 e0/0). Combien de paquets perdus ? Recommence côté bloc B (PC3, en coupant R2 e0/0). Compare.

### Lab 2.4 — Graceful Restart (📖 SSO/NSF with GR)

1. Sur R1 : `router ospf 1` puis `nsf ietf`. Lis `show ip ospf` : repère les lignes NSF et *helper*.
2. `show redundancy` : pourquoi R1 ne peut-il pas faire de SSO ? Quel rôle peut-il quand même jouer pour un voisin doté de deux RP ?

Toute la solution est dans [`lab/solutions/`](lab/solutions/).

## 7. Niveau 3 — défis

**D1 — Cœur replié.** Le site d'une agence a un seul bâtiment et 6 switchs d'accès. Dessine le design (combien de niveaux, quelles paires) et justifie-le.

**D2 — Campus simplifié.** Imagine SW1 et SW2 remplacés par une paire StackWise Virtual, et chaque switch d'accès relié par un MEC. Qu'est-ce qui disparaît de la configuration du bloc A ? Qu'est-ce qui reste ?

**D3 — Bloc B en zone totalement stub.** Fais de l'area 1 une zone totalement stub. Que reste-t-il dans la table de SW5 ? Le chemin vers PC1 est-il toujours en ECMP ?

<details>
<summary>✅ Pistes</summary>

- **D1** : deux niveaux : une paire cœur / distribution (cœur replié) qui agrège l'accès et les blocs WAN, Internet et services.
- **D2** : HSRP (une seule passerelle logique), la racine STP par VLAN et les liens bloqués disparaissent ; STP reste activé comme filet de sécurité. Il reste les VLAN, les SVI et les EtherChannel.
- **D3** : `area 1 stub no-summary` sur R2 et R3, `area 1 stub` sur SW5. SW5 ne garde que ses réseaux et deux routes par défaut (une par ABR) : toujours deux chemins.
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | SW3 e0/1 (vers SW2) | `!stp && !cdp` puis `icmp` | ping continu PC1 → 198.51.100.1, puis `shutdown` SW1 e0/0 | Avant : BPDU RSTP seulement (VLAN 10 bloqué, aucun trafic utilisateur) ; après la coupure : le trafic ICMP apparaît (le port passe Root/FWD) |
| W2 | SW1 e0/1 (inter-distribution) | `hsrp` ; colonne `hsrp.state` | coupure de SW1 e0/0 | Hello HSRPv2 toutes les 250 ms (UDP 1985, 224.0.0.102) ; à la coupure : SW1 passe *Speak* puis *Standby*, SW2 *Active*, suivi d'un ARP gratuit |
| W3 | R1 e0/2 | `bfd` ; colonne `frame.time_delta_displayed` | — | paquets BFD (UDP 3784, ou 3785 en mode écho) toutes les 100 ms ; comparer à la fréquence des Hello OSPF (10 s) ; `bfd.flags` et *Diag* lors d'une coupure |
| W4 | R2 e0/1 (vers SW5) puis R2 e0/0 (vers R1) | `ospf.lsa == 3` | `clear ip ospf process` sur R2 | LSA de type 3 du résumé 172.16.112.0/23 envoyées vers le cœur (e0/0), pas vers l'area 1 (e0/1) où l'on voit les LSA de type 3 des réseaux du cœur |
| W5 | SW1 e0/1 | `ospf.msg.hello == 1 && ospf.hello.hello_interval` ; ou `ospf.lls` | `nsf ietf` sur R1 | Dans les Hello/LLS d'un voisin NSF-capable : le bit *RS* (restart signal) et le TLV *Extended Options* ; en temps normal, rien ne change : GR n'agit qu'au redémarrage |

> **Procédure.** Les bascules sont rapides (ms) : lance un ping continu, capture **avant** la coupure et utilise *Statistiques → I/O Graph* pour visualiser le trou de trafic. Compare bloc A (W1/W2) et bloc B (W3) sur un même graphe.

## 9. Exercices papier

**E1 — Couches.** Où place-t-on : a) 802.1X ; b) le résumé des routes ; c) la frontière de confiance QoS ; d) la racine STP ?

**E2 — Liens.** Sans cœur, combien de liens pour relier entièrement 5 paires de distribution ? Avec un cœur ?

**E3 — Deux ou trois ?** Trois raisons de passer à trois niveaux.

**E4 — Choisir.** Une application exige le même VLAN dans 4 switchs d'accès, sans aucun lien bloqué. Quelles options du livre conviennent ?

**E5 — GR.** Un routeur à deux RP bascule. Son voisin ne supporte pas les extensions GR. Que se passe-t-il avec SSO/NSF + GR ? Quelle solution ?

**E6 — Vocabulaire.** Classe : *SSO/NSF-capable*, *GR-aware*, *GR-unaware*. Lequel n'a pas besoin de deux RP ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) accès ; b) distribution ; c) accès ; d) distribution.
- **E2** : 5 × 4 = 20 liens (formule N × (N − 1) du livre) ; avec un cœur : 5 (un par paire, en pratique doublés pour la redondance).
- **E3** : campus de plusieurs bâtiments avec chacun sa distribution ; trop de blocs (WAN, Internet, data center, services) pour une seule paire ; trop de fibres vers un cœur replié.
- **E4** : campus simplifié (VSS / StackWise Virtual + MEC) ou SD-Access. L'accès L2 en boucle bloquerait des liens, l'accès routé n'étend pas les VLAN.
- **E5** : le voisin GR-unaware voit l'adjacence tomber et retire les routes : trafic perdu le temps de la reconvergence. Solution : NSR (pour ce voisin), éventuellement NSR + GR.
- **E6** : GR-aware (helper) : il suffit qu'il comprenne les extensions GR.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part07-architecture/ch22-enterprise-architecture solutions
python3 scripts/lab.py break part07-architecture/ch22-enterprise-architecture T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Le VLAN 10 fonctionne, mais le lien SW1–SW2 est chargé par du trafic qui ne devrait pas y passer. » | ⭐⭐ |
| **T2** | « Même symptôme que T1, mais la configuration HSRP n'a pas bougé. » | ⭐⭐ |
| **T3** | « PC1 fonctionne, mais tout son trafic remonte par SW2. » | ⭐⭐ |
| **T4** | « La table de routage du cœur a grossi depuis ce matin. » | ⭐ |
| **T5** | « SW5 n'a plus qu'un seul chemin vers le cœur ; les deux liens sont up/up. » | ⭐⭐ |
| **T6** | « Une coupure de lien vers R3 met plusieurs secondes à être détectée par le cœur ; vers R2, c'est instantané. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : SW2 a une priorité HSRP 120 sur le VLAN 10 : il est actif alors que SW1 est racine STP. Les trames montent vers SW1 puis traversent le lien inter-distribution. Correction : `no standby 10 priority 120` (retour à 100) sur SW2.
- **T2** : SW1 a une priorité STP 61440 sur le VLAN 10 : SW2 devient racine, HSRP reste actif sur SW1. Correction : `spanning-tree vlan 10 priority 24576` sur SW1.
- **T3** : le VLAN 10 est retiré du trunk SW3 e0/0 : le seul chemin passe par SW2. Correction : `switchport trunk allowed vlan add 10`.
- **T4** : R2 ne résume plus l'area 1 : R1 reçoit le /23 de R3 et les /24 de R2. Correction : `area 1 range 172.16.112.0 255.255.254.0` sur R2.
- **T5** : intervalle Hello à 5 s sur R3 e0/1 : plus d'adjacence avec SW5. Correction : `no ip ospf hello-interval 5`.
- **T6** : BFD retiré d'OSPF sur R1 e0/3 : la panne n'est détectée qu'à l'expiration du dead interval. Correction : `ip ospf bfd`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part07-architecture/ch22-enterprise-architecture
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 22` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Rôles des couches accès, distribution et cœur ?
2. Quand ajouter un cœur ?
3. Qu'est-ce qu'un cœur replié ?
4. Pourquoi aligner racine STP et HSRP actif ?
5. Avantages et limites de l'accès routé ?
6. Qu'apporte le campus simplifié ?
7. Pourquoi le data center utilise-t-il un leaf–spine ?
8. Que recopient SSO et NSF ?
9. Différence entre GR et NSR ?
10. Pourquoi NSF n'est-il pas configurable ?

<details>
<summary>✅ Réponses</summary>

1. Accès : connexion et politique des terminaux. Distribution : agrégation, frontière L2/L3, passerelles, résumé. Cœur : dorsale rapide et redondante entre les blocs.
2. Au-delà de deux ou trois paires de distribution (bâtiments, blocs), pour éviter le maillage N × (N − 1).
3. Le design à deux niveaux où la distribution assure aussi le rôle de cœur.
4. Sinon les trames montent vers la racine puis traversent le lien inter-distribution pour atteindre la passerelle active : chemin sous-optimal.
5. Pas de STP ni de FHRP, tous les uplinks utilisés (ECMP), convergence rapide, dépannage par ping et traceroute. Mais pas de VLAN étendu, et des switchs d'accès L3 plus chers.
6. Un seul switch logique (VSS, StackWise Virtual, StackWise) avec des EtherChannel multichâssis : pas de FHRP, pas de liens bloqués, VLAN étendus, bascule SSO entre châssis.
7. Le trafic y est surtout est–ouest (entre serveurs) : chaque leaf est à deux sauts de tous les autres.
8. SSO : configuration, état des cartes et protocoles de niveau 2. NSF : la FIB.
9. GR repose sur des voisins qui comprennent les extensions GR et gardent les routes ; NSR recopie tout l'état de contrôle sur le standby et ne prévient personne.
10. Il est activé automatiquement avec SSO ; le mot-clé `nsf` de la CLI configure Graceful Restart.
</details>

**Checklist** — je sais :

- [ ] expliquer les trois couches et les designs à deux et trois niveaux ;
- [ ] configurer un bloc d'accès L2 avec racine STP et HSRP alignés ;
- [ ] configurer un bloc d'accès routé avec résumé à la distribution ;
- [ ] utiliser BFD et le suivi d'objets pour accélérer la bascule ;
- [ ] expliquer SSO, NSF, GR et NSR et choisir une combinaison.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 21 — Troubleshooting Wireless Connectivity](../../part06-wireless/ch21-wireless-troubleshooting/README.md)
- 📚 [Partie VII — vue d'ensemble](../README.md)
- ➡️ [Chapitre 23 — Fabric Technologies](../ch23-fabric/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. Item 1.1 (« describe » les designs 2-tier/3-tier et la haute disponibilité) : à l'examen, ce sont des questions de choix de design ; ici, tu **réalises** la migration pour en comprendre chaque conséquence. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part07-architecture/ch22-enterprise-architecture solutions` (bloc A en L2, bloc B routé).

**Contexte.** Après audit, NetCorp migre le **bloc A en accès routé** : plus de STP bloquant, plus de HSRP, convergence sub-seconde, et le cœur ne doit voir qu'un résumé par bloc.

**Exigences**

1. Les quatre liens SW1/SW2 ↔ SW3/SW4 deviennent **routés** : 10.101.103.0/24 (SW1-SW3), 10.101.104.0/24 (SW1-SW4), 10.102.103.0/24 (SW2-SW3), 10.102.104.0/24 (SW2-SW4), convention NetCorp (.101/.102 côté distribution, .103/.104 côté accès). Le lien SW1-SW2 devient routé aussi (10.101.102.0/24).
2. SW3 : SVI VLAN 10 = 172.16.10.254/24 (PC1 inchangé). SW4 : SVI VLAN 10 = **172.16.11.254/24**, et PC2 passe en 172.16.11.12/24.
3. OSPF : le bloc A (liens accès-distribution, SVI passives) en **zone 2** ; SW1 et SW2 deviennent ABR 0/2 et n'annoncent au cœur que **172.16.10.0/23**. Tous les liens routés en point-to-point.
4. Plus aucun HSRP ni SVI sur SW1/SW2 pour les VLAN 10/20 ; aucun port en état *BLK* sur SW3/SW4.
5. BFD (100 ms × 3) entre accès et distribution du bloc A.
6. **Prédictions écrites** : (a) nombre de chemins ECMP de SW3 vers 198.51.100.1 ; (b) ce que PC1 utilise désormais comme passerelle et pourquoi il n'y a plus besoin de FHRP ; (c) ce que l'on perd avec ce design (une phrase).
7. Tests : PC1 → 198.51.100.1, PC2 → 198.51.100.1, PC1 → PC2, PC1 → PC3 ; coupure de SW3 e0/0 pendant un ping continu : perte < 1 s.

**Contraintes**

- C1 : aucune route statique.
- C2 : pas de `spanning-tree mode` ni de priorité STP à changer : si STP a encore un port bloqué, le design est faux.
- C3 : le bloc B n'est pas modifié.

**Grille (10 points)** : liens routés et adressage (2) · SVI d'accès et PC2 (1) · zone 2, ABR, résumé /23 (3) · plus de HSRP, zéro port bloqué (1) · BFD (1) · prédictions (1) · tests et bascule (1).

```bash
python3 scripts/lab.py check part07-architecture/ch22-enterprise-architecture --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! SW1 (SW2 symétrique avec 10.102.x)
no interface Vlan10
no interface Vlan20
interface Ethernet0/1
 no switchport
 ip address 10.101.102.101 255.255.255.0
 ip ospf network point-to-point
 ip ospf 1 area 0
interface Ethernet0/2
 no switchport
 ip address 10.101.103.101 255.255.255.0
 ip ospf network point-to-point
 ip ospf 1 area 2
 bfd interval 100 min_rx 100 multiplier 3
 ip ospf bfd
interface Ethernet0/3
 no switchport
 ip address 10.101.104.101 255.255.255.0
 ip ospf network point-to-point
 ip ospf 1 area 2
 bfd interval 100 min_rx 100 multiplier 3
 ip ospf bfd
router ospf 1
 area 2 range 172.16.10.0 255.255.254.0
! SW3 (SW4 : 10.101.104.104, 10.102.104.104, SVI 172.16.11.254)
ip routing
interface range Ethernet0/0 - 1
 no switchport
 ip ospf network point-to-point
 ip ospf 1 area 2
 bfd interval 100 min_rx 100 multiplier 3
 ip ospf bfd
interface Ethernet0/0
 ip address 10.101.103.103 255.255.255.0
interface Ethernet0/1
 ip address 10.102.103.103 255.255.255.0
interface Vlan10
 ip address 172.16.10.254 255.255.255.0
 ip ospf 1 area 2
router ospf 1
 router-id 10.255.255.103
 passive-interface Vlan10
! PC2 : ip address 172.16.11.12 255.255.255.0 / ip default-gateway 172.16.11.254
```

- **6a** : **2** chemins (via SW1 et via SW2, coûts égaux) : `show ip route 198.51.100.1` sur SW3 montre deux blocs. Le lien SW1-SW2 routé sert de secours si SW1 perd son uplink vers R1.
- **6b** : la SVI de SW3 (172.16.10.254), locale : une seule passerelle physique, pas de redondance de premier saut à assurer ; la redondance est au niveau des uplinks (ECMP + BFD).
- **6c** : le VLAN 10 ne peut plus s'étendre entre SW3 et SW4 : chaque switch d'accès a son sous-réseau (d'où PC2 en 172.16.11.x). Mobilité L2 impossible sans overlay (SD-Access).
- **Résumé** : `area 2 range 172.16.10.0 255.255.254.0` sur **les deux** ABR ; R1 voit `O IA 172.16.10.0/23` par deux chemins. `show spanning-tree` sur SW3 : plus aucune instance sur les uplinks (ports routés) ; seul le port de PC1 reste en STP (Desg FWD, edge).
- **Bascule** : BFD fait tomber l'adjacence en 300 ms, SPF recalcule, le second chemin ECMP absorbe : 0 à 1 ping perdu.
</details>
