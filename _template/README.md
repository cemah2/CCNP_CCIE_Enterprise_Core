# Chapitre NN — Titre

<!-- Modèle commun à tous les chapitres : garder les 13 sections et leur ordre. -->

| | |
|---|---|
| 📖 **Livre** | Chapitre NN « … » (p. X-Y) |
| 🎯 **Blueprint ENCOR v1.2** | items concernés, ou « hors v1.2 » |
| 🏷️ **Tags** | 🎯 … · 📘 … |
| ⏱️ **Durée** | Lecture ≈ … · Labs ≈ … |
| 🖥️ **Ressources EVE-NG** | N nœuds, ≈ X Go de RAM |
| ✅ **Prérequis** | chapitres … |

## Sommaire
1. Objectifs · 2. Correspondance livre ↔ workbook · 3. Topologie · 4. Concepts en schémas · 5. Lab niveau 1 (guidé) · 6. Lab niveau 2 (autonome) · 7. Niveau 3 (défis) · 8. Wireshark · 9. Exercices papier · 10. Tickets · 11. Validation automatique · 12. Auto-évaluation · 13. Pour aller plus loin

## 1. Objectifs
- verbes d'action mesurables (configurer, vérifier, expliquer, mesurer, dépanner)

## 2. Correspondance livre ↔ workbook
| Section du livre | Page | Où la pratiquer |
|---|---|---|

## 3. La topologie
`![Topologie](lab/topology.svg)` + tableau d'adressage + commande `lab.py build`

## 4. Les concepts en schémas
Diagrammes Mermaid : flowchart (algorithmes), sequenceDiagram (échanges protocolaires), stateDiagram (machines à états).

## 5. Lab niveau 1 — guidé
Commandes fournies, une sous-section par section du livre (📖), avec des questions ❓ d'observation.

## 6. Lab niveau 2 — autonome
Objectifs seulement, sans commandes.

## 7. Niveau 3 — défis
Contraintes de production, prédiction avant exécution, cas limites. Corrigé replié.

## 8. Wireshark
| # | Où capturer | Action | Ce qu'il faut trouver |

## 9. Exercices papier
Calculs, décodage, prédiction. Corrigé replié.

## 10. Tickets de dépannage
Symptôme seul ; panne injectée par `lab.py break`. Corrigé replié.

## 11. Validation automatique
`python3 scripts/lab.py check <chapitre> [--level N]`

## 12. Auto-évaluation
10 questions + checklist « je sais ».

## 13. Pour aller plus loin
Bonus, références, lien vers le chapitre suivant.
