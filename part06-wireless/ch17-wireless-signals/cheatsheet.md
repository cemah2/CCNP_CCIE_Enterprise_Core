# Cheatsheet — Chapitre 17 : Wireless Signals and Modulation

## Fréquences

| Bande | Plage | Canaux |
|---|---|---|
| 2,4 GHz | 2,400-2,4835 GHz | 1-14 tous les 5 MHz, signal 22 MHz → **1, 6, 11** |
| 5 GHz | 5,150-5,825 GHz : U-NII-1, U-NII-2, U-NII-2 étendu (5,470-5,725), U-NII-3 | tous les 20 MHz, sans chevauchement |
| 6 GHz | 5,925-7,125 GHz : U-NII-5 à 8 | Wi-Fi 6E |

Longueur d'onde : 2,4 GHz ≈ 12,5 cm · 5 GHz ≈ 6 cm · 6 GHz ≈ 5 cm (λ = c / f). Phase : en phase = s'additionnent ; 180° = s'annulent.

## Puissance

| Changement | dB |
|---|---|
| = | 0 |
| ×2 / ÷2 | +3 / −3 |
| ×10 / ÷10 | +10 / −10 |

dB = 10 log10(P2/P1) · dBm = référence 1 mW (100 mW = 20 dBm, 1 mW = 0 dBm, 0,001 mW = −30 dBm) · dBi = gain d'antenne vs isotrope.

- **EIRP** = Tx (dBm) − câble (dB) + antenne (dBi)
- **Signal reçu** = Tx − câble Tx + antenne Tx − perte de trajet + antenne Rx − câble Rx
- **FSPL** (dB) = 20 log10(d) + 20 log10(f) + 32,44 (d en km, f en MHz) ; +6 dB à chaque doublement de distance ; plus forte en 5 et 6 GHz.
- Valeurs typiques : EIRP 0 à 20 dBm ; reçu 0 à −100 dBm ; sensibilité ≈ −82 dBm ; voix ≥ −67 dBm.
- **RSSI** : valeur de puissance reçue (échelle constructeur). **SNR** = signal (dBm) − bruit (dBm).

## Modulation et standards

DSSS (2,4 GHz, 802.11b) · OFDM (sous-porteuses en parallèle) · BPSK, QPSK, 16/64/256/1024-QAM (phase + amplitude).

| | Wi-Fi | Bandes | Max | Largeurs |
|---|---|---|---|---|
| 802.11b | 1 | 2,4 | 11 Mb/s | 22 MHz |
| 802.11a | 2 | 5 | 54 Mb/s | 20 MHz |
| 802.11g | 3 | 2,4 | 54 Mb/s | 22 MHz |
| 802.11n (HT) | 4 | 2,4 + 5 | 150 Mb/s/flux, 4 flux | 20/40 |
| 802.11ac (VHT) | 5 | 5 | 866 Mb/s/flux, 4 flux | jusqu'à 160 |
| 802.11ax (HE) | 6 / 6E | 2,4 + 5 / 6 | 1,2 Gb/s/flux, 8 flux, OFDMA | jusqu'à 160 |

## Plusieurs radios

MIMO T×R:S (émetteurs × récepteurs : flux spatiaux) · multiplexage spatial (débit) · beamforming (émission focalisée) · MRC (combinaison en réception) · adaptation dynamique du débit (modulation plus simple quand le signal baisse).
