# Chapitre 29 — Introduction to Automation Tools

| | |
|---|---|
| 📖 **Livre** | Chapitre 29 « Introduction to Automation Tools » (p. 892-925) |
| 🎯 **Blueprint ENCOR v1.2** | 6.6 « Construct an EEM applet to automate configuration, troubleshooting, or data collection » · 6.7 « Compare agent vs. agentless orchestration tools, such as Chef, Puppet, Ansible, and SaltStack » |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 2 h · Labs ≈ 4 h |
| 🖥️ **Ressources EVE-NG** | 3 IOL ≈ 2 Go · **toolbox** (Ansible, TFTP, syslog) reliée par Cloud1 |
| ✅ **Prérequis** | Chapitres 24 (syslog), 26 (SSH), 28 (YAML, Python) · [00-setup/03](../../00-setup/03-toolbox-ubuntu.md) |

> Deux façons d'automatiser : **sur l'équipement** avec EEM (réagir à un événement local) et **depuis l'extérieur** avec un outil d'orchestration. Ansible, sans agent, se pratique pour de vrai depuis la toolbox ; Puppet, Chef et SaltStack demandent des agents que IOS n'héberge pas : ils sont travaillés en comparaison.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`lab/`](lab/) · [`checks.py`](checks.py) · [`ansible/`](ansible/)

---

## 1. Objectifs

- Écrire des applets EEM déclenchées par un journal, une commande, une minuterie ou à la main.
- Utiliser variables, expressions régulières et conditions dans une applet ; lancer un script Tcl.
- Décrire Puppet, Chef et SaltStack (agents) et leurs variantes sans agent (Puppet Bolt, Salt SSH).
- Écrire et lancer des playbooks Ansible : inventaire, modules `cisco.ios`, modèles Jinja2, idempotence, sauvegardes.
- Choisir un outil selon le contexte.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Embedded Event Manager · EEM Applets | 894-899 | §4.1 · Lab 1.1, 1.2, 2.1 · Tickets T4, T5 |
| EEM and Tcl Scripts · EEM Summary | 899-902 | Lab 1.3 · Défi D1 |
| Agent-Based Automation Tools : Puppet, Chef, SaltStack | 902-912 | §4.2 · Ex. E5, E6 |
| Agentless Automation Tools : Ansible | 912-922 | §4.3 · Lab 2.2 à 2.5 · Tickets T1, T2, T3, T6 |
| Puppet Bolt · SaltStack SSH · Comparing Tools | 922-925 | §4.2 · Ex. E7 |

## 3. La topologie

![Topologie du chapitre 29](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| Toolbox (via Cloud1) | station de contrôle Ansible, serveur TFTP et syslog | 192.168.250.10 |
| R1 | routeur de bordure, applets EEM | e0/0 192.168.250.1 · Lo0 10.255.255.1 · Lo1 10.255.1.1 |
| R2, R3 | routeurs gérés | Lo0 10.255.255.2 / .3 |

**État de départ** : OSPF entre les trois routeurs (le réseau 192.168.250.0/24 est annoncé) et SSH prêt (`ansible` / `NetCorpAnsible1`, niveau 15). Aucune applet EEM, aucune configuration NTP ni syslog.

```bash
python3 scripts/lab.py build part09-sdn/ch29-automation-tools --start
```

Depuis la toolbox : `ssh ansible@10.255.255.2` doit fonctionner avant de lancer Ansible.

## 4. Les concepts en schémas

### 4.1 Une applet EEM

```mermaid
flowchart LR
    EV["Détecteur d'événement<br/>syslog · cli · timer · track · interface · none"] --> SV["Serveur EEM"] --> AC["Actions<br/>cli · syslog · mail · regexp · if · puts · reload"]
```

```
event manager applet NOM
 event syslog pattern "<expression>" [period n]
 action 1.0 cli command "enable"
 action 2.0 cli command "configure terminal"
 action 3.0 syslog msg "…"
event manager run NOM               ! pour une applet « event none »
show event manager policy registered
debug event manager action cli
```

Les actions s'exécutent dans l'**ordre alphanumérique** de leurs étiquettes (1.0, 1.5, 2.0…). Variables utiles : `$_cli_result`, `$_info_routername` ; `event manager environment` crée des variables globales.

### 4.2 Outils avec et sans agent

| | Puppet | Chef | Ansible | SaltStack |
|---|---|---|---|---|
| Architecture | serveur Puppet et agents | serveur Chef et clients | station de contrôle et hôtes distants | master et minions |
| Langage | Puppet DSL | Ruby DSL | YAML | YAML |
| Vocabulaire | modules, manifests | cookbooks, recipes | playbooks, plays | pillars, grains (états SLS) |
| Mode | pull (l'agent demande) | pull | push (SSH) | push (bus d'événements) |
| Version sans agent | Puppet Bolt | — | (sans agent de base) | Salt SSH |

Les outils à agent conviennent aux serveurs ; pour des équipements réseau qui n'hébergent pas d'agent, l'approche sans agent (SSH, API) s'impose.

### 4.3 Ansible

```mermaid
flowchart LR
    INV["Inventaire<br/>(hôtes, groupes, variables)"] --> PB["Playbook YAML<br/>plays → tâches → modules"]
    PB --> CTRL["Station de contrôle<br/>(toolbox)"]
    CTRL -->|"SSH (network_cli)<br/>ou API (httpapi, netconf)"| R["Routeurs"]
    TPL["Modèles Jinja2"] --> PB
```

| Commande | Rôle |
|---|---|
| `ansible-playbook playbook.yml [--check] [--diff] [-l R2]` | lancer un playbook (à blanc, avec différences, limité à un hôte) |
| `ansible-inventory --graph` | afficher l'inventaire |
| `ansible routers -m cisco.ios.ios_command -a "commands='show clock'"` | commande ponctuelle (*ad hoc*) |
| `ansible-galaxy collection install cisco.ios` | installer une collection |

**Idempotence** : un playbook relancé ne change rien si l'état voulu est déjà atteint (`changed=0`).

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Une applet qui répare (📖 EEM Applets)

Sur R1, crée `LOOP1` : quand Loopback1 passe en *administratively down*, l'applet la remet en service et écrit un message syslog. Teste : `interface Loopback1`, `shutdown`, puis `show ip interface brief` et `show logging | include EEM`. Active `debug event manager action cli` pour voir chaque action.

<details>
<summary>💡 Solution</summary>

```
event manager applet LOOP1
 event syslog pattern "Interface Loopback1, changed state to administratively down" period 1
 action 1.0 cli command "enable"
 action 2.0 cli command "configure terminal"
 action 3.0 cli command "interface Loopback1"
 action 4.0 cli command "no shutdown"
 action 5.0 cli command "end"
 action 6.0 syslog priority notifications msg "EEM LOOP1 : Loopback1 remise en service"
```
</details>

### Lab 1.2 — Sauvegarder à chaque `write memory` (📖 EEM Applets)

Variable d'environnement `tftpserver` = `tftp://192.168.250.10/`, puis une applet `BACKUP-CONFIG` déclenchée par la commande `write mem…`, qui copie la running-config vers `$tftpserver$_info_routername-backup.cfg` (encadrée par `file prompt quiet`). Teste avec `write memory`, puis regarde `/srv/tftp/` sur la toolbox.

### Lab 1.3 — Une applet manuelle (📖 EEM and Tcl)

Applet `PING-TOOLBOX` avec `event none` : elle pingue la toolbox et affiche le résultat (`action … puts "$_cli_result"`). Lance-la avec `event manager run PING-TOOLBOX`.

Validation : `python3 scripts/lab.py check part09-sdn/ch29-automation-tools --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Surveiller avec une condition

Applet `OSPF-WATCH` : toutes les 60 s (`event timer watchdog time 60`), compte les voisins OSPF FULL (`show ip ospf neighbor | count FULL`), extrait le nombre avec `regexp`, et écrit un syslog d'avertissement **s'il y en a moins de deux**. Teste en coupant R1 e0/2.

<details>
<summary>💡 Solution</summary>

```
event manager applet OSPF-WATCH
 event timer watchdog time 60
 action 1.0 cli command "enable"
 action 2.0 cli command "show ip ospf neighbor | count FULL"
 action 3.0 regexp "= ([0-9]+)" "$_cli_result" match nb
 action 4.0 if $nb lt 2
 action 5.0  syslog priority warnings msg "EEM OSPF-WATCH : seulement $nb voisin(s) OSPF FULL"
 action 6.0 end
```
</details>

### Lab 2.2 — Premiers pas avec Ansible (📖 Ansible)

```bash
cd part09-sdn/ch29-automation-tools/ansible
ansible-inventory --graph
ansible-playbook 01_facts.yml
ansible-playbook 02_show.yml
```

Lis [`ansible.cfg`](ansible/ansible.cfg), [`inventory.yml`](ansible/inventory.yml) et [`group_vars/routers.yml`](ansible/group_vars/routers.yml) : où sont définis le type de connexion, l'OS et le compte ? Pourquoi le mot de passe est-il lu dans une variable d'environnement ?

### Lab 2.3 — Configurer et vérifier l'idempotence

```bash
ansible-playbook 03_baseline.yml --check --diff     # à blanc : ce qui changerait
ansible-playbook 03_baseline.yml                    # changed=…
ansible-playbook 03_baseline.yml                    # changed=0
```

### Lab 2.4 — Un modèle Jinja2

[`04_loopbacks.yml`](ansible/04_loopbacks.yml) applique [`templates/loopback100.j2`](ansible/templates/loopback100.j2) : chaque routeur reçoit 10.100.<router_id>.1/32. Ajoute dans le modèle une seconde ligne qui dépend d'une variable que tu définis dans `host_vars/R2.yml`.

### Lab 2.5 — Sauvegardes et comparaison avec le livre

`ansible-playbook 05_backup.yml`, puis `ls backups/`. Compare enfin [`99_book_style.yml`](ansible/99_book_style.yml) (style du livre : `connection: local`, modules sans espace de noms) avec 03 : qu'est-ce qui a changé dans Ansible depuis ?

Toute la configuration attendue des routeurs est dans [`lab/solutions/`](lab/solutions/).

## 7. Niveau 3 — défis

**D1 — Un script Tcl.** Avec `tclsh` sur R1, écris dans `flash:ping.tcl` une boucle qui pingue 10.255.255.2 et 10.255.255.3, puis appelle-le depuis une applet `event none` (comme l'exemple du livre).

**D2 — Ansible et EEM ensemble.** Écris un playbook qui déploie l'applet `LOOP1` sur les trois routeurs (avec `parents:` pour les lignes d'action) et qui vérifie ensuite qu'elle est enregistrée.

**D3 — Salt SSH.** Sur la toolbox, installe `salt-ssh`, déclare R1 dans le *roster* et tente une commande. Pourquoi la plupart des modules Salt ne fonctionnent-ils pas sur IOS ?

<details>
<summary>✅ Pistes</summary>

- **D1** : `tclsh`, puis `puts [open "flash:ping.tcl" w+] {foreach a {10.255.255.2 10.255.255.3} {puts [exec "ping $a"]}}`, `tclquit`. Applet : `action 1.1 cli command "tclsh flash:ping.tcl"`.
- **D2** : `cisco.ios.ios_config` avec `parents: event manager applet LOOP1` et les lignes `event …` / `action …`, puis `cisco.ios.ios_command` sur `show event manager policy registered` et un `assert`.
- **D3** : Salt SSH copie et exécute du Python sur la cible ; IOS n'a pas d'interpréteur Python accessible : il faut des modules réseau dédiés (proxy minions, NAPALM, Netmiko).
</details>

## 8. Wireshark

| # | Point de capture | Ce qu'il faut trouver |
|---|---|---|
| W1 | lien R1 e0/0 – Cloud1, pendant `write memory` | transfert TFTP (UDP 69 puis ports dynamiques) de la sauvegarde EEM |
| W2 | même lien, filtre `syslog` | messages « EEM … » envoyés par R1 (si `logging host` est configuré) |
| W3 | lien R1 – R2, pendant `ansible-playbook 02_show.yml` | une session SSH par hôte, ouverte par la toolbox ; aucun agent ni port spécial |

## 9. Exercices papier

**E1 — Déclencheurs.** Quel détecteur d'événement EEM pour : a) réagir à un message syslog ; b) intercepter une commande tapée ; c) agir toutes les heures ; d) lancer à la main ?

**E2 — Ordre.** Dans quel ordre s'exécutent les actions 1.0, 10.0, 2.0, 1.5 ?

**E3 — Variables.** Que contient `$_cli_result` ? À quoi sert `event manager environment` ?

**E4 — `sync`.** Dans `event cli pattern "write mem.*" sync yes`, que signifie `sync yes` ?

**E5 — Agents.** Pourquoi Puppet et Chef sont-ils peu adaptés aux routeurs ? Quelles variantes sans agent existent ?

**E6 — Vocabulaire.** Associe : manifests, recipes, playbooks, pillars ↔ Puppet, Chef, Ansible, SaltStack.

**E7 — Choisir.** Une équipe réseau à l'aise en ligne de commande, sans développeur Ruby, doit automatiser 200 routeurs sans rien y installer : quel outil ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) `event syslog pattern` ; b) `event cli pattern` ; c) `event timer cron` ou `watchdog` ; d) `event none` (+ `event manager run`).
- **E2** : 1.0, 1.5, 10.0, 2.0 (ordre alphanumérique, pas numérique).
- **E3** : la sortie de la dernière commande `cli` ; définir des variables globales réutilisables par toutes les applets.
- **E4** : l'applet s'exécute avant la commande, qui attend son résultat (avec `skip`, elle peut même être annulée) ; `sync no` lance l'applet en parallèle.
- **E5** : ils reposent sur un agent installé sur la cible, que IOS n'héberge pas ; Puppet Bolt et Salt SSH.
- **E6** : manifests ↔ Puppet, recipes ↔ Chef, playbooks ↔ Ansible, pillars ↔ SaltStack.
- **E7** : Ansible (sans agent, YAML, SSH).
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2** (applets EEM en place, playbooks 03 et 04 appliqués).

```bash
python3 scripts/lab.py push  part09-sdn/ch29-automation-tools solutions
python3 scripts/lab.py break part09-sdn/ch29-automation-tools T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Ansible : R2 *unreachable* (connexion refusée), R1 et R3 répondent. » | ⭐ |
| **T2** | « Ansible : sur R3, les tâches `ios_config` échouent, les `show` passent. » | ⭐⭐ |
| **T3** | « Ansible : R2 et R3 injoignables (délai dépassé), R1 répond. » | ⭐⭐ |
| **T4** | « Loopback1 de R1 reste éteinte après un `shutdown` ; l'applet existe toujours. » | ⭐⭐ |
| **T5** | « `write memory` sur R1 : plus aucune sauvegarde n'arrive sur la toolbox. » | ⭐ |
| **T6** | « Ansible : R2 refuse la connexion SSH, alors que les vty acceptent SSH. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : vty de R2 en `transport input telnet`. Correction : `transport input ssh`.
- **T2** : le compte `ansible` de R3 est au niveau 1 : il ne peut pas entrer en configuration. Correction : `username ansible privilege 15 …`.
- **T3** : R1 n'annonce plus 192.168.250.0/24 dans OSPF : R2 et R3 ne savent plus répondre à la toolbox. Correction : `network 192.168.250.0 0.0.0.255 area 0`.
- **T4** : le motif syslog de `LOOP1` vise Loopback11. Correction : `event syslog pattern "Interface Loopback1, changed state to administratively down" period 1`.
- **T5** : la variable `tftpserver` pointe vers 192.168.250.100. Correction : `event manager environment tftpserver tftp://192.168.250.10/`.
- **T6** : les clés RSA de R2 ont été supprimées : plus de serveur SSH. Correction : `crypto key generate rsa modulus 2048` (puis `ip ssh version 2`).
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part09-sdn/ch29-automation-tools
```

## 12. Auto-évaluation

1. Les trois éléments d'une applet EEM ?
2. Détecteurs d'événements que tu connais ?
3. Comment déboguer une applet ?
4. Quand préférer un script Tcl à une applet ?
5. Différence entre outil à agent et sans agent ?
6. Langages et vocabulaire de Puppet, Chef, Ansible, SaltStack ?
7. Les fichiers d'un projet Ansible ?
8. Qu'est-ce que l'idempotence, et comment la vérifier ?
9. À quoi sert `--check --diff` ?
10. Pourquoi un modèle Jinja2 ?

<details>
<summary>✅ Réponses</summary>

1. Un nom, un événement déclencheur, des actions.
2. syslog, cli, timer (watchdog, cron, countdown, absolute), track, interface, snmp, none.
3. `debug event manager action cli` (et `debug event manager all`), `show event manager history events`.
4. Pour une logique plus riche (boucles, fichiers, traitements) que les actions d'une applet.
5. À agent : un logiciel installé sur chaque cible (pull). Sans agent : connexion à distance par SSH ou API (push).
6. Puppet : DSL Puppet, modules et manifests. Chef : Ruby, cookbooks et recipes. Ansible : YAML, playbooks et plays. SaltStack : YAML, pillars et grains.
7. `ansible.cfg`, inventaire, `group_vars` / `host_vars`, playbooks, modèles.
8. Relancer un playbook ne change rien si l'état est déjà le bon : `changed=0` au second passage.
9. Simuler l'exécution et montrer les différences sans rien modifier.
10. Générer des configurations différentes par équipement à partir d'un même modèle et de variables.
</details>

**Checklist** — je sais :

- [ ] écrire une applet EEM sur syslog, CLI, minuterie ou à la demande ;
- [ ] utiliser `regexp`, `if` et les variables EEM ;
- [ ] comparer Puppet, Chef, Ansible et SaltStack ;
- [ ] écrire un inventaire et des playbooks Ansible pour IOS ;
- [ ] vérifier l'idempotence et générer des configurations avec Jinja2.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 28 — Foundational Network Programmability Concepts](../ch28-programmability/README.md)
- ➡️ [Chapitre 30 — Lab d'intégration et examens blancs](../../part10-final/ch30-integration/README.md) · [Chapitre 31 — Module Δ v1.2](../../part10-final/ch31-delta-v12/README.md)
