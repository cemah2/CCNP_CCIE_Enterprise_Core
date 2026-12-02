# Chapitre 17 — Résultats de référence annotés

Pas de lab EVE-NG : ce sont les résultats de `rf.py` pour les labs du README, avec le raisonnement « de tête » attendu à l'examen.

---

## 1. Lois du dB (Lab 1.1)

```
$ python3 rf.py db 17 34
+3.01 dB                                   ► ×2 = +3 dB
$ python3 rf.py db 100 50
-3.01 dB                                   ► ÷2 = −3 dB
$ python3 rf.py db 1 100
+20.00 dB                                  ► ×100 = ×10 ×10 = +20 dB
$ python3 rf.py db 5 200
+16.02 dB                                  ► ×40 = ×10 ×2 ×2 = 10 + 3 + 3 = 16 dB
```

## 2. dBm (Lab 1.2)

```
$ python3 rf.py mw2dbm 50
16.99 dBm                                  ► 100 mW = 20 dBm, ÷2 → 17 dBm
$ python3 rf.py dbm2mw -70
1e-07 mW                                   ► −70 dBm = 10^-7 mW : les RSSI usuels (−40 à −80 dBm) sont des fractions infimes de mW
$ python3 rf.py db 100 0.000031623
-65.00 dB                                  ► 20 dBm − (−45 dBm) = 65 dB de perte de trajet
```

| mW | 1 | 2 | 10 | 50 | 100 | 200 |
|---|---|---|---|---|---|---|
| dBm | 0 | 3 | 10 | 17 | 20 | 23 |

## 3. EIRP et longueur d'onde (Labs 1.3, 1.4)

```
$ python3 rf.py eirp 20 2 5
EIRP = 23.0 dBm                            ► 20 − 2 + 5 ; avec 10 dBi : 28 dBm
$ python3 rf.py wavelength 2.4
λ = 12.49 cm                               ► 5 GHz ≈ 6 cm, 6 GHz ≈ 5 cm : antennes plus courtes (λ/2, λ/4)
```

## 4. Bilan de liaison (Lab 2.1)

```
$ python3 rf.py budget 20 2 4 100 5.5 4 2
Signal reçu = -63.3 dBm (FSPL 87.3 dB)     ► 20 − 2 + 4 − 87,3 + 4 − 2 = −63,3 dBm
```

► Avec un trajet de 69 dB (schéma §4.2) : 20 − 2 + 4 − 69 + 4 − 2 = **−45 dBm**. Pour recevoir −67 dBm avec ce trajet, l'émetteur pourrait descendre à −2 dBm (0,6 mW) : les AP réduisent souvent leur puissance (RRM) pour limiter les cellules.

## 5. Espace libre (Lab 2.2)

```
$ for d in 1 10 20 40 100; do python3 rf.py fspl $d 2.4; done
FSPL = 40.1 dB                             ► 1 m
FSPL = 60.1 dB                             ► 10 m : +20 dB pour ×10
FSPL = 66.1 dB                             ► 20 m : +6 dB par doublement de distance
FSPL = 72.1 dB                             ► 40 m
FSPL = 80.1 dB                             ► 100 m
$ python3 rf.py fspl 100 5.5
FSPL = 87.3 dB                             ► +7,2 dB par rapport à 2,4 GHz à distance égale : portée moindre en 5 GHz
```

## 6. SNR (Lab 2.3)

```
$ python3 rf.py snr -54 -90
SNR = 36.0 dB                              ► excellent : 256/1024-QAM possibles
$ python3 rf.py snr -54 -65
SNR = 11.0 dB                              ► même RSSI, mais plancher de bruit haut : modulation robuste (BPSK/QPSK), débit faible
```

► Sensibilité −82 dBm : en dessous, le récepteur ne décode plus la modulation la plus simple, quel que soit le bruit.

## 7. MIMO (Lab 2.4)

► AP 4×4:4 et client 2×2:2 → **2 flux spatiaux**. Les deux chaînes restantes servent au beamforming (TxBF) vers ce client et au MRC en réception, ou à un second client en MU-MIMO.
