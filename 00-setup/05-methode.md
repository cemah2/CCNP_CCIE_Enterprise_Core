# 05 — Méthode de travail et planning

## 1. Le cycle d'un chapitre

```mermaid
flowchart LR
    A["📖 Lire une section<br/>du livre"] --> B["🧪 Lab niveau 1<br/>(guidé)"]
    B --> A
    B --> C["🧪 Lab niveau 2<br/>(autonome)"]
    C --> D["🦈 Wireshark<br/>+ exercices papier"]
    D --> E["🛠️ Tickets<br/>de dépannage"]
    E --> F["🧗 Défis<br/>niveau 3"]
    F --> G["✅ check + auto-évaluation"]
    G --> H["🗂️ Flashcards Anki<br/>(révision espacée)"]
```

1. **Alterne lecture et pratique**, section par section. Le tableau « Correspondance livre ↔ workbook » de chaque chapitre indique quel lab suit quelle section.
2. **Niveau 1 — guidé** : les commandes sont données. Tape-les toi-même, ne colle pas la solution.
3. **Niveau 2 — autonome** : seuls les objectifs sont donnés. Cherche les commandes dans le livre, dans le `cheatsheet.md` ou avec `?`.
4. **Wireshark** : chaque protocole est observé « sur le fil ». C'est ce qui fixe vraiment la théorie.
5. **Tickets** : une panne est injectée et tu ne connais que le symptôme. Les premières questions de l'examen sont des labs, et le dépannage méthodique s'entraîne.
6. **Niveau 3 — défis** : contraintes de production, prédiction, cas limites. Ce sont les compétences attendues au niveau CCIE.
7. **Validation** : `python3 scripts/lab.py check <chapitre>`, puis les questions d'auto-évaluation **sans regarder**, puis le **QCM** du chapitre : `python3 scripts/quiz.py --chapitre N` (20 questions au format de l'examen, avec la page du livre dans chaque corrigé).
8. **Flashcards** : importe `flashcards.csv` dans Anki (*Fichier → Importer*, séparateur point-virgule, le 3e champ correspond aux tags) et fais tes révisions chaque jour.
9. **Lab chronométré (§14)** : quelques jours plus tard, refais le chapitre « comme à l'examen » : énoncé fermé, 25-30 minutes, puis `check --level 4`. C'est le meilleur indicateur de ce qui est vraiment acquis.
10. **Sorties de référence** : à tout moment, `lab/expected-outputs.md` donne les `show` de l'état final, annotés ligne par ligne. Sers-t'en pour vérifier ta **lecture** d'une sortie, pas pour copier une configuration.
11. **Progression** : `python3 scripts/lab.py progress` résume, chapitre par chapitre, tes checks (N1 à N4), tes QCM et tes tickets résolus (`lab.py ticket <ch> T1 --resolu --note "…"`). Le carnet de dépannage ([07-carnet-depannage.md](07-carnet-depannage.md)) complète ce tableau avec tes commandes décisives.

## 2. Les étiquettes

| Tag | Signification |
|---|---|
| 🎯 | Au programme de l'examen **ENCOR v1.2** (en vigueur depuis le 19 mars 2026) |
| 📘 | Traité dans le livre (2e édition, alignée sur la v1.1), mais **hors du blueprint v1.2** ou seulement à décrire |
| ⭐ … ⭐⭐⭐ | Difficulté d'un ticket |

Le livre est suivi **intégralement**, y compris les parties 📘. Les tags t'aident seulement à prioriser tes révisions de fin de parcours.

## 3. Méthode de dépannage imposée pour les tickets

1. **Reproduire** le symptôme (ping, traceroute, test applicatif).
2. **Délimiter** : qui fonctionne, qui ne fonctionne pas, depuis où ?
3. **Choisir une couche** de départ (bas → haut, haut → bas, ou suivre le paquet).
4. **Formuler une hypothèse** et la vérifier par **une** commande `show`.
5. **Corriger** une seule chose à la fois.
6. **Valider** (`check`) et **documenter** : cause, symptôme, commande décisive.

> Note dans ton carnet la **commande décisive** de chaque ticket. Cette liste devient ta méthode personnelle pour l'examen.

## 4. Git : ton travail à part du workbook

Je publie le contenu du workbook sur la branche `main`. Pour garder tes notes et tes configurations sans conflit :

```bash
git switch -c travail          # ta branche personnelle
# … tes notes dans <chapitre>/mes-notes.md, tes configs dans <chapitre>/mes-configs/
git add -A && git commit -m "ch01 : niveau 2 terminé"
git push -u origin travail

# récupérer un nouveau chapitre publié sur main :
git fetch origin && git merge origin/main
```

C'est aussi un premier entraînement concret à Git, au programme du chapitre 28.

## 5. Planning indicatif (≈ 8 à 10 h par semaine)

| Semaines | Contenu | Repère |
|---|---|---|
| 1 | Phase 0 (plateforme, toolbox) + ch. 1 | Plateforme validée, premier `check` vert |
| 2-5 | Partie II : ch. 2-5 (STP, RSTP, MST, trunks, EtherChannel) + intégration L2 | Campus L2 de NetCorp |
| 6-13 | Partie III : ch. 6-13 (routage, EIGRP, OSPF, BGP, multicast) + intégration | Siège + agence + FAI routés |
| 14-16 | Partie IV : ch. 14-15 (QoS, NTP/PTP, FHRP, NAT) | Services |
| 17-18 | Partie V : ch. 16 (GRE, IPsec, LISP, VXLAN) | Agence 1 en overlay |
| 19-20 | Partie VI : ch. 17-21 (sans-fil, version allégée, hors v1.2) | Optionnel selon ton objectif |
| 21-25 | Partie VII : ch. 22-24 (architecture, SD-Access/SD-WAN, assurance) | Lab SD-WAN complet |
| 26-27 | Partie VIII : ch. 25-26 (NAC, sécurité des équipements) | ISE + AAA |
| 28-31 | Partie IX : ch. 27-29 (virtualisation, programmabilité, automatisation) + module Delta v1.2 | NetCorp piloté par API |
| 32-34 | Révisions : labs d'intégration, examens blancs chronométrés, flashcards | Examen |

## 6. Le jour de l'examen

- Format **ENCOR 350-401 v1.2** : 120 minutes. Depuis fin 2024, les questions de type **lab** sont regroupées au **début** de l'examen. C'est pourquoi les tickets et les examens blancs de ce workbook sont chronométrés.
- Les sujets marqués 🎯 « configure and verify » demandent de savoir **taper** la configuration. Pour ceux marqués « describe », il faut savoir l'**expliquer**.
- Vérifie la page officielle de l'examen avant de t'inscrire : <https://learningcontent.cisco.com/documents/marketing/exam-topics/350-401-ENCORE-v1.2.pdf>
