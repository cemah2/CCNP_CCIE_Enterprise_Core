# Chapitre 19 — Understanding Wireless Roaming and Location Services

| | |
|---|---|
| 📖 **Livre** | Chapitre 19 « Understanding Wireless Roaming and Location Services » (p. 572-589) |
| 🎯 **Blueprint ENCOR v1.2** | — (domaine Wireless retiré de la v1.2) |
| 🏷️ **Tags** | 📘 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 1 h 30 · Labs ≈ 3 h |
| 🖥️ **Ressources EVE-NG** | lab partagé du chapitre 18 (2 vWLC, R1, SW1) ≈ 5 Go |
| ✅ **Prérequis** | Chapitre 18 terminé (lab construit, assistant des vWLC fait) |

> Sans AP ni client, on ne peut pas **voir** une itinérance. On construit donc tout ce qui la rend possible entre deux contrôleurs (groupe de mobilité, tunnels entre WLC, ancre invités, 802.11r), on le vérifie par les commandes et les captures, et l'on s'entraîne à suivre les tables de clients sur des scénarios papier.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Décrire l'itinérance entre AP autonomes et entre AP d'un même WLC.
- Distinguer itinérance intercontrôleur de niveau 2 et de niveau 3 (ancre, foreign, tunnel entre WLC).
- Expliquer les accélérateurs d'itinérance : CCKM, mise en cache des clés, 802.11r.
- Configurer un groupe de mobilité et une ancre statique pour les invités.
- Décrire la différence entre groupe de mobilité, liste de mobilité et domaine.
- Expliquer la localisation des clients : RSS, trilatération, empreinte RF, serveurs de localisation.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Roaming Overview · Roaming Between Autonomous APs | 574-577 | §4.1 · Ex. E1 |
| Intracontroller Roaming | 577-578 | §4.1 · Ex. E2 |
| Roaming Between Centralized Controllers (CCKM, key caching, 802.11r) | 578-579 | §4.2 · Lab 2.2 · Ticket T6 |
| Layer 2 Roaming | 579-581 | §4.3 · Ex. E3 |
| Layer 3 Roaming (ancre, foreign, ancre statique) | 581-583 | §4.3 · Lab 1.3, 2.1 · Tickets T3, T4, T5 |
| Scaling Mobility with Mobility Groups | 583-584 | §4.4 · Lab 1.1, 1.2 · Tickets T1, T2 |
| Locating Devices in a Wireless Network | 584-587 | §4.5 · Ex. E6, E7 |

## 3. La topologie

![Topologie du lab sans-fil](lab/topology.svg)

Même lab que le chapitre 18 (`wireless-netcorp`).

**État de départ** : solution du chapitre 18.

```bash
python3 scripts/lab.py push part06-wireless/ch19-roaming-location initial
```

> `push` envoie aux WLC des listes de commandes AireOS. Les lignes déjà appliquées peuvent produire des avertissements (« already exists ») : c'est normal.

## 4. Les concepts en schémas

### 4.1 Les cas simples

| Cas | Qui garde l'état du client ? | Ce qui se passe à l'itinérance |
|---|---|---|
| AP autonomes | chaque AP (sa table d'associations) | le client se réassocie au nouvel AP ; les switchs réapprennent sa MAC |
| Même WLC (intracontrôleur) | le WLC, pour tous ses AP | le WLC met à jour le tunnel CAPWAP associé au client : rapide, VLAN inchangé |

Une réassociation (*Reassociation Request*) indique que le client vient d'un autre AP du même ESS.

### 4.2 Accélérer l'authentification

| Mécanisme | Principe |
|---|---|
| CCKM | un contrôleur garde les clés des clients et les distribue aux AP (Cisco, clients CCX) |
| Mise en cache des clés | le client garde les clés de ses associations précédentes et les présente en revenant (WPA2) |
| 802.11r (Fast BSS Transition) | le client obtient des clés pour l'AP cible **avant** l'itinérance |

Ces mécanismes ne fonctionnent qu'entre WLC du **même groupe de mobilité**.

### 4.3 Itinérance entre contrôleurs

```mermaid
flowchart LR
    subgraph L2 ["Niveau 2 : même VLAN des deux côtés"]
      direction TB
      A1["WLC1<br/>VLAN 50"] -->|"entrée du client<br/>transférée"| A2["WLC2<br/>VLAN 50"]
    end
    subgraph L3 ["Niveau 3 : sous-réseaux différents"]
      direction TB
      B1["WLC1 = ANCRE<br/>sous-réseau d'origine"] <-->|"tunnel entre WLC<br/>(trafic du client)"| B2["WLC2 = FOREIGN<br/>client associé ici"]
    end
```

- **Niveau 2** : le client garde son adresse ; WLC2 prend simplement l'entrée du client.
- **Niveau 3** : le client garde son adresse ; son trafic revient à l'**ancre** par un tunnel entre contrôleurs (CAPWAP sur le 9800 ; sur AireOS 8.7, EoIP par défaut, CAPWAP avec la « nouvelle mobilité »).
- **Ancre statique** : on choisit l'ancre (souvent un WLC en DMZ pour les invités). Tout le trafic invité y est tunnelé, quel que soit le WLC où le client s'associe.

### 4.4 Groupes, listes et domaine de mobilité

```mermaid
flowchart TB
    subgraph D ["Domaine de mobilité (liste de mobilité de chaque WLC, jusqu'à 72 entrées)"]
      subgraph G1 ["Groupe NETCORP (jusqu'à 24 WLC)"]
        W1["WLC1"]
        W2["WLC2"]
      end
      subgraph G2 ["Groupe NETCORP-BR"]
        W3["WLC3"]
      end
    end
    W1 <-->|"itinérance rapide<br/>(clés partagées)"| W2
    W2 <-->|"itinérance possible,<br/>authentification complète"| W3
```

Deux WLC qui ne se connaissent pas (absents de la liste de l'autre) : pas d'itinérance, le client recommence tout.

### 4.5 Localiser un client

| Méthode | Principe |
|---|---|
| AP d'association | précision = la cellule de l'AP |
| RSS d'un AP | une distance → un cercle |
| RSS de 3 AP ou plus | intersection des cercles (trilatération) |
| Empreinte RF | calibration de la carte (mesures réelles ou modèles : bureaux cloisonnés, plafonds hauts, extérieur) |
| Plateforme | WLC → Catalyst Center / Prime → serveur de localisation (Cisco Spaces, MSE, CMX) ; les *probe requests* entendues par plusieurs AP alimentent le calcul |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Le groupe de mobilité

1. Sur chaque WLC : `show mobility summary`. Repère le domaine (saisi dans l'assistant) et la ligne du contrôleur local : note sa MAC.
2. Sur WLC1 : `config mobility group member add <MAC de WLC2> 172.16.99.22 NETCORP`. Sur WLC2, l'inverse avec la MAC de WLC1.
3. Attends 30 s, puis `show mobility summary` : l'état doit passer à **Up** des deux côtés.

> Dans les fichiers de solution, la MAC est écrite `{{mac:WLC2}}` : `lab.py` la remplace par la MAC lue sur le contrôleur.

### Lab 1.2 — Tester les chemins entre WLC

```
mping 172.16.99.22     ! chemin de contrôle de la mobilité
eping 172.16.99.22     ! chemin de données (EoIP)
```

Les deux doivent répondre. Que signifierait un `mping` qui répond et un `eping` qui échoue ?

### Lab 1.3 — L'interface invités sur WLC2

Sur WLC2 : interface dynamique **guest** (VLAN 40, 172.16.40.22, passerelle et DHCP 172.16.40.254). Sur R1 : pool **WIFI-GUEST** (172.16.40.0/24, plage .100-.199, bail de 4 h).

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Ancre statique pour les invités (📖 Layer 3 Roaming)

Crée le WLAN 3 **NETCORP-GUEST** sur les deux WLC, **avec exactement la même sécurité** (ouvert pour l'instant ; la WebAuth arrive au chapitre 20). WLC2 est l'ancre : sur WLC2 le WLAN sort sur l'interface guest et s'ancre sur lui-même ; sur WLC1 il s'ancre sur 172.16.99.22.

<details>
<summary>💡 Solution</summary>

WLC2 :
```
config wlan create 3 NETCORP-GUEST NETCORP-GUEST
config wlan interface 3 guest
config wlan security wpa disable 3
config wlan mobility anchor add 3 172.16.99.22
config wlan enable 3
```
WLC1 :
```
config wlan create 3 NETCORP-GUEST NETCORP-GUEST
config wlan security wpa disable 3
config wlan mobility anchor add 3 172.16.99.22
config wlan enable 3
show mobility anchor
```
Sur WLC1, l'interface du WLAN 3 importe peu : le trafic des invités part dans le tunnel vers WLC2.
</details>

### Lab 2.2 — 802.11r (📖 Roaming Between Centralized Controllers)

Active Fast Transition sur le WLAN 1 des deux WLC, avec la gestion des clés FT 802.1X. Vérifie avec `show wlan 1`.

<details>
<summary>💡 Solution</summary>

```
config wlan disable 1
config wlan security ft enable 1
config wlan security wpa akm ft 802.1x enable 1
config wlan enable 1
```
</details>

## 7. Niveau 3 — défis

**D1 — Mesurer.** Combien de temps faut-il pour qu'un membre de mobilité passe de *Up* à *Down* quand on coupe le lien ? Retrouve les paramètres dans `show mobility summary` (keepalive) et vérifie en retirant le VLAN 99 du trunk de WLC2.

**D2 — Deux groupes.** Place WLC2 dans un autre groupe (NETCORP-BR) en le gardant dans la liste de WLC1. L'itinérance reste-t-elle possible ? Qu'est-ce qui se dégrade ?

**D3 — Équilibrer.** Un WLC de secours sert d'ancre invités pour 30 WLC répartis dans le pays. Quelle limite du livre rencontres-tu, et comment l'organiser ?

<details>
<summary>✅ Pistes</summary>

- **D1** : intervalle × nombre de keepalives (par défaut 10 s × 3) : environ 30 s.
- **D2** : oui, l'itinérance reste possible (le WLC est dans la liste), mais sans mise en cache des clés ni CCKM ni 802.11r : authentification complète.
- **D3** : un groupe de mobilité compte au plus 24 WLC, une liste de mobilité 72 entrées. Répartis les WLC en plusieurs groupes, tous présents dans la liste de l'ancre.
</details>

## 8. Wireshark

| # | Point de capture | Ce qu'il faut trouver |
|---|---|---|
| W1 | SW1 e0/2 (WLC2), filtre `udp.port == 16666` | messages de contrôle de mobilité (keepalives toutes les 10 s) entre .21 et .22 |
| W2 | même point pendant `eping 172.16.99.22` sur WLC1 | paquets EoIP (`ip.proto == 97`) : c'est le chemin de données des invités |
| W3 | même point après le ticket T2 | keepalives sans réponse côté WLC2 |

## 9. Exercices papier

**E1 — Autonome.** Un client passe de AP-1 à AP-2 (autonomes, même VLAN). Quelles tables changent, et où ?

**E2 — Intracontrôleur.** Même scénario avec deux AP sur le même WLC : qu'est-ce qui change dans le WLC ?

**E3 — Niveau 2 ou 3 ?** WLC1 met le WLAN dans 172.16.50.0/24, WLC2 dans 172.17.50.0/24. Type d'itinérance ? Quel WLC devient ancre, lequel foreign ?

**E4 — Mécanismes.** Lequel : a) le client garde ses clés précédentes ; b) un contrôleur central distribue les clés ; c) amendement IEEE qui négocie les clés avant de quitter l'AP ?

**E5 — Groupes.** Quatre WLC : A et B dans le groupe 1, C et D dans le groupe 2, et tous dans la liste de chacun. Un client passe de B à C : que se passe-t-il ?

**E6 — Localisation.** Pourquoi la puissance reçue d'un seul AP ne suffit-elle pas à placer un client ?

**E7 — Empreinte RF.** Quel problème corrige-t-elle ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : AP-1 retire le client de sa table, AP-2 l'ajoute ; les switchs réapprennent sa MAC sur le port d'AP-2.
- **E2** : le WLC associe désormais le client au tunnel CAPWAP d'AP-2 ; le client garde son VLAN et son adresse.
- **E3** : niveau 3 ; WLC1 (premier contrôleur du client) devient l'ancre, WLC2 le foreign.
- **E4** : a) mise en cache des clés ; b) CCKM ; c) 802.11r.
- **E5** : l'itinérance fonctionne, mais sans partage des clés : authentification complète.
- **E6** : une distance seule donne un cercle autour de l'AP ; il faut au moins trois AP.
- **E7** : la perte réelle (murs, mobilier) n'est pas celle de l'espace libre : la calibration rapproche le calcul de la réalité.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part06-wireless/ch19-roaming-location solutions
python3 scripts/lab.py break part06-wireless/ch19-roaming-location T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Les utilisateurs doivent se réauthentifier complètement en passant d'un bâtiment à l'autre. » | ⭐⭐ |
| **T2** | « WLC1 voit WLC2 *Down* dans le groupe de mobilité ; le réseau entre eux fonctionne. » | ⭐⭐ |
| **T3** | « Les invités associés à WLC1 recevraient une adresse du VLAN corp au lieu du VLAN 40. » | ⭐⭐ |
| **T4** | « Plus aucun invité ne pourrait passer par WLC1 : l'ancre refuse les clients. » | ⭐⭐⭐ |
| **T5** | « R1 ne joint plus 172.16.40.22 ; la mobilité est Up. » | ⭐ |
| **T6** | « Les téléphones Wi-Fi coupent la voix à chaque changement d'AP sur NETCORP-CORP. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : WLC2 est déclaré dans le groupe NETCORP-BR sur WLC1. Correction : supprimer le membre et le réajouter avec le groupe NETCORP.
- **T2** : WLC2 ne connaît plus WLC1 (membre supprimé). Correction : `config mobility group member add <MAC de WLC1> 172.16.99.21 NETCORP` sur WLC2.
- **T3** : l'ancre du WLAN 3 a été retirée sur WLC1 : les invités sortent localement. Correction : `config wlan mobility anchor add 3 172.16.99.22` (WLAN désactivé).
- **T4** : WPA a été réactivé sur le WLAN 3 de WLC2 : la sécurité diffère entre ancre et foreign. Correction : `config wlan security wpa disable 3` sur WLC2.
- **T5** : VLAN 40 retiré du trunk SW1 e0/2. Correction : `switchport trunk allowed vlan add 40`.
- **T6** : 802.11r désactivé sur le WLAN 1 de WLC1. Correction : `config wlan security ft enable 1` (WLAN désactivé).
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part06-wireless/ch19-roaming-location
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 19` (20 questions, corrigé immédiat ; `--examen` pour le chrono). Sorties à savoir lire : [`lab/expected-outputs.md`](lab/expected-outputs.md).

1. Différence entre Association Request et Reassociation Request ?
2. Pourquoi l'itinérance intracontrôleur est-elle rapide ?
3. Itinérance de niveau 2 ou 3 : qu'est-ce qui décide ?
4. Rôles d'ancre et de foreign ?
5. Pourquoi une ancre statique pour les invités ?
6. CCKM, mise en cache des clés, 802.11r ?
7. Taille maximale d'un groupe et d'une liste de mobilité ?
8. Deux WLC dans des groupes différents mais dans les listes l'un de l'autre ?
9. Comment localiser un client avec la puissance reçue ?
10. Où est calculée la position d'un client ?

<details>
<summary>✅ Réponses</summary>

1. L'association crée une nouvelle association ; la réassociation sert à passer d'un AP à un autre en conservant l'état.
2. Le WLC connaît déjà le client : il change seulement le tunnel CAPWAP qui le dessert.
3. Le sous-réseau (VLAN) du WLAN sur les deux contrôleurs : identique → niveau 2, différent → niveau 3.
4. Ancre : WLC d'origine, qui garde le sous-réseau du client ; foreign : WLC où le client est associé, qui tunnelle son trafic vers l'ancre.
5. Pour faire sortir tout le trafic invité à un seul endroit (souvent une DMZ), quel que soit le WLC.
6. Voir §4.2.
7. 24 WLC par groupe, 72 entrées par liste.
8. Itinérance possible, mais sans partage des clés : authentification complète.
9. Avec la puissance reçue par au moins trois AP (trilatération), corrigée par l'empreinte RF.
10. Sur un serveur de localisation (Cisco Spaces, MSE, CMX), à partir des données transmises par les WLC.
</details>

**Checklist** — je sais :

- [ ] décrire chaque cas d'itinérance et les tables impliquées ;
- [ ] configurer et vérifier un groupe de mobilité ;
- [ ] configurer une ancre statique et tester les chemins (`mping`, `eping`) ;
- [ ] activer 802.11r ;
- [ ] expliquer la localisation des clients.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 18 — Wireless Infrastructure](../ch18-wireless-infrastructure/README.md)
- ➡️ [Chapitre 20 — Authenticating Wireless Clients](../ch20-wireless-auth/README.md)
