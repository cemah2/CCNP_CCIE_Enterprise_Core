# Chapitre 16 — Overlay Tunnels

| | |
|---|---|
| 📖 **Livre** | Chapitre 16 « Overlay Tunnels » (p. 466-509) |
| 🎯 **Blueprint ENCOR v1.2** | 2.2 « Configure and verify data path virtualization technologies : VRF, **GRE and IPsec tunneling** » · 2.3 « Describe network virtualization concepts : **LISP, VXLAN** » |
| 🏷️ **Tags** | 🎯 GRE, IPsec (configuration) · 🎯 LISP, VXLAN (description seulement) |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 4 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 4 routeurs IOL ≈ 2 Go de RAM |
| ✅ **Prérequis** | Chapitres 6 (routage statique) et 8 (OSPF) |

> Le livre ne configure ni LISP ni VXLAN, et le blueprint demande seulement de les **décrire** : ils sont traités ici en schémas et en exercices (§4.5, §4.6, Ex. E5 à E7). Ils reviennent en pratique avec SD-Access au chapitre 23.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Configurer un tunnel GRE, y faire tourner OSPF, et maîtriser MTU, keepalive et TTL.
- Reconnaître et corriger le routage récursif.
- Expliquer IPsec : AH et ESP, modes transport et tunnel, algorithmes, transform sets, IKEv1 (main, aggressive, quick mode) et IKEv2.
- Chiffrer un tunnel GRE (profil IPsec ou crypto map) et monter une VTI.
- Comparer les solutions VPN (site à site, DMVPN, GET VPN, FlexVPN, accès distant).
- Décrire LISP (EID, RLOC, ITR/ETR, MS/MR, PITR/PETR) et VXLAN (VNI, VTEP, plans de contrôle).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Generic Routing Encapsulation (GRE) Tunnels · Configuration · Example | 469-474 | Lab 1.2, 1.3, 1.5 · Ticket T1 |
| Problems with Overlay Networks: Recursive Routing | 474-475 | Lab 1.4 · Ticket T2 |
| IPsec Fundamentals · Authentication Header · ESP | 475-478 | §4.2 · Ex. E2 |
| Transform Sets | 478-480 | Lab 2.1 · Ticket T4 |
| Internet Key Exchange · IKEv1 · IKEv2 | 480-484 | Lab 2.1 · **Lab 2.4 (IKEv2)** · §4.3 · Ex. E3 · Tickets T3, T6 |
| IPsec VPNs (site à site, DMVPN, GET VPN, FlexVPN, accès distant) | 484-487 | Défi D4 · Ex. E4 |
| Site-to-Site GRE over IPsec (crypto map, profil IPsec) | 487-493 | Lab 2.1, 2.2 |
| Site-to-Site VTI over IPsec | 493-495 | Lab 2.3 · Ticket T5 |
| Cisco LISP (architecture, plans de contrôle et de données, opérations, PETR, PITR) | 495-504 | §4.5 · Ex. E5, E6 |
| Virtual Extensible LAN (VXLAN) | 504-507 | §4.6 · Ex. E7 |

## 3. La topologie

![Topologie du chapitre 16](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| R1 | siège | Lo1 172.16.10.1/24 · e0/0 100.64.1.1/30 · Tunnel12 172.31.12.1 · Tunnel14 172.31.14.1 |
| R2 | agence 1 | Lo1 172.17.10.1/24 · e0/0 100.64.2.2/30 · Tunnel12 172.31.12.2 |
| R4 | agence 2 | Lo1 172.18.10.1/24 · e0/0 100.64.4.4/30 · Tunnel14 172.31.14.4 |
| R3 | FAI / Internet | 100.64.x.1 vers chaque site · Lo1 198.51.100.1 · **aucune route vers les réseaux privés** |

**État de départ** : underlay en place (adresses publiques, route par défaut de chaque site vers R3) ; ni tunnel, ni IGP, ni IPsec.

```bash
python3 scripts/lab.py build part05-overlay/ch16-overlay-tunnels --start
```

## 4. Les concepts en schémas

### 4.1 Encapsulations comparées

```mermaid
flowchart TB
    subgraph G["GRE"]
        g1["IP externe<br/>(100.64.1.1 → 100.64.2.2)"] --- g2["GRE (4 o)"] --- g3["IP d'origine<br/>(172.16.10.1 → 172.17.10.1)"] --- g4["Données"]
    end
    subgraph T["GRE over IPsec — mode transport"]
        t1["IP externe"] --- t2["ESP"] --- t3["GRE"] --- t4["IP d'origine"] --- t5["Données"] --- t6["ESP trailer + ICV"]
    end
    subgraph V["VTI — IPsec mode tunnel"]
        v1["IP externe"] --- v2["ESP"] --- v4["IP d'origine"] --- v5["Données"] --- v6["ESP trailer + ICV"]
    end
```

Surcoût de GRE : 24 octets au minimum (20 d'en-tête IP + 4 de GRE) → `ip mtu 1400` sur le tunnel laisse de la marge pour IPsec.

### 4.2 IPsec en un tableau

| Service | Mécanismes |
|---|---|
| Authentification des pairs | clé prépartagée (PSK), certificats (RSA) |
| Confidentialité | DES, 3DES (à éviter), **AES** 128/192/256 |
| Intégrité | HMAC-MD5 (à éviter), **HMAC-SHA** |
| Échange de clés | Diffie-Hellman : groupes 1, 2, 5 à éviter → **14 et plus** |
| Anti-rejeu | numéros de séquence |

| En-tête | Protocole IP | Chiffre ? | Traverse le NAT ? |
|---|---|---|---|
| AH | 51 | non (intégrité + authentification) | non |
| ESP | 50 | oui | oui (NAT-T) |

Depuis IOS XE 17.11.1, les algorithmes faibles (DES, 3DES, MD5, RSA < 2 048 bits) sont refusés par défaut.

### 4.3 IKEv1 et IKEv2

```mermaid
sequenceDiagram
    participant I as Initiateur
    participant R as Répondeur
    Note over I,R: IKEv1 phase 1 — main mode (6 messages, identités protégées)
    I->>R: MM1 propositions (chiffrement, hachage, DH, authentification, durée)
    R->>I: MM2 proposition retenue
    I->>R: MM3 échange DH
    R->>I: MM4 échange DH
    I->>R: MM5 authentification (chiffrée)
    R->>I: MM6 authentification (chiffrée)
    Note over I,R: IKEv1 phase 2 — quick mode (3 messages) → 2 SA IPsec unidirectionnelles
    I->>R: QM1
    R->>I: QM2
    I->>R: QM3
    Note over I,R: IKEv2 : IKE_SA_INIT (2) + IKE_AUTH (2) = 4 messages, SA enfant comprise
```

Aggressive mode : 3 messages au lieu de 6, mais identités exposées. Durée de vie IKE par défaut : 24 h — seul paramètre qui peut différer (le plus court l'emporte). ISAKMP : UDP 500.

### 4.4 Crypto map ou profil IPsec ?

| | Crypto map | Profil IPsec (`tunnel protection`) |
|---|---|---|
| Où ? | interface physique de sortie | interface tunnel |
| Trafic protégé | défini par une ACL crypto (`permit gre host A host B`) | tout ce qui sort du tunnel |
| Inconvénients | ACL souvent fausses, TCAM, pas de MPLS, configuration lourde | — |
| Recommandé | non (mais encore très répandu) | **oui** |

Les deux méthodes sont compatibles entre elles d'un pair à l'autre.

### 4.5 LISP : séparer identité et localisation

```mermaid
sequenceDiagram
    participant H1 as Hôte EID 10.1.1.1
    participant ITR as ITR (site 1)
    participant MSMR as Map Server / Map Resolver
    participant ETR as ETR (site 2, RLOC 100.64.2.2)
    participant H2 as Hôte EID 10.1.2.2
    ETR->>MSMR: Map-Register 10.1.2.0/24 → 100.64.2.2
    MSMR->>ETR: Map-Notify (UDP 4342)
    H1->>ITR: paquet vers 10.1.2.2
    ITR->>MSMR: Map-Request (UDP 4342)
    MSMR->>ETR: Map-Request relayée
    ETR->>ITR: Map-Reply 10.1.2.2 → 100.64.2.2
    ITR->>ETR: données encapsulées (UDP 4341)
    ETR->>H2: paquet d'origine
```

PETR : sortie vers les sites non LISP (après une *negative map reply*) · PITR : entrée depuis les sites non LISP · Instance ID (24 bits) pour la segmentation.

### 4.6 VXLAN

```mermaid
flowchart LR
    A["Trame Ethernet d'origine"] --> B["En-tête VXLAN<br/>VNI 24 bits (16 M segments)"]
    B --> C["UDP 4789<br/>(8472 sur d'anciens Linux)"]
    C --> D["IP externe : VTEP → VTEP"]
    D --> E["Underlay L3"]
```

VXLAN = plan de données seulement (MAC dans IP/UDP). Plans de contrôle chez Cisco : multicast, unicast statique, **MP-BGP EVPN** (datacenter), **LISP** (campus, SD-Access).

## 5. Lab niveau 1 — guidé

### Lab 1.1 — L'underlay (📖 GRE Tunnels)

1. Sur R1 : `ping 100.64.2.2`, puis `ping 172.17.10.1 source Loopback1` et `traceroute 172.17.10.1 source Loopback1`. Où le trafic s'arrête-t-il, et pourquoi ?

### Lab 1.2 — Un tunnel GRE (📖 GRE Tunnel Configuration)

```
interface Tunnel12
 ip address 172.31.12.1 255.255.255.0
 ip mtu 1400
 tunnel source Ethernet0/0
 tunnel destination 100.64.2.2
```

1. Configure R1 **seulement**, puis `show interfaces Tunnel12` : le tunnel est-il up/up alors que R2 n'a rien ? Pourquoi ?
2. Ajoute `keepalive 5 3`. Que se passe-t-il au bout de 15 s ? Configure ensuite l'autre extrémité sur R2 (avec `keepalive 5 3` aussi).
3. Repère dans `show interfaces Tunnel12` : source, destination, *Tunnel protocol/transport*, keepalive, MTU.

### Lab 1.3 — OSPF dans le tunnel (📖 GRE Configuration Example)

1. Sur R1 et R2 : OSPF sur le LAN (Lo1, passive) et sur le réseau du tunnel. **Pas** sur les interfaces Internet.
2. `show ip ospf neighbor`, `show ip route ospf` : par où passe 172.17.10.0/24 ?
3. `traceroute 172.17.10.1 source Loopback1` : combien de sauts ? Où sont passés les routeurs de l'underlay ? Que devient le TTL d'origine ?

### Lab 1.4 — Routage récursif (📖 Recursive Routing)

1. Ajoute par erreur l'interface Internet dans OSPF sur R1 et R2 (`network 100.64.1.0 0.0.0.3 area 0`, `network 100.64.2.0 0.0.0.3 area 0`).
2. Observe les journaux (`%ADJ-5-PARENT`, `%TUN-5-RECURDOWN`) et l'état du tunnel pendant une minute. Explique la boucle.
3. Corrige. Quelle règle de conception en retenir ?

### Lab 1.5 — MTU (📖 GRE Tunnel Configuration, étape 7)

1. `ping 172.17.10.1 source Loopback1 size 1400 df-bit` puis `size 1401 df-bit`. Résultats ?
2. Pourquoi est-il préférable que le routeur connaisse la MTU du tunnel plutôt que de fragmenter après encapsulation ?

Validation : `python3 scripts/lab.py check part05-overlay/ch16-overlay-tunnels --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — GRE over IPsec avec un profil (📖 Site-to-Site GRE over IPsec)

Sur R1 et R2 :

```
crypto isakmp policy 10
 encryption aes 256
 hash sha256
 authentication pre-share
 group 14
crypto isakmp key NETCORP-VPN address <IP publique du pair>
crypto ipsec transform-set TS-TRANSPORT esp-aes 256 esp-sha256-hmac
 mode transport
crypto ipsec profile PROF-GRE
 set transform-set TS-TRANSPORT
interface Tunnel12
 tunnel protection ipsec profile PROF-GRE
```

1. `show crypto isakmp sa` : état ? Que signifie QM_IDLE ?
2. `show crypto ipsec sa` : compteurs *encaps/encrypt/decaps/decrypt*, SPI entrant et sortant, mode négocié.
3. Pourquoi le mode transport suffit-il ici ?
4. Retire `keepalive` du tunnel si tu l'avais mis : avec IPsec, quel mécanisme détecte la perte du pair ?

### Lab 2.2 — La même chose avec une crypto map (📖 crypto maps)

1. Sur R2, retire `tunnel protection` et protège le tunnel par une crypto map : ACL `permit gre host 100.64.2.2 host 100.64.1.1`, `crypto map VPN 10 ipsec-isakmp` (`match address`, `set peer`, `set transform-set`), appliquée sur **e0/0**.
2. Le tunnel remonte-t-il avec R1, resté en profil ? Pourquoi les deux méthodes sont-elles compatibles ?
3. Reviens au profil sur R2.

### Lab 2.3 — VTI vers l'agence 2 (📖 Site-to-Site VTI over IPsec)

1. Sur R1 et R4 : transform set `TS-TUNNEL` (`mode tunnel`), profil `PROF-VTI`, puis `interface Tunnel14` avec `tunnel mode ipsec ipv4` et `tunnel protection ipsec profile PROF-VTI`. OSPF sur 172.31.14.0/24.
2. `show interfaces Tunnel14 | include protocol` : *IPSEC/IP*. Quelle différence d'encapsulation avec Tunnel12 (§4.1) ?
3. Siège → agence 2 : `ping 172.18.10.1 source Loopback1`. Agence 1 → agence 2 passe-t-elle par le siège ?

### Lab 2.4 — Le même VTI en IKEv2 (📖 IKEv2)

> IKEv2 est la version que l'on déploie aujourd'hui (FlexVPN, SD-WAN). Expérience sur **Tunnel14** (R1 ↔ R4), à défaire à la fin pour retrouver la solution du chapitre (IKEv1), ou à garder si tu préfères : le `check` accepte les deux.

Sur R1 et R4 (exemple pour R1 ; R4 symétrique avec l'adresse 100.64.1.1 du pair) :
```
crypto ikev2 proposal PROP-AES256
 encryption aes-cbc-256
 integrity sha256
 group 14
crypto ikev2 policy POL-NETCORP
 proposal PROP-AES256
crypto ikev2 keyring KR-NETCORP
 peer R4
  address 100.64.4.4
  pre-shared-key NETCORP-VPN
crypto ikev2 profile IKEV2-PROF
 match identity remote address 100.64.4.4 255.255.255.255
 authentication remote pre-share
 authentication local pre-share
 keyring local KR-NETCORP
crypto ipsec profile PROF-VTI
 set ikev2-profile IKEV2-PROF
```
1. `clear crypto session`, puis `show crypto ikev2 sa` : état *READY*, et les algorithmes négociés (`show crypto ikev2 sa detailed`). `show crypto isakmp sa` est-il encore pertinent pour ce tunnel ?
2. Compare le nombre de messages IKE pour monter la session (W2 contre W5) : 9 en IKEv1 (6 + 3), combien en IKEv2 ?
3. ❓ Quelles sont, d'après le livre, les trois raisons de préférer IKEv2 ? Lequel des deux permet l'authentification **asymétrique** (pre-share d'un côté, certificat de l'autre) ?
4. Retour arrière éventuel : `no set ikev2-profile IKEV2-PROF` dans `PROF-VTI` (le profil retombe sur ISAKMP/IKEv1), `clear crypto session`.

<details>
<summary>✅ Réponses</summary>

1. *READY* avec la *Local/Remote* spi ; `show crypto isakmp sa` ne montre plus rien pour ce pair (ISAKMP = IKEv1). Les SA IPsec, elles, se lisent toujours dans `show crypto ipsec sa`.
2. **4** messages (IKE_SA_INIT ×2, IKE_AUTH ×2), la première Child SA étant créée dans IKE_AUTH. Les Child SA suivantes : 2 messages (CREATE_CHILD_SA).
3. Moins de messages (plus rapide), NAT-T et détection de pair mort intégrés (DPD), authentification asymétrique et EAP, résistance aux dénis de service (cookies). L'asymétrie n'existe qu'en IKEv2 (`authentication remote` et `authentication local` séparés).
</details>

Validation : `python3 scripts/lab.py check part05-overlay/ch16-overlay-tunnels --level 2`

## 7. Niveau 3 — défis

**D1 — Source sur loopback.** Pourquoi utiliser une loopback comme source de tunnel sur un routeur à deux accès Internet ? Que faudrait-il ajouter dans ce lab pour que ça marche ?

**D2 — Compter les messages.** Combien de messages faut-il pour monter une première SA IPsec avec IKEv1 main mode ? Aggressive mode ? IKEv2 ? Et pour une SA IPsec supplémentaire ?

**D3 — Agence 1 ↔ agence 2 en direct.** Avec 2 agences, deux tunnels suffisent. Combien en faudrait-il pour 50 agences en maillage complet ? Quelle solution du livre répond à ce problème ?

**D4 — Choisir une solution VPN.** a) 300 agences, trafic agence-agence fréquent ; b) partenaire équipé d'un pare-feu d'un autre constructeur ; c) chiffrement sur un WAN MPLS privé en conservant multicast et QoS ; d) télétravailleurs.

<details>
<summary>✅ Pistes</summary>

- **D1** : la loopback reste joignable si l'un des accès tombe. Il faut que la loopback soit annoncée (ou routée en statique) **dans l'underlay**, vers chaque FAI — et surtout pas dans l'IGP de l'overlay (routage récursif).
- **D2** : 6 + 3 = 9 ; 3 + 3 = 6 ; 4. SA supplémentaire : 3 (quick mode) contre 2 (CREATE_CHILD_SA).
- **D3** : n(n−1)/2 = 1 225 tunnels pour 50 sites. DMVPN (mGRE + IPsec + NHRP) crée les tunnels agence-agence à la demande ; FlexVPN aussi.
- **D4** : a) DMVPN ou FlexVPN ; b) VPN IPsec site à site standard (multi-constructeur) ; c) GET VPN ; d) VPN d'accès distant (client logiciel ou SSL).
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R3 e0/0, Lab 1.3 | `gre` ; colonnes `ip.ttl` (externe) et `ip.ttl` du paquet interne | ping/traceroute dans le tunnel | GRE (proto 47) : IP externe 100.64.1.1 → 100.64.2.2 (TTL 255), en-tête GRE (*Protocol Type* 0x0800), puis le paquet OSPF (224.0.0.5) ou ICMP d'origine **lisible**, avec son propre TTL |
| W2 | R3 e0/0 | `isakmp` ; colonne `isakmp.exchangetype` | `clear crypto session` sur R1 | ISAKMP UDP 500 : **6** messages *Identity Protection (Main Mode)* puis **3** *Quick Mode* ; à partir du 5e message, le contenu est chiffré |
| W3 | R3 e0/0, Lab 2.1 | `esp` ; colonne `esp.spi` | ping dans Tunnel12 | ESP (proto 50) : SPI (à comparer avec `show crypto ipsec sa`), numéro de séquence croissant, contenu illisible. Plus aucun `gre` visible |
| W4 | R3 e0/2, Lab 2.3 | `esp` + colonne `frame.len` | ping 100 octets vers l'agence 2 | ESP vers R4 : comparer la taille d'un même ping avec W3 (mode tunnel sans GRE : 4 octets de GRE en moins, 20 d'IP externe en plus par rapport au transport) |
| W5 | R3 e0/2, Lab 2.4 | `isakmp` (IKEv2 utilise aussi le dissecteur isakmp) ; `isakmp.version == 0x20` | `clear crypto session` sur R1 | IKEv2 : **IKE_SA_INIT** (2 messages, en clair : propositions, KE, nonces) puis **IKE_AUTH** (2 messages chiffrés) : 4 au total |
| W6 | R3 e0/0 pendant le Lab 1.4 | `gre` + colonne `ip.dst` | routage récursif | Des paquets GRE **dont le paquet interne est lui-même du GRE** vers 100.64.2.2 : la boucle d'encapsulation, juste avant `%TUN-5-RECURDOWN` |

> **Procédure.** Le FAI (R3) voit tout l'underlay : c'est le meilleur point de capture pour comparer GRE clair, GRE over IPsec et VTI. Pour déchiffrer l'ESP dans Wireshark (pédagogique), les clés se lisent avec `show crypto ipsec sa detail` sur certaines images ; sinon, contente-toi des SPI et des tailles.

## 9. Exercices papier

**E1 — Surcoût.** Un paquet de 1 400 octets traverse un tunnel GRE. Taille sur l'underlay ? Avec ESP en plus, que faut-il ajouter (approximativement) ?

**E2 — AH ou ESP.** Quel en-tête : a) chiffre ; b) protège aussi l'en-tête IP externe ; c) protocole 50 ; d) traverse un NAT ; e) recommandé ?

**E3 — IKEv1.** Quels paramètres une proposition de phase 1 contient-elle ? Lequel peut différer entre les pairs ? Que produit la phase 2, et à quoi sert PFS ?

**E4 — Solutions VPN.** Associe : multi-constructeur ; mGRE + NHRP ; sans tunnel, en-tête d'origine conservé ; framework IKEv2 unifié ; client sur poste.

**E5 — Vocabulaire LISP.** Définis EID, RLOC, ITR, ETR, xTR, MS, MR, PITR, PETR. Quel rôle LISP joue-t-il dans SD-Access ?

**E6 — Ports et messages LISP.** Port du plan de données ? Des messages de contrôle ? Qui répond à une Map-Request par défaut ? Comment l'ETR peut-il déléguer cette réponse au Map Server ?

**E7 — VXLAN.** Taille du VNI et nombre de segments ? Port UDP officiel ? Rôle d'un VTEP et de ses deux interfaces ? Pourquoi VXLAN plutôt que des VLAN dans un datacenter virtualisé ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 1 400 + 24 = 1 424 octets. ESP ajoute un en-tête, un IV, un bourrage et un ICV (plusieurs dizaines d'octets) — d'où `ip mtu 1400` sur le tunnel.
- **E2** : a) ESP ; b) AH ; c) ESP ; d) ESP (avec NAT-T) ; e) ESP.
- **E3** : chiffrement, hachage, méthode d'authentification, groupe DH, durée de vie. La durée de vie peut différer (la plus courte gagne). La phase 2 crée deux SA IPsec unidirectionnelles ; PFS refait un échange DH pour que les nouvelles clés ne dépendent pas des précédentes.
- **E4** : IPsec site à site ; DMVPN ; GET VPN ; FlexVPN ; VPN d'accès distant.
- **E5** : voir §4.5 et le cheatsheet. Dans SD-Access, LISP est le plan de contrôle (le *control plane node* est un MS/MR).
- **E6** : UDP 4341 (données), UDP 4342 (contrôle). L'ETR, par défaut. Avec le bit *proxy map reply* (P) dans son Map-Register.
- **E7** : 24 bits, ≈ 16 millions. UDP 4789. Le VTEP encapsule et désencapsule ; interfaces locales (pont vers les hôtes) et interface IP (côté cœur, identifie le VTEP). VXLAN dépasse la limite des 4 096 VLAN, s'appuie sur un underlay L3 (ECMP, pas de STP) et réduit les tables MAC du cœur.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part05-overlay/ch16-overlay-tunnels solutions
python3 scripts/lab.py break part05-overlay/ch16-overlay-tunnels T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Tunnel12 est up/up des deux côtés, mais aucun voisin OSPF ni trafic. » | ⭐⭐ |
| **T2** | « Tunnel12 tombe et remonte toutes les minutes ; les journaux parlent de *recursive routing*. » | ⭐⭐ |
| **T3** | « Agence 1 coupée : `show crypto isakmp sa` sur R1 ne passe jamais à QM_IDLE vers R2. » | ⭐⭐ |
| **T4** | « Agence 1 : la phase 1 IKE est établie (QM_IDLE), mais aucune SA IPsec n'apparaît. » | ⭐⭐⭐ |
| **T5** | « Agence 2 : plus de voisin OSPF à travers le tunnel ; l'agence 1 fonctionne. » | ⭐⭐ |
| **T6** | « Les deux agences sont coupées en même temps ; l'accès Internet fonctionne partout. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : R2 envoie son tunnel vers 100.64.1.11 au lieu de 100.64.1.1. Sans keepalive, la ligne reste up dès qu'une route (ici la route par défaut) mène à la destination. Correction : `tunnel destination 100.64.1.1`.
- **T2** : les interfaces Internet ont été ajoutées à OSPF : chaque routeur apprend la destination du tunnel **par le tunnel**. Correction : retirer `network 100.64.x.x … area 0` sur R1 et R2.
- **T3** : clé prépartagée différente sur R2 (NETCORP-VPX) : la phase 1 échoue à l'authentification (MM5/MM6). Correction : `crypto isakmp key NETCORP-VPN address 100.64.1.1`.
- **T4** : le transform set de R2 utilise AES 128 au lieu d'AES 256 : la phase 2 (quick mode) n'a pas de proposition commune. Correction : `crypto ipsec transform-set TS-TRANSPORT esp-aes 256 esp-sha256-hmac`.
- **T5** : Tunnel14 de R4 est repassé en GRE (`tunnel mode gre ip`) alors que R1 est en VTI : encapsulations incompatibles. Correction : `tunnel mode ipsec ipv4`.
- **T6** : la politique ISAKMP de R1 est passée en AES 128 : plus aucune proposition de phase 1 commune avec R2 ni R4. Correction : `encryption aes 256` sous `crypto isakmp policy 10`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part05-overlay/ch16-overlay-tunnels
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 16` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Les étapes de configuration d'un tunnel GRE ?
2. Quand un tunnel GRE est-il up/up ? À quoi servent les keepalives ?
3. Qu'est-ce que le routage récursif et comment l'éviter ?
4. Les quatre services d'IPsec ?
5. AH ou ESP : numéros de protocole, différences ?
6. Mode transport ou mode tunnel ?
7. Algorithmes et groupes DH à éviter ?
8. Phases et modes d'IKEv1 ? Nombre de messages ?
9. Échanges d'IKEv2 ?
10. Crypto map ou profil IPsec : différences ?
11. Différence entre GRE over IPsec et VTI ?
12. LISP : quel problème, quels composants, quels ports ?
13. VXLAN : VNI, port, VTEP, plans de contrôle ?

<details>
<summary>✅ Réponses</summary>

1. `interface Tunnel`, `tunnel source`, `tunnel destination`, adresse IP, puis bande passante, keepalive et `ip mtu` en option.
2. Dès qu'une route vers la destination existe. Les keepalives (10 s, 3 essais par défaut) vérifient que l'autre extrémité répond vraiment.
3. Le routeur apprend la destination du tunnel à travers le tunnel lui-même. On n'annonce jamais l'underlay dans l'IGP de l'overlay.
4. Authentification des pairs, confidentialité, intégrité, anti-rejeu.
5. AH = 51 (intégrité, pas de chiffrement, pas de NAT) ; ESP = 50 (chiffrement, intégrité, NAT-T).
6. Transport : seule la charge utile est protégée, l'en-tête d'origine sert au routage. Tunnel : tout le paquet est encapsulé avec un nouvel en-tête.
7. DES, 3DES, MD5 ; groupes DH 1, 2 et 5 (utiliser 14 et plus).
8. Phase 1 : main mode (6) ou aggressive mode (3) → SA ISAKMP bidirectionnelle ; phase 2 : quick mode (3) → 2 SA IPsec unidirectionnelles.
9. IKE_SA_INIT, IKE_AUTH (4 messages au total), puis CREATE_CHILD_SA (2) pour d'autres SA.
10. La crypto map s'applique à l'interface physique avec une ACL crypto ; le profil s'applique au tunnel (`tunnel protection`), plus simple et recommandé.
11. GRE over IPsec ajoute GRE puis ESP (mode transport recommandé) ; la VTI (`tunnel mode ipsec ipv4`) n'a pas d'en-tête GRE (ESP en mode tunnel).
12. La croissance de la table de routage Internet ; EID/RLOC, ITR/ETR, MS/MR, PITR/PETR ; UDP 4341 (données) et 4342 (contrôle).
13. 24 bits ; UDP 4789 ; extrémité qui encapsule/désencapsule ; multicast, unicast statique, MP-BGP EVPN, LISP.
</details>

**Checklist** — je sais :

- [ ] monter un tunnel GRE avec un IGP, et régler MTU et keepalive ;
- [ ] diagnostiquer le routage récursif ;
- [ ] configurer IKEv1, transform set et profil IPsec, et lire les SA ;
- [ ] protéger GRE par crypto map ou par profil, et monter une VTI ;
- [ ] décrire LISP et VXLAN.

## 13. Pour aller plus loin

- La partie VII (chapitre 23) remet LISP et VXLAN en scène dans SD-Access.
- Le chapitre 17 ouvre la partie Wireless (📘 hors v1.2).
- ➡️ [Chapitre 17 — Wireless Signals and Modulation](../../part06-wireless/ch17-wireless-signals/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. Item 2.2 (« configure and verify GRE and IPsec tunneling »). Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part05-overlay/ch16-overlay-tunnels initial` (underlay seul).

**Contexte.** Raccordement de deux agences au siège par Internet, avec des contraintes différentes par agence : l'agence 1 doit transporter de l'OSPF multicast et rester agnostique du protocole (GRE), l'agence 2 n'a besoin que d'IPv4 unicast (VTI). Tout doit être chiffré.

**Exigences**

1. **Tunnel12** (R1 ↔ R2) : GRE, 172.31.12.0/24, MTU IP 1400, source par interface, protégé par IPsec en **mode transport** via un **profil** (IKEv1 : AES-256, SHA-256, DH 14, clé pré-partagée `NetCorp-2026`). Détection de perte du pair par **keepalive GRE 10 s × 3**.
2. **Tunnel14** (R1 ↔ R4) : **VTI** (pas de GRE), 172.31.14.0/24, profil IPsec en mode tunnel, **IKEv2** (proposition AES-CBC-256 / SHA-256 / groupe 14, clé pré-partagée `NetCorp-2026`).
3. OSPF zone 0 sur les LAN (passifs) et les deux tunnels **uniquement**. L'adresse publique ne doit apparaître dans aucune instruction OSPF.
4. L'agence 1 doit joindre l'agence 2 **à travers le siège**.
5. **Prédictions écrites** : (a) `Tunnel protocol/transport` affiché pour chaque tunnel ; (b) le protocole IP visible par le FAI sur chaque lien une fois tout en place ; (c) ce qu'afficherait `show crypto isakmp sa` pour le pair R4.
6. Tests : `ping 172.17.10.1 source Loopback1` et `ping 172.18.10.1 source Loopback1` depuis R1 ; `ping 172.18.10.1 source Loopback1` depuis R2 ; `ping 172.17.10.1 source Loopback1 size 1400 df-bit` réussit, `size 1401` échoue.

**Contraintes**

- C1 : aucune crypto map ; profils uniquement.
- C2 : aucune route statique vers les réseaux privés.
- C3 : aucun protocole de routage autre qu'OSPF dans l'overlay.

**Grille (10 points)** : Tunnel12 GRE + IPsec transport + keepalive (3) · Tunnel14 VTI IKEv2 (3) · OSPF propre, sans récursion (2) · prédictions (1) · tests (1).

```bash
python3 scripts/lab.py check part05-overlay/ch16-overlay-tunnels --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R1 (R2 symétrique pour Tunnel12, R4 symétrique pour Tunnel14)
crypto isakmp policy 10
 encryption aes 256
 hash sha256
 authentication pre-share
 group 14
crypto isakmp key NetCorp-2026 address 100.64.2.2
crypto ipsec transform-set TS-TRANSPORT esp-aes 256 esp-sha256-hmac
 mode transport
crypto ipsec profile PROF-GRE
 set transform-set TS-TRANSPORT
interface Tunnel12
 ip address 172.31.12.1 255.255.255.0
 ip mtu 1400
 keepalive 10 3
 tunnel source Ethernet0/0
 tunnel destination 100.64.2.2
 tunnel protection ipsec profile PROF-GRE
!
crypto ikev2 proposal PROP-AES256
 encryption aes-cbc-256
 integrity sha256
 group 14
crypto ikev2 policy POL-NETCORP
 proposal PROP-AES256
crypto ikev2 keyring KR-NETCORP
 peer R4
  address 100.64.4.4
  pre-shared-key NetCorp-2026
crypto ikev2 profile IKEV2-PROF
 match identity remote address 100.64.4.4 255.255.255.255
 authentication remote pre-share
 authentication local pre-share
 keyring local KR-NETCORP
crypto ipsec transform-set TS-TUNNEL esp-aes 256 esp-sha256-hmac
 mode tunnel
crypto ipsec profile PROF-VTI
 set transform-set TS-TUNNEL
 set ikev2-profile IKEV2-PROF
interface Tunnel14
 ip address 172.31.14.1 255.255.255.0
 ip mtu 1400
 tunnel source Ethernet0/0
 tunnel mode ipsec ipv4
 tunnel destination 100.64.4.4
 tunnel protection ipsec profile PROF-VTI
!
router ospf 1
 router-id 10.255.255.1
 passive-interface Loopback1
 network 172.16.10.0 0.0.0.255 area 0
 network 172.31.12.0 0.0.0.255 area 0
 network 172.31.14.0 0.0.0.255 area 0
```

- **5a** : Tunnel12 → `GRE/IP` (+ ligne *Tunnel protection via IPSec*), Tunnel14 → `IPSEC/IP`.
- **5b** : ESP (protocole 50) sur les deux liens, plus UDP 500 (IKE) au démarrage et lors des renouvellements ; plus aucun GRE (47) en clair.
- **5c** : rien pour R4 : ISAKMP = IKEv1 ; la session IKEv2 se lit dans `show crypto ikev2 sa` (état READY).
- **Exigence 4** : R2 apprend 172.18.10.0/24 par OSPF via R1 (Tunnel12 → Tunnel14) : deux sauts overlay, zéro route statique. `traceroute` depuis R2 : 172.31.12.1 puis 172.31.14.4.
- **Pièges** : clé ISAKMP déclarée pour le mauvais pair ; `keepalive` sur un seul côté (il fonctionne quand même mais l'énoncé demande les deux) ; `mode tunnel` oublié dans `TS-TUNNEL` (une VTI refuse le mode transport) ; `network 100.64.x` dans OSPF (routage récursif, exigence 3 et C2).
</details>
