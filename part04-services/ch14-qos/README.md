# Chapitre 14 — Quality of Service (QoS)

| | |
|---|---|
| 📖 **Livre** | Chapitre 14 « Quality of Service (QoS) » (p. 370-417) |
| 🎯 **Blueprint ENCOR v1.2** | 1.4 « Interpret wired and wireless QoS configurations : 1.4.a QoS components, 1.4.b QoS policy » |
| 🏷️ **Tags** | 🎯 tout le chapitre (l'examen demande surtout de **lire** une configuration QoS) |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 3 routeurs + 2 hôtes IOL ≈ 2 Go de RAM |
| ✅ **Prérequis** | Chapitre 1 (en-têtes 802.1Q et IP) |

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Expliquer les causes des problèmes de qualité (bande passante, délais, gigue, pertes) et calculer un délai de sérialisation.
- Comparer best effort, IntServ (RSVP) et DiffServ.
- Écrire et **lire** une politique MQC : class-map, policy-map, service-policy, politique hiérarchique.
- Classifier (ACL, DSCP, NBAR2) et marquer (CoS, DSCP), et placer la frontière de confiance.
- Convertir les DSCP (CS, AF, EF), connaître la classe scavenger et les catégories QoS du Wi-Fi.
- Configurer et lire les policers (1R2C, srTCM, trTCM), le lissage, LLQ/CBWFQ et WRED.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| The Need for QoS (bande passante, délais, gigue, pertes) | 374-377 | Lab 1.1 · Ex. E1 |
| QoS Models (best effort, IntServ/RSVP, DiffServ) | 377-379 | §4.1 · Ex. E7 |
| Modular QoS CLI (et politiques hiérarchiques) | 379-381 | Lab 1.2, 2.1 · §4.2 |
| Classification · Layer 7 (NBAR2) · MQC Classification | 381-385 | Lab 1.2 · Ticket T2 |
| Marking · Layer 2 (PCP, DEI) · Layer 3 (ToS, DS field) | 385-387 | Lab 1.3 · W1 · Ex. E3 |
| DSCP Per-Hop Behaviors (CS, DF, AF, EF) · Scavenger | 387-391 | Lab 1.3 · Ex. E2 |
| Trust Boundary · Class-Based Marking Configuration | 391-393 | Lab 1.3 · Tickets T1, T6 |
| A Practical Example: Wireless QoS | 393-394 | §4.3 · Ex. E3 |
| Policing and Shaping · placement · markdown | 394-395 | Lab 1.4, 2.1 · Ticket T3 |
| Token Bucket Algorithms | 395-397 | Lab 1.4 · Ex. E4 |
| Class-Based Policing · 1R2C · srTCM · trTCM | 398-405 | Lab 1.4, 1.5 · Ex. E5 · Ticket T4 |
| Congestion Management (files historiques, CBWFQ, LLQ) | 406-408 | Lab 2.2 |
| Congestion-Avoidance Tools (tail drop, RED, WRED, ECN) | 408-410 | Lab 2.3 |
| CBWFQ Configuration (règles de cohabitation) | 410-413 | Lab 2.2, 2.4 · Ex. E6 |

## 3. La topologie

![Topologie du chapitre 14](lab/topology.svg)

| Équipement | Rôle |
|---|---|
| PC1 | « téléphone IP » (172.17.20.11) : envoie son trafic voix marqué EF |
| PC2 | poste utilisateur (172.17.10.11) : non fiable, peut marquer n'importe quoi |
| R1 | bordure WAN de l'agence : classification, marquage, policers en entrée ; lissage et files en sortie |
| R2 | FAI : **police à 1 Mb/s** tout ce qui arrive de NetCorp (fourni) |
| R3 | siège : serveurs 172.16.30.0/24, « streaming » 172.16.99.0/24, et une politique **DSCP-COUNTERS** (fournie) qui compte les paquets reçus par DSCP |

**État de départ** : OSPF, policer du FAI et compteurs DSCP en place ; aucune QoS sur R1.

```bash
python3 scripts/lab.py build part04-services/ch14-qos --start
```

**Générer du trafic marqué** (sur PC1 ou PC2) — le ToS vaut DSCP × 4 :

| Marquage | ToS | Exemple |
|---|---|---|
| EF (46) | 184 | `ping 172.16.30.1 repeat 100 tos 184` |
| AF21 (18) | 72 | `ping 172.16.30.1 repeat 100 tos 72` |
| CS1 (8) | 32 | `ping 172.16.99.1 repeat 100 tos 32` |
| Charge | — | `ping 172.16.30.1 repeat 5000 size 1500 timeout 0` |

**Lire les compteurs du siège** : `clear counters Ethernet0/0` puis `show policy-map interface Ethernet0/0 input` sur R3.

## 4. Les concepts en schémas

### 4.1 Les trois modèles

| | Best effort | IntServ | DiffServ |
|---|---|---|---|
| Principe | aucun traitement | l'application réserve (RSVP PATH/RESV, CAC) | le réseau classe et marque ; traitement par saut (PHB) |
| État dans le réseau | aucun | **par flux, sur chaque nœud** | aucun (par classe) |
| Passage à l'échelle | oui | non | oui |
| Garantie de bout en bout | non | oui | non (par saut) |

### 4.2 MQC

```mermaid
flowchart LR
    A["ACL · DSCP · CoS · NBAR2<br/>(match …)"] --> B["class-map<br/>match-all (ET) / match-any (OU)"]
    B --> C["policy-map<br/>class X → actions :<br/>set · police · shape · priority · bandwidth · random-detect"]
    C --> D["service-policy input|output<br/>sur l'interface"]
    C -. "politique enfant" .-> E["policy-map parent<br/>(shape) → service-policy enfant"]
```

Tout ce qui ne correspond à aucune classe tombe dans **class-default**.

### 4.3 Repères de marquage

| Trafic | DSCP | Décimal | CoS | Wi-Fi |
|---|---|---|---|---|
| Voix | EF | 46 | 5 | Platinum |
| Vidéo interactive | AF41 | 34 | 4 | Gold |
| Signalisation | CS3 | 24 | 3 | — |
| Transactionnel | AF21 | 18 | 2 | — |
| Best effort | DF / CS0 | 0 | 0 | Silver (défaut) |
| Arrière-plan | AF11 | 10 | 1 | Bronze |
| Scavenger | CS1 | 8 | 1 | — |
| Contrôle réseau (routage) | CS6 | 48 | 6 | — |

AF*xy* = 8*x* + 2*y* (x = classe, y = probabilité de rejet 1 à 3). ToS (octet) = DSCP × 4.

### 4.4 Les trois policers

```mermaid
flowchart TD
    P["Paquet"] --> T{"Type de policer"}
    T --> A["1R2C (1 seau Bc)<br/>conform / exceed"]
    T --> B["srTCM, RFC 2697 (Bc + Be alimenté par le surplus de Bc)<br/>conform → exceed → violate"]
    T --> C["trTCM, RFC 2698 (seau CIR + seau PIR)<br/>on teste d'abord violate (> PIR), puis exceed (> CIR)"]
```

### 4.5 La chaîne de sortie de R1

```mermaid
flowchart LR
    IN["Paquets marqués"] --> CL{"Classe"}
    CL -- EF --> PQ["LLQ : priority percent 30<br/>(policée en cas de congestion)"]
    CL -- AF2x --> Q1["CBWFQ 50 % du reste + WRED"]
    CL -- CS1 --> Q2["CBWFQ 5 % du reste"]
    CL -- reste --> Q3["class-default 45 % + fair-queue"]
    PQ --> S["Planificateur"]
    Q1 --> S
    Q2 --> S
    Q3 --> S
    S --> SH["Lisseur parent<br/>shape average 1 Mb/s"] --> TX["Tx-ring → WAN"]
```

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Sans QoS (📖 The Need for QoS)

1. Sur R3 : `clear counters Ethernet0/0`. Sur PC1 puis PC2 : `ping 172.16.30.1 repeat 50 tos 184`. Sur R3 : `show policy-map interface Ethernet0/0 input`. Dans quelle classe arrive le trafic du PC2 ? Est-ce acceptable ?
2. Sur PC2, lance une charge (`ping 172.16.30.1 repeat 5000 size 1500 timeout 0`) et, en même temps, sur PC1 : `ping 172.16.30.1 repeat 200`. Pertes et temps aller-retour (min/avg/max) de la « voix » ? Sur R2 : `show policy-map interface Ethernet0/0 input`, compteurs *exceeded*.
3. Calcule le délai de sérialisation d'un paquet de 1 500 octets à 1 Mb/s, puis à 10 Mb/s.

### Lab 1.2 — Classifier avec MQC (📖 MQC, Classification)

Sur R1 :

```
ip access-list extended ACL-SERVERS
 permit ip any 172.16.30.0 0.0.0.255
ip access-list extended ACL-STREAMING
 permit ip any 172.16.99.0 0.0.0.255
class-map match-all VOICE
 match dscp ef
class-map match-all CRITICAL-IN
 match access-group name ACL-SERVERS
class-map match-all SCAVENGER-IN
 match access-group name ACL-STREAMING
```

1. `show class-map`. Quelle différence entre `match-all` et `match-any` ? Que se passerait-il avec deux lignes `match` dans `VOICE` ?
2. NBAR2 : essaie `match protocol icmp` dans une class-map de test. Quels sont les deux modes de NBAR2 ?

### Lab 1.3 — Marquer et placer la frontière de confiance (📖 Marking, Trust Boundary)

1. Port téléphone (e0/0, entrée) : politique `MARK-PHONE`, classe `VOICE` → `set dscp ef` ; `class-default` → `set dscp default`.
2. Port utilisateur (e0/1, entrée) : politique `MARK-PC` — `SCAVENGER-IN` → `set dscp cs1` ; `CRITICAL-IN` → `set dscp af21` (provisoire) ; `class-default` → `set dscp default`.
3. Refais le test du Lab 1.1, étape 1. Que deviennent les paquets « EF » du PC2 vers les serveurs ? Vers le streaming ?
4. Pourquoi marquer au plus près de la source ? Que fait un téléphone Cisco du marquage du PC branché derrière lui ?

### Lab 1.4 — Policer à un débit (📖 Token Bucket, 1R2C)

1. Dans `MARK-PC`, classe `SCAVENGER-IN` : ajoute `police 64000 conform-action transmit exceed-action drop`.
2. `show policy-map MARK-PC` : quelle valeur de Bc IOS a-t-il choisie ? Retrouve-la par le calcul. Quel est le Tc correspondant ?
3. Sur PC2 : `ping 172.16.99.1 repeat 500 size 1000 timeout 0`. Combien de paquets conformes, combien dépassent (`show policy-map interface Ethernet0/1 input`) ?

### Lab 1.5 — Policers à trois couleurs (📖 srTCM, trTCM)

1. Classe `CRITICAL-IN` : remplace le `set` par un **srTCM** : `police 256000 conform-action set-dscp-transmit af21 exceed-action set-dscp-transmit af22 violate-action set-dscp-transmit af23`. `show policy-map MARK-PC` : Bc ? Be ?
2. Remplace-le par un **trTCM** : `police cir 256000 pir 512000` avec les mêmes actions. Bc et Be par défaut ?
3. Charge vers les serveurs depuis PC2 (`size 1000 timeout 0`), puis lis sur R3 la répartition AF21 / AF22 / AF23. Dans quel ordre le trTCM teste-t-il les couleurs ?

Validation : `python3 scripts/lab.py check part04-services/ch14-qos --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Lisser au débit du contrat (📖 Policing and Shaping)

1. Constat : sans lissage, R1 émet à la vitesse de l'interface et le FAI jette le surplus — sans distinction de classe.
2. Crée `WAN-SHAPER` (parent) : `class class-default` → `shape average 1000000`, appliquée en **sortie** sur e0/2. Refais la charge : les *exceeded* de R2 augmentent-ils encore ? Où les paquets attendent-ils (ou sont-ils jetés) maintenant ?
3. Pourquoi le lissage est-il déconseillé pour le trafic temps réel… et pourquoi est-il pourtant indispensable ici ?

### Lab 2.2 — LLQ et CBWFQ (📖 Congestion Management, CBWFQ Configuration)

1. Crée la politique enfant `WAN-QUEUING` : `VOICE` → `priority percent 30` ; `CRITICAL` (`match dscp af21 af22 af23`) → `bandwidth remaining percent 50` ; `SCAVENGER` (`match dscp cs1`) → `bandwidth remaining percent 5` ; `class-default` → `bandwidth remaining percent 45` + `fair-queue`.
2. Rattache-la au parent : `service-policy WAN-QUEUING` sous `class class-default` de `WAN-SHAPER`.
3. Refais le test du Lab 1.1, étape 2 (charge + voix). Compare pertes et gigue de la voix. `show policy-map interface Ethernet0/2 output` : file prioritaire, drops par classe.
4. Pourquoi `percent 30` vaut-il 300 kb/s ici, et non 3 Mb/s ?

### Lab 2.3 — WRED (📖 Congestion-Avoidance Tools)

1. Dans `CRITICAL` : `random-detect dscp-based`. Dans `show policy-map interface Ethernet0/2 output`, compare les seuils min/max d'AF21, AF22 et AF23.
2. Pourquoi le tail drop est-il néfaste pour TCP ? Quel lien avec la remarque à trois couleurs du Lab 1.5 ?

### Lab 2.4 — Ce que MQC refuse (📖 CBWFQ Configuration, règles)

Dans une politique de test, essaie et note la réponse d'IOS :

1. `random-detect` dans la classe `VOICE` (qui a `priority`) ;
2. `bandwidth percent 20` dans une classe, alors qu'une autre classe a `priority` sans `police` ;
3. `shape average 500000` dans une politique appliquée en **entrée** ;
4. deux classes, l'une en `bandwidth percent`, l'autre en `bandwidth remaining percent`.

Validation : `python3 scripts/lab.py check part04-services/ch14-qos --level 2`

## 7. Niveau 3 — défis

**D1 — Deux classes prioritaires.** Ajoute une classe vidéo (AF41) en `priority level 2 percent 20` et passe la voix en `priority level 1 percent 30`. Quel intérêt par rapport à une seule file prioritaire ? Que devient la somme des pourcentages ?

**D2 — Voix trop gourmande.** La voix envoie 600 kb/s (bien plus que 30 %). Que se passe-t-il quand le lien est congestionné ? Et quand il ne l'est pas ? Démontre-le.

**D3 — Marquage descendant.** Les paquets revenant du siège vers l'agence ne sont ni marqués ni mis en file sur R2/R3 (pas de QoS côté siège). Où et comment faudrait-il traiter ce sens ?

**D4 — Bc trop petit.** Configure `police 64000 bc 1000` sur le streaming. Que se passe-t-il avec des paquets de 1 500 octets ? Pourquoi le livre recommande-t-il Bc ≥ taille maximale d'un paquet ?

<details>
<summary>✅ Pistes</summary>

- **D1** : deux niveaux de priorité, la voix passe toujours avant la vidéo, et chaque classe a son propre policer conditionnel. Les pourcentages de priorité s'ajoutent (ici 50 %) ; le reste est partagé par `bandwidth remaining`.
- **D2** : en congestion, la voix est policée à 300 kb/s (le reste est jeté) pour ne pas affamer les autres files. Sans congestion, le policer conditionnel de `priority percent` ne s'applique pas.
- **D3** : en sortie de la bordure du siège vers le WAN (lissage + files), et marquage à l'entrée côté siège. La QoS est par saut : chaque sens doit être traité là où la congestion se produit.
- **D4** : un paquet plus grand que Bc ne trouve jamais assez de jetons : il est toujours en dépassement, donc jeté. D'où Bc ≥ MTU (et le défaut max(1 500 octets, CIR/32)).
</details>

## 8. Wireshark

| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | R1 e0/1 puis R1 e0/2 | `icmp && ip.dsfield.dscp == 46` (entrée) puis `icmp && ip.dsfield.dscp == 18` / `== 8` (sortie) | ping du PC2 avec `tos 184` vers les serveurs puis le streaming | DSCP 46 à l'entrée, DSCP 18 (AF21) ou 8 (CS1) à la sortie : la frontière de confiance en action. Colonne à ajouter : `ip.dsfield.dscp` |
| W2 | R1 e0/2 pendant la charge | `ip.src == 172.17.10.11` + colonne `frame.time_delta_displayed` | charge depuis PC2 | Espacement régulier des paquets lissés (≈ 12 ms entre deux paquets de 1 500 octets à 1 Mb/s) ; trames OSPF à DSCP 48 (CS6) intercalées |
| W3 | (sur un trunk du chapitre 1) | `vlan.priority` | ping avec `tos` depuis un PC du ch. 1 | champ 802.1Q : PCP (3 bits), DEI, VLAN ID ; le PCP reste à 0 si personne ne le fixe (le DSCP ne se traduit pas tout seul en CoS) |
| W4 | R2 e0/0 (entrée du FAI) | `icmp` + statistiques *I/O Graph* | charge sans puis avec le shaper de R1 | Sans shaper : rafales à 10 Mb/s, puis trous (le FAI jette) ; avec : débit plat à 1 Mb/s |
| W5 | R1 e0/2 pendant la charge + voix | `ip.dsfield.dscp == 46` + colonne `frame.time_delta_displayed` | Lab 2.2 | La régularité des paquets EF (gigue) avant/après la LLQ : écarts de 100 à 600 ms en FIFO, ≈ constants avec la file prioritaire |

> **Procédure.** Pour mesurer la gigue, *Statistiques → I/O Graph* avec un filtre sur le DSCP, ou *Téléphonie → RTP* si tu génères du vrai RTP. Les pings IOL ne sont pas du RTP, mais l'écart entre paquets suffit à voir l'effet des files.

## 9. Exercices papier

**E1 — Délais.** a) Sérialisation de 1 500 octets à 1 Mb/s, à 100 Mb/s, à 10 Gb/s. b) Propagation sur 4 000 km de fibre (indice 1,5). c) Recommandations G.114 pour la latence ?

**E2 — DSCP.** Valeurs décimales et binaires de AF11, AF23, AF31, AF41, EF, CS3, CS6. Valeur du ToS pour AF31 ? Quelle IP Precedence correspond à EF ?

**E3 — CoS et Wi-Fi.** CoS de la voix et de la vidéo (802.1p) ? Catégories QoS du Wi-Fi et leurs marquages ?

**E4 — Seau à jetons.** a) CIR 120 Mb/s, Bc 12 Mb : Tc ? Nombre de Tc par seconde ? b) Bc par défaut pour `police 64000` ? pour `police 32000` ? pour `police 50000000` ?

**E5 — Couleurs.** Pour chaque policer (1R2C, srTCM, trTCM) : nombre de seaux, nombre de couleurs, ce qui remplit le second seau, ordre des tests.

**E6 — Lire une politique.**

```
policy-map Q
 class VOIP
  priority level 1 percent 30
 class VIDEO
  priority level 2 percent 20
 class CRITICAL
  bandwidth remaining percent 60
  random-detect dscp-based
 class class-default
  bandwidth remaining percent 40
  fair-queue
```

Appliquée sous un parent `shape average 50000000`. Débit garanti à la voix sous congestion ? À CRITICAL, si la voix et la vidéo consomment tout leur quota ? La configuration est-elle valide ?

**E7 — Modèles.** Pourquoi IntServ passe-t-il mal à l'échelle ? Pourquoi DiffServ n'offre-t-il pas de garantie de bout en bout ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) 12 ms · 120 µs · 1,2 µs. b) 4 000 km / 200 000 km/s = 20 ms. c) ≤ 150 ms pour le temps réel (la qualité ne se dégrade vraiment qu'au-delà de 200 ms), ≤ 400 ms dans tous les cas.
- **E2** : AF11 = 10 (001010) · AF23 = 22 (010110) · AF31 = 26 (011010) · AF41 = 34 (100010) · EF = 46 (101110) · CS3 = 24 (011000) · CS6 = 48 (110000). ToS AF31 = 104. EF ↔ IPP 5.
- **E3** : voix CoS 5, vidéo CoS 4. Platinum (5 / EF), Gold (4 / AF41), Silver (0 / 0, défaut), Bronze (1 / AF11).
- **E4** : a) Tc = 12 000 000 / 120 000 000 × 1 000 = 100 ms ; 10 Tc par seconde. b) max(1 500, 64 000/32 = 2 000) = **2 000 octets** ; max(1 500, 1 000) = **1 500** ; 50 000 000/32 = **1 562 500**.
- **E5** : 1R2C : 1 seau, 2 couleurs. srTCM : 2 seaux, 3 couleurs, Be rempli par le surplus de Bc, tests conform → exceed → violate. trTCM : 2 seaux alimentés par CIR et PIR, 3 couleurs, tests violate → exceed → conform.
- **E6** : 30 % de 50 Mb/s = 15 Mb/s. Reste : 50 − 15 − 10 = 25 Mb/s, dont 60 % = 15 Mb/s pour CRITICAL. Valide : `bandwidth remaining` cohabite avec `priority`, et `random-detect` / `fair-queue` sont accompagnés d'un `bandwidth`.
- **E7** : IntServ maintient un état RSVP par flux sur chaque nœud (et dans les deux sens). DiffServ applique des politiques indépendantes à chaque saut, sans signalisation : rien ne garantit le traitement sur un saut mal configuré.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part04-services/ch14-qos solutions
python3 scripts/lab.py break part04-services/ch14-qos T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Au siège, des paquets EF arrivent du poste PC2 ; en période de charge, la voix du téléphone est dégradée. » | ⭐⭐ |
| **T2** | « Le marquage EF de la voix arrive bien au siège, mais la voix est hachée dès que le WAN est chargé. La file prioritaire de R1 reste vide. » | ⭐⭐ |
| **T3** | « Pertes aléatoires sur le WAN, toutes classes confondues, voix comprise ; R1 ne voit presque aucune congestion. » | ⭐⭐⭐ |
| **T4** | « L'application critique arrive au siège presque entièrement en AF22/AF23, et souffre beaucoup sous charge. » | ⭐⭐ |
| **T5** | « Depuis les postes, l'accès aux serveurs est devenu très lent ; le téléphone n'a aucun problème. » | ⭐⭐ |
| **T6** | « La voix n'a plus aucune priorité ; au siège, le compteur EF ne bouge plus. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : la politique `MARK-PC` n'est plus appliquée sur R1 e0/1 : la frontière de confiance a disparu, les marquages du PC passent tels quels (et remplissent la file prioritaire). Correction : `service-policy input MARK-PC` sur e0/1.
- **T2** : la class-map `VOICE` correspond désormais à AF41 : la voix (EF) tombe dans class-default en sortie. Correction : `match dscp ef` (et retirer `match dscp af41`).
- **T3** : le lisseur parent est à 2 Mb/s, au-dessus du contrat : R1 ne voit pas de congestion (pas de mise en file), et le policer du FAI jette le surplus aveuglément. Correction : `shape average 1000000`.
- **T4** : le trTCM de `CRITICAL-IN` a des débits dix fois trop bas (CIR 25,6 kb/s, PIR 51,2 kb/s) : presque tout est remarqué AF22/AF23, que WRED jette en priorité. Correction : `police cir 256000 pir 512000 …`.
- **T5** : l'ACL `ACL-STREAMING` contient aussi 172.16.30.0/24 : le trafic vers les serveurs est classé scavenger (testé en premier dans `MARK-PC`), remarqué CS1 et policé à 64 kb/s. Correction : supprimer la ligne `permit ip any 172.16.30.0 0.0.0.255` de l'ACL.
- **T6** : la classe `VOICE` a été retirée de `MARK-PHONE` : tout le trafic du téléphone tombe dans class-default et est remarqué DSCP 0. Correction : recréer `class VOICE` avec `set dscp ef` **avant** class-default.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part04-services/ch14-qos
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 14` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Les trois causes principales des problèmes de qualité ? Les quatre composantes du délai ?
2. Différence entre IntServ et DiffServ ?
3. Les trois briques de MQC ? Que contient class-default ?
4. `match-all` ou `match-any` par défaut ?
5. Où classifier et marquer ? Qu'est-ce que la frontière de confiance ?
6. Taille et position du champ PCP ? Du champ DSCP ? Combien de valeurs ?
7. Formule AF ? Valeur d'EF ? Rôle de CS1 ?
8. Policer ou lisseur : différences, sens d'application, effet sur TCP ?
9. Formules Tc et Bc ? Bc par défaut d'un policer ?
10. Différence entre srTCM et trTCM ?
11. Pourquoi LLQ plutôt que PQ ? Que se passe-t-il quand la file prioritaire dépasse son quota ?
12. Pourquoi WRED plutôt que tail drop ?

<details>
<summary>✅ Réponses</summary>

1. Manque de bande passante, latence et gigue, pertes. Propagation, sérialisation, traitement (fixes) et variation de délai (variable).
2. IntServ réserve par flux avec RSVP (état sur chaque nœud) ; DiffServ classe et marque, puis applique un traitement par saut, sans signalisation.
3. Class-map, policy-map, service-policy. class-default reçoit tout le trafic non classé.
4. `match-all` (ET).
5. Au plus près de la source ; la frontière de confiance est le point où l'on accepte (ou réécrit) les marquages reçus.
6. PCP : 3 bits dans l'étiquette 802.1Q (8 valeurs). DSCP : 6 bits du champ DS (ex-ToS), 64 valeurs, plus 2 bits d'ECN.
7. AF*xy* = 8*x* + 2*y* ; EF = 46 ; CS1 = scavenger (moins que best effort).
8. Le policer jette ou remarque (entrée ou sortie, provoque des retransmissions TCP) ; le lisseur met en file et retarde (sortie seulement, moins de retransmissions, ajoute de la gigue).
9. Tc = Bc / CIR × 1 000 (ms) ; Bc = CIR × Tc / 1 000. Bc par défaut : max(1 500 octets, CIR/32).
10. srTCM : un débit, le second seau reçoit le surplus du premier. trTCM : deux débits (CIR et PIR), deux seaux indépendants, violate testé en premier.
11. PQ peut affamer les autres files ; LLQ police la file prioritaire en cas de congestion. Au-delà de son quota (congestion), le trafic prioritaire est jeté.
12. Le tail drop jette tout d'un coup et provoque la synchronisation globale de TCP ; WRED jette au hasard avant saturation, et davantage les marquages à forte probabilité de rejet.
</details>

**Checklist** — je sais :

- [ ] calculer délais de sérialisation et paramètres de seau à jetons ;
- [ ] écrire class-maps, policy-maps et politiques hiérarchiques ;
- [ ] marquer et placer la frontière de confiance ;
- [ ] configurer et lire 1R2C, srTCM et trTCM ;
- [ ] lisser au débit d'un contrat et construire LLQ + CBWFQ + WRED ;
- [ ] **lire** n'importe quelle configuration QoS et en déduire les débits garantis.

## 13. Pour aller plus loin

- Le chapitre 15 aborde les services IP : NTP, PTP, FHRP (HSRP, VRRP, GLBP) et NAT.
- ➡️ [Chapitre 15 — IP Services](../ch15-ip-services/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. L'item 1.4 est « **interpret** » : la moitié des points vient des **prédictions écrites**. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part04-services/ch14-qos solutions`.

**Contexte.** Le contrat WAN de l'agence passe à **2 Mb/s** et la visioconférence arrive sur le port téléphone (le terminal marque sa vidéo **AF41**). La direction exige que la vidéo ne puisse jamais affamer les données critiques.

**Partie A — Interpréter (sans rien taper, 8 min)**

1. Lis `show policy-map MARK-PC` : donne Bc et Tc du policer de la classe SCAVENGER-IN, et explique ce qu'il advient d'un paquet « rouge » dans CRITICAL-IN.
2. Lis `show policy-map interface Ethernet0/2 output` : à combien de kb/s la voix est-elle limitée en congestion ? Que vaut Bc du shaper, et pourquoi ?
3. Un paquet AF23 et un paquet AF21 arrivent dans une file CRITICAL à profondeur moyenne 30 : lequel WRED risque-t-il de jeter, et pourquoi ?

**Partie B — Configurer (17 min)**

4. Le shaper WAN passe à **2 Mb/s** avec un Tc de **10 ms** (calcule Bc). La LLQ voix reste à 30 % **du nouveau débit**.
5. Nouvelle classe **VIDEO** (DSCP AF41) : confiance sur le port téléphone (le marquage AF41 est conservé, tout le reste du port téléphone hors EF/AF41 passe à défaut), et en sortie WAN `bandwidth remaining percent 30`, avec WRED par DSCP. Les autres classes « remaining » sont ajustées pour totaliser 100 : CRITICAL 40, SCAVENGER 5, class-default 25.
6. Le policer du streaming passe à **128 kb/s** avec un Bc de **8 000 octets**. Prédiction : nouveau Tc.
7. Test : depuis PC1, `ping 172.16.30.1 repeat 20 tos 136` (AF41 = 34 × 4) : la classe VIDEO de `show policy-map interface Ethernet0/2 output` doit compter 20 paquets ; depuis PC2 avec `tos 136` : **0** paquet dans VIDEO (remarqué à la frontière).

**Contraintes**

- C1 : une seule politique en sortie de e0/2 (la hiérarchie parent/enfant existante est modifiée, pas remplacée).
- C2 : aucune seconde classe `priority`.
- C3 : pas de `match access-group` pour la vidéo : classification par DSCP uniquement.

**Grille (10 points)** : partie A (3 : 1 par question) · shaper 2 Mb/s, Bc juste (2) · classe VIDEO entrée + sortie + WRED (2) · pourcentages cohérents (1) · policer 128 k / Bc 8000 et Tc (1) · test (1).

```bash
python3 scripts/lab.py check part04-services/ch14-qos --level 4
```

<details>
<summary>✅ Corrigé</summary>

**A1** : Bc = 64 000 / 32 = 2 000 octets, Tc = 2 000 × 8 / 64 000 = 0,25 s. Un paquet rouge (au-delà du PIR 512 kb/s) est **transmis** remarqué AF23 : le policer ne jette pas, il dégrade.
**A2** : 30 % de 1 Mb/s = **300 kb/s** (`Priority: 30% (300 kbps)`) ; Bc = 4 000 bits car Tc par défaut = 4 ms au-dessus de 320 kb/s (1 000 000 × 0,004).
**A3** : AF23 : son seuil minimum WRED est le plus bas (drop precedence 3), il est jeté en premier ; AF21 a le seuil le plus haut.

```
! R1
class-map match-all VIDEO
 match dscp af41
policy-map MARK-PHONE
 class VIDEO
  set dscp af41
! (l'ordre : VOICE, VIDEO, puis class-default → set dscp default)
policy-map WAN-QUEUING
 class VIDEO
  bandwidth remaining percent 30
  random-detect dscp-based
 class CRITICAL
  bandwidth remaining percent 40
 class SCAVENGER
  bandwidth remaining percent 5
 class class-default
  bandwidth remaining percent 25
policy-map WAN-SHAPER
 class class-default
  shape average 2000000 20000
policy-map MARK-PC
 class SCAVENGER-IN
  police 128000 8000 conform-action transmit exceed-action drop
```

- **Exigence 4** : Bc = CIR × Tc = 2 000 000 × 0,010 = **20 000 bits** (`shape average 2000000 20000`). La LLQ reste « 30 % » : IOS recalcule 600 kb/s tout seul, c'est l'intérêt du pourcentage.
- **Exigence 5** : la classe VIDEO doit être placée **avant** `class-default` dans `MARK-PHONE` ; sur IOS, une classe ajoutée se place avant class-default automatiquement. Le PC2 qui envoie AF41 passe par `MARK-PC` où rien ne reconnaît AF41 → `class-default` → `set dscp default` : 0 dans VIDEO en sortie (c'est la frontière de confiance qui travaille, pas une ACL).
- **Exigence 6** : Tc = 8 000 × 8 / 128 000 = **0,5 s** (plus long que le défaut 0,25 s : rafales de 8 000 octets tolérées).
- Pièges : taper `bandwidth percent` (refusé car la politique est en `remaining`) ; ajouter `priority` à VIDEO (C2) ; oublier `random-detect` sur VIDEO.
</details>
