# Chapitre 21 — Troubleshooting Wireless Connectivity

| | |
|---|---|
| 📖 **Livre** | Chapitre 21 « Troubleshooting Wireless Connectivity » (p. 608-621) |
| 🎯 **Blueprint ENCOR v1.2** | — (domaine Wireless retiré de la v1.2) |
| 🏷️ **Tags** | 📘 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 1 h · Labs ≈ 3 h |
| 🖥️ **Ressources EVE-NG** | lab partagé + ISE ≈ 21 Go (ISE facultatif : tickets T1 à T6 sans lui) |
| ✅ **Prérequis** | Chapitres 18 à 20 |

> Le livre dépanne avec la vue **Client 360**, la **Radioactive Trace** et les pages d'AP d'un 9800. Sur ton vWLC AireOS, les mêmes informations se lisent en CLI (§4.3). Sans client ni AP, les cas « client » et « AP » se travaillent sur des **sorties d'exemple** écrites pour ce workbook (§9) ; les tickets cassent, eux, la configuration réelle du lab.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Dérouler une méthode de dépannage d'un client : RF, association, authentification, adresse IP.
- Lire l'état d'un client sur le WLC (signal, SNR, AP, canal, sécurité, état d'autorisation).
- Collecter une trace détaillée d'un client.
- Diagnostiquer un AP : état, statistiques de join, radios, utilisation du canal, profils et tags.
- Faire un bilan de santé complet d'une infrastructure sans-fil.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Introduction : conditions d'une association réussie | 609-610 | §4.1 |
| Troubleshooting Client Connectivity from the WLC (Client 360) | 611-613 | §4.2, §4.3 · Lab 1.1 |
| Checking the Client's Association and Signal Status | 613-614 | Ex. E1, E2 |
| Checking the Client Properties · AP Properties · Client Security | 614-615 | Ex. E3 · Tickets T2, T3, T4 |
| Troubleshooting the Client (Radioactive Trace) | 615-617 | Lab 1.2 |
| Troubleshooting Connectivity Problems at the AP (join statistics, radios, tags) | 617-620 | Lab 2.1 · Ex. E4, E5 · Tickets T1, T5, T6 |

## 3. La topologie

![Topologie du lab sans-fil](lab/topology.svg)

**État de départ** : solution du chapitre 20 (tout fonctionne).

```bash
python3 scripts/lab.py push part06-wireless/ch21-wireless-troubleshooting initial
python3 scripts/lab.py check part06-wireless/ch21-wireless-troubleshooting   # bilan de référence
```

## 4. Les concepts en schémas

### 4.1 Les trois conditions d'un client qui fonctionne

```mermaid
flowchart LR
    RF["1. RF<br/>à portée d'un AP,<br/>s'associe au BSS"] --> AUTH["2. Authentification<br/>PSK, 802.1X (AAA)<br/>ou WebAuth"] --> IP["3. Adresse IP<br/>DHCP dans le bon VLAN"]
    RF -.- Q1["Signal, SNR, canal,<br/>WLAN activé, radio activée"]
    AUTH -.- Q2["Clé, RADIUS joignable,<br/>secret, politique ISE"]
    IP -.- Q3["Interface / VLAN, trunk,<br/>DHCP, plage disponible"]
```

Dépanne dans l'ordre : inutile de chercher un problème DHCP chez un client qui n'est pas associé.

### 4.2 États d'un client sur AireOS (*Policy Manager State*)

```mermaid
flowchart LR
    S["START"] --> L2["8021X_REQD<br/>(ou PSK)"] --> C["L2AUTHCOMPLETE"] --> D["DHCP_REQD"] --> W["WEBAUTH_REQD<br/>(si WebAuth)"] --> R["RUN"]
```

L'état où un client reste bloqué indique l'étape fautive.

### 4.3 Du 9800 (livre) à AireOS (lab)

| Besoin | 9800 (GUI) | AireOS 8.7 (CLI) |
|---|---|---|
| Liste des clients | Monitoring > Wireless > Clients | `show client summary` |
| Vue d'un client (AP, canal, RSSI, SNR, sécurité, état) | Client 360 | `show client detail <mac>` |
| Trace détaillée d'un client | Troubleshooting > Radioactive Trace | `debug client <mac>` puis `debug disable-all` |
| Liste et état des AP | Monitoring > Wireless > AP Statistics | `show ap summary` |
| Statistiques de join | onglet Join Statistics | `show ap join stats summary all` · `show ap join stats detailed <mac>` |
| Radios, canal, puissance, utilisation | AP > Radios | `show advanced 802.11a summary` · `show ap auto-rf 802.11a <ap>` |
| Profils et tags d'un AP | AP > Tags | `show ap config general <ap>` (groupe d'AP) |
| Journaux | Monitoring > Logs | `show msglog` · `show traplog` |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Le bilan de santé

Sur chaque WLC, note les résultats :

```
show sysinfo
show interface summary
show wlan summary
show mobility summary
show radius summary
show 802.11a
show 802.11b
show client summary
show ap summary
show ap join stats summary all
show msglog
```

Sur R1 : `show ip dhcp pool`, `show ip dhcp binding`, `show hosts`. Sur SW1 : `show interfaces trunk`.

### Lab 1.2 — Trace d'un client (équivalent Radioactive Trace)

Sans client réel, on observe la mécanique :

```
debug client 00:11:22:33:44:55
show debug
test aaa radius username alice password NetCorpAlice1 wlan-id 1
debug disable-all
```

À quoi sert la MAC du `debug client` ? Que voit-on (ou non) pendant le test RADIUS ? Active ensuite `debug aaa events enable`, refais le test, et compare.

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Lire un AP sans AP

Pour chaque commande de la colonne AireOS du §4.3, écris ce que tu y chercherais pour : a) un AP qui ne rejoint pas le WLC ; b) un AP joint dont les clients sont lents ; c) un AP dont les clients n'ont pas le bon VLAN.

<details>
<summary>💡 Proposition</summary>

- a) `show ap join stats summary all` puis `detailed` : dernière étape atteinte (discovery, join, config), raison de l'échec (DTLS, certificat, image) ; côté réseau : option 43, DNS, routage vers le management du WLC.
- b) `show client detail` (RSSI, SNR, débit), `show advanced 802.11a summary` et `show ap auto-rf` (canal, puissance, utilisation, interférences).
- c) `show ap config general` (groupe d'AP), `show wlan apgroups` (WLAN ↔ interface), `show interface detailed`.
</details>

### Lab 2.2 — Les tickets

Résous les six tickets du §10 en suivant l'ordre du §4.1, en notant pour chacun la **première** commande qui t'a mis sur la piste.

## 7. Niveau 3 — défis

**D1 — Script de bilan.** Étends `checks.py` avec un test de ton choix (par exemple : le WLAN 3 de WLC1 et celui de WLC2 ont la même sécurité).

**D2 — Les tickets en aveugle.** Demande à quelqu'un d'injecter deux tickets au hasard (`break` deux fois, de chapitres 18 à 21 différents) et retrouve-les sans lire les énoncés.

**D3 — Journaux centralisés.** Envoie les journaux des deux WLC vers un serveur syslog (un nœud Linux du lab). Quelle commande AireOS ? Quel niveau choisir ?

<details>
<summary>✅ Pistes</summary>

- **D1** : comparer les lignes `Web Based Authentication` et `Wi-Fi Protected Access` de `show wlan 3` sur les deux WLC.
- **D2** : commence par `lab.py check` du chapitre 21 : les tests en échec désignent la zone.
- **D3** : `config logging syslog host <IP>` et `config logging syslog level warnings` (ou `notifications`) ; vérifier avec `show logging`.
</details>

## 8. Wireshark

| # | Point de capture | Ce qu'il faut trouver |
|---|---|---|
| W1 | SW1 e0/0 (R1), filtre `bootp` | (avec un client Linux du lab dans le VLAN 50) DISCOVER → OFFER → REQUEST → ACK, puis le cas du ticket T3 : DISCOVER sans OFFER |
| W2 | SW1 e0/3 (ISE), filtre `radius` | requêtes et réponses pendant un `test aaa radius` ; leur absence dans les tickets RADIUS du chapitre 20 |
| W3 | SW1 e0/1 (WLC1), filtre `udp.port == 16666` | keepalives de mobilité, et leur disparition au ticket T1 |

## 9. Exercices papier

Les sorties suivantes sont des **exemples écrits pour ce workbook** (format AireOS simplifié).

**E1 — Un client lent.**

```
Client MAC Address............................... 3c:22:fb:10:20:30
AP Name.......................................... AP-2F-EST
Wireless LAN Network Name (SSID)................. NETCORP-CORP
Policy Manager State............................. RUN
Current Rate..................................... m2
Radio Signal Strength Indicator.................. -79 dBm
Signal to Noise Ratio............................ 9 dB
Channel.......................................... 36
```

Diagnostic ? Que vérifier ensuite ?

**E2 — Un client bien placé mais lent.** RSSI −48 dBm, SNR 12 dB. Qu'est-ce qui diffère du cas E1 ?

**E3 — Bloqué.** Trois clients du WLAN NETCORP-GUEST restent en `DHCP_REQD`, un client du WLAN NETCORP-CORP reste en `8021X_REQD`. Quelles pistes pour chacun ?

**E4 — Un AP qui ne joint pas.**

```
Last join error type............................. DTLS handshake failure
Time at last unsuccessful join attempt........... ...
Last AP disconnect reason........................ Heart beat timer expiry
```

Interprète les deux lignes. Quelles causes chercher ?

**E5 — Canal saturé.** Les radios 2,4 GHz de trois AP voisins affichent 85 % d'utilisation du canal, sur les canaux 1, 1 et 6. Que proposes-tu ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : signal faible (−79 dBm) et SNR très bas (9 dB) : le client est loin ou mal placé, il utilise un débit minimal. Vérifier la couverture (autres AP proches ?), le comportement d'itinérance du client et la puissance des AP voisins.
- **E2** : le signal est fort mais le bruit l'est aussi : interférence (analyse de spectre, autre équipement sur le canal).
- **E3** : invités en DHCP_REQD : chemin vers l'ancre (mobilité, EoIP), interface guest et VLAN 40 sur l'ancre, serveur DHCP et plage disponible. Client en 8021X_REQD : RADIUS (serveur activé, joignable, secret), politique ISE, supplicant.
- **E4** : l'AP a déjà été joint puis a perdu le WLC (heartbeats sans réponse : lien, routage, WLC redémarré). Le nouvel essai échoue à l'établissement DTLS : certificats (horloge du WLC ou de l'AP, certificat expiré), filtrage d'UDP 5246, MTU.
- **E5** : deux AP voisins partagent le canal 1 (interférence co-canal) : répartir sur 1, 6 et 11, réduire la puissance, ou désactiver des radios 2,4 GHz et pousser les clients en 5 GHz.
</details>

## 10. Tickets de dépannage

État de départ : **solution** (identique à celle du chapitre 20).

```bash
python3 scripts/lab.py push  part06-wireless/ch21-wireless-troubleshooting solutions
python3 scripts/lab.py break part06-wireless/ch21-wireless-troubleshooting T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Les AP de WLC1 se sont tous déconnectés ; WLC2 voit WLC1 *Down* en mobilité. » | ⭐⭐ |
| **T2** | « Les invités s'associent, la page WebAuth ne s'affiche jamais : ils n'obtiennent pas d'adresse. » | ⭐⭐ |
| **T3** | « Les nouveaux clients de NETCORP-CORP n'obtiennent plus d'adresse ; ceux déjà connectés fonctionnent. » | ⭐⭐ |
| **T4** | « Plus personne ne voit le SSID NETCORP-CORP sur les AP de WLC1. » | ⭐ |
| **T5** | « Sur WLC1, plus aucun client 5 GHz ; le 2,4 GHz est saturé. » | ⭐⭐ |
| **T6** | « WLC2 répond depuis le VLAN 99, mais plus depuis les autres réseaux ; mobilité et RADIUS en panne sur WLC2. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : VLAN 99 retiré du trunk SW1 e0/1 : WLC1 a perdu son management. Correction : `switchport trunk allowed vlan add 99`.
- **T2** : sur WLC2, l'interface guest annonce un serveur DHCP 172.16.40.253 inexistant. Correction : `config interface dhcp dynamic-interface guest primary 172.16.40.254`.
- **T3** : R1 exclut 172.16.50.100-199 : le pool WIFI-CORP n'a plus d'adresse libre. Correction : `no ip dhcp excluded-address 172.16.50.100 172.16.50.199`.
- **T4** : WLAN 1 désactivé sur WLC1. Correction : `config wlan enable 1`.
- **T5** : réseau 802.11a désactivé sur WLC1. Correction : `config 802.11a enable network`.
- **T6** : passerelle du management de WLC2 = 172.16.99.253. Correction : `config interface address management 172.16.99.22 255.255.255.0 172.16.99.254`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part06-wireless/ch21-wireless-troubleshooting
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 21` (20 questions, corrigé immédiat ; `--examen` pour le chrono). Sorties à savoir lire : [`lab/expected-outputs.md`](lab/expected-outputs.md).

1. Les trois conditions d'une connexion réussie ?
2. Signal et SNR : seuils indicatifs d'un bon client ?
3. Que montre la vue Client 360, et son équivalent AireOS ?
4. À quoi sert une Radioactive Trace ?
5. Un client bloqué en DHCP_REQD : où chercher ?
6. Que montrent les statistiques de join d'un AP ?
7. Que signifie une utilisation de canal élevée ?
8. Pourquoi vérifier les tags (ou le groupe d'AP) d'un AP ?

<details>
<summary>✅ Réponses</summary>

1. Être à portée et associé à un AP, s'authentifier, obtenir une adresse IP.
2. Signal de −67 dBm ou mieux et SNR d'au moins 20 à 25 dB pour des débits élevés (et la voix).
3. AP et canal, signal et SNR, capacités, propriétés du client, sécurité, état ; `show client detail <mac>`.
4. Collecter toutes les étapes du traitement d'un client précis quand la cause n'est pas évidente.
5. VLAN et interface du WLAN (ou de l'ancre), trunk, serveur DHCP indiqué, pool et plages disponibles.
6. Les dernières tentatives de join et de déconnexion, avec leur cause.
7. Le canal est très occupé (trop de clients ou d'AP voisins, interférences) : performances dégradées.
8. Ils déterminent les WLAN publiés, le VLAN des clients et les paramètres RF de l'AP.
</details>

**Checklist** — je sais :

- [ ] dépanner un client dans l'ordre RF → authentification → IP ;
- [ ] lire l'état d'un client et d'un AP sur AireOS ;
- [ ] lancer et arrêter une trace de client ;
- [ ] faire le bilan de santé du lab et retrouver une panne en aveugle.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 20 — Authenticating Wireless Clients](../ch20-wireless-auth/README.md)
- ➡️ [Chapitre 22 — Enterprise Network Architecture](../../part07-architecture/ch22-enterprise-architecture/README.md)
- 🔁 Tout le lab sans-fil : [Partie VI](../README.md)
