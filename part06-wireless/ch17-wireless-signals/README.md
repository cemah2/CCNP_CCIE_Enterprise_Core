# Chapitre 17 — Wireless Signals and Modulation

| | |
|---|---|
| 📖 **Livre** | Chapitre 17 « Wireless Signals and Modulation » (p. 510-541) |
| 🎯 **Blueprint ENCOR v1.2** | — (le domaine Wireless a été retiré de la v1.2) |
| 🏷️ **Tags** | 📘 tout le chapitre (au programme de l'examen v1.1, toujours utile en entreprise) |
| ⏱️ **Durée** | Lecture ≈ 2 h · Exercices ≈ 3 h |
| 🖥️ **Ressources** | aucun lab EVE-NG : calculatrice [`rf.py`](rf.py) (Python 3) ; en option, un portable Wi-Fi et Wireshark |
| ✅ **Prérequis** | aucun |

> Ce chapitre est de la physique : on ne peut pas émuler la radio dans EVE-NG. Le « lab » est donc fait de calculs (à la main d'abord, puis vérifiés avec `rf.py`) et, si tu le peux, de captures Wi-Fi réelles.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Outils](#3-les-outils) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-niveau-1--guidé) · 6. [Niveau 2](#6-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Cas de dépannage](#10-cas-de-dépannage) · 11. [Validation](#11-validation) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (résultats de référence) · [`rf.py`](rf.py)

---

## 1. Objectifs

- Décrire une onde : fréquence, bande, canal, largeur, phase, longueur d'onde.
- Comparer des puissances en dB **de tête** (lois de 0, 3 et 10) et convertir mW ↔ dBm.
- Calculer une EIRP et un bilan de liaison ; expliquer la perte en espace libre.
- Interpréter RSSI, sensibilité et SNR.
- Décrire DSSS, OFDM, les modulations (BPSK → QAM) et les amendements 802.11.
- Expliquer MIMO, flux spatiaux, beamforming, MRC et l'adaptation du débit.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Understanding Basic Wireless Theory · Frequency (bandes, canaux) | 512-519 | §4.1 · Ex. E1, E2 |
| Understanding Phase · Measuring Wavelength | 519-520 | Lab 1.4 · Ex. E3 |
| Understanding RF Power and dB · Important dB Laws | 520-524 | Lab 1.1 · Ex. E4 |
| Comparing Power Against a Reference: dBm | 524-525 | Lab 1.2 |
| Measuring Power Changes Along the Signal Path (dBi, EIRP, bilan) | 525-527 | Lab 1.3 · Lab 2.1 · §4.2 |
| Free Space Path Loss | 527-529 | Lab 2.2 · Ex. E5 |
| Understanding Power Levels at the Receiver (RSSI, sensibilité, SNR) | 529-531 | Lab 2.3 · Cas C1-C3 |
| Carrying Data Over an RF Signal (DSSS, OFDM, QAM) | 531-533 | §4.3 · Ex. E6 |
| Maintaining AP–Client Compatibility (amendements 802.11) | 533-535 | §4.4 · Ex. E7 |
| Using Multiple Radios (MIMO, multiplexage spatial, TxBF, MRC) | 535-538 | Lab 2.4 · Ex. E8 |
| Maximizing the AP–Client Throughput | 538-539 | Cas C4-C6 |

## 3. Les outils

Pas de topologie EVE-NG pour ce chapitre.

```bash
cd part06-wireless/ch17-wireless-signals
python3 rf.py                   # aide
python3 rf.py budget 20 2 4 100 5.5 4 2
python3 rf.py quiz 15           # entraînement chronométrable
```

Option « terrain » : un portable dont la carte Wi-Fi sait passer en mode moniteur (ou un smartphone avec une application d'analyse Wi-Fi) pour observer RSSI, bruit et canaux réels.

## 4. Les concepts en schémas

### 4.1 Bandes et canaux

| Bande | Plage | Canaux | À retenir |
|---|---|---|---|
| 2,4 GHz (ISM) | 2,400-2,4835 GHz | 1 à 14, espacés de 5 MHz | signal de 22 MHz → seuls **1, 6, 11** ne se chevauchent pas |
| 5 GHz (U-NII-1, 2, 2-Étendue, 3) | 5,150-5,825 GHz (trou 5,350-5,470) | espacés de 20 MHz | canaux sans chevauchement, agrégeables en 40/80/160 MHz |
| 6 GHz (U-NII-5 à 8) | 5,925-7,125 GHz | espacés de 20 MHz | Wi-Fi 6E uniquement |

### 4.2 Le chemin du signal

```mermaid
flowchart LR
    TX["Émetteur<br/>+20 dBm (100 mW)"] -->|"câble −2 dB"| A1["Antenne +4 dBi"]
    A1 -->|"EIRP = 22 dBm"| FS["Espace libre<br/>−69 dB"]
    FS --> A2["Antenne +4 dBi"]
    A2 -->|"câble −2 dB"| RX["Récepteur<br/>−45 dBm"]
```

Signal reçu = Tx − câble Tx + antenne Tx − perte de trajet + antenne Rx − câble Rx. Les mW se **multiplient**, les dB s'**additionnent**.

### 4.3 Moduler les données

```mermaid
flowchart LR
    B["BPSK<br/>1 bit/symbole"] --> Q["QPSK<br/>2 bits"] --> Q16["16-QAM<br/>4 bits"] --> Q64["64-QAM<br/>6 bits"] --> Q256["256-QAM<br/>8 bits (802.11ac)"] --> Q1024["1024-QAM<br/>10 bits (802.11ax)"]
```

Plus la modulation est complexe, plus le débit est élevé… et plus il faut un bon SNR. Un client qui s'éloigne **redescend** vers une modulation plus simple (adaptation dynamique du débit).

### 4.4 Les amendements 802.11

| Amendement | Wi-Fi | Bandes | Débit max | Largeurs |
|---|---|---|---|---|
| 802.11b | 1 | 2,4 GHz | 11 Mb/s (DSSS) | 22 MHz |
| 802.11a | 2 | 5 GHz | 54 Mb/s (OFDM) | 20 MHz |
| 802.11g | 3 | 2,4 GHz | 54 Mb/s (OFDM) | 22 MHz |
| 802.11n (HT) | 4 | 2,4 et 5 GHz | 150 Mb/s par flux, 4 flux | 20/40 MHz |
| 802.11ac (VHT) | 5 | 5 GHz | 866 Mb/s par flux, 4 flux | jusqu'à 160 MHz |
| 802.11ax (HE) | 6 / 6E | 2,4 · 5 / 6 GHz | 1,2 Gb/s par flux, 8 flux, OFDMA | jusqu'à 160 MHz |

### 4.5 Plusieurs radios

| Technique | Principe | Gain |
|---|---|---|
| MIMO T×R:S | T émetteurs, R récepteurs, S flux spatiaux | base des suivantes |
| Multiplexage spatial | flux indépendants sur le même canal | débit |
| Beamforming (TxBF) | déphasage des émissions pour qu'elles s'additionnent chez le client | signal reçu, portée |
| MRC | le récepteur combine les signaux de plusieurs antennes | SNR en réception |

## 5. Niveau 1 — guidé

Fais chaque calcul **de tête** (comme à l'examen), puis vérifie avec `rf.py`.

### Lab 1.1 — Les lois du dB

1. 17 mW → 34 mW ? 100 mW → 50 mW ? 1 mW → 100 mW ? 5 mW → 200 mW (décompose en ×2 et ×10) ?
2. Pourquoi additionne-t-on des dB quand les puissances se multiplient ?

### Lab 1.2 — dBm

1. Convertis 1, 2, 10, 50, 100 et 200 mW en dBm, puis 0, −3, −10, −30 et −70 dBm en mW.
2. Un AP émet à 100 mW, le client reçoit 0,000031623 mW. Perte totale en dB ? `rf.py db 100 0.000031623`.

### Lab 1.3 — EIRP

1. Émetteur 20 dBm, câble 2 dB, antenne 5 dBi : EIRP ? Et si l'antenne passe à 10 dBi ?
2. Pourquoi le gain d'une antenne s'exprime-t-il en dBi et non en dBm ?

### Lab 1.4 — Longueur d'onde

`rf.py wavelength 2.4`, puis 5 et 6. Pourquoi les antennes 5 GHz sont-elles plus petites ?

## 6. Niveau 2 — autonome

### Lab 2.1 — Bilan de liaison

Reprends le schéma du §4.2 avec un trajet de 69 dB. Vérifie −45 dBm. Puis : quelle puissance d'émission faut-il pour recevoir −67 dBm (seuil courant pour la voix) avec le même trajet ?

### Lab 2.2 — Espace libre

1. `rf.py fspl` à 1, 10, 20, 40 et 100 m en 2,4 GHz. Que vaut la perte supplémentaire à chaque doublement de distance ?
2. Même chose en 5,5 GHz et 6,5 GHz. Pourquoi la portée diminue-t-elle avec la fréquence (à EIRP égale) ?

### Lab 2.3 — RSSI et SNR

Deux mesures : (−54 dBm, bruit −90 dBm) et (−54 dBm, bruit −65 dBm). SNR de chacune ? Laquelle permet un débit élevé ? Sensibilité d'un récepteur à −82 dBm : que signifie-t-elle ?

### Lab 2.4 — MIMO

Un AP 4×4:4 et un client 2×2:2. Combien de flux spatiaux sont utilisés ? Que peut faire l'AP de ses chaînes radio en trop ?

## 7. Niveau 3 — défis

**D1 — Plan de canaux 2,4 GHz.** Six AP dans un couloir, en ligne. Attribue les canaux pour qu'aucun voisin direct ne partage ou ne chevauche le canal d'un autre.

**D2 — Pourquoi pas 160 MHz partout ?** Combien de canaux de 160 MHz tiennent dans la bande 5 GHz (U-NII-1 à 3) ? Quel inconvénient dans un bâtiment dense ?

**D3 — Le vrai multiplicateur.** Un client 802.11ac 1×1:1 en 80 MHz et un client 802.11n 3×3:3 en 40 MHz : lequel a le débit théorique le plus élevé ? (Ordre de grandeur, sans calculatrice.)

<details>
<summary>✅ Pistes</summary>

- **D1** : 1, 6, 11, 1, 6, 11 — seuls trois canaux sans chevauchement en 2,4 GHz.
- **D2** : environ deux (U-NII-1+2 et une partie de U-NII-2 étendu) selon la réglementation. Peu de canaux → interférences entre AP voisins (co-canal).
- **D3** : ordres de grandeur : 802.11ac 1 flux en 80 MHz ≈ 433 Mb/s ; 802.11n 3 flux en 40 MHz ≈ 450 Mb/s — très proches : la largeur de canal compte autant que le nombre de flux.
</details>

## 8. Wireshark

| # | Capture (Wi-Fi réel, mode moniteur) | Ce qu'il faut trouver |
|---|---|---|
| W1 | trames Beacon de ton AP | SSID, canal, débits supportés, en-tête Radiotap : *Antenna signal* (dBm), *Noise* si disponible |
| W2 | trames de données d'un client proche puis éloigné | variation du débit / MCS et du signal |
| W3 | (sans mode moniteur) application d'analyse Wi-Fi | carte des canaux : chevauchements en 2,4 GHz, largeurs en 5 GHz |

## 9. Exercices papier

**E1 — Bandes.** Plages des bandes 2,4, 5 et 6 GHz ? Quels sous-blocs U-NII en 5 GHz ?

**E2 — Canaux.** Pourquoi les canaux 2,4 GHz se chevauchent-ils ? Combien de canaux sans chevauchement ?

**E3 — Phase.** Deux signaux identiques déphasés de 180° : que se passe-t-il à la réception ? Et en phase ?

**E4 — dB de tête.** 4 mW → 16 mW ? 40 mW → 4 mW ? 100 mW → 40 mW (approximation) ?

**E5 — EIRP et réception.** Tx 20 dBm, câbles 2 dB, antennes 5 dBi des deux côtés. EIRP ? Si la perte de trajet vaut 70 dB, signal reçu ?

**E6 — Modulation.** Que modifie la QAM dans le signal ? Différence entre DSSS et OFDM ?

**E7 — Standards.** Quel amendement : a) seulement 5 GHz, jusqu'à 160 MHz ; b) OFDMA ; c) 11 Mb/s ; d) premier à utiliser MIMO dans les deux bandes ?

**E8 — MIMO.** Que signifie 3×3:2 ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : 2,400-2,4835 ; 5,150-5,825 (U-NII-1, U-NII-2, U-NII-2 étendu, U-NII-3) ; 5,925-7,125 (U-NII-5 à 8).
- **E2** : canaux espacés de 5 MHz pour un signal de 22 MHz ; 3 canaux (1, 6, 11).
- **E3** : ils s'annulent ; en phase, ils s'additionnent.
- **E4** : +6 dB ; −10 dB ; ≈ −4 dB (100 → 50 = −3, 50 → 40 ≈ −1).
- **E5** : EIRP = 20 − 2 + 5 = 23 dBm ; reçu = 23 − 70 + 5 − 2 = −44 dBm.
- **E6** : la QAM fait varier la **phase** et l'**amplitude**. DSSS étale un signal sur une large bande (2,4 GHz, 802.11b) ; OFDM répartit les données sur de nombreuses sous-porteuses en parallèle.
- **E7** : a) 802.11ac ; b) 802.11ax ; c) 802.11b ; d) 802.11n.
- **E8** : 3 émetteurs, 3 récepteurs, 2 flux spatiaux.
</details>

## 10. Cas de dépannage

Ici, pas de panne à injecter : six situations à diagnostiquer.

| Cas | Situation |
|---|---|
| **C1** | Un client affiche −50 dBm mais n'obtient que 6 Mb/s. Le plancher de bruit mesuré est −55 dBm. |
| **C2** | Un client 5 GHz à 25 m de l'AP est très lent, alors qu'un client 2,4 GHz au même endroit va bien. |
| **C3** | L'équipe veut monter la puissance de l'AP au maximum pour « améliorer » les clients à −80 dBm. Les clients ont une puissance d'émission faible. |
| **C4** | Trois AP en 2,4 GHz réglés sur les canaux 1, 3 et 5 : beaucoup d'erreurs et de réémissions. |
| **C5** | Un client 2×2:2 n'atteint jamais le débit annoncé par un AP 4×4:4. |
| **C6** | Une antenne directionnelle de 10 dBi remplace l'antenne de 4 dBi d'un pont : l'autorité impose une EIRP maximale de 20 dBm et l'émetteur est réglé à 17 dBm. |

<details>
<summary>✅ Analyses</summary>

- **C1** : SNR = 5 dB, beaucoup trop faible : interférence ou bruit. Le signal est fort, mais la modulation doit rester très simple. Chercher la source de bruit (analyse de spectre).
- **C2** : perte en espace libre plus forte en 5 GHz : à cette distance, le signal 5 GHz est faible → débits bas. Ajouter des AP 5 GHz plutôt que pousser la puissance.
- **C3** : le lien doit fonctionner dans les deux sens : un client faible n'entendra pas mieux l'AP qui crie plus fort (bilan asymétrique). Il faut densifier.
- **C4** : en 2,4 GHz, seuls 1, 6 et 11 ne se chevauchent pas : 1, 3 et 5 se brouillent mutuellement.
- **C5** : le nombre de flux utilisables est limité par l'équipement le moins capable (2).
- **C6** : avec 2 dB de câble, EIRP = 17 − 2 + 10 = 25 dBm : trop. Il faut descendre l'émetteur à 12 dBm (12 − 2 + 10 = 20 dBm).
</details>

## 11. Validation

```bash
python3 part06-wireless/ch17-wireless-signals/rf.py quiz 20
```

Objectif : 18/20 sans calculatrice ni `rf.py` ouvert à côté.

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 17` (20 questions, corrigé immédiat ; `--examen` pour le chrono). Sorties à savoir lire : [`lab/expected-outputs.md`](lab/expected-outputs.md).

1. Unités : Hz, kHz, MHz, GHz ? Qu'est-ce qu'un canal et sa largeur ?
2. Les trois lois du dB ?
3. dBm, dBi : à quoi se rapportent-ils ?
4. Formule de l'EIRP ? Du bilan de liaison ?
5. Pourquoi la perte en espace libre augmente-t-elle avec la fréquence ?
6. RSSI, sensibilité, SNR : définitions ?
7. Les modulations du plus simple au plus complexe ?
8. Les amendements 802.11 et leurs bandes ?
9. Que signifie 2×3:2 ?
10. Différence entre beamforming et MRC ?
11. Que fait un émetteur quand le signal se dégrade ?

<details>
<summary>✅ Réponses</summary>

1. 1 Hz = 1 cycle/s, puis ×10³ à chaque préfixe. Un canal est une fréquence centrale normalisée ; la largeur est la bande occupée par le signal.
2. 0 dB = égal ; +3 dB = ×2 (−3 = ÷2) ; +10 dB = ×10 (−10 = ÷10).
3. dBm : par rapport à 1 mW (puissance absolue). dBi : gain d'antenne par rapport à une antenne isotrope.
4. EIRP = Tx − câble + gain d'antenne. Reçu = Tx − câble + antenne − trajet + antenne − câble.
5. Dans la formule de la FSPL, le terme 20log(f) augmente avec la fréquence (en pratique, des antennes plus petites captent aussi moins d'énergie).
6. RSSI : puissance reçue (valeur propre au constructeur, souvent convertie en dBm). Sensibilité : signal minimal décodable. SNR : écart entre le signal et le bruit (dB), plus grand = mieux.
7. BPSK, QPSK, 16-QAM, 64-QAM, 256-QAM, 1024-QAM.
8. Voir §4.4.
9. 2 émetteurs, 3 récepteurs, 2 flux spatiaux.
10. Le beamforming agit à l'émission (phases ajustées pour renforcer le signal chez le client) ; le MRC agit à la réception (combinaison des signaux de plusieurs antennes).
11. Il passe à une modulation moins complexe (et donc à un débit plus bas), plus robuste.
</details>

**Checklist** — je sais :

- [ ] convertir mW ↔ dBm et comparer des puissances de tête ;
- [ ] calculer EIRP, bilan de liaison et SNR ;
- [ ] expliquer FSPL, RSSI et sensibilité ;
- [ ] décrire bandes, canaux, modulations et amendements 802.11 ;
- [ ] expliquer MIMO, flux spatiaux, beamforming et MRC.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 16 — Overlay Tunnels](../../part05-overlay/ch16-overlay-tunnels/README.md)
- 📚 [Partie VI — vue d'ensemble et lab partagé](../README.md)
- ➡️ [Chapitre 18 — Wireless Infrastructure](../ch18-wireless-infrastructure/README.md)
