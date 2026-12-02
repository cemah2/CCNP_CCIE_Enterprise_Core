# Améliorations v2 — audit, principes et état d'avancement

Ce document trace ce qui a été ajouté au workbook (v2), pourquoi, et ce qui reste à faire. Il sert de feuille de route : chaque chapitre passe par la même grille.

## 1. Audit de la v1 (décembre 2026)

Points forts conservés tels quels :

- Couverture **complète** du livre : les 31 chapitres, avec une table « Correspondance livre ↔ workbook » qui renvoie chaque section du livre à un lab, un exercice, un ticket ou une capture.
- Labs à trois niveaux, topologies EVE-NG générées depuis `topology.yaml`, configurations initiales et solutions, tickets encodés, validation automatique (`checks.py`), flashcards Anki, fiches de commandes, entreprise fil rouge NetCorp.
- Moteur d'examens blancs (100 questions transverses) au chapitre 30.

Manques identifiés (et comblés par la v2) :

| Manque | Pourquoi c'est important pour l'examen | Réponse v2 |
|---|---|---|
| Pas de QCM par chapitre (10 questions ouvertes seulement) | L'ENCOR est à 80 % des QCM avec distracteurs ; il faut s'entraîner au **format** (« Choose two », « Refer to the exhibit ») | `quiz.yaml` par chapitre (20 questions originales, extraits de sorties, explication + page du livre) et `scripts/quiz.py` qui agrège toutes les banques |
| Pas de sorties de référence | Lire une sortie `show` est la moitié des questions ; sans référence, on ne sait pas si l'on a **bien lu** | `lab/expected-outputs.md` : les `show` de l'état final, annotés ligne par ligne (►), numérotés pour être cités depuis le README |
| Captures Wireshark sans filtre | Sans filtre d'affichage, on ne trouve pas le paquet ; la capture reste théorique | Colonne « Filtre d'affichage » + procédure, et de nouvelles captures (W5, W6) sur les points fins (TTL eBGP, flags LACP, LSA 8/9…) |
| Pas de mise en situation « item de lab » | Depuis fin 2024 les labs sont **en début d'examen**, chronométrés, énoncé fermé | Section 14 « Lab chronométré — format examen » : contexte, exigences numérotées, contraintes, grille, prédictions écrites, `check --level 4` |
| Trous techniques | Items testables et absents : eBGP entre loopbacks (`ebgp-multihop`/`update-source`), états BGP Idle/Active, `soft-reconfiguration` vs route refresh, origine/MED/`always-compare-med` | Labs 2.6-2.8 (ch. 11), Lab 2.7 (ch. 12), complétés dans les tables de correspondance |
| Pas de suivi de progression | Sur 34 semaines, il faut savoir où l'on en est | `lab.py check` journalise, `lab.py ticket … --resolu` note les tickets, `lab.py progress` affiche le tableau de bord, `quiz.py` journalise les scores |
| Pas d'aide à la méthode de dépannage ni au vocabulaire anglais | L'examen est en anglais ; les tickets demandent une méthode | `00-setup/07-carnet-depannage.md` (fiche, commandes décisives, réflexes) et `00-setup/08-glossaire.md` (FR ↔ EN, formulations d'énoncés) |
| Petites incohérences | — | Doublon d'en-tête (ch. 11), références croisées, template |

## 2. La grille v2 appliquée à chaque chapitre

1. `quiz.yaml` — 20 questions, au moins 3 avec un extrait de sortie, au moins 2 à réponses multiples, chaque question reliée à une section du livre.
2. `lab/expected-outputs.md` — 8 à 11 sorties de l'état `solutions`, annotées, dont au moins une sortie « pendant la panne » (journal, debug).
3. Section 8 — filtres d'affichage Wireshark et procédure de capture.
4. Section 14 — lab chronométré format examen, grille de notation, corrigé replié, et fonction `l4_exam` dans `checks.py` (`check --level 4` ne vérifie que ce scénario).
5. Nouveaux labs quand une section du livre n'était couverte que par un exercice papier.
6. Références croisées : sommaire, « Fichiers associés », pointeur vers le QCM en section 12.

## 3. État d'avancement

| Partie | Chapitres | QCM | Sorties annotées | Filtres Wireshark | Lab examen + check N4 | Labs ajoutés |
|---|---|---|---|---|---|---|
| I | 1 | ✅ | ✅ | ✅ | ✅ | — |
| II | 2, 3, 4, 5 | ✅ | ✅ | ✅ | ✅ | — |
| III | 6, 7, 8, 9, 10, 11, 12, 13 | ✅ | ✅ | ✅ | ✅ | ch. 11 : 2.6 multihop, 2.7 états, 2.8 soft-reconfiguration · ch. 12 : 2.7 origine/MED |
| IV | 14, 15 | ✅ | ✅ | ✅ | ✅ | ch. 15 : 1.6 NTP authentifié et contrôle d'accès |
| V | 16 | ✅ | ✅ | ✅ | ✅ | ch. 16 : 2.4 VTI en IKEv2 ; LISP/VXLAN « describe » couverts par le QCM |
| VI | 17, 18, 19, 20, 21 | ✅ | ✅ (WLC/ISE ; `rf.py` pour le ch. 17) | — (pas d'AP réel) | — (les tickets du ch. 21 tiennent ce rôle) | — |
| VII | 22, 23, 24 | ✅ | ✅ | ✅ | ✅ | debug conditionnel et ERSPAN déjà présents, repris dans le lab examen |
| VIII | 25, 26 | ✅ | ✅ | ✅ | ✅ | ch. 25 : résilience RADIUS, port multi-domain · ch. 26 : CoPP complet, durcissement, AAA avec secours |
| IX | 27, 28, 29 | ✅ | ✅ | ✅ | ✅ (ch. 27 : `ovs-lab.sh exam`) | ch. 27 : règles OpenFlow, conteneur sur OVS · ch. 28 : codes HTTP, PUT idempotent, NETCONF multi-modèles · ch. 29 : garde-fou `event cli`, `track`, playbooks EEM/audit |
| Final | 30, 31 | ✅ (banque transverse + ch. 31) | ✅ (ch. 31) | ✅ (ch. 31) | ✅ (ch. 31 : Anycast RP, bidir étendu, filtre SA) | — |

Légende : ✅ fait · — non applicable.

**Bilan** : 30 chapitres avec QCM (600 questions + banque de 100), 30 fichiers de sorties annotées, 25 labs chronométrés avec vérification de niveau 4 (ch. 1-16, 22-29, 31), 25 sections Wireshark avec filtres d'affichage.

## 4. Idées non retenues (pour l'instant)

- **Captures `.pcap` synthétiques** (générées avec scapy) pour s'entraîner à Wireshark sans EVE-NG : utile hors ligne, mais le risque d'une capture « trop propre » est réel. À envisager pour les protocoles que l'IOL ne produit pas (PTP, MACsec).
- **Labs d'intégration par partie** : le chapitre 30 les couvre déjà en six journées ; mieux vaut l'enrichir que le dupliquer.
- **Zones stub/NSSA, authentification OSPF, EIGRP stub, route reflectors** : hors du livre (2e édition) et hors du blueprint v1.2. Mentionnés dans les défis quand ils éclairent un comportement, pas labbés.

## 5. Comment contribuer un chapitre v2

1. Lire `_template/README.md` (v2) et un chapitre déjà migré (par exemple `part03-routing/ch08-ospf`).
2. Écrire `quiz.yaml` puis `python3 scripts/quiz.py --chapitre N --n 3` pour valider le format (les valeurs contenant « : » doivent être entre guillemets).
3. Écrire `lab/expected-outputs.md` à partir des configurations `lab/solutions/` (et, si possible, de vraies sorties du lab).
4. Ajouter la section 14 et `l4_exam` dans `checks.py` ; vérifier avec `python3 -c "import ast; ast.parse(open('checks.py').read())"`.
5. Mettre à jour la table « Correspondance livre ↔ workbook » si un lab a été ajouté.
