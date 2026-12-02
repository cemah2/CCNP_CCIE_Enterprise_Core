#!/usr/bin/env python3
"""
Examen blanc chronométré — chapitre 30.

Ce script est conservé pour compatibilité : le moteur vit désormais dans scripts/quiz.py,
qui agrège la banque transverse de ce dossier (questions.yaml) ET les quiz.yaml de chaque chapitre.

  python3 examen.py                       ≡ python3 scripts/quiz.py --examen --n 50 --minutes 60
  python3 examen.py --n 100 --minutes 120 ≡ python3 scripts/quiz.py --examen --n 100 --minutes 120
  python3 examen.py --domaine 3 --n 20    ≡ python3 scripts/quiz.py --examen --domaine 3 --n 20
  python3 examen.py --revision            ≡ python3 scripts/quiz.py --n 50

Ajoutez --banque ch30 pour ne tirer que dans la banque transverse (comportement historique).
"""
import runpy
import sys
from pathlib import Path

QUIZ = Path(__file__).resolve().parents[3] / "scripts" / "quiz.py"

if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--revision" in argv:
        argv.remove("--revision")
    else:
        argv = ["--examen"] + argv
    if not any(a.startswith("--minutes") for a in argv) and "--examen" in argv:
        argv += ["--minutes", "60"]
    if not any(a.startswith("--n") for a in argv):
        argv += ["--n", "50"]
    sys.argv = [str(QUIZ)] + argv
    runpy.run_path(str(QUIZ), run_name="__main__")
