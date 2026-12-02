#!/usr/bin/env python3
"""
Examen blanc chronométré — workbook CCNP/CCIE Enterprise Core (chapitre 30)

Exemples :
  python3 examen.py                       # 50 questions, 60 minutes, pondérées par domaine
  python3 examen.py --n 100 --minutes 120 # examen long (banque entière)
  python3 examen.py --domaine 3 --n 20    # entraînement ciblé sur le domaine 3
  python3 examen.py --seed 42             # même tirage qu'un collègue
  python3 examen.py --revision            # pas de chrono, explication après chaque question

Réponse : une lettre (B) ou plusieurs lettres pour les questions à choix multiples (AC).
  ?  = passer la question (on y revient à la fin)     q = terminer l'examen

Le score sur 1000 est INDICATIF : il ne correspond pas au barème officiel, que Cisco ne publie pas.
"""
import argparse
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML manquant : pip install pyyaml")

BANK = Path(__file__).with_name("questions.yaml")
LETTERS = "ABCDEFGH"


def load():
    data = yaml.safe_load(BANK.read_text(encoding="utf-8"))
    return data, data["questions"]


def weighted_sample(questions, weights, n, rng):
    """Tire n questions en respectant au mieux la pondération des domaines."""
    by_dom = defaultdict(list)
    for q in questions:
        by_dom[q["domaine"]].append(q)
    total_w = sum(weights[d] for d in by_dom)
    quota = {d: round(n * weights[d] / total_w) for d in by_dom}
    while sum(quota.values()) > n:  # corrige les arrondis
        quota[max(quota, key=quota.get)] -= 1
    while sum(quota.values()) < n:
        quota[max(by_dom, key=lambda d: weights[d])] += 1
    picked = []
    for d, k in quota.items():
        picked += rng.sample(by_dom[d], min(k, len(by_dom[d])))
    rng.shuffle(picked)
    return picked


def shuffled(q, rng):
    """Mélange les choix et recalcule les indices des bonnes réponses."""
    order = list(range(len(q["choix"])))
    rng.shuffle(order)
    choices = [q["choix"][i] for i in order]
    good = {order.index(i) for i in q["reponses"]}
    return choices, good


def ask(i, n, q, choices, good, remaining):
    print("\n" + "─" * 72)
    clock = f" · reste {int(remaining // 60)}:{int(remaining % 60):02d}" if remaining is not None else ""
    print(f"Question {i}/{n} · domaine {q['domaine']} · chapitre {q['chapitre']}{clock}")
    print(q["question"])
    if len(good) > 1:
        print(f"(Choisir {len(good)} réponses.)")
    for k, c in enumerate(choices):
        print(f"  {LETTERS[k]}. {c}")
    while True:
        a = input("Réponse : ").strip().upper().replace(" ", "").replace(",", "")
        if a in ("?", "Q"):
            return a
        if a and all(ch in LETTERS[:len(choices)] for ch in a):
            return {LETTERS.index(ch) for ch in a}
        print("  Entrer une ou plusieurs lettres, ? pour passer, q pour terminer.")


def main():
    p = argparse.ArgumentParser(description="Examen blanc chronométré (banque originale du workbook)")
    p.add_argument("--n", type=int, default=50, help="nombre de questions (défaut 50)")
    p.add_argument("--minutes", type=int, default=60, help="durée (défaut 60 ; 0 = sans limite)")
    p.add_argument("--seed", type=int, help="graine du tirage (reproductible)")
    p.add_argument("--domaine", type=int, choices=range(1, 7), help="un seul domaine")
    p.add_argument("--revision", action="store_true", help="sans chrono, corrigé après chaque question")
    args = p.parse_args()

    data, questions = load()
    weights = {int(k): v for k, v in data["poids_domaines"].items()}
    names = {int(k): v for k, v in data["domaines"].items()}
    rng = random.Random(args.seed)
    if args.domaine:
        pool = [q for q in questions if q["domaine"] == args.domaine]
        exam = rng.sample(pool, min(args.n, len(pool)))
    else:
        exam = weighted_sample(questions, weights, min(args.n, len(questions)), rng)
    limit = None if (args.revision or args.minutes == 0) else args.minutes * 60
    print(f"Examen : {len(exam)} questions" + (f", {args.minutes} minutes" if limit else ", sans limite de temps")
          + (f", graine {args.seed}" if args.seed is not None else "") + ".")
    print("Pas de retour en arrière sur une question répondue (comme à l'examen) ; ? permet de passer.")
    input("Entrée pour commencer… ")

    prepared = [(q, *shuffled(q, rng)) for q in exam]
    answers, queue, start = {}, list(range(len(prepared))), time.monotonic()
    stopped = False
    while queue and not stopped:
        skipped = []
        for idx in queue:
            remaining = None if limit is None else limit - (time.monotonic() - start)
            if remaining is not None and remaining <= 0:
                print("\n⏰ Temps écoulé.")
                stopped = True
                break
            q, choices, good = prepared[idx]
            a = ask(idx + 1, len(prepared), q, choices, good, remaining)
            if a == "Q":
                stopped = True
                break
            if a == "?":
                skipped.append(idx)
                continue
            answers[idx] = a
            if args.revision:
                ok = a == good
                print(("  ✅ Correct. " if ok else f"  ❌ Réponse : {''.join(LETTERS[g] for g in sorted(good))}. ") + q["explication"])
        if skipped and not stopped and len(skipped) < len(queue):
            print(f"\n{len(skipped)} question(s) passée(s) : on y revient.")
        elif skipped and not stopped:
            break  # tout a été passé une seconde fois : on termine
        queue = skipped

    elapsed = time.monotonic() - start
    score = defaultdict(lambda: [0, 0])
    wrong = []
    for idx, (q, choices, good) in enumerate(prepared):
        score[q["domaine"]][1] += 1
        if answers.get(idx) == good:
            score[q["domaine"]][0] += 1
        else:
            wrong.append((idx, q, choices, good, answers.get(idx)))
    ok = sum(s[0] for s in score.values())
    print("\n" + "═" * 72)
    print(f"Résultat : {ok}/{len(prepared)} ({100 * ok / len(prepared):.0f} %) en {int(elapsed // 60)} min {int(elapsed % 60)} s")
    print(f"Score indicatif : {round(300 + 700 * ok / len(prepared))}/1000 (repère du workbook : viser 80 % avant l'examen)")
    for d in sorted(score):
        g, t = score[d]
        bar = "█" * round(20 * g / t) + "░" * (20 - round(20 * g / t))
        print(f"  D{d} {names[d]:<22} {bar} {g}/{t}")
    if wrong and input("\nAfficher le corrigé des erreurs ? [O/n] ").strip().lower() != "n":
        for idx, q, choices, good, a in wrong:
            mine = "non répondu" if a is None else "".join(LETTERS[x] for x in sorted(a))
            print(f"\n[{q['id']} · ch{q['chapitre']}] {q['question']}")
            for k, c in enumerate(choices):
                print(f"   {'✔' if k in good else ' '} {LETTERS[k]}. {c}")
            print(f"   Votre réponse : {mine}. {q['explication']}")
    weak = [names[d] for d in score if score[d][0] / score[d][1] < 0.7]
    if weak:
        print("\nÀ retravailler : " + ", ".join(weak) + " (relire les chapitres cités, refaire leurs flashcards et tickets).")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExamen interrompu.")
