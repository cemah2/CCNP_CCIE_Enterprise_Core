# Chapitre 10 — OSPFv3

| | |
|---|---|
| 📖 **Livre** | Chapitre 10 « OSPFv3 » (p. 230-243) |
| 🎯 **Blueprint ENCOR v1.2** | 3.2.b « Configure and verify simple **OSPFv2/v3** environments … » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 1 h · Labs ≈ 3 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 4 routeurs + 1 PC IOL ≈ 2,5 Go de RAM |
| ✅ **Prérequis** | Chapitres 8 et 9 · adressage IPv6 (link-local, /64, notation hexadécimale) |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Citer les différences entre OSPFv2 et OSPFv3 (familles d'adresses, LSA, link-local, router-id, authentification, instances).
- Configurer OSPFv3 pour IPv6 interface par interface, sur plusieurs zones, avec un router-id explicite.
- Vérifier voisins, interfaces, LSDB et routes, en traduisant les commandes OSPFv2.
- Appliquer passive, résumé IPv6 (sans se tromper en hexadécimal) et type de réseau.
- Transporter IPv4 dans OSPFv3 (famille d'adresses IPv4).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| OSPFv3 Fundamentals (différences avec OSPFv2) | 231-232 | §4.1 · Ex. E1 |
| OSPFv3 Link-State Advertisement | 232 | §4.2 · Lab 1.6 · Ex. E4 |
| OSPFv3 Communication (proto 89, FF02::5, FF02::6) | 232-233 | Lab 1.3 · W1 · Ex. E3 |
| OSPFv3 Configuration (étapes, router-id) | 233-235 | Lab 1.1, 1.2 · Ticket T1 |
| OSPFv3 Verification | 235-237 | Lab 1.3, 1.4 · Ex. E5 |
| Passive Interface | 237-238 | Lab 1.5 · Ticket T2 |
| Summarization (piège hexadécimal) | 238-239 | Lab 2.2 · Ticket T3 · Ex. E2 |
| Network Type | 239-240 | Lab 2.1 · Ticket T5 |
| IPv4 Support in OSPFv3 | 240-242 | Lab 2.3 · Ticket T4 · W2 |

## 3. La topologie

![Topologie du chapitre 10](lab/topology.svg)

| Lien | IPv6 | IPv4 |
|---|---|---|
| PC1 – R1 e0/1 (LAN DATA siège) | 2001:db8:16:10::/64 (R1 = ::254, PC1 = ::11) | 172.16.10.0/24 (.254 / .11) |
| R1 e0/0 – R2 e0/0 | 2001:db8:1:2::/64 | 10.1.2.0/24 |
| R2 e0/1 – R3 e0/1 | **link-local uniquement** | 10.2.3.0/24 |
| R3 e0/0 – R4 e0/0 | 2001:db8:3:4::/64 | 10.3.4.0/24 |

Link-local statiques : **FE80::n** sur toutes les interfaces de Rn. Loopbacks : 2001:db8:ffff::n/128 et 10.255.255.n/32.

**État de départ** : adressage en place et `ipv6 unicast-routing` activé. **R4 n'a aucune adresse IPv4** (agence « IPv6 only » à ce stade).

```bash
python3 scripts/lab.py build part03-routing/ch10-ospfv3 --start
```

## 4. Les concepts en schémas

### 4.1 OSPFv2 ou OSPFv3 ?

| | OSPFv2 | OSPFv3 |
|---|---|---|
| Familles d'adresses | IPv4 | IPv6 **et** IPv4 |
| Activation | `network` ou `ip ospf … area` | `ospfv3 <pid> {ipv6\|ipv4} area <n>` (pas de `network`) |
| Transport | IPv4, proto 89 | IPv6, proto 89, source **link-local** |
| Multicast | 224.0.0.5 / 224.0.0.6 | FF02::5 / FF02::6 |
| Adresses dans les paquets | oui | non : les préfixes sont dans des LSA dédiés |
| Router-id | automatique possible | 32 bits ; 0.0.0.0 (pas d'adjacence) s'il n'y a aucune IPv4 → à configurer |
| Voisins | même sous-réseau | lien commun suffit (link-local) |
| Authentification | dans OSPF | extensions IPsec d'IPv6 |
| Instances | — | champ Instance ID (IPv4 : 64-95) |

### 4.2 Les LSA d'OSPFv3

```mermaid
flowchart LR
    subgraph TOPO["Topologie (utilisée par le SPF)"]
        A["Router LSA<br/>interfaces, types, coûts"]
        B["Network LSA<br/>segment avec DR"]
    end
    subgraph PREF["Préfixes (hors SPF complet)"]
        C["Intra-Area Prefix LSA<br/>préfixes de la zone"]
        D["Link LSA<br/>link-local + préfixes du lien<br/>(portée : le lien)"]
        E["Inter-Area Prefix LSA<br/>(ex-Summary, type 3)"]
    end
    TOPO --> F["Ajouter un préfixe ne<br/>relance pas le SPF complet"]
    PREF --> F
```

### 4.3 Configuration minimale

```mermaid
flowchart TD
    A["ipv6 unicast-routing"] --> B["router ospfv3 1<br/>router-id 10.255.255.n"]
    B --> C["(facultatif) address-family ipv6 unicast<br/>address-family ipv4 unicast"]
    C --> D["interface …<br/>ospfv3 1 ipv6 area X<br/>ospfv3 1 ipv4 area X"]
    D --> E["IPv4 dans OSPFv3 : l'interface<br/>doit aussi avoir IPv6 (link-local suffit)"]
```

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Le router-id (📖 OSPFv3 Configuration, étape 2)

1. Sur R4 (sans IPv4), tape `router ospfv3 1`, puis `do show ospfv3`. Quel message apparaît ? Quel router-id ?
2. Configure `router-id 10.255.255.4`. Pourquoi une valeur au format IPv4 sur un routeur purement IPv6 ?
3. Sur R1, R2 et R3, configure aussi le router-id 10.255.255.n (bonne pratique, même si une IPv4 existe).

### Lab 1.2 — Activer OSPFv3 sur les interfaces (📖 OSPFv3 Configuration, étape 4)

```
interface Ethernet0/0
 ospfv3 1 ipv6 area 0
```

1. R1 : Lo0, e0/0, e0/1 en zone 0. R2 : toutes ses interfaces en zone 0. R3 : Lo0 et e0/1 en zone 0, e0/0 en zone 1. R4 : tout en zone 1.
2. Sur R4, passe Lo1 et Lo2 en `ospfv3 network point-to-point` (annonce du /64 et non d'un hôte).
3. Essaie `network 2001:db8:1:2::/64 area 0` sous `router ospfv3 1`. Que répond IOS ?

### Lab 1.3 — Voisins sur link-local (📖 Communication, Verification)

1. `show ospfv3 ipv6 neighbor` sur R3 : la colonne *Interface ID* remplace l'adresse du voisin. À quoi correspond-elle ?
2. R2 e0/1 et R3 e0/1 n'ont **aucune adresse globale**. L'adjacence se forme-t-elle ? Pourquoi est-ce possible en OSPFv3 ?
3. `show ospfv3 interface Ethernet0/1` sur R3 : *Link Local Address*, *Interface ID*, *Instance ID*, *Network Type*, DR/BDR.

### Lab 1.4 — Routes (📖 Verification)

1. `show ipv6 route ospf` sur R1 : quelles routes sont `O`, lesquelles `OI` ? Quel est le next-hop de chacune ?
2. Depuis PC1 : `ping 2001:db8:17:10::1`. (PC1 apprend sa passerelle par les RA de R1.)
3. La traduction est presque mécanique : `show ip ospf …` → `show ospfv3 ipv6 …`. Trouve l'équivalent de `show ip ospf interface brief` et de `show ip ospf database`.

### Lab 1.5 — Interface passive (📖 Passive Interface)

1. Sur R1 : `router ospfv3 1` → `passive-interface Ethernet0/1`. Où est placée la commande : au niveau du processus ou d'une famille d'adresses ? Qu'est-ce que cela implique ?
2. Vérifie avec `show ospfv3 interface Ethernet0/1 | include Passive`. Le préfixe 2001:db8:16:10::/64 est-il toujours annoncé ?

### Lab 1.6 — La LSDB d'OSPFv3 (📖 OSPFv3 Link-State Advertisement)

1. `show ospfv3 database` sur R3 : repère les sections *Router Link States*, *Net Link States*, *Link (Type-8) Link States*, *Intra Area Prefix Link States* et *Inter Area Prefix Link States*, pour chaque zone.
2. Note le numéro de séquence du Router LSA et de l'Intra-Area Prefix LSA de R4 (`show ospfv3 database router adv-router 10.255.255.4`, puis `… prefix adv-router 10.255.255.4`).
3. Ajoute une seconde adresse sur R4 Lo2 : `ipv6 address 2001:db8:17:21::1/64`. Lequel des deux LSA a changé ? Quel intérêt pour le SPF ? Retire ensuite cette adresse.

Validation : `python3 scripts/lab.py check part03-routing/ch10-ospfv3 --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Type de réseau (📖 Network Type)

1. Quel est le type de réseau du lien R2-R3 ? Qui est DR ?
2. Passe-le en point-to-point des deux côtés. Vérifie (`show ospfv3 interface brief` : état P2P).

### Lab 2.2 — Résumé IPv6 (📖 Summarization)

1. **Sur papier, en hexadécimal** : plus petit préfixe couvrant 2001:db8:17:10::/64 et 2001:db8:17:20::/64 ?
2. Le plan NetCorp réserve 2001:db8:17::/48 à l'agence 1. Configure le résumé sur l'ABR, **sous la famille d'adresses** IPv6 :
   ```
   router ospfv3 1
    address-family ipv6 unicast
     area 1 range 2001:DB8:17::/48
   ```
3. Vérifie sur R1 (`show ipv6 route ospf`). Métrique du résumé ? Route de rejet sur R3 ?

### Lab 2.3 — IPv4 dans OSPFv3 (📖 IPv4 Support in OSPFv3)

1. Donne à R4 son adressage IPv4 : Lo0 10.255.255.4/32, Lo1 172.17.10.1/24, Lo2 172.17.20.1/24, e0/0 10.3.4.4/24.
2. Sur chaque interface déjà en OSPFv3 : `ospfv3 1 ipv4 area <même zone>`.
3. `show ospfv3 ipv4 neighbor`, puis `show ospfv3 interface brief` : combien de lignes par interface ? Compare l'*Instance ID* des deux familles (`show ospfv3 interface Ethernet0/0`).
4. `show ip route ospfv3` sur R1. Les routes sont-elles `O`/`O IA` comme en OSPFv2 ?
5. Résume 172.17.0.0/16 sous `address-family ipv4 unicast` de R3.
6. **Expérience** : sur R3 e0/0, la famille IPv4 pourrait-elle fonctionner sans aucune adresse IPv6 sur l'interface ? Vérifie la réponse sur le lien R2-R3 (link-local seul) : est-ce suffisant ?

Validation : `python3 scripts/lab.py check part03-routing/ch10-ospfv3 --level 2`

> Anciennes commandes : `ipv6 router ospf 1` et `ipv6 ospf 1 area 0` existent encore sur certains IOS. Le livre (et l'examen) utilisent la syntaxe `router ospfv3` / `ospfv3 … area`.

## 7. Niveau 3 — défis

**D1 — Liens sans adresse globale.** Le lien R2-R3 n'a que des link-local. Depuis PC1, lance `traceroute 2001:db8:17:10::1`. Quelle adresse R3 utilise-t-il pour répondre ? Avantages et inconvénients de ce choix pour l'exploitation ?

**D2 — Router-id en double.** Que se passe-t-il si R4 reçoit le router-id 10.255.255.3 (celui de R3) ? Prédis, puis teste (`router-id` puis `clear ospfv3 process`). Remets ensuite 10.255.255.4.

**D3 — Hexadécimal.** Quel est le plus petit résumé de 2001:db8:17:a0::/64 à 2001:db8:17:bf::/64 ? Et de 2001:db8:17:9::/64 et 2001:db8:17:10::/64 ?

**D4 — Une famille, pas l'autre.** Comment faire en sorte que le lien R1-R2 ne transporte qu'IPv6 dans OSPFv3, mais que R1 continue à annoncer son LAN en IPv4 ?

<details>
<summary>✅ Pistes</summary>

- **D1** : R3 répond avec une adresse globale d'une autre interface (souvent celle de l'interface de sortie vers la source, sinon une autre adresse du routeur). Le diagnostic est moins lisible, mais il y a moins d'adresses à gérer et une surface d'attaque réduite.
- **D2** : désaccord sur l'identité : l'adjacence R3-R4 ne se forme pas, et IOS signale un router-id dupliqué.
- **D3** : a0 = 1010 0000 et bf = 1011 1111 : 3 bits communs → **2001:db8:17:a0::/59**. 9 = 0000 1001 et 10 = 0001 0000 : 3 bits communs (000) → **2001:db8:17::/59** (couvre 0 à 1f).
- **D4** : `no ospfv3 1 ipv4 area 0` sur R1 e0/0 et R2 e0/0 : la famille IPv4 de R1 n'a plus de voisin… et son LAN IPv4 n'est plus annoncé à personne. Il faut donc un autre chemin IPv4 (impossible dans cette topologie linéaire) : la question montre que chaque famille construit sa propre topologie.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R1 e0/0 | `ospf && ipv6` puis `ospf.msg.hello == 1` | attendre 10 s | Hello OSPFv3 : IPv6 source FE80::1, destination FF02::5, *Next Header* 89, *OSPF Version 3*, router-id, *Instance ID* 0, *Interface ID*, options (V6, E, R), **pas de masque** |
| W2 | même lien, après le Lab 2.3 | `ospf.instance_id == 64` | — | Second flux de Hello : toujours en IPv6 link-local, mais *Instance ID* 64 (famille IPv4) et bit d'option **AF** positionné |
| W3 | R3 e0/0 pendant `shutdown`/`no shutdown` de R4 Lo2 | `ospf.msg.lsupdate == 1` ; déplier *LSA-type 0x2009* | — | LSU contenant un *Intra-Area-Prefix LSA* (type 9, 0x2009) de R4 (et non un Router LSA 0x2001) : seul le préfixe a changé |
| W4 | R2 e0/1 (link-local seul) | `ospf` | — | Adjacence complète (DBD, LSR, LSU) entre FE80::2 et FE80::3 sans qu'aucune adresse globale n'apparaisse : la preuve que la link-local suffit |
| W5 | R3 e0/0 | `ospf.msg.lsupdate == 1` ; *LSA-type 0x2008* | `clear ospfv3 process` sur R4 | Le *Link LSA* (type 8) de R4 : sa link-local et les préfixes du lien, envoyé en FF02::5 mais jamais relayé au-delà du lien |

> **Procédure.** Les types de LSA OSPFv3 s'affichent en hexadécimal dans Wireshark : 0x2001 Router, 0x2002 Network, 0x2003 Inter-Area Prefix, 0x2004 Inter-Area Router, 0x4005 AS-External, 0x0008 Link, 0x2009 Intra-Area Prefix. Le chiffre de poids fort code la **portée** (0 = lien, 2 = zone, 4 = AS).

## 9. Exercices papier

**E1 — v2 ou v3 ?** Pour chaque affirmation, indique v2, v3 ou les deux : a) proto 89 ; b) voisins sur link-local ; c) authentification dans l'en-tête OSPF ; d) LSA d'Intra-Area Prefix ; e) élection DR/BDR ; f) commande `network`.

**E2 — Résumé hexadécimal.** Plus petit préfixe couvrant 2001:db8:17:10::/64 et 2001:db8:17:20::/64 ? Et 2001:db8::1/128, 2001:db8::2/128, 2001:db8::3/128 ?

**E3 — Destinations.** À quelle adresse un DROTHER envoie-t-il un LSU ? Et le DR ? Les Hello ?

**E4 — Quel LSA ?** On change le coût d'une interface ; on ajoute une adresse IPv6 sur une loopback ; un DR est élu sur un nouveau segment. Quel LSA change à chaque fois ?

**E5 — Traduction.** Donne l'équivalent OSPFv3 IPv6 de : `show ip ospf neighbor`, `show ip ospf interface brief`, `show ip route ospf`, `ip ospf network point-to-point`, `network … area 0`.

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) les deux ; b) v3 ; c) v2 (v3 : IPsec) ; d) v3 ; e) les deux ; f) v2.
- **E2** : le 4e hextet vaut 0x0010 = 0000 0000 0001 0000 et 0x0020 = 0000 0000 0010 0000 : 10 bits communs → **2001:db8:17::/58** (couvre :0 à :3f). Les loopbacks ::1 à ::3 : `2001:db8::/126` (le livre retient /65, plus large, pour les besoins de l'exemple). Piège : ne jamais lire « 10 » et « 20 » comme des décimaux.
- **E3** : DROTHER → FF02::6 (DR et BDR) ; DR → FF02::5 (tous) ; Hello → FF02::5.
- **E4** : Router LSA (coût) ; Intra-Area Prefix LSA (et Link LSA si l'adresse est sur un lien) ; Network LSA (créé par le DR).
- **E5** : `show ospfv3 ipv6 neighbor` · `show ospfv3 interface brief` · `show ipv6 route ospf` · `ospfv3 network point-to-point` · `ospfv3 1 ipv6 area 0` sur l'interface.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part03-routing/ch10-ospfv3 solutions
python3 scripts/lab.py break part03-routing/ch10-ospfv3 T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « L'agence 1 est injoignable en IPv6, mais l'IPv4 fonctionne parfaitement. » | ⭐⭐ |
| **T2** | « R1 n'a plus aucun voisin OSPFv3, ni en IPv6 ni en IPv4. » | ⭐ |
| **T3** | « Le siège a perdu les réseaux IPv6 de l'agence 1 ; R3 et R4 sont pourtant voisins. » | ⭐⭐ |
| **T4** | « L'agence 1 est isolée en IPv4 et en IPv6. Pourtant `ping 10.3.4.3` depuis R4 répond. » | ⭐⭐⭐ |
| **T5** | « R2 et R3 ne sont plus voisins, dans aucune famille d'adresses. » | ⭐ |
| **T6** | « PC1 atteint l'agence 1 en IPv4 mais pas en IPv6. Les voisinages sont parfaits. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : sur R3 e0/0, la famille IPv6 a été placée en zone 0 (la famille IPv4 est restée en zone 1). Désaccord de zone en IPv6 seulement. Correction : `ospfv3 1 ipv6 area 1`.
- **T2** : `passive-interface Ethernet0/0` au niveau du processus OSPFv3 de R1 : la commande s'applique aux deux familles. Correction : `no passive-interface Ethernet0/0`.
- **T3** : `area 1 range 2001:DB8:17::/48 not-advertise` sous la famille IPv6 de R3. Correction : supprimer `not-advertise` (`area 1 range 2001:DB8:17::/48`).
- **T4** : R4 e0/0 n'a plus aucune adresse IPv6 (`no ipv6 address`) : IPv6 est désactivé sur l'interface, et OSPFv3 ne peut plus envoyer de paquets, même pour la famille IPv4. Correction : remettre `ipv6 address FE80::4 link-local` et `ipv6 address 2001:DB8:3:4::4/64`.
- **T5** : Hello à 5 s sur R2 e0/1 : les temporisateurs ne correspondent plus (pour les deux familles). Correction : `no ospfv3 hello-interval`.
- **T6** : R1 e0/1 n'est plus dans OSPFv3 pour IPv6 (`no ospfv3 1 ipv6 area 0`) : le LAN de PC1 n'est plus annoncé en IPv6. Correction : `ospfv3 1 ipv6 area 0`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch10-ospfv3
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 10` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Cinq différences entre OSPFv2 et OSPFv3 ?
2. Quelles adresses source et destination utilise un Hello OSPFv3 ?
3. Que se passe-t-il sans router-id sur un routeur sans IPv4 ?
4. Comment active-t-on OSPFv3 sur une interface ?
5. Quels LSA portent les préfixes en OSPFv3 ? Pourquoi les séparer de la topologie ?
6. Comment s'affichent les routes intra- et inter-zones dans `show ipv6 route` ?
7. Où placer `passive-interface` pour qu'elle s'applique aux deux familles ?
8. Où se configure le résumé IPv6, et avec quelle syntaxe ?
9. Prérequis pour transporter IPv4 dans OSPFv3 ?
10. Quelle plage d'Instance ID est utilisée par la famille IPv4 ?

<details>
<summary>✅ Réponses</summary>

1. Familles d'adresses multiples, nouveaux LSA, plus d'adresses dans les en-têtes, portée d'inondation par LSA, voisins en link-local (pas besoin de sous-réseau commun), authentification par IPsec, Instance ID.
2. Source : link-local de l'interface ; destination : FF02::5.
3. Le router-id vaut 0.0.0.0 et aucune adjacence ne se forme : il faut `router-id`.
4. `ospfv3 <pid> ipv6 area <n>` (ou `ipv4`) sur l'interface. Il n'y a pas de commande `network`.
5. Intra-Area Prefix LSA et Link LSA (Inter-Area Prefix LSA entre zones). Un changement de préfixe ne relance pas le SPF complet.
6. `O` et `OI`, avec la link-local du voisin comme next-hop.
7. Directement sous `router ospfv3` (hors famille d'adresses).
8. Sur l'ABR, sous `address-family ipv6 unicast` : `area <n> range <préfixe>/<longueur>`.
9. Une adresse IPv4 sur l'interface, IPv6 activé (link-local au minimum), et `ospfv3 <pid> ipv4 area <n>`.
10. 64 à 95 (RFC 5838).
</details>

**Checklist** — je sais :

- [ ] expliquer ce qui change entre OSPFv2 et OSPFv3 ;
- [ ] configurer OSPFv3 multi-zones en IPv6, router-id compris ;
- [ ] vérifier voisins, interfaces, LSDB et routes ;
- [ ] configurer passive, résumé IPv6 et type de réseau ;
- [ ] ajouter la famille IPv4 et en connaître les prérequis.

## 13. Pour aller plus loin

- Le chapitre 11 aborde BGP, y compris MP-BGP pour IPv6.
- ➡️ [Chapitre 11 — BGP](../ch11-bgp/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. L'item 3.2.b cite « OSPFv2/v3 » : les mêmes exigences qu'au chapitre 9, en IPv6, avec la famille IPv4 en prime. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch10-ospfv3 initial` (adressage IPv6 en place, R4 sans IPv4).

**Contexte.** NetCorp migre le routage vers OSPFv3 pour les deux familles. L'agence 1 (R4) doit d'abord fonctionner en IPv6 seul, puis recevoir IPv4 **sans ajouter de processus OSPFv2**.

**Exigences**

1. OSPFv3 processus 1, router-id 10.255.255.n partout, zones : R1, R2 et les interfaces de R3 vers R2 en zone 0 ; R3 e0/0 et tout R4 en zone 1. Les LAN de R4 (Lo1, Lo2) annoncés en /64 ; le LAN de PC1 (R1 e0/1) sans Hello mais annoncé.
2. Le lien R2 ↔ R3 reste **sans adresse globale** et doit être en **point-to-point**.
3. Sur le lien R3 ↔ R4 : Hello **5 s**, Dead **20 s**.
4. Le siège ne doit voir l'agence 1 que sous le **plus petit préfixe IPv6** couvrant 2001:db8:17:10::/64 et 2001:db8:17:20::/64.
5. Ajouter IPv4 à R4 (Lo0 10.255.255.4/32, Lo1 172.17.10.1/24, Lo2 172.17.20.1/24, e0/0 10.3.4.4/24) et transporter IPv4 dans le **même** processus OSPFv3 sur tous les routeurs, dans les mêmes zones. Le siège ne doit voir l'agence 1 en IPv4 que sous le **plus petit préfixe** couvrant 172.17.10.0/24 et 172.17.20.0/24.
6. **Prédiction écrite** : le next-hop que R1 affichera pour les routes IPv6 de l'agence, et le code (O / OI) de chacune.
7. PC1 doit joindre 2001:db8:17:10::1 et 172.17.10.1.

**Contraintes**

- C1 : aucune instruction `network`, aucun processus `router ospf` (OSPFv2).
- C2 : résumés **uniquement** sur l'ABR, sous la famille concernée.
- C3 : une seule commande par temporisateur et par interface (pas de réglage par famille).

**Grille (10 points)** : zones, RID, passives, /64 (2) · p2p R2-R3 sans adresse globale (1) · temporisateurs (1) · résumé IPv6 exact (2) · famille IPv4 + résumé IPv4 exact (3) · prédiction et tests (1).

```bash
python3 scripts/lab.py check part03-routing/ch10-ospfv3 --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! Tous : router ospfv3 1 / router-id 10.255.255.n
! R1
router ospfv3 1
 router-id 10.255.255.1
 passive-interface Ethernet0/1
interface Loopback0
 ospfv3 1 ipv6 area 0
 ospfv3 1 ipv4 area 0
interface Ethernet0/0
 ospfv3 1 ipv6 area 0
 ospfv3 1 ipv4 area 0
interface Ethernet0/1
 ospfv3 1 ipv6 area 0
 ospfv3 1 ipv4 area 0
! R2 e0/1 et R3 e0/1 (link-local seulement)
interface Ethernet0/1
 ospfv3 network point-to-point
 ospfv3 1 ipv6 area 0
 ospfv3 1 ipv4 area 0
! R3 e0/0 et R4 e0/0
interface Ethernet0/0
 ospfv3 hello-interval 5
 ospfv3 dead-interval 20
 ospfv3 1 ipv6 area 1
 ospfv3 1 ipv4 area 1
! R4 Lo1/Lo2 : ospfv3 network point-to-point + les deux familles en zone 1
! R3 (ABR) — exigences 4 et 5
router ospfv3 1
 address-family ipv6 unicast
  area 1 range 2001:DB8:17::/58
 address-family ipv4 unicast
  area 1 range 172.17.0.0 255.255.224.0
```

- **Exigence 4** : 0x0010 et 0x0020 partagent 10 bits → /48 + 10 = **/58** (2001:db8:17::/58 couvre 2001:db8:17:0:: à 2001:db8:17:3f::). Le /48 du plan NetCorp est acceptable en production mais la grille demande le plus petit : c'est l'exercice d'hexadécimal du Lab 2.2.
- **Exigence 5** : 10 = 0000**1**010, 20 = 000**1**0100 → 3 bits communs → **/19** (172.17.0.0 – 172.17.31.255). Le piège est de répondre /23 ou /20 de tête.
- **C3** : `ospfv3 hello-interval` (sans `ipv6`/`ipv4`) s'applique aux deux familles ; la variante par famille existe mais l'énoncé l'interdit. Vérification : `show ospfv3 interface Ethernet0/0 | include Hello` sur R3 et R4, les deux familles affichent `Hello 5, Dead 20`.
- **Prédiction** : next-hop `FE80::2, Ethernet0/0` pour tout ; code `OI` pour les préfixes de l'agence (zone 1, résumés par R3), `O` pour les liens de la zone 0.
- **Exigence 1, R4 sans IPv4 au départ** : le `router-id` manuel est obligatoire avant que quoi que ce soit ne démarre. Et sur R4, `ospfv3 1 ipv4 area 1` n'a d'effet qu'une fois les adresses IPv4 posées (exigence 5) ; la famille attend sans erreur.
</details>
