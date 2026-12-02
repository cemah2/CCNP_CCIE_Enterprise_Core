# Chapitre 6 — IP Routing Essentials

| | |
|---|---|
| 📖 **Livre** | Chapitre 6 « IP Routing Essentials » (p. 124-153) |
| 🎯 **Blueprint ENCOR v1.2** | 2.2 « Data path virtualization : **VRF** » · 3.2.d « Configure and verify **policy-based routing** » · bases de tout le domaine 3.2 |
| 🏷️ **Tags** | 🎯 VRF, PBR · 📘 types de protocoles, AD, statiques (fondamentaux indispensables) |
| ⏱️ **Durée** | Lecture ≈ 1 h 30 · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 5 nœuds IOL ≈ 4 Go de RAM |
| ✅ **Prérequis** | Chapitre 1 (RIB, FIB, CEF, ARP) |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé-routage-statique) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Classer les protocoles de routage : IGP ou EGP ; vecteur de distance, vecteur de distance amélioré, état de liens, vecteur de chemin.
- Appliquer **dans l'ordre** les trois critères de sélection : plus long préfixe, puis distance administrative, puis métrique.
- Configurer et **casser** chaque type de route statique : directement attachée, récursive, complète, flottante, vers Null0, IPv6 (y compris vers une link-local).
- Mettre en place de l'ECMP et l'observer dans CEF.
- Configurer du **PBR** et constater qu'il ne modifie pas la RIB.
- Créer une **VRF** avec des adresses qui chevauchent la table globale, et la vérifier.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Routing Protocol Overview (DV, DV amélioré, état de liens, vecteur de chemin) | 126-132 | §4.1 · Ex. E1 |
| Path Selection · Prefix Length | 132-133 | Lab 1.1 · Ex. E2 |
| Administrative Distance | 133-135 | Lab 2.2 · Ex. E3 · Tickets T4, T5, T6 |
| Metrics · ECMP · Unequal-Cost Load Balancing | 135-137 | Lab 2.1 (l'inégal est au ch. 7) |
| Directly Attached Static Routes | 138-139 | Lab 1.4 · W1 |
| Recursive Static Routes | 139-140 | Lab 1.2, 1.3 |
| Fully Specified Static Routes | 141 | Lab 1.5 |
| Floating Static Routing | 141-143 | Lab 1.5 · Défi D1 |
| Static Routes to Null Interfaces | 143-145 | Lab 1.6 · Ticket T6 |
| IPv6 Static Routes | 145-146 | Lab 1.7 |
| Policy-based Routing | 146-148 | Lab 2.3 · Tickets T1, T2 · Défi D3 |
| Virtual Routing and Forwarding | 149-152 | Lab 2.4 · Ticket T3 · Défi D2 |

## 3. La topologie

![Topologie du chapitre 6](lab/topology.svg)

| Lien | IPv4 | IPv6 |
|---|---|---|
| R1 e0/0 ↔ R2 e0/0 (principal) | 10.1.2.0/24 | 2001:db8:1:2::/64 + link-local FE80::1 / FE80::2 |
| R1 e0/1 ↔ R2 e0/1 (secours) | 10.1.102.0/24 | — |
| R1 e0/2 ↔ R2 e0/2 (**VRF MGMT**) | 10.1.2.0/24 — **le même** que le lien principal | — |
| R2 e0/3 ↔ R3 e0/0 | 10.2.3.0/24 | — |
| R2 e1/0 ↔ R4 e0/0 | 10.2.4.0/24 | 2001:db8:2:4::/64 |
| R3 e0/1 ↔ R4 e0/1 | 10.3.4.0/24 | — |
| R4 e0/2 ↔ R5 e0/0 | 10.4.5.0/24 | 2001:db8:4:5::/64 |
| Loopback0 de Rn | 10.255.255.n/32 | 2001:db8:ffff::n/128 (R1, R2, R4, R5) |

Les liens secondaires reprennent la convention NetCorp `10.X.Y.0/24` avec **+100** sur le 3e octet (10.1.102.0/24).

**État de départ** : interfaces adressées, **aucune route**. R5, « Internet », est fourni prêt : il route 10.0.0.0/8 et 172.16.0.0/12 vers R4.

```bash
python3 scripts/lab.py build part03-routing/ch06-routing-essentials --start
```

## 4. Les concepts en schémas

### 4.1 Quatre familles de protocoles

| Famille | Exemples | Ce qui est annoncé | Vue du réseau | Analogie du livre |
|---|---|---|---|---|
| Vecteur de distance | RIPv2 | « réseau X à N sauts, par moi » | voisins seulement | panneau routier |
| Vecteur de distance amélioré | EIGRP (DUAL) | délai total, bande passante minimale | voisins + table topologique | — |
| État de liens | OSPF, IS-IS | l'état de **chaque lien**, inondé tel quel | carte complète (LSDB) + SPF | GPS |
| Vecteur de chemin | BGP | attributs, dont l'AS_PATH (anti-boucle) | politique | — |

### 4.2 Comment le routeur choisit (dans cet ordre)

```mermaid
flowchart TD
    P["Paquet vers D"] --> L["FIB : le plus long préfixe qui contient D<br/>(/28 bat /26, qui bat /24, qui bat /0)"]
    L --> Q{"Comment ce préfixe est-il entré dans la RIB ?"}
    Q --> AD["Si plusieurs sources proposent CE préfixe :<br/>la plus faible distance administrative gagne"]
    AD --> M["Dans un même protocole :<br/>la meilleure métrique gagne"]
    M --> E{"Plusieurs chemins<br/>à métrique égale ?"}
    E -- oui --> ECMP["ECMP : tous installés<br/>(répartition par flux dans CEF)"]
    E -- non --> ONE["Un seul chemin installé"]
```

> ⚠️ L'AD départage des sources pour un préfixe **identique**. Une route statique /16 (AD 1) ne bat **pas** une route OSPF /24 (AD 110) pour une destination contenue dans le /24 : le plus long préfixe passe avant l'AD.

| Source | AD |
|---|---|
| Connecté · statique vers une interface | 0 |
| Statique (next-hop) | 1 |
| Résumé EIGRP | 5 |
| eBGP | 20 |
| EIGRP interne | 90 |
| OSPF | 110 |
| IS-IS | 115 |
| RIP | 120 |
| EIGRP externe | 170 |
| iBGP | 200 |
| Inutilisable | 255 |

### 4.3 Quelle route statique choisir ?

```mermaid
flowchart TD
    S["Route statique vers un réseau"] --> A{"Lien point-à-point<br/>sans ARP (série) ?"}
    A -- oui --> DA["Directement attachée :<br/>ip route R M Serial0/0"]
    A -- non --> B{"Le next-hop est-il<br/>directement connecté ?"}
    B -- non --> REC["Récursive multi-sauts :<br/>il faut une route vers le next-hop<br/>(PAS la route par défaut)"]
    B -- oui --> C{"Risque de récursion<br/>vers la mauvaise interface ?"}
    C -- oui --> FS["Complète :<br/>ip route R M e0/0 10.1.2.2"]
    C -- non --> REC2["Récursive simple :<br/>ip route R M 10.1.2.2"]
    FS --> F{"Secours d'une autre route ?"}
    REC2 --> F
    F -- oui --> FL["Flottante : AD plus élevée<br/>ip route … 210"]
```

### 4.4 PBR : la RIB n'est pas consultée… jusqu'à un certain point

```mermaid
sequenceDiagram
    autonumber
    participant IN as R2 e0/0 (ip policy)
    participant RM as route-map PBR-VOICE
    participant RIB as RIB / FIB
    IN->>RM: paquet reçu (source 172.16.20.1)
    alt correspond à l'ACL (permit) et next-hop joignable
        RM->>IN: forward vers 10.2.3.3 (R3)
    else ne correspond pas, ou next-hop absent
        RM->>RIB: routage normal (destination)
        RIB->>IN: forward vers 10.2.4.4 (R4)
    end
    Note over RIB: show ip route ne montre JAMAIS la décision PBR
```

### 4.5 VRF : plusieurs routeurs dans un routeur

```mermaid
flowchart LR
    subgraph R1["R1"]
        G1["Table globale<br/>e0/0 10.1.2.1 · Lo0 10.255.255.1"]
        V1["VRF MGMT<br/>e0/2 10.1.2.1 · Lo99 10.255.255.1"]
    end
    subgraph R2["R2"]
        G2["Table globale<br/>e0/0 10.1.2.2"]
        V2["VRF MGMT<br/>e0/2 10.1.2.2 · Lo99 10.255.255.2"]
    end
    G1 --- G2
    V1 --- V2
```

Mêmes adresses, aucun conflit : chaque VRF a sa RIB, sa FIB et ses interfaces.

## 5. Lab niveau 1 — guidé (routage statique)

### Lab 1.1 — Le plus long préfixe (📖 Prefix Length)

Sur R2, crée trois routes vers le même bloc, en **diminuant** la longueur du préfixe :

```
ip route 203.0.113.0 255.255.255.0 10.2.4.4
ip route 203.0.113.0 255.255.255.192 10.2.3.3
ip route 203.0.113.0 255.255.255.240 Null0
```

Pour 203.0.113.14, 203.0.113.42 et 203.0.113.100, **prédis** le next-hop, puis vérifie avec `show ip cef 203.0.113.X` et `show ip route 203.0.113.0 255.255.255.0 longer-prefixes`. Supprime ensuite les trois routes.

### Lab 1.2 — Construire la connectivité avec des statiques récursives (📖 Recursive Static Routes)

| Routeur | Routes à créer (next-hop IP) |
|---|---|
| R1 | `0.0.0.0/0 → 10.1.2.2` |
| R2 | `172.16.10.0/24` et `172.16.20.0/24 → 10.1.2.1` · `10.255.255.1/32 → 10.1.2.1` · `0.0.0.0/0 → 10.2.4.4` |
| R3 | `0.0.0.0/0 → 10.3.4.4` · `172.16.0.0/16 → 10.2.3.2` |
| R4 | `0.0.0.0/0 → 10.4.5.5` · `172.16.0.0/16`, `10.1.0.0/16`, `10.255.255.1/32`, `10.255.255.2/32`, `10.2.3.0/24 → 10.2.4.2` · `10.255.255.3/32 → 10.3.4.3` |

Test : `ping 198.51.100.1 source loopback1` depuis R1. Lis `show ip route static` : où apparaît `[1/0]` ?

### Lab 1.3 — La limite de la récursion (📖 Recursive Static Routes)

1. Sur R1 : `ip route 203.0.113.0 255.255.255.0 10.4.5.5` (next-hop **à trois sauts**).
2. `show ip route 203.0.113.0` : la route est-elle installée ? Pourquoi, alors que la route par défaut « couvre » 10.4.5.5 ?
3. Ajoute `ip route 10.4.5.0 255.255.255.0 10.1.2.2`, puis revérifie. Retrouve la double résolution avec `show ip cef 203.0.113.1 detail`.
4. Supprime ces deux routes.

### Lab 1.4 — La statique directement attachée sur Ethernet (📖 Directly Attached Static Routes)

1. Sur R1 : `ip route 198.51.100.0 255.255.255.0 Ethernet0/0`.
2. Ping 198.51.100.1, puis `show ip arp` sur R1 : pourquoi R1 a-t-il une entrée ARP pour **198.51.100.1** ? Qui a répondu ?
3. Sur R2 e0/0 : `no ip proxy-arp`. Vide l'ARP de R1 et refais le test.
4. Remets `ip proxy-arp`, puis supprime la route. ❓ Pourquoi le livre déconseille-t-il ce type de route sur Ethernet ?

### Lab 1.5 — Statique complète et flottante (📖 Fully Specified, Floating Static Routing)

Remplace la route par défaut de R1, et les routes de R2 vers les LAN de R1, par des statiques **complètes** :

```
R1(config)# no ip route 0.0.0.0 0.0.0.0 10.1.2.2
R1(config)# ip route 0.0.0.0 0.0.0.0 Ethernet0/0 10.1.2.2 10
R1(config)# ip route 0.0.0.0 0.0.0.0 Ethernet0/1 10.1.102.2 210
R2(config)# ip route 172.16.10.0 255.255.255.0 Ethernet0/0 10.1.2.1 10
R2(config)# ip route 172.16.10.0 255.255.255.0 Ethernet0/1 10.1.102.1 210
!  … idem pour 172.16.20.0/24 et 10.255.255.1/32
```

1. `show ip route 0.0.0.0` sur R1 : AD 10. Où est la route en AD 210 ?
2. **Panne propre** : `shutdown` sur R1 e0/0 **et** R2 e0/0. La bascule se fait-elle ? `show ip route static` sur les deux routeurs.
3. `no shutdown` des deux côtés, puis **panne d'un seul côté** : `shutdown` sur R1 e0/0 seulement (sur IOL, R2 e0/0 reste up). Ping depuis R1 Lo1 vers 198.51.100.1 : où partent les paquets à l'aller, et au retour ?
4. ❓ Quelle conclusion en tires-tu sur la robustesse des statiques ? (→ Défi D1)

### Lab 1.6 — Null0 contre les boucles (📖 Static Routes to Null Interfaces)

1. Depuis R5 : `traceroute 172.16.99.99 numeric`. R5 envoie le bloc 172.16.0.0/12 à R4. Que se passe-t-il entre R2 et R4 ?
2. Sur R2, le routeur qui « possède » le bloc 172.16.0.0/16 : `ip route 172.16.0.0 255.255.0.0 Null0`.
3. Refais le traceroute. Les LAN 172.16.10.0/24 et 172.16.20.0/24 sont-ils toujours joignables ? Pourquoi ?

### Lab 1.7 — Statiques IPv6 (📖 IPv6 Static Routes)

```
R1(config)# ipv6 route ::/0 Ethernet0/0 FE80::2
R2(config)# ipv6 route 2001:DB8:16::/48 Ethernet0/0 FE80::1
R2(config)# ipv6 route 2001:DB8:FFFF::1/128 Ethernet0/0 FE80::1
R2(config)# ipv6 route ::/0 2001:DB8:2:4::4
R4(config)# ipv6 route 2001:DB8:16::/48 2001:DB8:2:4::2
R4(config)# ipv6 route 2001:DB8:1:2::/64 2001:DB8:2:4::2
R4(config)# ipv6 route 2001:DB8:FFFF::1/128 2001:DB8:2:4::2
R4(config)# ipv6 route 2001:DB8:FFFF::2/128 2001:DB8:2:4::2
R4(config)# ipv6 route ::/0 2001:DB8:4:5::5
```

1. Essaie `ipv6 route ::/0 FE80::2` **sans** interface sur R1 : que répond IOS ?
2. Test : `ping 2001:DB8:FFFF::5 source loopback0` depuis R1. Puis `show ipv6 route static`.

Validation : `python3 scripts/lab.py check part03-routing/ch06-routing-essentials --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — ECMP (📖 Equal-Cost Multipathing)

**Objectif** : R2 doit atteindre 10.255.255.4 (Lo0 de R4) par **deux** chemins de coût égal, le lien direct et le passage par R3, avec uniquement des statiques.
Vérifie avec `show ip route 10.255.255.4` (*traffic share count*) et compare `show ip cef exact-route 10.2.4.2 10.255.255.4` avec `… 10.255.255.2 10.255.255.4`.

### Lab 2.2 — Distance administrative en action (📖 Administrative Distance)

1. Active OSPF partout (configuration fournie, détails aux chapitres 8-9) :
   ```
   router ospf 1
    router-id 10.255.255.<n>
    network 10.0.0.0 0.255.255.255 area 0
   ! + sur R1 : network 172.16.0.0 0.0.255.255 area 0
   ! + sur R5 : network 198.51.100.0 0.0.0.255 area 0 et network 203.0.113.0 0.0.0.255 area 0
   ! + sur R1 e0/1 et R2 e0/1 : ip ospf cost 100 (lien de secours)
   ```
2. Les routes OSPF apparaissent-elles dans `show ip route` de R2 pour 172.16.10.0/24 ? Pourquoi ? Où les trouver malgré tout (`show ip ospf database`, `show ip route ospf`) ?
3. **Objectif** : OSPF doit devenir la source principale, et les statiques ne servir **qu'en dernier recours**, sur le lien de secours. Garde uniquement la route vers Null0, l'ECMP du Lab 2.1 et l'IPv6.
4. ❓ Pourquoi 198.51.100.0/24 apparaît-il en /32 dans la table de R1 ? (Indice : le type de réseau OSPF des loopbacks, au chapitre 8.)

### Lab 2.3 — Policy-based routing (📖 Policy-based Routing)

**Exigence** : le trafic **voix** (source 172.16.20.0/24) qui entre sur R2 depuis R1 passe par **R3**. Le reste suit la RIB. Si R3 devient injoignable, la voix doit utiliser R4.

Vérifications :
- `traceroute 198.51.100.1 source loopback2 numeric` et `… source loopback1` depuis R1 ;
- `show route-map PBR-VOICE` (compteurs de correspondances) et `show ip policy` sur R2 ;
- `show ip route 198.51.100.1` sur R2 : la RIB a-t-elle changé ?

### Lab 2.4 — VRF (📖 Virtual Routing and Forwarding)

**Exigence** : un réseau de gestion **isolé** entre R1 et R2 sur e0/2. Il réutilise **les mêmes** adresses que la table globale : 10.1.2.0/24 sur le lien, et des loopbacks Lo99 en 10.255.255.1 et 10.255.255.2. Il doit permettre un ping Lo99 ↔ Lo99.

| Commande | Ce qu'il faut voir |
|---|---|
| `show vrf` · `show ip vrf interfaces` | VRF MGMT, interfaces e0/2 et Lo99 |
| `show ip route vrf MGMT` | uniquement les routes de la VRF |
| `ping vrf MGMT 10.255.255.2 source lo99` | succès |
| `ping 10.255.255.2` (sans vrf) | succès aussi… mais vers la Lo0 **globale** de R2 |

❓ *Que se passe-t-il pour l'adresse IP de e0/2 si tu tapes `vrf forwarding MGMT` **après** `ip address` ?* (→ ticket T3)

Validation : `python3 scripts/lab.py check part03-routing/ch06-routing-essentials --level 2`

## 7. Niveau 3 — défis

**D1 — Statique qui détecte une panne distante.** Le Lab 1.5 montre qu'une statique ne voit pas une panne côté voisin. Sans protocole de routage, fais en sorte que la route principale de R1 soit retirée quand R2 ne répond plus (indice : `ip sla` + `track`, approfondis au chapitre 24).

**D2 — Sortir de la VRF.** Depuis la VRF MGMT de R1, l'équipe veut joindre 198.51.100.1. Essaie avec une route statique « fuyante » (`ip route vrf MGMT 198.51.100.0 255.255.255.0 10.1.2.2 global`). Pourquoi la réponse ne revient-elle jamais **dans cette topologie** ? Que faudrait-il ?

**D3 — PBR pour le trafic du routeur lui-même.** Les pings émis **par R2** depuis sa Lo0 vers 198.51.100.1 doivent passer par R3. Pourquoi `ip policy` ne suffit-il pas ?

**D4 — Prédire la RIB.** R2 reçoit 10.50.0.0/16 en OSPF (AD 110), possède une statique 10.50.0.0/16 en AD 120 et une statique 10.50.1.0/24 en AD 250. Pour 10.50.1.1, puis 10.50.2.1, quelle route est utilisée ? Combien d'entrées voit-on dans la RIB ?

<details>
<summary>✅ Pistes</summary>

- **D1** :
  ```
  ip sla 1
   icmp-echo 10.1.2.2 source-interface Ethernet0/0
   frequency 5
  ip sla schedule 1 life forever start-time now
  track 1 ip sla 1 reachability
  ip route 0.0.0.0 0.0.0.0 Ethernet0/0 10.1.2.2 10 track 1
  ```
  La flottante (AD 210) prend le relais dès que l'objet track passe à *Down*. Pense à faire la même chose sur R2 pour le retour.
- **D2** : les adresses de la VRF **chevauchent** la table globale. La réponse de R5 est adressée à 10.255.255.1… qui, dans la table globale, est la Lo0 de R1 : elle n'entre jamais dans la VRF. Il faudrait des adresses uniques, ou du NAT (chapitre 15). C'est le revers de l'isolement.
- **D3** : `ip policy` s'applique aux paquets **reçus** sur une interface. Le trafic généré localement se traite avec `ip local policy route-map …`.
- **D4** : pour 10.50.1.1, la /24 (AD 250) gagne, car le plus long préfixe passe avant l'AD. Pour 10.50.2.1, c'est la /16 en OSPF (AD 110 < 120). La RIB contient deux entrées : la /16 en OSPF et la /24 statique. La statique /16 en AD 120 reste hors de la RIB.
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R1 e0/0 | `arp.dst.proto_ipv4 == 198.51.100.1` | Lab 1.4 | ARP request de R1 « who-has 198.51.100.1 » et réponse de **R2** avec sa propre MAC (proxy ARP). Après `no ip proxy-arp` sur R2 : la requête reste sans réponse |
| W2 | R2 e0/3 (vers R3) | `ip.src == 172.16.20.0/24` puis `ip.src == 172.16.10.0/24` | Lab 2.3 | Seuls les paquets de source 172.16.20.0/24 y passent (PBR) ; le second filtre ne doit rien montrer |
| W3 | R2 e1/0 | `ip.dst == 172.16.99.99` + colonne `ip.ttl` | Lab 1.6 avant le Null0 | Le même paquet vers 172.16.99.99 passe et repasse, avec un TTL qui baisse de 2 à chaque tour (R2 puis R4). Après le Null0 : un seul passage, puis `icmp.type == 3` (unreachable) de R2 vers R5 |
| W4 | R2 e0/0 | `ospf` | Lab 2.2 | Les Hello OSPF vers 224.0.0.5 (protocole IP 89), en avant-première du chapitre 8 |
| W5 | R1 e0/2 (VRF MGMT) | `icmp` | `ping vrf MGMT 10.255.255.2 source lo99` | Des paquets 10.255.255.1 → 10.255.255.2 identiques à ceux que l'on verrait sur e0/0 pour les Lo0 globales : sur le fil, **rien** ne distingue une VRF (VRF-lite n'étiquette pas) |
| W6 | R1 e0/0 | `icmpv6.type == 135 \|\| icmpv6.type == 136` | ping IPv6 après `clear ipv6 neighbors` | Neighbor Solicitation vers l'adresse multicast sollicitée `ff02::1:ffxx:xxxx` et Neighbor Advertisement : l'équivalent d'ARP, pour résoudre le next-hop link-local FE80::2 |

> **Procédure.** Pour W3, capture **avant** de lancer le traceroute et limite à `ip.dst == 172.16.99.99` : la boucle génère beaucoup de paquets. Pour W2, deux captures (une par source) ou la colonne `ip.src` triée.

## 9. Exercices papier

**E1 — Familles.** Classe RIPv2, EIGRP, OSPF, IS-IS et BGP selon IGP/EGP et selon l'algorithme. Lequel ne tient pas compte de la vitesse des liens ?

**E2 — Plus long préfixe.** Table : 10.0.0.0/8 → A · 10.1.0.0/16 → B · 10.1.1.0/24 → C · 10.1.1.128/25 → D · 0.0.0.0/0 → E. Où partent 10.1.1.200, 10.1.1.5, 10.1.2.1, 10.2.0.1 et 11.0.0.1 ?

**E3 — AD.** Un préfixe est appris par EIGRP interne, par OSPF et par une statique à AD 95. Lequel est installé ? Et si le processus EIGRP s'arrête ?

**E4 — Statiques.** Pour chaque situation, choisis le type de route : a) lien série PPP ; b) next-hop sur Ethernet, avec une autre interface qui pourrait aussi résoudre le next-hop ; c) secours d'une route OSPF ; d) bloc /16 dont on n'utilise que quelques /24 ; e) next-hop IPv6 link-local.

**E5 — Route-map.** Dans une route-map de PBR, que se passe-t-il pour un paquet qui correspond à une ACL dont la ligne est `deny` ? Et pour un paquet qui ne correspond à aucune séquence ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : IGP = RIPv2 (vecteur de distance), EIGRP (vecteur de distance amélioré), OSPF et IS-IS (état de liens). EGP = BGP (vecteur de chemin). C'est RIPv2 qui ne compte que les sauts.
- **E2** : 10.1.1.200 → D · 10.1.1.5 → C · 10.1.2.1 → B · 10.2.0.1 → A · 11.0.0.1 → E.
- **E3** : EIGRP interne (90) gagne. Si EIGRP s'arrête, la statique (95) passe devant OSPF (110).
- **E4** : a) directement attachée · b) complète · c) flottante (AD > 110) · d) Null0 sur le bloc, plus des routes spécifiques · e) complète (interface + link-local), obligatoire.
- **E5** : un `deny` dans l'ACL signifie « ne correspond pas » : le paquet passe à la séquence suivante, puis, faute de correspondance, il est routé **normalement** (RIB). Une séquence `route-map … deny` qui correspond renvoie aussi au routage normal. Le PBR ne jette jamais de trafic par lui-même.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2** (OSPF, statiques flottantes, ECMP, PBR, VRF).

```bash
python3 scripts/lab.py push  part03-routing/ch06-routing-essentials solutions
python3 scripts/lab.py break part03-routing/ch06-routing-essentials T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Le trafic voix ne passe plus par R3, alors que la route-map est bien appliquée et que ses compteurs augmentent. » | ⭐⭐ |
| **T2** | « Le PBR voix est configuré sur R2, mais il n'a strictement aucun effet. » | ⭐ |
| **T3** | « Le ping de gestion `ping vrf MGMT 10.255.255.2` depuis R1 échoue depuis une "petite modification" sur R2. » | ⭐ |
| **T4** | « Un traceroute depuis R3 vers le LAN DATA de R1 (172.16.10.1) fait un détour par R4. » | ⭐ |
| **T5** | « Le trafic Internet de R1 passe par le lien de secours, alors que le lien principal fonctionne. » | ⭐⭐ |
| **T6** | « Le LAN DATA de R1 est injoignable depuis tout le réseau. Le LAN VOICE fonctionne. OSPF semble pourtant correct. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : le next-hop est devenu `10.2.3.33`, une adresse qui n'existe pas. PBR ne peut pas l'utiliser et retombe sur la RIB : la route-map correspond, mais n'agit pas. Correction : `set ip next-hop 10.2.3.3 10.2.4.4`.
- **T2** : `ip policy` a été déplacé sur e0/3. PBR agit sur le trafic **entrant**, et la voix entre par e0/0. Correction : remettre la policy sur e0/0.
- **T3** : `vrf forwarding` a été retapé sur e0/2, ce qui **efface l'adresse IP**. Correction : `ip address 10.1.2.2 255.255.255.0` sur e0/2.
- **T4** : une statique `172.16.10.0/24 → 10.3.4.4` (AD 1) sur R3 l'emporte sur OSPF. Correction : la supprimer.
- **T5** : une statique `198.51.100.0/24 → Ethernet0/1 10.1.102.2` (AD 1) sur R1 bat les routes OSPF. Correction : la supprimer, ou lui donner une AD de secours.
- **T6** : une statique `172.16.10.0/24 → Null0` (AD 1) sur R2 bat la route OSPF du même préfixe. C'est un « trou noir » volontaire mal placé. Correction : la supprimer ; le /16 vers Null0 suffit.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch06-routing-essentials
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 6` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Quels sont les trois critères de sélection, dans l'ordre ?
2. Quelle AD a une statique vers une interface ? vers un next-hop ?
3. Pourquoi une statique récursive ne peut-elle pas résoudre son next-hop par la route par défaut ?
4. Quel est l'avantage d'une statique complète ?
5. Que montre `show ip route` pour une route flottante en service ?
6. Pourquoi Null0 évite-t-il les boucles ?
7. Quand une statique IPv6 doit-elle obligatoirement être complète ?
8. Pourquoi le PBR complique-t-il le dépannage ?
9. Une VRF isole-t-elle IPv4, IPv6 ou les deux ?
10. Que se passe-t-il quand on applique `vrf forwarding` à une interface déjà adressée ?

<details>
<summary>✅ Réponses</summary>

1. Plus long préfixe, puis AD, puis métrique.
2. 0 et 1.
3. C'est une règle d'IOS. Elle évite qu'une route s'appuie sur une route par défaut qui pourrait pointer vers… elle-même.
4. Pas de récursion vers une mauvaise interface, pas d'ARP pour chaque destination, et la route est retirée si l'interface tombe.
5. Avec un next-hop, la vue globale affiche `[210/0]`. Pour une route vers une interface seule (« directly connected »), l'AD n'apparaît pas : `show ip route <réseau>` la donne (*distance 210*).
6. Les destinations non attribuées du bloc correspondent au résumé vers Null0 au lieu de la route par défaut : elles sont jetées au lieu de rebondir.
7. Quand le next-hop est une adresse link-local.
8. La décision n'apparaît pas dans la RIB : `show ip route` montre un chemin, et le trafic en prend un autre.
9. Les deux (`vrf definition` multiprotocole, avec `address-family ipv4` et/ou `ipv6`).
10. L'adresse IP (et IPv6) est supprimée : il faut la reconfigurer.
</details>

**Checklist** — je sais :

- [ ] appliquer plus long préfixe, puis AD, puis métrique, sur un exemple ;
- [ ] configurer et choisir chaque type de statique, IPv6 comprise ;
- [ ] expliquer pourquoi une statique ne voit pas une panne distante ;
- [ ] configurer et vérifier ECMP, PBR et une VRF.

## 13. Pour aller plus loin

- Le partage de charge **inégal** n'existe qu'avec EIGRP (`variance`) : c'est au chapitre 7.
- ➡️ [Chapitre 7 — EIGRP](../ch07-eigrp/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. Deux items du blueprint sont « configure and verify » : PBR (3.2.d) et VRF (2.2). Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch06-routing-essentials solutions` (OSPF, PBR voix, VRF MGMT en place).

**Contexte.** NetCorp ajoute une règle de routage par politique et un second réseau virtuel. Rien de ce qui fonctionne aujourd'hui ne doit changer : la voix continue de passer par R3, les données suivent la RIB.

**Exigences**

1. Sur R2 : le trafic du LAN DATA (172.16.10.0/24) **à destination de 203.0.113.0/24 uniquement** doit passer par R3 (10.2.3.3). Le trafic DATA vers toute autre destination suit la RIB. La politique voix existante reste en place et doit continuer de fonctionner.
2. Sur R2 : les paquets **émis par R2 lui-même** depuis sa Loopback0 vers 198.51.100.0/24 doivent passer par R3. Le trafic de R2 vers toute autre destination n'est pas concerné.
3. VRF **GUEST** sur R2 et R4 : sous-interfaces 802.1Q (VLAN 40) sur le lien R2 e1/0 ↔ R4 e0/0, adressées 192.168.24.2/24 et 192.168.24.4/24 ; loopbacks Lo40 192.168.40.2/32 (R2) et 192.168.40.4/32 (R4) dans la VRF ; routes statiques dans la VRF pour que `ping vrf GUEST 192.168.40.4 source Lo40` réussisse depuis R2. La table globale ne doit contenir **aucun** préfixe 192.168.x.
4. Vérifications à produire (notées dans ton carnet) : un `traceroute` prouvant l'exigence 1, un prouvant qu'une autre destination DATA suit la RIB, `show ip policy`, `show ip route vrf GUEST`.

**Contraintes**

- C1 : une seule route-map appliquée sur R2 e0/0 (IOS n'en accepte qu'une par interface) : étends l'existante.
- C2 : aucune route statique dans la table globale, aucune modification d'OSPF.
- C3 : les sous-interfaces doivent être créées **dans la VRF avant** d'être adressées.

**Grille (10 points)** : exigence 1 sans casser la voix (3) · exigence 2 (2) · VRF GUEST isolée et fonctionnelle (3) · vérifications présentées (1) · aucune régression (`check --level 2` toujours vert) (1).

```bash
python3 scripts/lab.py check part03-routing/ch06-routing-essentials --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R2 — exigence 1 : une nouvelle séquence dans la route-map existante
ip access-list extended ACL-DATA-TO-113
 permit ip 172.16.10.0 0.0.0.255 203.0.113.0 0.0.0.255
route-map PBR-VOICE permit 20
 match ip address ACL-DATA-TO-113
 set ip next-hop 10.2.3.3
! (la séquence 10 — voix — reste ; pas de séquence « deny » finale nécessaire : ce qui ne correspond pas suit la RIB)

! R2 — exigence 2 : trafic local
ip access-list extended ACL-LOCAL-R3
 permit ip host 10.255.255.2 198.51.100.0 0.0.0.255
route-map PBR-LOCAL permit 10
 match ip address ACL-LOCAL-R3
 set ip next-hop 10.2.3.3
ip local policy route-map PBR-LOCAL

! R2 — exigence 3
vrf definition GUEST
 address-family ipv4
 exit-address-family
interface Ethernet1/0.40
 encapsulation dot1Q 40
 vrf forwarding GUEST
 ip address 192.168.24.2 255.255.255.0
interface Loopback40
 vrf forwarding GUEST
 ip address 192.168.40.2 255.255.255.255
ip route vrf GUEST 192.168.40.4 255.255.255.255 192.168.24.4
! R4 : symétrique (Ethernet0/0.40, Lo40 192.168.40.4, ip route vrf GUEST 192.168.40.2/32 → 192.168.24.2)
```

- **Exigence 1** : le piège est la nouvelle ACL ; `permit ip 172.16.10.0 0.0.0.255 any` enverrait **tout** DATA vers R3 et le `check` le détecte (DATA → 198.51.100.1 doit passer par R4). Tester : `traceroute 203.0.113.1 source lo1` (R3 au saut 2) et `traceroute 198.51.100.1 source lo1` (R4 au saut 2) depuis R1.
- **Exigence 2** : `ping 198.51.100.1 source lo0` depuis R2 passe par R3 (`debug ip policy` le montre : « policy match », « policy routed »), `ping 203.0.113.1 source lo0` suit la RIB. `show ip policy` affiche une ligne `local` en plus de `Ethernet0/0`.
- **Exigence 3** : la sous-interface 802.1Q sur un routeur, c'est le chapitre 1 ; l'interface physique e1/0 reste dans la table globale avec son adresse 10.2.4.2 — une seule interface physique, deux tables de routage. `show ip route` (global) ne doit montrer aucun 192.168.x : si c'est le cas, une interface a été adressée **avant** `vrf forwarding` (C3).
- Régression : après les ajouts, `check --level 2` doit rester entièrement vert ; c'est la définition de « sans casser ce qui marche ».
</details>
