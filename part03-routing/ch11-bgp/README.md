# Chapitre 11 — BGP

| | |
|---|---|
| 📖 **Livre** | Chapitre 11 « BGP » (p. 244-287) |
| 🎯 **Blueprint ENCOR v1.2** | 3.2.c « Configure and verify **eBGP between directly connected neighbors** (best path selection algorithm and neighbor relationships) » |
| 🏷️ **Tags** | 🎯 eBGP, sessions, annonces · 📘 iBGP, agrégation, MP-BGP (au programme du livre, à la marge du blueprint) |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 6 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 5 routeurs IOL ≈ 2,5 Go de RAM |
| ✅ **Prérequis** | Chapitres 6, 8 et 10 |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Connaître les ASN (publics, privés 16 et 32 bits), les catégories d'attributs et la prévention des boucles par l'AS_PATH.
- Établir des sessions eBGP et iBGP, suivre les états et les messages, lire `summary` et `neighbors`.
- Annoncer des préfixes (`network`, redistribution) et suivre leur parcours dans les trois tables BGP.
- Comprendre pourquoi un AS de transit a besoin d'un maillage iBGP complet et de next-hops joignables.
- Agréger (`aggregate-address`, `summary-only`, `as-set`) et en lire les attributs.
- Transporter IPv6 avec MP-BGP.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Autonomous System Numbers | 246-247 | Ex. E1 |
| Path Attributes | 247 | §4.1 · Ex. E2 |
| Loop Prevention | 247-248 | Lab 2.2 · W3 |
| Address Families · Inter-Router Communication (TCP 179, **multi-hop**, update-source) | 248-249 | Lab 1.1 · Lab 2.5 · **Lab 2.6** · W5 |
| BGP Session Types (iBGP, eBGP) | 249-251 | Lab 1.4, 1.5 · §4.3 · Ex. E4 |
| BGP Messages (OPEN, UPDATE, NOTIFICATION, KEEPALIVE, hold time) | 252 | W1, W2 · Ex. E5 · Défi D2 |
| BGP Neighbor States | 253-255 | Lab 1.1 · **Lab 2.7** · §4.2 · Ex. E3 · Tickets T1, T6 |
| Basic BGP Configuration (étapes, router-id, `no bgp default ipv4-unicast`) | 255-257 | Lab 1.1, 1.2 · Ticket T5 |
| Verification of BGP Sessions | 257-260 | Lab 1.1 |
| Route Advertisement (`network`) | 260-262 | Lab 1.3 · Ticket T4 |
| Receiving and Viewing Routes (Adj-RIB-In, Loc-RIB, Adj-RIB-Out) | 262-265 | Lab 1.6 · **Lab 2.8** (Adj-RIB-In conservée) · §4.4 |
| Route Advertisements from Indirect Sources | 265-268 | Lab 2.4 |
| IPv4 Route Summarization · Aggregate Address | 268-274 | Lab 2.1 · Défi D3 |
| Atomic Aggregate · Route Aggregation with AS_SET | 274-278 | Lab 2.2 |
| Multiprotocol BGP for IPv6 · IPv6 Configuration · IPv6 Summarization | 278-285 | Lab 2.5 · Ex. E6 |

## 3. La topologie

![Topologie du chapitre 11](lab/topology.svg)

| Équipement | AS | Rôle | Adresses |
|---|---|---|---|
| R1 | 65001 | Bordure Internet de NetCorp | Lo1-3 172.16.10/20/30.1/24 · Lo1-2 2001:db8:16:10/20::1/64 · e0/0 10.1.2.1 et 2001:db8:1:2::1 (FE80::1) |
| R2 | 64501 | Bordure du FAI 1 côté NetCorp | e0/0 10.1.2.2 et 2001:db8:1:2::2 (FE80::2) · Lo2 2001:db8:abcd::1/48 |
| R3 | 64501 | Cœur du FAI 1 | 10.2.3.3 · 10.3.4.3 |
| R4 | 64501 | Bordure du FAI 1 côté Internet | 10.3.4.4 · 10.4.5.4 |
| R5 | 64502 | « Internet » | Lo1 198.51.100.1/24 · Lo2 203.0.113.1/24 · statique 192.0.2.0/24 → Null0 |

**État de départ** : adressage complet ; **OSPF déjà en place dans l'AS 64501** (R2, R3, R4, avec les liens eBGP en passive) ; aucune configuration BGP.

```bash
python3 scripts/lab.py build part03-routing/ch11-bgp --start
```

## 4. Les concepts en schémas

### 4.1 Les attributs (PA)

| Catégorie | Reconnu partout ? | Toujours présent ? | Exemples |
|---|---|---|---|
| Well-known mandatory | oui | oui | AS_PATH, NEXT_HOP, ORIGIN |
| Well-known discretionary | oui | non | LOCAL_PREF, ATOMIC_AGGREGATE |
| Optional transitive | non | non, mais transmis d'AS en AS | AGGREGATOR, communautés |
| Optional non-transitive | non | non, pas transmis hors de l'AS voisin | MED |

### 4.2 Les états d'une session

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Idle
    Idle --> Connect : démarrage, TCP vers le port 179
    Connect --> OpenSent : TCP établi, OPEN envoyé
    Connect --> Active : échec TCP
    Active --> OpenSent : TCP établi
    Active --> Connect : nouvel échec
    OpenSent --> OpenConfirm : OPEN reçu et valide (version, AS, RID, adresse, sécurité)
    OpenSent --> Idle : erreur → NOTIFICATION
    OpenConfirm --> Established : KEEPALIVE reçu
    Established --> Idle : hold time expiré, erreur
```

Une session qui reste en **Active** signifie presque toujours que TCP n'aboutit pas (adresse, route, ACL, mot de passe…).

### 4.3 eBGP et iBGP

| | eBGP | iBGP |
|---|---|---|
| Voisin | autre AS | même AS |
| TTL par défaut | 1 (voisin direct) | 255 (multi-hop) |
| NEXT_HOP | remplacé par l'adresse source de la session | **conservé** (doit être joignable dans l'AS) |
| AS_PATH | AS local ajouté en tête | inchangé |
| AD | 20 | 200 |
| Ré-annonce | vers tous les voisins | une route iBGP n'est pas ré-annoncée à un autre voisin iBGP → **maillage complet** |

### 4.4 Le parcours d'une route

```mermaid
flowchart LR
    A["Voisin"] --> B["Adj-RIB-In<br/>(brut)"]
    B --> C["Politique entrante"]
    C --> D["Loc-RIB<br/>show bgp ipv4 unicast"]
    N["network / redistribute<br/>(route présente dans la RIB)"] --> D
    D --> E{"Next-hop joignable<br/>et route valide ?"}
    E -- oui --> F["Meilleur chemin (>)"]
    F --> G["RIB<br/>show ip route bgp"]
    F --> H["Politique sortante"]
    H --> I["Adj-RIB-Out<br/>… advertised-routes"]
    I --> J["Voisins"]
```

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Première session eBGP (📖 Basic BGP Configuration, Verification, Neighbor States)

R1 désactive l'activation automatique de la famille IPv4 ; R2 garde le comportement par défaut :

```
R1(config)# router bgp 65001
R1(config-router)# bgp router-id 10.255.255.1
R1(config-router)# no bgp default ipv4-unicast
R1(config-router)# neighbor 10.1.2.2 remote-as 64501
R1(config-router)# address-family ipv4
R1(config-router-af)# neighbor 10.1.2.2 activate

R2(config)# router bgp 64501
R2(config-router)# bgp router-id 10.255.255.2
R2(config-router)# neighbor 10.1.2.1 remote-as 65001
```

1. Juste après avoir configuré R1 seul, `show bgp ipv4 unicast summary` : quel état ? Pourquoi ?
2. Une fois les deux côtés configurés : lis chaque colonne du `summary` (V, AS, MsgRcvd, MsgSent, TblVer, Up/Down, State/PfxRcd).
3. `show tcp brief` sur R1 et R2 : lequel a ouvert la connexion TCP ? Comment le sais-tu ?
4. `show bgp ipv4 unicast neighbors 10.1.2.2` : hold time et keepalive ? Capacités négociées ? Compteurs de messages (Opens, Keepalives, Updates) ?

### Lab 1.2 — Deuxième session eBGP

Configure R4 (AS 64501) ↔ R5 (AS 64502), avec `bgp router-id 10.255.255.n`.

### Lab 1.3 — Annoncer des réseaux (📖 Route Advertisement)

1. Sur R1, sous `address-family ipv4` : `network 172.16.10.0 mask 255.255.255.0` (idem pour .20 et .30). Sur R5 : `network 198.51.100.0 mask 255.255.255.0`.
2. `show bgp ipv4 unicast` sur R1 : next-hop, poids (*Weight*) et origine (`i`) des routes locales ?
3. Essaie `network 172.16.0.0 mask 255.255.0.0` sur R1. La route apparaît-elle ? Quelle condition `network` impose-t-il ? Supprime la ligne.

### Lab 1.4 — iBGP et le problème du transit (📖 iBGP)

1. Configure **uniquement** une session iBGP R2 ↔ R4 (adresses 10.2.3.2 et 10.3.4.4, joignables par l'OSPF du FAI).
2. Sur R4 : `show bgp ipv4 unicast`. Que signifie le `i` ? Quel est le next-hop des routes de NetCorp ? Pourquoi R4 sait-il le joindre ?
3. R5 reçoit-il les réseaux de NetCorp ? Depuis R1 : `ping 198.51.100.1 source Loopback1`, puis `traceroute 198.51.100.1 source Loopback1`. Où le trafic s'arrête-t-il, et pourquoi ?

### Lab 1.5 — Maillage iBGP complet

1. Ajoute les sessions R2 ↔ R3 et R3 ↔ R4. Refais le ping.
2. Sur R3 : `show ip route 198.51.100.0`. Quelle AD ? Pourquoi R3 ne peut-il pas apprendre ces routes de R4 seulement via R2 (ou l'inverse), sans session directe ?

### Lab 1.6 — Les trois tables (📖 Receiving and Viewing Routes)

1. **Loc-RIB** : `show bgp ipv4 unicast` sur R2. Explique `*`, `>`, `i`, la colonne Path et le code d'origine.
2. Détail d'un préfixe : `show bgp ipv4 unicast 172.16.10.0/24` sur R4 (AS_PATH, next-hop, « from », origine, localpref, « best »).
3. **Adj-RIB-Out** : `show bgp ipv4 unicast neighbors 10.1.2.2 advertised-routes` sur R1, puis `… neighbors 10.1.2.1 advertised-routes` sur R2. Compare les next-hops.
4. **RIB** : `show ip route bgp` sur R1 et R3.

Validation : `python3 scripts/lab.py check part03-routing/ch11-bgp --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Agréger chez NetCorp (📖 Aggregate Address)

1. Sur R1 : `aggregate-address 172.16.0.0 255.255.0.0`. Que reçoit R5 ?
2. Ajoute `summary-only`. Quel code d'état prennent les /24 sur R1 ? Que reçoit R5 maintenant ?
3. `show ip route bgp` sur R1 : vers où pointe 172.16.0.0/16 ? Avec quelle AD ? À quoi sert-elle ?
4. `show bgp ipv4 unicast 172.16.0.0/16` sur R5 : repère *atomic-aggregate* et *aggregated by*.

### Lab 2.2 — Perte d'information et AS_SET (📖 Atomic Aggregate, AS_SET)

1. Sur R2 (FAI) : `aggregate-address 172.16.0.0 255.240.0.0 summary-only`. Quel AS_PATH voit R5 pour 172.16.0.0/12 ? Quelle information a disparu ?
2. Ajoute `as-set`. Nouvel AS_PATH sur R5 ? R1 reçoit-il encore 172.16.0.0/12 ? Pourquoi (`show bgp ipv4 unicast neighbors 10.1.2.2 advertised-routes` sur R2 aide à comprendre) ?
3. Supprime cet agrégat de R2.

### Lab 2.3 — Lire l'AS_PATH (📖 Loop Prevention)

Sur R5, AS_PATH de 172.16.0.0/16 ? Sur R1, AS_PATH de 198.51.100.0/24 ? Dans quel ordre lit-on les AS ? Lequel est l'origine ?

### Lab 2.4 — Sources indirectes (📖 BGP Route Advertisements from Indirect Sources)

1. Sur R5 : `network 192.0.2.0` (sans `mask`). Quel masque est déduit ? Pourquoi la route est-elle annoncée alors qu'aucune interface n'est dans ce réseau ?
2. Sur R5 : `redistribute connected`. Quels préfixes apparaissent chez R2 ? Avec quelle origine (`i` ou `?`) ? Lesquels n'auraient sans doute pas dû être annoncés ?

### Lab 2.5 — MP-BGP pour IPv6 (📖 Multiprotocol BGP for IPv6)

1. Session IPv6 R1 ↔ R2 sur les adresses globales 2001:db8:1:2::1/::2 :
   - R1 : `neighbor 2001:DB8:1:2::2 remote-as 64501`, puis `activate` sous `address-family ipv6`.
   - R2 : même logique, **et** `no neighbor 2001:DB8:1:2::1 activate` sous `address-family ipv4`. Pourquoi ?
2. R1 annonce 2001:db8:16:10::/64 et 2001:db8:16:20::/64 ; R2 annonce 2001:db8:ffff::2/128 et 2001:db8:abcd::/48.
3. `show bgp ipv6 unicast neighbors 2001:DB8:1:2::2` : cherche la capacité *Address family IPv6 Unicast*.
4. `show ipv6 route bgp` sur R2 : quel next-hop figure dans la RIB ?
5. Agrège sur R1 en 2001:db8:16::/48 avec `summary-only`. Quel serait le plus petit agrégat possible ?

### Lab 2.6 — eBGP entre loopbacks : `ebgp-multihop` et `update-source` (📖 Inter-Router Communication)

> En production, une session eBGP vers un FAI relié par **deux** liens parallèles se monte souvent entre loopbacks, pour survivre à la panne d'un lien. C'est aussi le cas d'école du TTL eBGP. Expérience à **annuler** à la fin (étape 6) pour garder la solution du chapitre.

1. Donne à chaque côté une route vers la loopback de l'autre : `ip route 10.255.255.2 255.255.255.255 10.1.2.2` sur R1, `ip route 10.255.255.1 255.255.255.255 10.1.2.1` sur R2. Vérifie `ping 10.255.255.2 source Loopback0`.
2. Sur R1, **en plus** de la session existante : `neighbor 10.255.255.2 remote-as 64501`, `neighbor 10.255.255.2 update-source Loopback0`, puis `activate` sous `address-family ipv4`. Sur R2 : `neighbor 10.255.255.1 remote-as 65001` et `update-source Loopback0`.
3. `show bgp ipv4 unicast summary` : la session loopback reste en **Idle/Active**. `debug ip bgp` (30 s, puis `undebug all`) : cherche la ligne qui mentionne le TTL ou « *no route* ». ❓ *Pourquoi un paquet émis par R1 depuis Lo0 vers 10.255.255.2 n'arrive-t-il jamais à l'application BGP de R2, alors que le ping fonctionne ?* (Indice : `show bgp ipv4 unicast neighbors 10.255.255.2 | include TTL|External`.)
4. Ajoute `neighbor 10.255.255.2 ebgp-multihop 2` sur R1 **seulement**. La session monte-t-elle ? Pourquoi un seul côté ne suffit-il pas ? Complète R2.
5. Une fois établie : `show bgp ipv4 unicast neighbors 10.255.255.2 | include External|hops|Local host` — TTL annoncé, adresse et port TCP locaux. Puis `show bgp ipv4 unicast 198.51.100.0` sur R1 : deux chemins (lien et loopback), lequel est `>` et par quel critère (**router-id ? adresse de voisin la plus basse ?** → chapitre 12, dernière étape de l'algorithme) ?
6. **Retour arrière** : supprime les deux voisins loopback (`no neighbor 10.255.255.x`) et les deux statiques.

> ⚠️ `ebgp-multihop 255` « marche toujours » mais désactive la protection du TTL : donne la valeur juste (2 ici). Les sessions **iBGP** n'ont pas ce problème (TTL 255 par défaut), d'où `update-source Loopback0` sans `multihop` au Lab 1.5 si tu l'avais fait entre loopbacks.

### Lab 2.7 — Lire les états d'un voisin : Idle, Connect, Active (📖 BGP Neighbor States)

Chaque panne ci-dessous bloque la session R1 ↔ R2 dans un état précis. Pour chacune : **prédis** l'état, provoque, lis `show bgp ipv4 unicast summary` **et** `show bgp ipv4 unicast neighbors 10.1.2.2 | include BGP state|Last reset|Connections`, puis répare.

| # | Panne (sur R2, sauf mention) | État prédit | État lu | Ce que dit `Last reset` / le journal |
|---|---|---|---|---|
| a | `neighbor 10.1.2.1 shutdown` | | | |
| b | ACL en entrée sur R2 e0/0 : `deny tcp any any eq 179` puis `deny tcp any eq 179 any`, `permit ip any any` | | | |
| c | Sur R1 : `no ip route`… rien à faire, le lien est connecté ; remplace par `neighbor 10.1.2.2 remote-as 64501` → `64510` sur R1 | | | |
| d | `neighbor 10.1.2.1 password Secret` sur R2 seul | | | |
| e | `neighbor 10.1.2.1 ttl-security hops 1` sur R2 seul (si l'image l'accepte) | | | |

<details>
<summary>✅ Lecture attendue</summary>

- **a** : `Idle (Admin)` : arrêt administratif, aucun TCP tenté. `Last reset: Admin. shutdown`.
- **b** : R1 alterne **Active** (il tente d'ouvrir TCP, SYN sans réponse) et **Idle** (temporisateur de reconnexion) ; R2, qui ne voit rien arriver, reste en **Active** aussi. `show tcp brief` : des connexions en `SYNSENT`. Aucune NOTIFICATION : TCP n'est jamais établi.
- **c** : TCP monte, les OPEN s'échangent, puis **NOTIFICATION** `OPEN Message Error / Bad Peer AS` ; la session retombe en Idle et le journal de R2 affiche `%BGP-3-NOTIFICATION: sent to neighbor 10.1.2.1 2/2 (peer in wrong AS)`. C'est le ticket T1.
- **d** : R2 attend une signature MD5 (option TCP 19) que R1 n'envoie pas : R2 jette les SYN ; `%TCP-6-BADAUTH: No MD5 digest from 10.1.2.1…` sur R2. État **Active** des deux côtés. C'est le ticket T6.
- **e** : `ttl-security` impose un TTL **reçu** ≥ 255 − hops ; R1 envoie TTL 1 → rejeté. Même symptôme qu'un multihop manquant (Active). Les deux côtés doivent être cohérents (`ttl-security` est l'opposé de `ebgp-multihop` : il attend un TTL proche de 255 émis par un voisin qui le configure aussi).
- **Connect** est fugace (TCP en cours) ; **OpenSent / OpenConfirm** ne se voient qu'en `debug ip bgp` ; **Established** s'affiche par un **nombre** (préfixes reçus) dans la colonne State/PfxRcd.
</details>

### Lab 2.8 — Adj-RIB-In conservée : `soft-reconfiguration inbound` (📖 Receiving and Viewing Routes)

1. Sur R1 : `show bgp ipv4 unicast neighbors 10.1.2.2 received-routes`. Que répond IOS ? Pourquoi la table Adj-RIB-In n'est-elle pas conservée par défaut ?
2. Sous `address-family ipv4` de R1 : `neighbor 10.1.2.2 soft-reconfiguration inbound`. Recommence la commande de l'étape 1, puis compare avec `… routes` (Loc-RIB filtrée pour ce voisin). Avec quelle commande peut-on désormais réappliquer une politique d'entrée sans couper la session ? (→ chapitre 12, Lab 1.5 : *route refresh* contre *soft reconfiguration*.)
3. `show bgp ipv4 unicast neighbors 10.1.2.2 | include Route refresh|soft` : la capacité *route refresh* est négociée ; quel est alors l'inconvénient de garder `soft-reconfiguration inbound` sur un routeur qui reçoit la table Internet complète ?

<details>
<summary>✅ Réponses</summary>

1. `% Inbound soft reconfiguration not enabled on 10.1.2.2` : par défaut IOS ne stocke que la Loc-RIB (mémoire).
2. `clear bgp ipv4 unicast 10.1.2.2 soft in` rejoue la copie locale des routes reçues sans redemander au voisin.
3. Avec *route refresh* (RFC 2918), `clear … soft in` suffit sans copie locale : le voisin renvoie ses routes. `soft-reconfiguration inbound` double la mémoire consommée ; son seul intérêt restant est de **voir** ce que le voisin envoie avant filtrage (dépannage).
</details>

Validation : `python3 scripts/lab.py check part03-routing/ch11-bgp --level 2`

> En production, les sessions iBGP s'établissent entre loopbacks (`update-source`), et l'on règle souvent le next-hop avec `next-hop-self` : le livre utilise ici les adresses des liens et un IGP, et revient sur `next-hop-self` au chapitre 12.

## 7. Niveau 3 — défis

**D1 — NetCorp transit ?** Au chapitre 12, NetCorp aura deux FAI. Pourquoi une entreprise ne doit-elle jamais servir de transit entre eux ? Que se passerait-il ici si R1 annonçait à un second FAI les routes reçues de R2 ?

**D2 — Négociation du hold time.** R1 : `neighbor 10.1.2.2 timers 10 30`. R2 garde ses valeurs par défaut. Quel hold time sera utilisé ? Quel intervalle de keepalive de chaque côté ? Vérifie (il faut réinitialiser la session).

**D3 — Agréger sans `aggregate-address`.** Annonce 172.16.0.0/16 depuis R1 par la méthode « statique » du livre. Quelle différence de comportement si les trois loopbacks tombent ?

**D4 — Next-hop injoignable.** Que voit R3 si l'OSPF du FAI n'annonce plus le lien 10.4.5.0/24 ? Comment le livre (chapitre 12) règle-t-il ce problème sans toucher à l'IGP ?

<details>
<summary>✅ Pistes</summary>

- **D1** : l'entreprise payerait la bande passante du trafic des autres, et deviendrait un chemin de secours non voulu pour Internet. On n'annonce aux FAI que ses propres préfixes (filtrage, chapitre 12).
- **D2** : le plus petit hold time des deux OPEN, soit 30 s. Le keepalive vaut un tiers du hold time négocié : 10 s des deux côtés (R1 l'a configuré à 10, R2 le déduit de 30/3).
- **D3** : `ip route 172.16.0.0 255.255.0.0 Null0` + `network 172.16.0.0 mask 255.255.0.0`. La statique existe toujours : le /16 reste annoncé même si tous les composants disparaissent. `aggregate-address` ne l'annonce que s'il reste au moins un composant.
- **D4** : les routes de R5 deviennent invalides chez R3 et R2 (pas de `>`, next-hop inaccessible), et ne sont plus ré-annoncées. Le livre utilise `next-hop-self` sur les bordures (R4 annonce alors ses routes avec son propre next-hop).
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R1 e0/0 | `tcp.port == 179` puis `bgp.type == 1` | `clear bgp ipv4 unicast 10.1.2.2` | poignée de main TCP vers le port 179 (qui envoie le SYN ?) ; OPEN (version 4, *My AS*, *Hold Time*, *BGP Identifier*, capacités : multiprotocole AFI/SAFI, route refresh, ASN 4 octets) ; KEEPALIVE (`bgp.type == 4`, 19 octets) |
| W2 | R1 e0/0 | `bgp.type == 2` | `shutdown` puis `no shutdown` de R1 Lo3 | UPDATE : attributs ORIGIN, AS_PATH, NEXT_HOP, NLRI ; puis un UPDATE de **retrait** (*Withdrawn Routes* non vide, aucun attribut) |
| W3 | R1 e0/0 pendant le Lab 2.2 | `bgp.type == 2 && bgp.update.path_attribute.as_path` | — | UPDATE de R2 contenant l'AS_SET `{65001}` (type de segment 1), ATOMIC_AGGREGATE et AGGREGATOR |
| W4 | R1 e0/0 après le Lab 2.5 | `bgp.mp_reach_nlri_afi == 2` | `clear bgp ipv6 unicast *` sur R1 | UPDATE IPv6 : attribut MP_REACH_NLRI (AFI 2, SAFI 1, **deux** next-hops : global + link-local) ; la session elle-même est en TCP sur IPv6 |
| W5 | R1 e0/0 pendant le Lab 2.6 | `tcp.port == 179 && ip.src == 10.255.255.1` + colonne `ip.ttl` | session loopback sans puis avec `ebgp-multihop 2` | TTL **1** dans les SYN de R1 (jetés par R2 : l'application n'est pas le premier saut IP… ou plutôt R2 refuse un voisin eBGP non directement connecté) ; TTL **2** après `ebgp-multihop 2` |
| W6 | R1 e0/0 pendant le Lab 2.7 (c) | `bgp.type == 3` | `remote-as 64510` sur R1 | NOTIFICATION de R2 : *Error code 2 (OPEN Message Error)*, *subcode 2 (Bad Peer AS)*, suivie d'un FIN TCP |

> **Procédure.** Une session BGP stable n'émet qu'un KEEPALIVE par minute : force les événements (`clear`, `shutdown` d'une loopback) après avoir lancé la capture. Colonnes utiles : `bgp.type`, `ip.ttl`, `tcp.flags`.

## 9. Exercices papier

**E1 — ASN.** Classe en public, privé 16 bits, privé 32 bits ou à éviter : 3356, 64512, 65001, 65534, 65535, 4 200 000 000, 4 294 967 295.

**E2 — Attributs.** Range dans les 4 catégories : AS_PATH, NEXT_HOP, ORIGIN, LOCAL_PREF, ATOMIC_AGGREGATE, AGGREGATOR, MED.

**E3 — États.** Quel état affiche le `summary` dans chacun des cas : a) aucune route vers l'adresse du voisin ; b) mauvais `remote-as` d'un côté ; c) `neighbor … shutdown` ; d) le voisin a reçu l'OPEN mais pas encore le KEEPALIVE ?

**E4 — eBGP ou iBGP ?** Pour chaque comportement, indique eBGP, iBGP ou les deux : TTL 1 ; AD 200 ; ajout de l'AS local à l'AS_PATH ; next-hop conservé ; TCP 179.

**E5 — Hold time.** A propose 90 s, B 180 s. Hold time négocié ? Keepalive ? Et si A propose 0 ?

**E6 — Agrégat IPv6.** Plus petit agrégat de 2001:db8::1/128, 2001:db8::2/128, 2001:db8::3/128 et 2001:db8:0:23::/64 ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 3356 public ; 64512, 65001, 65534 privés 16 bits ; 4 200 000 000 privé 32 bits ; 65535 et 4 294 967 295 à éviter (RFC 7300).
- **E2** : well-known mandatory : AS_PATH, NEXT_HOP, ORIGIN · well-known discretionary : LOCAL_PREF, ATOMIC_AGGREGATE · optional transitive : AGGREGATOR · optional non-transitive : MED.
- **E3** : a) Active (ou Idle) : TCP ne peut pas aboutir ; b) Idle/Active, avec NOTIFICATION « bad remote AS » à chaque tentative ; c) Idle (Admin) ; d) OpenConfirm.
- **E4** : TTL 1 : eBGP · AD 200 : iBGP · ajout de l'AS : eBGP · next-hop conservé : iBGP · TCP 179 : les deux.
- **E5** : 90 s (la plus petite valeur) ; keepalive 30 s. Avec 0 : hold time 0, aucun keepalive.
- **E6** : 4e hextet : 0x0000 à 0x0023 = 0000 0000 0010 0011 → 10 bits communs avec 0 → **2001:db8::/58** (piège : 23 est hexadécimal, soit 35).
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part03-routing/ch11-bgp solutions
python3 scripts/lab.py break part03-routing/ch11-bgp T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « La session IPv4 entre NetCorp et le FAI ne monte plus ; les logs de R2 parlent de NOTIFICATION. » | ⭐ |
| **T2** | « Le siège n'atteint plus Internet. Toutes les sessions eBGP sont établies, et R1 reçoit bien 198.51.100.0/24. » | ⭐⭐ |
| **T3** | « R1 ne reçoit plus aucun préfixe Internet ; R2 les a pourtant dans sa table BGP, mais sans `>`. » | ⭐⭐⭐ |
| **T4** | « Plus aucun réseau IPv4 du siège n'est annoncé au FAI. La session est établie. » | ⭐⭐ |
| **T5** | « IPv6 Internet coupé ; IPv4 fonctionne. La session IPv6 est pourtant configurée des deux côtés. » | ⭐ |
| **T6** | « La session IPv4 R1-R2 reste en Active ; R2 enregistre des erreurs TCP liées à une authentification. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : R1 déclare son voisin en `remote-as 64510` au lieu de 64501 : l'AS de l'OPEN ne correspond pas. Correction : supprimer le voisin et le recréer avec `remote-as 64501` (puis `activate`).
- **T2** : la session iBGP R3 ↔ R2 a disparu. R3 ne connaît plus les réseaux de NetCorp (R4 ne lui ré-annonce pas une route iBGP) : le trafic retour est jeté chez R3. Correction : recréer `neighbor 10.2.3.2 remote-as 64501` sur R3.
- **T3** : R4 n'annonce plus le lien 10.4.5.0/24 dans OSPF : le next-hop 10.4.5.5 est inaccessible pour R2 et R3, les routes ne sont plus « best » et ne partent plus vers R1. Correction : remettre `network 10.4.5.0 0.0.0.255 area 0` sous `router ospf 1` de R4.
- **T4** : les `network` /24 ont été remplacés par `network 172.16.0.0 mask 255.255.0.0`, absent de la RIB : aucun préfixe local, donc aucun composant pour l'agrégat. Correction : remettre les trois `network … mask 255.255.255.0`.
- **T5** : la famille IPv6 n'est plus activée pour le voisin sur R1 (`no neighbor 2001:DB8:1:2::2 activate`). Avec `no bgp default ipv4-unicast`, aucun AFI n'est actif pour ce voisin : pas de session. Correction : `neighbor 2001:DB8:1:2::2 activate` sous `address-family ipv6`.
- **T6** : mot de passe MD5 configuré sur R2 seulement. Correction : retirer `neighbor 10.1.2.1 password …` ou le configurer à l'identique sur R1.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part03-routing/ch11-bgp
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 11` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Plages d'ASN privés ?
2. Les quatre catégories d'attributs, avec un exemple chacune ?
3. Comment BGP évite-t-il les boucles entre AS ?
4. Port et protocole de transport ? Pourquoi BGP peut-il être multi-hop ?
5. Trois différences entre eBGP et iBGP ?
6. Les quatre messages BGP ?
7. Les six états, dans l'ordre ? Que signifie un voisin bloqué en Active ?
8. Les étapes de configuration d'une session, et l'effet de `no bgp default ipv4-unicast` ?
9. Condition pour qu'un `network` annonce un préfixe ?
10. Les trois tables BGP ?
11. Que font `summary-only` et `as-set` ?
12. Comment active-t-on une session MP-BGP IPv6 ?

<details>
<summary>✅ Réponses</summary>

1. 64512-65534 et 4 200 000 000-4 294 967 294.
2. Well-known mandatory (AS_PATH), well-known discretionary (LOCAL_PREF), optional transitive (AGGREGATOR), optional non-transitive (MED).
3. Un routeur rejette un préfixe dont l'AS_PATH contient son propre AS.
4. TCP 179 ; TCP peut traverser plusieurs routeurs, à condition d'avoir une route vers le voisin.
5. TTL (1 contre 255), next-hop (modifié contre conservé), AS_PATH (prepend contre inchangé), AD (20 contre 200).
6. OPEN, UPDATE, NOTIFICATION, KEEPALIVE.
7. Idle, Connect, Active, OpenSent, OpenConfirm, Established. Active : la connexion TCP échoue.
8. `router bgp <as>`, `bgp router-id`, `neighbor … remote-as`, `address-family`, `neighbor … activate`. Sans activation automatique d'IPv4, les deux dernières étapes deviennent obligatoires.
9. Le préfixe exact (réseau et masque) doit être présent dans la RIB.
10. Adj-RIB-In, Loc-RIB, Adj-RIB-Out.
11. `summary-only` supprime les composants ; `as-set` conserve les AS des composants dans l'AS_PATH de l'agrégat (au risque de le faire rejeter par ces AS).
12. `neighbor <IPv6> remote-as …` puis `activate` sous `address-family ipv6` (et désactivation sous `ipv4` si nécessaire).
</details>

**Checklist** — je sais :

- [ ] établir et vérifier des sessions eBGP et iBGP ;
- [ ] annoncer des préfixes et suivre une route dans les trois tables ;
- [ ] expliquer le maillage iBGP et la joignabilité du next-hop ;
- [ ] agréger en IPv4 et IPv6 et lire ATOMIC_AGGREGATE, AGGREGATOR, AS_SET ;
- [ ] configurer MP-BGP IPv6.

## 13. Pour aller plus loin

- Le chapitre 12 ajoute le multihoming, le filtrage (prefix-lists, AS_PATH, route-maps), les communautés et l'algorithme de sélection du meilleur chemin.
- ➡️ [Chapitre 12 — Advanced BGP](../ch12-advanced-bgp/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. L'item 3.2.c (« eBGP entre voisins directement connectés ») est l'un des rares items BGP « configure and verify » : il doit être **rapide et sans erreur**. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part03-routing/ch11-bgp initial` (adressage, OSPF du FAI).

**Contexte.** Mise en production du raccordement de NetCorp au FAI 1, selon le cahier des charges du FAI.

**Exigences**

1. Session eBGP IPv4 R1 ↔ R2 montée **entre les Loopback0** (10.255.255.1 / 10.255.255.2) ; routes statiques /32 de part et d'autre vers la loopback du pair ; TTL **strictement suffisant**. `bgp router-id` explicite partout. Sur R1 : aucune famille activée par défaut.
2. Hold time négocié de **30 s** sur cette session ; authentification MD5 avec le mot de passe `NetCorp-FAI1`.
3. R1 n'annonce au FAI **qu'un seul préfixe IPv4** : 172.16.0.0/16, tant qu'au moins un des trois LAN existe. Les /24 ne doivent pas sortir.
4. Session eBGP R4 ↔ R5 sur le lien, R5 annonce 198.51.100.0/24 et 203.0.113.0/24 avec l'origine **IGP**.
5. iBGP du FAI (R2, R3, R4) en maillage complet, sessions **entre Loopback0**. Le transit NetCorp ↔ Internet doit fonctionner sans `next-hop-self` (indice : qu'annonce déjà l'OSPF du FAI ?).
6. Session eBGP **IPv6** R1 ↔ R2 sur les adresses globales du lien ; R1 n'annonce que 2001:db8:16::/48 ; R2 annonce 2001:db8:abcd::/48. Cette session ne doit porter **aucune** famille IPv4.
7. **Prédiction écrite** : dans `show bgp ipv4 unicast summary` de R1, que contient la colonne State/PfxRcd quand tout est en place ? Et avant que R2 ne soit configuré ?
8. Tests : R1 Lo1 → 198.51.100.1, R1 → 2001:db8:abcd::1 (Lo2 de R2), R5 → 172.16.10.1.

**Contraintes**

- C1 : `ebgp-multihop 255` interdit ; `ttl-security` non demandé.
- C2 : aucune redistribution ; `network` et `aggregate-address` seulement.
- C3 : pas de `next-hop-self`.

**Grille (10 points)** : session loopback R1-R2 avec multihop juste, update-source, RID, no default ipv4 (3) · timers + MD5 (1) · agrégat seul (1) · R4-R5 et origine i (1) · iBGP loopbacks et transit OK (2) · IPv6 propre (1) · prédiction et tests (1).

```bash
python3 scripts/lab.py check part03-routing/ch11-bgp --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R1
ip route 10.255.255.2 255.255.255.255 10.1.2.2
router bgp 65001
 bgp router-id 10.255.255.1
 no bgp default ipv4-unicast
 neighbor 10.255.255.2 remote-as 64501
 neighbor 10.255.255.2 ebgp-multihop 2
 neighbor 10.255.255.2 update-source Loopback0
 neighbor 10.255.255.2 timers 10 30
 neighbor 10.255.255.2 password NetCorp-FAI1
 neighbor 2001:DB8:1:2::2 remote-as 64501
 address-family ipv4
  neighbor 10.255.255.2 activate
  network 172.16.10.0 mask 255.255.255.0
  network 172.16.20.0 mask 255.255.255.0
  network 172.16.30.0 mask 255.255.255.0
  aggregate-address 172.16.0.0 255.255.0.0 summary-only
 address-family ipv6
  neighbor 2001:DB8:1:2::2 activate
  network 2001:DB8:16:10::/64
  network 2001:DB8:16:20::/64
  aggregate-address 2001:DB8:16::/48 summary-only
! R2
ip route 10.255.255.1 255.255.255.255 10.1.2.1
router bgp 64501
 bgp router-id 10.255.255.2
 neighbor 10.255.255.1 remote-as 65001
 neighbor 10.255.255.1 ebgp-multihop 2
 neighbor 10.255.255.1 update-source Loopback0
 neighbor 10.255.255.1 password NetCorp-FAI1
 neighbor 10.255.255.3 remote-as 64501
 neighbor 10.255.255.3 update-source Loopback0
 neighbor 10.255.255.4 remote-as 64501
 neighbor 10.255.255.4 update-source Loopback0
 neighbor 2001:DB8:1:2::1 remote-as 65001
 address-family ipv4
  no neighbor 2001:DB8:1:2::1 activate
 address-family ipv6
  neighbor 2001:DB8:1:2::1 activate
  network 2001:DB8:ABCD::/48
  network 2001:DB8:FFFF::2/128
! R3, R4 : iBGP entre loopbacks (update-source Loopback0), R4 ↔ R5 sur le lien ; R5 : network … mask … pour ses deux préfixes
```

- **Exigence 1** : `ebgp-multihop 2` (la loopback est à 2 sauts IP : lien + loopback). Un seul côté configuré = session en Active (R2 jette les SYN à TTL 1). Les timers suffisent d'un seul côté (négociation : le plus petit hold time gagne) ; le mot de passe doit être **identique des deux côtés**.
- **Exigence 5** : les routes de R5 arrivent chez R2/R3 avec le next-hop 10.4.5.5 ; l'OSPF du FAI annonce 10.4.5.0/24 (passive) → next-hop résolu, pas besoin de `next-hop-self`. Si le `check` montre les routes sans `>` sur R3, c'est que l'OSPF du FAI n'a pas le lien eBGP (ticket T3).
- **Exigence 6** : sans `no neighbor … activate` sous `address-family ipv4` sur R2, la session IPv6 porte aussi une famille IPv4 (inutile, et le `check` le refuse). Sur R1, `no bgp default ipv4-unicast` règle la question.
- **Prédiction** : un nombre (préfixes reçus : 2, les deux réseaux de R5) ; avant la configuration de R2 : `Idle` puis `Active` en alternance.
- Piège : taper `aggregate-address` sans les `network` des /24 : aucun composant, donc pas d'agrégat (ticket T4).
</details>
