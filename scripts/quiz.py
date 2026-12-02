#!/usr/bin/env python3
"""
quiz.py — QCM et examens blancs du workbook (banques originales, format ENCOR).

Banques utilisées :
  • part*/ch*/quiz.yaml                       un QCM par chapitre (15 à 20 questions)
  • part10-final/ch30-integration/examens/questions.yaml   banque transverse (100 questions)

Exemples :
  python3 scripts/quiz.py --chapitre 8                  # révision du chapitre 8 (sans chrono, corrigé immédiat)
  python3 scripts/quiz.py --chapitre 8 --examen         # le même chapitre, chronométré, corrigé à la fin
  python3 scripts/quiz.py --partie 3 --n 40             # 40 questions tirées des chapitres 6 à 13
  python3 scripts/quiz.py --domaine 3 --n 20            # un domaine du blueprint v1.2
  python3 scripts/quiz.py --examen --n 100 --minutes 120   # examen blanc complet (toutes les banques)
  python3 scripts/quiz.py --seed 42                     # tirage reproductible
  python3 scripts/quiz.py --liste                       # inventaire des banques

Réponse : une lettre (B) ou plusieurs lettres (AC) pour les questions à réponses multiples.
  ?  = passer la question (on y revient à la fin)     q = terminer

Les résultats sont ajoutés à progress.json (racine du dépôt) : voir `python3 scripts/lab.py progress`.
Le score sur 1000 est INDICATIF : Cisco ne publie pas son barème.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML manquant : pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
PROGRESS = ROOT / "progress.json"
LETTERS = "ABCDEFGH"
DOMAINES = {1: "Architecture", 2: "Virtualisation", 3: "Infrastructure",
            4: "Network Assurance", 5: "Sécurité", 6: "Automatisation et IA"}
POIDS = {1: 15, 2: 10, 3: 30, 4: 10, 5: 20, 6: 15}
PARTIES = {1: [1], 2: [2, 3, 4, 5], 3: list(range(6, 14)), 4: [14, 15], 5: [16], 6: list(range(17, 22)),
           7: [22, 23, 24], 8: [25, 26], 9: [27, 28, 29], 10: [30, 31]}


# --------------------------------------------------------------------------- #
# Chargement des banques
# --------------------------------------------------------------------------- #
def banks() -> list[tuple[str, Path]]:
    found = sorted(ROOT.glob("part*/ch*/quiz.yaml"))
    ch30 = ROOT / "part10-final" / "ch30-integration" / "examens" / "questions.yaml"
    out = [(p.parent.name, p) for p in found]
    if ch30.exists():
        out.append(("ch30-banque-transverse", ch30))
    return out


def load_all() -> list[dict]:
    questions: list[dict] = []
    seen = set()
    for name, path in banks():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        default_ch = data.get("chapitre")
        default_dom = data.get("domaine")
        for q in data.get("questions", []):
            q = dict(q)
            q.setdefault("chapitre", default_ch)
            q.setdefault("domaine", default_dom)
            q["banque"] = name
            if not q.get("id") or not q.get("choix") or not q.get("reponses"):
                sys.exit(f"{path} : question incomplète ({q.get('id')})")
            if any(i >= len(q["choix"]) for i in q["reponses"]):
                sys.exit(f"{path} : {q['id']} : indice de réponse hors limites")
            key = (name, q["id"])
            if key in seen:
                sys.exit(f"{path} : identifiant en double {q['id']}")
            seen.add(key)
            questions.append(q)
    return questions


def chapter_number(arg: str) -> int:
    """Accepte 8, ch08, ch08-ospf ou part03-routing/ch08-ospf."""
    s = arg.strip().rstrip("/").split("/")[-1]
    if s.lower().startswith("ch"):
        s = s[2:].split("-")[0]
    return int(s)


# --------------------------------------------------------------------------- #
# Tirage
# --------------------------------------------------------------------------- #
def weighted_sample(questions, n, rng):
    by_dom = defaultdict(list)
    for q in questions:
        by_dom[q["domaine"]].append(q)
    total_w = sum(POIDS[d] for d in by_dom)
    quota = {d: round(n * POIDS[d] / total_w) for d in by_dom}
    while sum(quota.values()) > n:
        quota[max(quota, key=quota.get)] -= 1
    while sum(quota.values()) < n:
        quota[max(by_dom, key=lambda d: POIDS[d])] += 1
    picked = []
    for d, k in quota.items():
        picked += rng.sample(by_dom[d], min(k, len(by_dom[d])))
    rng.shuffle(picked)
    return picked


def shuffled(q, rng):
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
    if q.get("extrait"):
        print("```")
        print(q["extrait"].rstrip())
        print("```")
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


def explain(q) -> str:
    s = q.get("explication", "")
    if q.get("livre"):
        s += f"  📖 {q['livre']}"
    return s


# --------------------------------------------------------------------------- #
# Progression
# --------------------------------------------------------------------------- #
def log_result(kind: str, entry: dict):
    data = {"quiz": [], "checks": []}
    if PROGRESS.exists():
        try:
            data = json.loads(PROGRESS.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    data.setdefault(kind, []).append({"date": datetime.now().isoformat(timespec="minutes"), **entry})
    PROGRESS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser(description="QCM par chapitre et examens blancs (banques originales du workbook)",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sel = p.add_argument_group("sélection")
    sel.add_argument("--chapitre", help="un chapitre (8, ch08, ou chemin du dossier)")
    sel.add_argument("--partie", type=int, choices=sorted(PARTIES), help="une partie du workbook (1 à 10)")
    sel.add_argument("--domaine", type=int, choices=sorted(DOMAINES), help="un domaine du blueprint v1.2")
    sel.add_argument("--banque", choices=["chapitres", "ch30", "toutes"], default="toutes",
                     help="quiz de chapitre, banque transverse du ch. 30, ou les deux (défaut)")
    sel.add_argument("--n", type=int, help="nombre de questions (défaut : toutes pour un chapitre, 50 sinon)")
    mode = p.add_argument_group("mode")
    mode.add_argument("--examen", action="store_true", help="chronométré, corrigé à la fin (défaut : révision)")
    mode.add_argument("--minutes", type=int, help="durée en mode examen (défaut : 1,2 min par question)")
    mode.add_argument("--seed", type=int, help="graine du tirage")
    mode.add_argument("--liste", action="store_true", help="inventaire des banques et sortie")
    mode.add_argument("--sans-log", action="store_true", help="ne pas enregistrer le résultat dans progress.json")
    args = p.parse_args()

    questions = load_all()
    if args.liste:
        by_bank = defaultdict(int)
        for q in questions:
            by_bank[q["banque"]] += 1
        for b in sorted(by_bank):
            print(f"  {b:<36} {by_bank[b]:>4} questions")
        print(f"  {'TOTAL':<36} {len(questions):>4}")
        return
    if args.banque == "chapitres":
        questions = [q for q in questions if q["banque"] != "ch30-banque-transverse"]
    elif args.banque == "ch30":
        questions = [q for q in questions if q["banque"] == "ch30-banque-transverse"]

    label = "toutes banques"
    pool = questions
    if args.chapitre:
        ch = chapter_number(args.chapitre)
        pool = [q for q in pool if q["chapitre"] == ch]
        label = f"chapitre {ch}"
    if args.partie:
        pool = [q for q in pool if q["chapitre"] in PARTIES[args.partie]]
        label = f"partie {args.partie}"
    if args.domaine:
        pool = [q for q in pool if q["domaine"] == args.domaine]
        label = f"domaine {args.domaine} ({DOMAINES[args.domaine]})"
    if not pool:
        sys.exit("Aucune question ne correspond à cette sélection (voir --liste).")

    rng = random.Random(args.seed)
    n = args.n or (len(pool) if (args.chapitre or args.partie) else 50)
    n = min(n, len(pool))
    if args.chapitre or args.partie or args.domaine:
        exam = rng.sample(pool, n)
    else:
        exam = weighted_sample(pool, n, rng)

    revision = not args.examen
    minutes = args.minutes if args.minutes is not None else round(1.2 * len(exam))
    limit = None if (revision or minutes == 0) else minutes * 60
    print(f"{'Examen' if not revision else 'Révision'} — {label} : {len(exam)} questions"
          + (f", {minutes} minutes" if limit else "") + (f", graine {args.seed}" if args.seed is not None else "") + ".")
    if not revision:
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
            if revision:
                ok = a == good
                print(("  ✅ Correct. " if ok else f"  ❌ Réponse : {''.join(LETTERS[g] for g in sorted(good))}. ")
                      + explain(q))
        if skipped and not stopped and len(skipped) < len(queue):
            print(f"\n{len(skipped)} question(s) passée(s) : on y revient.")
        elif skipped and not stopped:
            break
        queue = skipped

    elapsed = time.monotonic() - start
    score = defaultdict(lambda: [0, 0])
    per_ch = defaultdict(lambda: [0, 0])
    wrong = []
    for idx, (q, choices, good) in enumerate(prepared):
        score[q["domaine"]][1] += 1
        per_ch[q["chapitre"]][1] += 1
        if answers.get(idx) == good:
            score[q["domaine"]][0] += 1
            per_ch[q["chapitre"]][0] += 1
        else:
            wrong.append((idx, q, choices, good, answers.get(idx)))
    ok = sum(s[0] for s in score.values())
    total = len(prepared)
    print("\n" + "═" * 72)
    print(f"Résultat : {ok}/{total} ({100 * ok / total:.0f} %) en {int(elapsed // 60)} min {int(elapsed % 60)} s")
    if not revision:
        print(f"Score indicatif : {round(300 + 700 * ok / total)}/1000 (repère du workbook : viser 80 % avant l'examen)")
    for d in sorted(score):
        g, t = score[d]
        bar = "█" * round(20 * g / t) + "░" * (20 - round(20 * g / t))
        print(f"  D{d} {DOMAINES[d]:<22} {bar} {g}/{t}")
    if len(per_ch) > 1:
        print("  Par chapitre : " + " · ".join(f"ch{c} {g}/{t}" for c, (g, t) in sorted(per_ch.items())))
    if wrong and input("\nAfficher le corrigé des erreurs ? [O/n] ").strip().lower() != "n":
        for idx, q, choices, good, a in wrong:
            mine = "non répondu" if a is None else "".join(LETTERS[x] for x in sorted(a))
            print(f"\n[{q['id']} · ch{q['chapitre']}] {q['question']}")
            for k, c in enumerate(choices):
                print(f"   {'✔' if k in good else ' '} {LETTERS[k]}. {c}")
            print(f"   Votre réponse : {mine}. {explain(q)}")
    weak = [f"ch{c}" for c, (g, t) in sorted(per_ch.items()) if g / t < 0.7]
    if weak:
        print("\nÀ retravailler : " + ", ".join(weak) + " (relire la section « Correspondance livre ↔ workbook », refaire flashcards et tickets).")
    if not args.sans_log:
        log_result("quiz", {"selection": label, "mode": "examen" if not revision else "revision",
                            "score": ok, "total": total, "minutes": round(elapsed / 60, 1),
                            "chapitres": {str(c): g_t for c, g_t in per_ch.items()}})


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInterrompu.")
