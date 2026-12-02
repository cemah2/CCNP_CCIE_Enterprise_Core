# Chapitre 31 — Module Δ v1.2 : ce que le blueprint ajoute au livre

| | |
|---|---|
| 📖 **Livre** | Chapitre 31 « ENCOR 350-401 Exam Updates » (p. 932-935) : le livre renvoie aux mises à jour en ligne ; ce module les traite |
| 🎯 **Blueprint ENCOR v1.2** | 3.3.d SSM, **bidir, MSDP** · 4.5 Catalyst Center, workflows **AI-powered** · 1.2 / 6.4 vocabulaire **Catalyst SD-WAN** · 5.3 sécurité des API REST · 5.4.d TrustSec et MACsec |
| 🏷️ **Tags** | 🎯 tout le chapitre (contenu hors livre) |
| ⏱️ **Durée** | Lecture ≈ 2 h · Lab ≈ 3 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 4 routeurs et 3 hôtes IOL ≈ 3 Go |
| ✅ **Prérequis** | Chapitre 13 (multicast), 23 (fabrics), 24 (assurance), 25, 28 |

> Le livre (2e édition) suit le blueprint v1.1. La v1.2 s'applique depuis le 19 mars 2026 : ce module rassemble ce qui manque, avec un lab multicast pour les deux protocoles nouveaux (Bidir-PIM, MSDP) et des fiches pour le reste.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Ce qui change en v1.2](#2-ce-qui-change-en-v12) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Décrire et configurer Bidir-PIM ; expliquer le DF et l'absence d'état (S,G).
- Décrire et configurer MSDP entre deux domaines PIM ; expliquer les messages SA.
- Comparer ASM, SSM, Bidir-PIM et MSDP, et savoir lequel utiliser.
- Décrire les workflows classiques et à base d'IA de Catalyst Center.
- Utiliser le vocabulaire Catalyst SD-WAN de la v1.2.
- Décrire les bonnes pratiques de sécurité des API REST, et TrustSec et MACsec.

## 2. Ce qui change en v1.2

| Changement | Dans le workbook |
|---|---|
| Domaine 6 renommé *Automation and Artificial Intelligence* (15 %) | ch. 28, 29 ; §4.4 ici |
| Multicast étendu : SSM, **bidir, MSDP** (3.3.d) | ch. 13 (SSM) ; **lab de ce chapitre** (bidir, MSDP) |
| DNA Center → **Catalyst Center**, avec workflows **AI-powered** (4.5) | ch. 24 §4.5 ; §4.4 ici |
| Cisco SD-WAN → **Catalyst SD-WAN** : vManage, vSmart, vBond, vAnalytics → Manager, Controller, Validator, Analytics | ch. 23 ; §4.5 ici |
| Sécurité des API REST (5.3) | ch. 28 §4.7 ; §4.6 ici |
| TrustSec et MACsec (5.4.d) | ch. 25 §4.6-4.7 ; §4.7 ici |
| **Retiré** : le sans-fil (passé à la filière CCNP Wireless) | ch. 17-21 gardés en 📘 |
| **Retiré** : la comparaison des mécanismes de commutation matérielle et logicielle (CEF, CAM, TCAM, FIB, RIB, adjacences) | ch. 1 : utile pour comprendre, plus exigé |

La table complète blueprint ↔ livre ↔ workbook est dans [00-setup/06](../../00-setup/06-blueprint-v1.2.md).

## 3. La topologie

![Topologie du chapitre 31](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| R1 | RP du siège (ASM 239.1.0.0/16), RP bidir (239.2.0.0/16), pair MSDP | Lo0 10.255.255.1 · Lo1 10.255.1.1 |
| R2 | premier et dernier saut du siège | Lo0 10.255.255.2 · .254 des LAN 172.16.30.0/24 et 172.16.10.0/24 |
| R3 | RP de l'agence, pair MSDP | Lo0 10.255.255.3 |
| R4 | dernier saut de l'agence (IGMPv3) | Lo0 10.255.255.4 · 172.17.10.254 |
| SRC1 | source | 172.16.30.50 |
| PC1 | récepteur bidir 239.2.2.2 | 172.16.10.11 |
| PC2 | récepteur 239.1.1.1 (puis SSM 232.1.1.1) | 172.17.10.11 |

**État de départ** : OSPF, PIM-SM sur toutes les interfaces, `ip pim ssm default` partout, RP statiques **par domaine** (le siège ne connaît que R1, l'agence que R3). PC2 est abonné à 239.1.1.1, mais rien n'arrive : l'agence ne sait pas qu'une source existe au siège.

```bash
python3 scripts/lab.py build part10-final/ch31-delta-v12 --start
```

## 4. Les concepts en schémas

### 4.1 Bidir-PIM

```mermaid
flowchart LR
    S1["Source"] -->|"remonte vers le RP<br/>(par le DF de chaque segment)"| RP["RP bidir<br/>(adresse, pas forcément un routeur)"]
    S2["Autre source"] --> RP
    RP -->|"redescend l'arbre partagé (*,G)"| R1["Récepteurs"]
```

| | PIM-SM (ASM) | Bidir-PIM |
|---|---|---|
| Arbres | partagé puis arbre de plus court chemin (S,G) | **un seul arbre partagé bidirectionnel** (*,G) |
| Enregistrement des sources | Register vers le RP | aucun : le trafic remonte vers le RP |
| États | (*,G) **et** (S,G) | **(*,G) seulement** : très économe |
| Anti-boucle | RPF vers la source ou le RP | **DF** (*designated forwarder*) élu par segment pour chaque RP |
| Usage | général | beaucoup de sources et de récepteurs (visioconférence, marchés financiers) |

Le RP bidir peut être une adresse *fantôme* : le trafic remonte vers le lien qui la porte. Configuration : `ip pim bidir-enable` et `ip pim rp-address <RP> <ACL> bidir` sur **tous** les routeurs du domaine.

### 4.2 MSDP

```mermaid
sequenceDiagram
    participant S as Source (siège)
    participant RA as RP siège (R1)
    participant RB as RP agence (R3)
    participant R as Récepteur (agence)
    S->>RA: Register (172.16.30.50, 239.1.1.1)
    RA->>RB: MSDP SA (source, groupe, RP d'origine) — TCP 639
    R->>RB: (*,239.1.1.1) via IGMP + PIM Join
    RB->>RA: PIM Join (S,G) vers la source, à travers le domaine du siège
    S-->>R: Flux par l'arbre (S,G) inter-domaine
```

MSDP relie des **RP de domaines PIM différents** (ou les RP d'une même adresse en *Anycast RP*). Il ne transporte que l'**annonce** des sources (SA) ; les données suivent ensuite l'arbre PIM. Vérification RPF des SA : avec un seul pair MSDP, tout est accepté ; sinon, règles fondées sur BGP / MBGP.

### 4.3 Choisir

| Besoin | Solution |
|---|---|
| Quelques sources connues, récepteurs qui choisissent la source | **SSM** (232.0.0.0/8, IGMPv3) : pas de RP, pas de MSDP, même entre domaines |
| Plusieurs-à-plusieurs, beaucoup de sources | **Bidir-PIM** |
| ASM entre domaines (ou plusieurs RP pour la même adresse) | **MSDP** |
| ASM classique dans un domaine | PIM-SM avec RP (statique, Auto-RP, BSR) |

### 4.4 Catalyst Center : workflows classiques et AI-powered

| Workflow classique | Rôle |
|---|---|
| Design, Policy, Provision | hiérarchie de sites, paramètres, profils ; politiques (VN, groupes) ; déploiement, PnP, ZTP, SWIM |
| Assurance | scores de santé, vues 360°, Network Time Travel, Path Trace (ch. 24) |
| Plateforme (Intent API) | API REST, intégrations (ITSM, ISE), Cisco Workflows (ch. 28) |

| Fonction à base d'IA | Ce qu'elle apporte |
|---|---|
| AI Network Analytics | lignes de base **apprises** propres à chaque réseau (au lieu de seuils fixes), détection d'anomalies, tendances, comparaisons entre sites et avec des réseaux du même secteur |
| Machine Reasoning Engine (MRE) | analyse de cause racine automatisée à partir d'une base de connaissances (expérience du TAC), étapes de correction proposées |
| AI-Enhanced RRM | optimisation radio fondée sur l'historique (côté sans-fil) |
| AI Endpoint Analytics | profilage et classification des terminaux |
| AI Assistant | questions en langage naturel : état du réseau, dépannage, documentation, guides de mise à jour et de conformité ; les propositions restent à valider par l'opérateur |

À retenir pour l'examen : l'IA **assiste** (détecte, corrèle, explique, propose) ; l'opérateur **décide**. Les fonctions d'IA reposent sur la télémétrie collectée par l'assurance et, pour certaines, sur un service cloud.

### 4.5 Catalyst SD-WAN : les nouveaux noms

| v1.1 / livre | v1.2 | Rôle |
|---|---|---|
| vManage | SD-WAN **Manager** | gestion, modèles, API |
| vSmart | SD-WAN **Controller** | OMP, politiques |
| vBond | SD-WAN **Validator** | authentification, orientation, NAT |
| vAnalytics | SD-WAN **Analytics** | analyses |
| vEdge / cEdge | routeurs **WAN Edge** | données (IPsec, BFD) |

### 4.6 Sécurité des API REST (5.3)

| Risque | Parade |
|---|---|
| Interception | HTTPS (TLS) uniquement, certificats vérifiés |
| Vol d'identifiants | jetons à durée de vie courte (ex. jeton de Catalyst Center), OAuth 2.0, clés d'API révocables ; jamais de secret dans le code |
| Droits excessifs | comptes dédiés, **RBAC**, moindre privilège |
| Abus, déni de service | limitation de débit (*rate limiting*), quotas |
| Injection, données malformées | validation des entrées côté serveur, schémas |
| Actions non tracées | journalisation et audit de chaque appel |
| Exposition | API de gestion sur un réseau dédié, ACL, pas d'exposition Internet |

### 4.7 TrustSec et MACsec en une phrase

TrustSec : une politique par **groupes** (SGT) — classification à l'entrée, propagation (en ligne ou SXP), application par SGACL à la sortie. MACsec : chiffrement **802.1AE** saut par saut des trames Ethernet, clés MKA. Détails au [chapitre 25](../../part08-security/ch25-network-access-control/README.md).

## 5. Lab niveau 1 — guidé

### Lab 1.1 — État de départ

`show ip pim rp mapping` sur R2 et R4 : chaque domaine a son RP. Depuis SRC1 : `ping 239.1.1.1 repeat 3`. Pourquoi PC2 ne répond-il pas ? Sur R3 : `show ip mroute 239.1.1.1` (qui y a-t-il ? qui manque ?).

### Lab 1.2 — Bidir-PIM au siège

Sur R1 et R2 :

```
ip pim bidir-enable
ip access-list standard BIDIR-GROUPS
 permit 239.2.0.0 0.0.255.255
ip pim rp-address 10.255.1.1 BIDIR-GROUPS bidir
```

Puis depuis SRC1 : `ping 239.2.2.2 repeat 3` (PC1 répond). Sur R2 : `show ip mroute 239.2.2.2` (drapeau **B**, aucune entrée (S,G)) ; sur R1 : `show ip pim interface df` (DF de chaque segment).

Validation : `python3 scripts/lab.py check part10-final/ch31-delta-v12 --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — MSDP entre les deux RP

Établis une session MSDP entre R1 et R3, sources = Loopback0, puis relance `ping 239.1.1.1` depuis SRC1. PC2 doit répondre.

<details>
<summary>💡 Solution</summary>

R1 :
```
ip msdp peer 10.255.255.3 connect-source Loopback0
ip msdp originator-id Loopback0
```
R3 :
```
ip msdp peer 10.255.255.1 connect-source Loopback0
ip msdp originator-id Loopback0
```
Vérifications : `show ip msdp summary`, `show ip msdp peer`, `show ip msdp sa-cache` (sur R3), `show ip mroute 239.1.1.1` (sur R3 : (*,G) **et** (S,G) avec la source du siège).
</details>

### Lab 2.2 — SSM entre domaines, sans MSDP

PC2 s'abonne à `232.1.1.1 source 172.16.30.50` (IGMPv3, déjà activé sur R4 e0/1). SRC1 pingue 232.1.1.1. Ça marche : pourquoi n'a-t-on besoin ni du RP de l'agence ni de MSDP ? Coupe la session MSDP pour le vérifier.

Toute la solution est dans [`lab/solutions/`](lab/solutions/).

## 7. Niveau 3 — défis

**D1 — Anycast RP.** Donne à R1 et R3 une même Loopback2 10.255.0.100, déclare-la comme RP partout et garde MSDP entre leurs Loopback0. Qu'est-ce que cela apporte ?

**D2 — Filtrer les SA.** Empêche R1 d'annoncer à l'agence les sources des groupes 239.1.100.0/24 (flux réservés au siège).

**D3 — Catalyst Center AI.** Dans le sandbox Catalyst Center de DevNet, cherche les *Issues* et *Insights* : lesquelles viennent d'un seuil fixe, lesquelles d'une ligne de base apprise ?

<details>
<summary>✅ Pistes</summary>

- **D1** : les routeurs rejoignent le RP Anycast le plus proche (routage) ; MSDP synchronise les sources entre les RP. Redondance et partage de charge du RP sans protocole d'élection.
- **D2** : `ip access-list extended SA-OUT`, `deny ip any 239.1.100.0 0.0.0.255`, `permit ip any any`, puis `ip msdp sa-filter out 10.255.255.3 list SA-OUT`.
- **D3** : les problèmes « classiques » viennent de règles et de seuils ; les *AI-driven issues* et les tendances s'appuient sur les lignes de base d'AI Network Analytics (si la fonction est activée).
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | lien R1 – R3 | `msdp` (TCP 639) | `ping 239.1.1.1` depuis SRC1 | *Keepalive* périodiques (60 s), puis un **Source-Active** : `Entry count 1`, RP address 10.255.255.1, (172.16.30.50, 239.1.1.1) ; le premier SA peut contenir *Encapsulated data* (le paquet ICMP) |
| W2 | lien R1 – R2 | `pim.type == 10` ou `pim` + *DF Election* | relancer `ip pim bidir-enable` sur R2 | messages **DF Election** : Offer (métrique vers le RP 10.255.1.1), Winner ; aucun Register (`pim.type == 1`) pour 239.2.2.2 — comparer avec 239.1.1.1 où le Register de R2 apparaît |
| W3 | lien R3 – R4 | `igmp.version == 3` | PC2 s'abonne à 232.1.1.1 source 172.16.30.50 | *Membership Report v3*, record type **ALLOW_NEW_SOURCES** (ou CHANGE_TO_INCLUDE) : groupe 232.1.1.1, source 172.16.30.50 ; puis sur R3–R4 un Join (S,G) PIM sans passer par le RP |
| W4 | lien R1 – R3 | `pim.type == 3` (Join/Prune) | après le SA de W1 | Join (S,G) de R3 vers l'amont de 172.16.30.50 : l'arbre source inter-domaines, déclenché par la SA et le (*,G) local |
| W5 | lien R1 – R3 | `tcp.port == 639 && tcp.flags.syn == 1` | `clear ip msdp peer 10.255.255.3` | l'adresse la plus haute écoute, la plus basse initie la connexion (règle MSDP) : ici R3 (10.255.255.3) accepte, R1 connecte |

> **Procédure.** Pour W1, colonne *Info* : Wireshark décode MSDP nativement ; ouvre le SA pour voir le champ *Entry count* et la source encapsulée. Pour W2, le type PIM 10 = DF Election ; 1 = Register ; 2 = Register-Stop ; 3 = Join/Prune ; 0 = Hello.

## 9. Exercices papier

**E1 — États.** Avec 50 sources et 200 groupes, combien d'entrées dans la table multicast d'un routeur en PIM-SM (au pire) et en Bidir-PIM ?

**E2 — DF.** Que fait le DF d'un segment en Bidir-PIM ? Sur quel critère est-il élu ?

**E3 — MSDP.** Quel port et quel transport ? Qu'est-ce qu'un message SA contient ?

**E4 — Choisir.** a) diffusion IPTV de 20 chaînes, décodeurs IGMPv3 ; b) visioconférence où chacun émet ; c) deux entreprises partenaires qui veulent échanger des flux ASM.

**E5 — Catalyst Center.** Seuil fixe ou ligne de base apprise : « alerte si le temps d'association dépasse 3 s », « temps d'association inhabituel pour ce bâtiment un lundi matin » ?

**E6 — Noms.** Quel composant authentifie les WAN Edge et les oriente vers les autres contrôleurs ?

**E7 — API.** Trois mesures pour sécuriser une API REST de gestion.

<details>
<summary>✅ Corrigés</summary>

- **E1** : PIM-SM : jusqu'à 200 (*,G) + 50 × 200 (S,G) = 10 200 ; Bidir : 200 (*,G).
- **E2** : il est le seul à transmettre vers le RP le trafic du segment (et du RP vers le segment) ; élu sur la meilleure métrique unicast vers le RP (puis la plus haute adresse).
- **E3** : TCP 639 ; adresse de la source, groupe, adresse du RP d'origine.
- **E4** : a) SSM ; b) Bidir-PIM ; c) MSDP entre leurs RP.
- **E5** : seuil fixe ; ligne de base apprise (AI Network Analytics).
- **E6** : SD-WAN Validator (ex-vBond).
- **E7** : HTTPS avec certificats vérifiés, jetons à durée de vie courte et RBAC à moindre privilège (et limitation de débit, journalisation, validation des entrées).
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part10-final/ch31-delta-v12 solutions
python3 scripts/lab.py break part10-final/ch31-delta-v12 T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « La session MSDP entre les RP ne monte plus ; le ping unicast entre les loopbacks fonctionne. » | ⭐⭐ |
| **T2** | « MSDP est Up, mais l'agence ne reçoit plus 239.1.1.1 ; R3 n'a aucune SA pour ce groupe. » | ⭐⭐ |
| **T3** | « MSDP est Up et R3 a bien la SA, mais rien n'arrive à PC2 ; même le flux SSM s'est arrêté. » | ⭐⭐⭐ |
| **T4** | « PC1 ne reçoit plus 239.2.2.2 ; R2 affiche des entrées (S,G) pour ce groupe. » | ⭐⭐ |
| **T5** | « PC2 reçoit 239.1.1.1 mais plus 232.1.1.1. » | ⭐⭐ |
| **T6** | « PC2 ne reçoit plus 239.1.1.1 ; SSM fonctionne et MSDP est Up. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : R3 n'utilise plus Loopback0 comme source : il ouvre la session depuis 10.1.3.3, que R1 n'attend pas. Correction : `ip msdp peer 10.255.255.1 connect-source Loopback0`.
- **T2** : un filtre SA sortant sur R1 bloque 239.1.1.1. Correction : `no ip msdp sa-filter out 10.255.255.3 list 199`.
- **T3** : PIM est désactivé sur R1 e0/1 : MSDP (TCP) passe, mais aucun Join PIM ne traverse le lien inter-domaine. Correction : `ip pim sparse-mode` sur R1 e0/1.
- **T4** : R2 traite 239.2.0.0/16 en PIM-SM (mot-clé `bidir` absent) alors que R1 est en bidir. Correction : `ip pim rp-address 10.255.1.1 BIDIR-GROUPS bidir`.
- **T5** : R4 e0/1 est repassé en IGMPv2 : le rapport (S,G) d'IGMPv3 n'est plus compris. Correction : `ip igmp version 3`.
- **T6** : le RP de l'agence est faux sur R3 (10.255.255.33). Correction : `ip pim rp-address 10.255.255.3`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part10-final/ch31-delta-v12
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 31` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Qu'est-ce qui change en v1.2 par rapport au livre ?
2. Bidir-PIM : arbres, états, rôle du DF ?
3. MSDP : rôle, transport, contenu des SA ?
4. Pourquoi SSM n'a-t-il pas besoin de MSDP ?
5. Qu'est-ce qu'Anycast RP ?
6. Trois fonctions AI-powered de Catalyst Center ?
7. Nouveaux noms des composants SD-WAN ?
8. Cinq bonnes pratiques de sécurité des API ?

<details>
<summary>✅ Réponses</summary>

1. Voir §2 : sans-fil retiré, multicast étendu, Catalyst Center et IA, noms Catalyst SD-WAN, sécurité des API, domaine 6 « Automation and AI ».
2. Un seul arbre partagé bidirectionnel, états (*,G) seulement, un DF par segment transmet vers et depuis le RP.
3. Annoncer les sources actives d'un domaine aux RP des autres domaines ; TCP 639 ; source, groupe, RP d'origine.
4. Le récepteur indique la source : le routeur de dernier saut construit directement l'arbre (S,G), sans RP.
5. Plusieurs RP partagent une même adresse ; MSDP entre eux synchronise les sources.
6. AI Network Analytics (lignes de base, anomalies, comparaisons), Machine Reasoning Engine (cause racine), AI Assistant (langage naturel) ; aussi AI-Enhanced RRM et AI Endpoint Analytics.
7. Manager (vManage), Controller (vSmart), Validator (vBond), Analytics (vAnalytics).
8. HTTPS, jetons courts ou OAuth, RBAC et moindre privilège, limitation de débit, validation des entrées, journalisation, réseau de gestion dédié.
</details>

**Checklist** — je sais :

- [ ] configurer et vérifier Bidir-PIM ;
- [ ] configurer et vérifier MSDP entre deux domaines ;
- [ ] choisir entre ASM, SSM, Bidir-PIM et MSDP ;
- [ ] décrire les workflows classiques et à base d'IA de Catalyst Center ;
- [ ] utiliser les noms Catalyst SD-WAN ;
- [ ] décrire la sécurité des API REST, TrustSec et MACsec.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 30 — Labs d'intégration et examens blancs](../ch30-integration/README.md)
- 📚 [Partie finale — vue d'ensemble](../README.md)

Sources : [Cisco — 350-401 ENCOR v1.2 Exam Topics](https://learningcontent.cisco.com/documents/marketing/exam-topics/350-401-ENCORE-v1.2.pdf) · [Cisco Catalyst Center 3.3.1 Data Sheet](https://www.cisco.com/c/en/us/products/collateral/networking/catalyst-center-3-3-1-ds.html) · [Cisco Catalyst Center 3.2.3 Data Sheet](https://www.cisco.com/c/en/us/products/collateral/cloud-systems-management/dna-center/catalyst-center-3-2-3-ds.html) · [Catalyst Center — FAQ](https://www.cisco.com/c/en/us/products/collateral/cloud-systems-management/dna-center/nb-06-dna-center-faq-cte-en.html)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. Item 3.3.d (SSM, bidir, MSDP) « configure and verify ». État de départ : `lab/solutions/` (Bidir au siège, MSDP R1–R3). Vérification : `check --level 4`.

**Contexte.** NetCorp veut rendre le RP du siège redondant (Anycast RP), étendre Bidir-PIM à l'agence pour une application de salle de marché, et réserver certains flux au siège.

**Exigences**

1. **Anycast RP** : Loopback2 `10.255.0.100/32` sur R1 **et** R3, annoncée en OSPF ; le RP ASM de **tous** les routeurs des deux domaines devient `10.255.0.100` pour `239.1.0.0/16` ; MSDP reste entre les Loopback0 avec `originator-id Loopback0`.
2. Vérifie que R2 et R4 utilisent chacun le RP le plus proche (`show ip rpf 10.255.0.100`) et que PC2 reçoit toujours `239.1.1.1`.
3. **Bidir dans l'agence** : étends Bidir-PIM à R3 et R4 pour `239.2.0.0/16` avec le même RP bidir `10.255.1.1` (R1) ; PC2 s'abonne à `239.2.2.2` ; SRC1 doit recevoir les réponses de PC1 **et** PC2 ; aucune entrée (S,G) ne doit exister pour 239.2.2.2 sur R3.
4. **Filtre SA** : R1 n'annonce pas à R3 les sources des groupes `239.1.100.0/24` ; teste avec `ping 239.1.100.1` depuis SRC1 (PC2 ne doit pas être atteignable même s'il s'abonne).
5. **SSM** : PC2 s'abonne à `232.1.1.1` source `172.16.30.50` ; vérifie que cela fonctionne **avec MSDP coupé** (`shutdown` du pair puis rétablissement).
6. **Prédictions écrites** : (a) quel routeur R4 choisit comme RP Anycast et pourquoi ; (b) ce qui se passe si l'un des deux RP Anycast tombe (délai, mécanisme) ; (c) pourquoi l'élection du DF bidir change sur le lien R1–R3 quand on étend bidir à l'agence.

**Contraintes**

- C1 : les deux domaines gardent des RP statiques (pas d'Auto-RP ni de BSR).
- C2 : le pair MSDP reste `10.255.255.1 ↔ 10.255.255.3` (pas de pair sur l'adresse Anycast).
- C3 : `ip pim ssm default` inchangé.

**Grille (10 points)** : Anycast RP fonctionnel (3) · bidir étendu sans (S,G) (2) · filtre SA (2) · SSM indépendant de MSDP (1) · prédictions (2).

```bash
python3 scripts/lab.py check part10-final/ch31-delta-v12 --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R1 et R3 — Anycast RP
interface Loopback2
 ip address 10.255.0.100 255.255.255.255
 ip pim sparse-mode
 ip ospf 1 area 0
ip msdp originator-id Loopback0
! R1, R2, R3, R4 — RP ASM commun (ACL des groupes ASM)
ip access-list standard ASM-GROUPS
 permit 239.1.0.0 0.0.255.255
no ip pim rp-address 10.255.255.1          ! (siège)  / no ip pim rp-address 10.255.255.3 (agence)
ip pim rp-address 10.255.0.100 ASM-GROUPS
! R3 et R4 — Bidir
ip pim bidir-enable
ip access-list standard BIDIR-GROUPS
 permit 239.2.0.0 0.0.255.255
ip pim rp-address 10.255.1.1 BIDIR-GROUPS bidir
! R1 — filtre SA vers R3
ip access-list extended SA-OUT
 deny   ip any 239.1.100.0 0.0.0.255
 permit ip any any
ip msdp sa-filter out 10.255.255.3 list SA-OUT
! PC2
ip igmp join-group 239.2.2.2
ip igmp join-group 232.1.1.1 source 172.16.30.50
```

- **Vérifications** : `show ip pim rp mapping` (10.255.0.100 partout pour 239.1/16, 10.255.1.1 bidir pour 239.2/16) ; `R4# show ip rpf 10.255.0.100` → via R3 ; `R2# show ip rpf 10.255.0.100` → via R1 ; `R3# show ip mroute 239.2.2.2` → `(*,G)` flags `B`, pas de `(S,G)` ; `R3# show ip msdp sa-cache` sans 239.1.100.x ; `R1# show ip msdp peer 10.255.255.3 | include filter` → `Output (S,G) filter: list SA-OUT`.
- **6a** : R4 suit la route unicast la plus courte vers 10.255.0.100 : R3 (coût OSPF direct) ; R2 choisit R1. Chaque domaine « enregistre » chez son RP le plus proche, et MSDP synchronise.
- **6b** : la Loopback2 de ce RP disparaît d'OSPF (quelques secondes avec BFD/timers rapides, sinon dead-interval) : tous convergent vers l'autre RP ; les (S,G) existants survivent sur l'arbre source ; les nouveaux Register vont au RP restant. Pas d'élection, pas de protocole supplémentaire.
- **6c** : le DF d'un segment est le routeur ayant la meilleure métrique vers le RP bidir (10.255.1.1 sur R1). Sur le lien R1–R3, R1 (métrique 0, il porte le RP) devient DF ; R3 n'a de rôle de DF que sur ses segments vers R4 et le LAN de PC2. Tant que R3/R4 n'étaient pas bidir, ils ne participaient pas à l'élection et le groupe n'y existait pas.
- **Pièges** : oublier `ip pim sparse-mode` sur Loopback2 (le RP doit être une interface PIM) ; laisser l'ancien RP statique (deux mappings pour le même groupe : le plus long préfixe/plus haute adresse gagne, confusion) ; appliquer le `sa-filter` côté R3 en `in` (fonctionne mais contredit l'exigence « R1 n'annonce pas ») ; un routeur sans `bidir-enable` dans le chemin bloque l'élection du DF.
</details>
