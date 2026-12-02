#!/usr/bin/env python3
"""
Calculatrice RF et quiz — Chapitre 17 (Wireless Signals and Modulation)

Usage :
  python3 rf.py mw2dbm 100              → 20.0 dBm
  python3 rf.py dbm2mw -3               → 0.501 mW
  python3 rf.py db 17 34                → +3.01 dB (de 17 mW à 34 mW)
  python3 rf.py eirp 20 2 5             → EIRP = Tx (dBm) − câble (dB) + antenne (dBi)
  python3 rf.py fspl 100 2.4            → perte en espace libre à 100 m, 2,4 GHz
  python3 rf.py budget 20 2 4 100 5.5 4 2  → Tx, câble Tx, ant. Tx, distance (m), fréquence (GHz), ant. Rx, câble Rx
  python3 rf.py snr -54 -90             → SNR = signal − bruit
  python3 rf.py wavelength 5.5          → longueur d'onde
  python3 rf.py quiz [N]                → N questions tirées au hasard (défaut 10), corrigées
"""
import math
import random
import sys

C = 299_792_458  # m/s


def mw2dbm(mw: float) -> float:
    return 10 * math.log10(mw)


def dbm2mw(dbm: float) -> float:
    return 10 ** (dbm / 10)


def db(p1_mw: float, p2_mw: float) -> float:
    """Gain (ou perte) en dB pour passer de p1 à p2."""
    return 10 * math.log10(p2_mw / p1_mw)


def eirp(tx_dbm: float, cable_db: float, ant_dbi: float) -> float:
    return tx_dbm - cable_db + ant_dbi


def fspl(distance_m: float, freq_ghz: float) -> float:
    """Perte en espace libre (dB), d en mètres et f en MHz : 20log(d) + 20log(f) − 27,55.
    Équivalent à la formule du livre 20log(d) + 20log(f) + 32,44 avec d en km et f en MHz."""
    return 20 * math.log10(distance_m) + 20 * math.log10(freq_ghz * 1000) - 27.55


def budget(tx, cab_tx, ant_tx, d, f, ant_rx, cab_rx) -> float:
    return tx - cab_tx + ant_tx - fspl(d, f) + ant_rx - cab_rx


def wavelength_cm(freq_ghz: float) -> float:
    return C / (freq_ghz * 1e9) * 100


# ----------------------------------------------------------------------------- quiz
def q_dblaw():
    base = random.choice([1, 2, 4, 5, 10, 20, 25, 50])
    steps = random.choice([["×2"], ["×10"], ["×2", "×2"], ["×10", "×2"], ["÷2"], ["÷10"], ["×2", "×2", "×10"], ["÷2", "÷2"]])
    val, dbv = base, 0
    for s in steps:
        if s == "×2":
            val, dbv = val * 2, dbv + 3
        elif s == "×10":
            val, dbv = val * 10, dbv + 10
        elif s == "÷2":
            val, dbv = val / 2, dbv - 3
        else:
            val, dbv = val / 10, dbv - 10
    return (f"Un émetteur passe de {base} mW à {val:g} mW. Variation en dB (lois des 3 et des 10) ?", dbv, 0.5)


def q_mw2dbm():
    mw = random.choice([1, 2, 4, 10, 20, 25, 40, 50, 100, 200, 0.1, 0.5, 0.01])
    return (f"Combien de dBm pour {mw:g} mW ?", round(mw2dbm(mw)), 1)


def q_eirp():
    tx, cab, ant = random.choice([10, 14, 17, 20]), random.choice([1, 2, 3]), random.choice([2, 4, 5, 6, 10])
    return (f"Tx {tx} dBm, câble {cab} dB, antenne {ant} dBi. EIRP (dBm) ?", eirp(tx, cab, ant), 0.1)


def q_snr():
    s, n = random.choice([-50, -54, -60, -65, -67, -70]), random.choice([-90, -92, -95, -85, -80])
    return (f"Signal reçu {s} dBm, plancher de bruit {n} dBm. SNR (dB) ?", s - n, 0.1)


def q_budget():
    tx, cab, ant, loss = 20, 2, 4, random.choice([60, 65, 69, 72, 80])
    return (f"Tx {tx} dBm, câbles 2 dB de chaque côté, antennes {ant} dBi des deux côtés, perte de trajet {loss} dB. "
            f"Signal reçu (dBm) ?", tx - cab + ant - loss + ant - cab, 0.1)


def q_fspl_double():
    return ("En espace libre, de combien de dB la perte augmente-t-elle quand la distance double ?", 6, 0.5)


def q_streams():
    t, r, ss = random.choice([(2, 2, 2), (3, 3, 2), (3, 3, 3), (4, 4, 4), (2, 3, 2)])
    return (f"Un équipement est noté {t}×{r}:{ss}. Combien de flux spatiaux (spatial streams) ?", ss, 0)


QUESTIONS = [q_dblaw, q_dblaw, q_mw2dbm, q_eirp, q_snr, q_budget, q_fspl_double, q_streams]


def quiz(n: int = 10):
    score = 0
    for i in range(1, n + 1):
        text, answer, tol = random.choice(QUESTIONS)()
        try:
            given = float(input(f"\n[{i}/{n}] {text}\n> ").replace(",", ".").replace("+", ""))
        except (ValueError, EOFError):
            given = float("nan")
        if abs(given - answer) <= tol:
            score += 1
            print("   ✔ juste")
        else:
            print(f"   ✘ réponse attendue : {answer:g}")
    print(f"\nScore : {score}/{n}")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return
    cmd, args = argv[1], [float(a) for a in argv[2:] if a.replace('.', '', 1).replace('-', '', 1).isdigit()]
    if cmd == "mw2dbm":
        print(f"{mw2dbm(args[0]):.2f} dBm")
    elif cmd == "dbm2mw":
        print(f"{dbm2mw(args[0]):.4g} mW")
    elif cmd == "db":
        print(f"{db(args[0], args[1]):+.2f} dB")
    elif cmd == "eirp":
        print(f"EIRP = {eirp(*args[:3]):.1f} dBm")
    elif cmd == "fspl":
        print(f"FSPL = {fspl(args[0], args[1]):.1f} dB")
    elif cmd == "budget":
        print(f"Signal reçu = {budget(*args[:7]):.1f} dBm (FSPL {fspl(args[3], args[4]):.1f} dB)")
    elif cmd == "snr":
        print(f"SNR = {args[0] - args[1]:.1f} dB")
    elif cmd == "wavelength":
        print(f"λ = {wavelength_cm(args[0]):.2f} cm")
    elif cmd == "quiz":
        quiz(int(args[0]) if args else 10)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
