# Chapitre NN — Titre

<!-- Modèle commun à tous les chapitres (v2) : garder les 14 sections et leur ordre. -->

| | |
|---|---|
| 📖 **Livre** | Chapitre NN « … » (p. X-Y) |
| 🎯 **Blueprint ENCOR v1.2** | items concernés, ou « hors v1.2 » |
| 🏷️ **Tags** | 🎯 … · 📘 … |
| ⏱️ **Durée** | Lecture ≈ … · Labs ≈ … · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | N nœuds, ≈ X Go de RAM |
| ✅ **Prérequis** | chapitres … |

## Sommaire
1. Objectifs · 2. Correspondance livre ↔ workbook · 3. Topologie · 4. Concepts en schémas · 5. Lab niveau 1 (guidé) · 6. Lab niveau 2 (autonome) · 7. Niveau 3 (défis) · 8. Wireshark · 9. Exercices papier · 10. Tickets · 11. Validation automatique · 12. Auto-évaluation · 13. Pour aller plus loin · 14. Lab chronométré (format examen)

Fichiers associés : `cheatsheet.md` · `flashcards.csv` · **`quiz.yaml`** · `lab/` · **`lab/expected-outputs.md`** · `checks.py`

## 1. Objectifs
- verbes d'action mesurables (configurer, vérifier, expliquer, mesurer, dépanner)

## 2. Correspondance livre ↔ workbook
| Section du livre | Page | Où la pratiquer |
|---|---|---|

Chaque section du livre doit apparaître au moins une fois (lab, exercice, ticket, Wireshark ou quiz).

## 3. La topologie
`![Topologie](lab/topology.svg)` + tableau d'adressage + commande `lab.py build`

## 4. Les concepts en schémas
Diagrammes Mermaid : flowchart (algorithmes), sequenceDiagram (échanges protocolaires), stateDiagram (machines à états).

## 5. Lab niveau 1 — guidé
Commandes fournies, une sous-section par section du livre (📖), avec des questions ❓ d'observation.
Renvoyer vers `lab/expected-outputs.md` (« 👀 sortie n° X ») pour chaque `show` important.

## 6. Lab niveau 2 — autonome
Objectifs seulement, sans commandes.

## 7. Niveau 3 — défis
Contraintes de production, prédiction avant exécution, cas limites. Corrigé replié.

## 8. Wireshark
| # | Où capturer | Filtre d'affichage | Action | Ce qu'il faut trouver |
Toujours donner le filtre d'affichage exact et, si utile, le filtre de capture.

## 9. Exercices papier
Calculs, décodage, prédiction. Corrigé replié.

## 10. Tickets de dépannage
Symptôme seul ; panne injectée par `lab.py break`. Corrigé replié. Chaque ticket indique sa **commande décisive** dans le corrigé.

## 11. Validation automatique
`python3 scripts/lab.py check <chapitre> [--level N]` — niveaux 1, 2, (3) et 4 (lab examen).

## 12. Auto-évaluation
10 questions ouvertes + checklist « je sais » + renvoi au QCM : `python3 scripts/quiz.py --chapitre NN`.

## 13. Pour aller plus loin
Bonus, références, lien vers le chapitre suivant.

## 14. ⏱️ Lab chronométré — format examen
Un scénario de 20 à 30 min, énoncé façon « item de lab » ENCOR : contexte, exigences numérotées, contraintes (« ne pas utiliser… »), interdits.
État de départ précisé (`push initial` ou `solutions`), grille de notation (points par exigence), `check --level 4`. Corrigé replié.

---

## Fichiers annexes

- `quiz.yaml` : 15 à 20 questions originales au format de `scripts/quiz.py` (clés : `id`, `domaine`, `question`, `extrait` facultatif, `choix`, `reponses` (indices à partir de 0), `explication`, `livre`).
- `lab/expected-outputs.md` : sorties de référence annotées (état final de `lab/solutions/`), numérotées pour être citées depuis le README.
- `checks.py` : `CHECKS = [(niveau, titre, fonction), …]`, niveau 4 pour le lab chronométré.
