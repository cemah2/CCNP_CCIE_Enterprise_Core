# Chapitre 28 — Foundational Network Programmability Concepts

| | |
|---|---|
| 📖 **Livre** | Chapitre 28 « Foundational Network Programmability Concepts » (p. 850-891) |
| 🎯 **Blueprint ENCOR v1.2** | 4.6 configurer et vérifier NETCONF et RESTCONF · 5.3 sécurité des API REST · 6.1 Python · 6.2 JSON · 6.3 YANG · 6.4 API de Catalyst Center et de SD-WAN Manager · 6.5 codes de retour et contenu des API REST |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 4 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 1 c8000v (4 Go) + 1 IOL · **toolbox** reliée par Cloud1 (Python, ncclient, requests, curl, Postman) |
| ✅ **Prérequis** | [00-setup/03](../../00-setup/03-toolbox-ubuntu.md) (toolbox) · chapitre 23 lab B si tu veux interroger ton SD-WAN Manager |

> Tout ce chapitre se pratique depuis la toolbox contre un vrai Catalyst 8000V. Les scripts du dossier [`scripts/`](scripts/) sont courts et commentés : lis-les avant de les lancer, c'est l'objectif « interpréter un script Python » du blueprint. Les API de Catalyst Center se testent sur le sandbox DevNet décrit par le livre ; celles de SD-WAN Manager sur ton propre Manager du chapitre 23.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py) · [`scripts/`](scripts/)

---

## 1. Objectifs

- Comparer CLI et API ; distinguer API nord et sud.
- Utiliser une API REST : verbes HTTP, CRUD, codes de retour, en-têtes, authentification.
- Lire et écrire du JSON, du XML et du YAML.
- Expliquer YANG, NETCONF et RESTCONF, et les utiliser sur un Catalyst 8000V.
- Appeler les API de Catalyst Center et de SD-WAN Manager.
- Interpréter un script Python simple (variables, types, dictionnaires, fonctions, modules).
- Situer DevNet et GitHub ; appliquer les bonnes pratiques de sécurité des API.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Command-Line Interface · Application Programming Interface | 854-856 | §4.1 · Ex. E1 |
| Northbound API · Southbound API | 855-856 | §4.1 · Ex. E1 |
| Representational State Transfer (REST) APIs | 856-857 | §4.2 · Lab 1.2 · Ex. E2, E3 |
| API Tools and Resources · Introduction to Postman | 857-860 | Lab 1.2 ([collection Postman](scripts/NetCorp-ch28.postman_collection.json)) |
| Data Formats (XML and JSON) | 860-862 | §4.3 · Lab 1.4 · Ex. E4 |
| Cisco DNA Center APIs | 862-867 | Lab 2.3 · Ex. E7 |
| Cisco vManage APIs | 867-870 | Lab 2.4 |
| YANG Data Models | 870-872 | §4.4 · Lab 2.1 · Ex. E5 |
| NETCONF | 872-876 | §4.5 · Lab 2.1, 2.2 · Tickets T4, T5 |
| RESTCONF | 876-877 | §4.5 · Lab 1.3 · Tickets T1, T2, T3, T6 |
| Cisco DevNet · GitHub | 877-882 | §4.7 · Défi D3 |
| Basic Python Components and Scripts | 882-890 | §4.6 · Lab 1.4 · Ex. E8 |

## 3. La topologie

![Topologie du chapitre 28](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| Toolbox (via Cloud1) | client d'API | 192.168.250.10 |
| R1 (c8000v) | équipement programmable | Gi1 192.168.250.1 · Lo0 10.255.255.1 · Gi2 10.1.2.1 |
| R2 (IOL) | voisin OSPF (pour avoir des données d'état) | Lo0 10.255.255.2 · 10.1.2.2 |

**État de départ** : OSPF entre R1 et R2, R1 joignable depuis la toolbox. Ni compte, ni HTTPS, ni NETCONF, ni RESTCONF.

```bash
python3 scripts/lab.py build part09-sdn/ch28-programmability --start
cd part09-sdn/ch28-programmability/scripts      # sur la toolbox, avec l'environnement Python activé
```

Les scripts lisent `NC_HOST`, `NC_USER`, `NC_PASS` (défauts : 192.168.250.1, `api`, `NetCorpApi1`).

## 4. Les concepts en schémas

### 4.1 CLI, API nord et sud

```mermaid
flowchart TB
    APP["Applications, scripts, outils<br/>(Python, Ansible, Postman)"] -->|"API nord (northbound)<br/>REST"| CTRL["Contrôleur<br/>(Catalyst Center, SD-WAN Manager)"]
    CTRL -->|"API sud (southbound)<br/>NETCONF, RESTCONF, OpenFlow, SNMP, CLI"| DEV["Équipements"]
    APP -.->|"API de l'équipement<br/>NETCONF / RESTCONF"| DEV
```

La CLI est faite pour un humain ; elle n'est ni structurée ni transactionnelle. Une API échange des données structurées, validables et automatisables.

### 4.2 REST

| CRUD | Verbe HTTP | Exemple |
|---|---|---|
| Create | POST (ou PUT) | créer une interface |
| Read | GET | lire l'inventaire |
| Update | PUT (remplace), PATCH (modifie) | changer une description |
| Delete | DELETE | supprimer une interface |

| Code | Signification |
|---|---|
| 200 OK · 201 Created · 204 No Content | succès |
| 400 Bad Request | requête mal formée |
| 401 Unauthorized | authentification absente ou fausse |
| 403 Forbidden | authentifié mais pas autorisé |
| 404 Not Found | ressource inexistante |
| 500 Internal Server Error | erreur du serveur |

REST est sans état : chaque requête porte son authentification (Basic, jeton, cookie de session) et ses en-têtes (`Accept`, `Content-Type`).

### 4.3 JSON, XML, YAML

```mermaid
flowchart LR
    J["JSON<br/>{ clé : valeur }, [ listes ]<br/>RESTCONF, API REST"] --- X["XML<br/>&lt;balise&gt;valeur&lt;/balise&gt;<br/>NETCONF"] --- Y["YAML<br/>indentation, tirets<br/>Ansible"]
```

### 4.4 YANG

Un modèle YANG décrit la structure des données (conteneurs, listes, feuilles, types). Modèles **ouverts** (IETF, OpenConfig) ou **natifs** (`Cisco-IOS-XE-native`, `-oper`). YANG ne transporte rien : NETCONF et RESTCONF transportent des données conformes aux modèles.

### 4.5 NETCONF et RESTCONF

```mermaid
flowchart TB
    subgraph NC ["NETCONF (RFC 6241)"]
      C1["Contenu : données YANG en XML"] --> O1["Opérations : get, get-config, edit-config, copy-config,<br/>delete-config, lock, unlock, close-session, kill-session"]
      O1 --> M1["Messages : rpc / rpc-reply"] --> T1["Transport : SSH, TCP 830"]
    end
    subgraph RC ["RESTCONF (RFC 8040)"]
      C2["Contenu : YANG en JSON ou XML"] --> O2["Verbes HTTP : GET, POST, PUT, PATCH, DELETE"] --> T2["Transport : HTTPS"]
    end
```

| | NETCONF | RESTCONF |
|---|---|---|
| Datastores | running, candidate, startup | running (vue unifiée) |
| Transactions, verrous | oui (`lock`, `commit` sur candidate) | non |
| Client typique | ncclient, outils d'orchestration | navigateur, Postman, `requests`, curl |

### 4.6 Lire un script Python

| Élément | Exemple | À retenir |
|---|---|---|
| Commentaire, docstring | `# …` · `"""…"""` | `"""` permet aussi les chaînes sur plusieurs lignes |
| Variable et types | `HOST = "192.168.250.1"` · `port = 830` · `enabled = True` | chaîne, entier, booléen |
| Liste, dictionnaire | `["Gi1", "Gi2"]` · `{"name": "Lo100", "enabled": True}` | dictionnaire = paires clé : valeur |
| Module | `import requests` · `from ncclient import manager` | bibliothèques externes |
| Fonction | `def get(path):` … `return r.json()` | bloc défini par l'indentation |
| Boucle, condition | `for itf in data:` · `if r.status_code == 200:` | |

### 4.7 Sécuriser les API (v1.2)

HTTPS obligatoire (jamais HTTP en clair) · comptes dédiés aux API, moindre privilège · jetons à durée de vie courte plutôt que mots de passe répétés · secrets hors du code (variables d'environnement, coffre) · certificats valides et vérifiés en production · ACL sur l'accès de gestion · journalisation et limitation du débit des appels.

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Activer les API sur R1

```
ip domain name netcorp.local
crypto key generate rsa modulus 2048
aaa new-model
aaa authentication login default local
aaa authentication login CONSOLE none
aaa authorization exec default local
username api privilege 15 algorithm-type scrypt secret NetCorpApi1
ip http secure-server
ip http authentication local
netconf-yang
restconf
line con 0
 login authentication CONSOLE
```

Attends une à deux minutes, puis `show netconf-yang status` et `show platform software yang-management process`.

### Lab 1.2 — Premiers appels REST (📖 REST APIs, Postman)

Depuis la toolbox :

```bash
curl -sk -u api:NetCorpApi1 -H "Accept: application/yang-data+json" \
     https://192.168.250.1/restconf/data/Cisco-IOS-XE-native:native/hostname
curl -sk -u api:NetCorpApi1 -o /dev/null -w "%{http_code}\n" https://192.168.250.1/restconf/data/n-existe-pas
curl -sk -u api:mauvais    -o /dev/null -w "%{http_code}\n" https://192.168.250.1/restconf/data/Cisco-IOS-XE-native:native/hostname
```

Quels codes obtiens-tu ? Importe ensuite [`NetCorp-ch28.postman_collection.json`](scripts/NetCorp-ch28.postman_collection.json) dans Postman (vérification SSL désactivée) et rejoue les requêtes 1 à 3.

### Lab 1.3 — Lire et écrire avec RESTCONF (📖 RESTCONF)

```bash
python3 restconf_get.py
python3 restconf_loopback.py create     # PUT : HTTP 201
python3 restconf_get.py                 # Loopback100 apparaît
python3 restconf_loopback.py patch      # PATCH : HTTP 204
python3 restconf_get.py --raw Cisco-IOS-XE-native:native/interface/Loopback=100
```

Sur R1 : `show running-config interface Loopback100`. Pourquoi le modèle `ietf-interfaces` et le modèle natif donnent-ils deux vues de la même interface ?

### Lab 1.4 — Formats et Python (📖 Data Formats, Python)

`python3 formats.py` affiche les mêmes données en JSON, XML et YAML. Ouvre ensuite [`restconf_get.py`](scripts/restconf_get.py) et réponds : quel module fait les requêtes HTTP ? Où sont les identifiants ? Que renvoie la fonction `get` ? Que fait la boucle `for` ?

Validation : `python3 scripts/lab.py check part09-sdn/ch28-programmability --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — NETCONF en lecture (📖 YANG, NETCONF)

```bash
python3 netconf_get.py caps | grep -i -E "ietf-interfaces|ospf|native" | head
python3 netconf_get.py config
python3 netconf_get.py ospf
```

Quelle différence entre `<get-config>` (configuration) et `<get>` (configuration et état) ? Retrouve le voisin OSPF 10.255.255.2 dans la réponse.

### Lab 2.2 — NETCONF en écriture

`python3 netconf_edit.py` crée Loopback101. Lis le XML envoyé : quel espace de noms identifie le modèle ? À quoi sert `nc:operation="delete"` (`python3 netconf_edit.py delete`) ? Recrée-la ensuite.

### Lab 2.3 — L'API de Catalyst Center (📖 Cisco DNA Center APIs)

Avec le sandbox DevNet en accès libre (identifiants affichés sur la page du sandbox) :

```bash
DNAC_PASS='…' python3 catalyst_center_devices.py
```

Repère les deux temps : `POST …/auth/token` (authentification Basic, renvoie un jeton), puis `GET …/network-device` avec l'en-tête `X-Auth-Token`.

### Lab 2.4 — L'API de SD-WAN Manager (📖 Cisco vManage APIs)

Si ton lab B du chapitre 23 tourne :

```bash
VMANAGE=<adresse VPN 512> python3 sdwan_manager_devices.py
```

Trois étapes : `POST /j_security_check` (formulaire, cookie `JSESSIONID`), `GET /dataservice/client/token` (jeton XSRF), `GET /dataservice/device`.

Toute la configuration de R1 est dans [`lab/solutions/R1.cfg`](lab/solutions/R1.cfg).

## 7. Niveau 3 — défis

**D1 — Explorer un modèle.** Sur la toolbox, `pip install pyang`, récupère le modèle `ietf-interfaces.yang` (dépôt GitHub *YangModels/yang*) et affiche son arbre avec `pyang -f tree`. Retrouve les nœuds utilisés par `restconf_loopback.py`.

**D2 — Le datastore candidate.** Active `netconf-yang feature candidate-datastore`, puis modifie un script pour écrire dans `candidate`, verrouiller, valider (`commit`) et déverrouiller. Qu'est-ce que cela apporte par rapport à l'écriture directe dans `running` ?

**D3 — DevNet et GitHub.** Trouve sur DevNet le *Learning Lab* sur RESTCONF et, sur GitHub, le dépôt d'exemples *CiscoDevNet*. Clone un dépôt, crée une branche, modifie un fichier, fais un commit : quelles commandes Git as-tu utilisées ?

<details>
<summary>✅ Pistes</summary>

- **D1** : `pyang -f tree ietf-interfaces.yang` : `interfaces/interface* [name]` avec `name`, `description`, `type`, `enabled` ; l'IPv4 vient de l'augmentation `ietf-ip`.
- **D2** : `m.lock("candidate")`, `m.edit_config(target="candidate", …)`, `m.commit()`, `m.unlock("candidate")`. Les changements s'appliquent ensemble ou pas du tout, et personne ne modifie en même temps.
- **D3** : `git clone`, `git checkout -b`, `git add`, `git commit -m`, (`git push`).
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | lien R1 Gi1 – Cloud1 | `tls.handshake.type == 1 \|\| tls.handshake.type == 11` | `python3 restconf_get.py` | *Client Hello* (SNI = 192.168.250.1, versions TLS proposées) puis *Certificate* auto-signé de R1 (d'où `verify=False`) ; ensuite `tls.app_data` seulement : URI, en-têtes `Authorization: Basic` et JSON sont **invisibles** |
| W2 | même lien | `tcp.port == 830` | `python3 netconf_get.py config` | `SSH-2.0-…` en clair (bannières), *Key Exchange*, puis tout chiffré : le `<hello>` et les `<rpc>` NETCONF ne sont pas lisibles |
| W3 | même lien | `tcp.flags.syn == 1 && tcp.port == 830` | ticket T5 | SYN répétés vers 830 sans SYN-ACK : NETCONF désactivé ou filtré (comparer avec `tcp.flags.reset == 1` : port fermé = RST immédiat) |
| W4 | même lien | `http` | `curl -s -u api:NetCorpApi1 http://192.168.250.1/restconf/data/…` (HTTP, si `ip http server` activé) | la requête **en clair** : `Authorization: Basic YXBpOk5ldENvcnBBcGkx` (base64, pas chiffré : *Suivre → décoder*), la réponse JSON ; conclusion : jamais d'API sans TLS |
| W5 | même lien | `tcp.port == 443 && tcp.flags.fin == 1` | une requête `requests.get` sans session | FIN après chaque appel : REST est **sans état** (une connexion par requête, sauf `requests.Session()`) |

> **Procédure.** Pour décoder l'en-tête Basic de W4 : *clic droit → Copier → valeur*, puis `echo YXBpOk5ldENvcnBBcGkx | base64 -d`. Pour déchiffrer W1 dans Wireshark, il faudrait la clé de session (`SSLKEYLOGFILE` côté client Python avec `requests` ≥ 2.32 / OpenSSL) : exercice facultatif.

## 9. Exercices papier

**E1 — API.** Nord ou sud : a) un script interroge Catalyst Center ; b) Catalyst Center configure un switch en NETCONF ?

**E2 — Verbes.** Quel verbe pour : lire, créer, remplacer entièrement, modifier un seul champ, supprimer ?

**E3 — Codes.** Que signifient 201, 204, 401, 403, 404 ?

**E4 — JSON.** Combien d'interfaces dans `{"interfaces": [{"name": "Gi1"}, {"name": "Gi2", "enabled": false}]}` ? Quel est le type de `enabled` ?

**E5 — YANG.** Qu'est-ce qu'un modèle natif, un modèle ouvert ?

**E6 — NETCONF.** Les quatre couches de NETCONF et le port utilisé ?

**E7 — Jetons.** Pourquoi Catalyst Center renvoie-t-il un jeton plutôt que de demander le mot de passe à chaque appel ?

**E8 — Python.** Que fait ce code ?

```python
seuils = {"cpu": 80, "memoire": 90}
mesures = {"cpu": 93, "memoire": 41}
for cle, valeur in mesures.items():
    if valeur > seuils[cle]:
        print(f"ALERTE {cle} : {valeur} %")
```

<details>
<summary>✅ Corrigés</summary>

- **E1** : a) nord ; b) sud.
- **E2** : GET, POST (ou PUT), PUT, PATCH, DELETE.
- **E3** : créé ; succès sans contenu ; non authentifié ; authentifié mais interdit ; ressource introuvable.
- **E4** : deux ; booléen.
- **E5** : natif = propre au fournisseur (Cisco-IOS-XE-native), couvre toutes les fonctions ; ouvert = standard (IETF, OpenConfig), commun à plusieurs fournisseurs.
- **E6** : contenu, opérations, messages (RPC), transport (SSH) ; TCP 830.
- **E7** : le mot de passe ne circule qu'une fois ; le jeton expire et peut être révoqué ; c'est plus sûr et plus rapide.
- **E8** : il compare chaque mesure à son seuil et affiche « ALERTE cpu : 93 % ».
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**. Les symptômes se constatent depuis la toolbox avec les scripts.

```bash
python3 scripts/lab.py push  part09-sdn/ch28-programmability solutions
python3 scripts/lab.py break part09-sdn/ch28-programmability T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Toutes les requêtes RESTCONF renvoient 404, même sur des chemins justes. » | ⭐ |
| **T2** | « `curl` vers R1 : *Connection refused* ; NETCONF fonctionne. » | ⭐ |
| **T3** | « RESTCONF renvoie 401 avec le compte api ; le mot de passe est pourtant bon. » | ⭐⭐ |
| **T4** | « ncclient : *Connection refused* sur le port 830 ; RESTCONF fonctionne. » | ⭐ |
| **T5** | « ncclient expire (timeout) ; RESTCONF et le ping vers R1 fonctionnent. » | ⭐⭐ |
| **T6** | « RESTCONF : *Connection refused* sur 443, alors que `ip http secure-server` est bien présent. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : `no restconf` : le serveur HTTPS répond, mais plus le service RESTCONF. Correction : `restconf`.
- **T2** : serveur HTTPS arrêté. Correction : `ip http secure-server`.
- **T3** : le compte api est passé au niveau 1 ; RESTCONF exige le niveau 15. Correction : `username api privilege 15 …`.
- **T4** : `no netconf-yang`. Correction : `netconf-yang` (et attendre le démarrage des processus).
- **T5** : une ACL en entrée de Gi1 bloque TCP 830. Correction : `no ip access-group MGMT-IN in` (ou autoriser 830 depuis la toolbox).
- **T6** : le port HTTPS est passé à 8443. Correction : `no ip http secure-port` (ou appeler `https://192.168.250.1:8443`).
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part09-sdn/ch28-programmability
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 28` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Limites de la CLI pour l'automatisation ?
2. API nord et sud ?
3. Correspondance CRUD ↔ verbes HTTP ?
4. Codes 200, 201, 400, 401, 403, 404 ?
5. Différences entre JSON et XML ?
6. Qu'est-ce que YANG ?
7. Couches, port et opérations de NETCONF ?
8. RESTCONF : transport, formats, verbes ?
9. Comment s'authentifie-t-on sur Catalyst Center ? sur SD-WAN Manager ?
10. Qu'offre DevNet ?
11. Trois bonnes pratiques de sécurité des API ?

<details>
<summary>✅ Réponses</summary>

1. Sortie non structurée, difficile à analyser, pas de validation ni de transaction, un équipement à la fois.
2. Nord : vers les applications (au-dessus du contrôleur). Sud : du contrôleur vers les équipements.
3. Create = POST (PUT), Read = GET, Update = PUT / PATCH, Delete = DELETE.
4. OK ; créé ; requête invalide ; non authentifié ; interdit ; introuvable.
5. JSON : objets et tableaux, plus léger ; XML : balises, espaces de noms, plus verbeux.
6. Un langage de modélisation des données de configuration et d'état.
7. Contenu, opérations, messages RPC, transport SSH ; TCP 830 ; get, get-config, edit-config, copy-config, delete-config, lock, unlock, close-session, kill-session.
8. HTTPS ; JSON ou XML ; GET, POST, PUT, PATCH, DELETE.
9. Catalyst Center : POST sur l'API de jeton (Basic), puis en-tête X-Auth-Token. SD-WAN Manager : formulaire j_security_check (cookie JSESSIONID), puis jeton XSRF.
10. Documentation, parcours d'apprentissage, sandboxes, communauté, événements, exemples de code.
11. HTTPS, comptes à moindre privilège, jetons à durée limitée, secrets hors du code, ACL de gestion, journalisation.
</details>

**Checklist** — je sais :

- [ ] activer NETCONF et RESTCONF sur IOS XE ;
- [ ] utiliser curl, Postman et Python pour une API REST ;
- [ ] lire des données YANG en JSON et en XML ;
- [ ] écrire une configuration par RESTCONF et par NETCONF ;
- [ ] appeler les API de Catalyst Center et de SD-WAN Manager ;
- [ ] interpréter un script Python simple.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 27 — Virtualization](../ch27-virtualization/README.md)
- ➡️ [Chapitre 29 — Introduction to Automation Tools](../ch29-automation-tools/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**, depuis la toolbox (dossier `scripts/`), état de départ = `lab/solutions/` déjà appliqué (API actives). Items 6.1 (REST/JSON/YANG), 6.2 (NETCONF/RESTCONF/JSON), 6.5 (interprétation de scripts Python). Vérification : `check --level 4`.

**Contexte.** L'équipe automatisation NetCorp veut un script unique qui documente et modifie R1 par les API, et prouve qu'il sait lire les réponses.

**Exigences**

1. Par **RESTCONF**, crée `Loopback200` (`10.200.200.1/32`, description `Exam RESTCONF`) avec un seul appel **idempotent** (relancé deux fois, le second appel renvoie 204 et ne change rien).
2. Par **RESTCONF**, modifie la bannière MOTD de R1 en `NetCorp API exam` via le modèle **natif** (`Cisco-IOS-XE-native:native/banner/motd/banner`), sans toucher au reste de la configuration.
3. Par **NETCONF**, crée `Loopback201` (`10.201.201.1/32`, description `Exam NETCONF`) **et** une route statique `192.0.2.0/24 → Null0` (modèle natif, `ip/route`) dans **une seule** `<edit-config>`.
4. Par **NETCONF** (`<get>`), récupère l'état du voisin OSPF et écris dans `exam.json` un fichier JSON `{"neighbor": "10.255.255.2", "state": "…"}` produit par Python (pas à la main).
5. Code HTTP : provoque et note dans `exam.json` (clé `codes`) les codes obtenus pour : GET d'une interface inexistante ; POST de `Loopback200` alors qu'elle existe déjà ; PUT avec un corps JSON invalide ; GET avec le compte `noapi` (privilège 1, à créer en CLI).
6. **Prédictions écrites** : (a) ce que ferait un `PUT` sur `ietf-interfaces:interfaces` (la liste entière) avec seulement Loopback200 dans le corps ; (b) pourquoi `netconf-yang` exige un compte de privilège 15 ; (c) ce que change `feature candidate-datastore` pour l'exigence 3.

**Contraintes**

- C1 : aucune modification de configuration en CLI sur R1, sauf la création du compte `noapi`.
- C2 : les scripts utilisent `common.py` (pas de mot de passe en dur dans le nouveau code).
- C3 : `Loopback100`/`101` des labs doivent rester intactes.

**Grille (10 points)** : RESTCONF idempotent (2) · bannière native (1) · NETCONF multi-objets (2) · lecture d'état → JSON (2) · codes HTTP justes (2) · prédictions (1).

```bash
python3 scripts/lab.py check part09-sdn/ch28-programmability --level 4
```

<details>
<summary>✅ Corrigé</summary>

```python
# exam_restconf.py (extraits)
import json, requests
from common import HEADERS, PASS, RESTCONF, USER, VERIFY_TLS, quiet_tls_warnings
quiet_tls_warnings(); kw = dict(auth=(USER, PASS), headers=HEADERS, verify=VERIFY_TLS, timeout=15)
# 1. PUT = idempotent (201 puis 204)
url = f"{RESTCONF}/data/ietf-interfaces:interfaces/interface=Loopback200"
body = {"ietf-interfaces:interface": {"name": "Loopback200", "description": "Exam RESTCONF",
        "type": "iana-if-type:softwareLoopback", "enabled": True,
        "ietf-ip:ipv4": {"address": [{"ip": "10.200.200.1", "netmask": "255.255.255.255"}]}}}
print(requests.put(url, json=body, **kw).status_code)   # 201
print(requests.put(url, json=body, **kw).status_code)   # 204
# 2. bannière : PATCH sur le modèle natif
requests.patch(f"{RESTCONF}/data/Cisco-IOS-XE-native:native/banner/motd",
               json={"Cisco-IOS-XE-native:motd": {"banner": "NetCorp API exam"}}, **kw)        # 204
# 5. codes
codes = {}
codes["get_inexistante"] = requests.get(f"{RESTCONF}/data/ietf-interfaces:interfaces/interface=Loopback999", **kw).status_code  # 404
codes["post_existe"] = requests.post(f"{RESTCONF}/data/ietf-interfaces:interfaces", json=body, **kw).status_code                 # 409
codes["put_invalide"] = requests.put(url, data="{pas du json", **kw).status_code                                                   # 400
codes["get_noapi"] = requests.get(url, auth=("noapi", "NetCorpNoapi1"), headers=HEADERS, verify=VERIFY_TLS).status_code            # 403 (401 sur certaines versions)
```

```python
# exam_netconf.py (extraits, ncclient)
from ncclient import manager
import xmltodict, json
from common import HOST, USER, PASS
CFG = """<config xmlns:nc="urn:ietf:params:xml:ns:netconf:base:1.0">
 <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces"><interface>
  <name>Loopback201</name><description>Exam NETCONF</description>
  <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type><enabled>true</enabled>
  <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip"><address><ip>10.201.201.1</ip><netmask>255.255.255.255</netmask></address></ipv4>
 </interface></interfaces>
 <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><ip><route>
  <ip-route-interface-forwarding-list><prefix>192.0.2.0</prefix><mask>255.255.255.0</mask>
   <fwd-list><fwd>Null0</fwd></fwd-list></ip-route-interface-forwarding-list>
 </route></ip></native>
</config>"""
FILTER = """<filter><ospf-oper-data xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-ospf-oper"/></filter>"""
with manager.connect(host=HOST, port=830, username=USER, password=PASS, hostkey_verify=False) as m:
    print(m.edit_config(target="running", config=CFG).ok)          # 3. un seul edit-config, deux modèles
    d = xmltodict.parse(m.get(FILTER).xml)                           # 4. état
# navigation jusqu'au voisin (chemin selon la version IOS XE)
nbr = ...  # ospf-state/ospf-instance/ospf-area/ospf-interface/ospf-neighbor
json.dump({"neighbor": nbr["neighbor-id"], "state": nbr["state"], "codes": codes}, open("exam.json", "w"), indent=2)
```

```
! R1 (seule commande CLI autorisée)
username noapi privilege 1 algorithm-type scrypt secret NetCorpNoapi1
```

- **6a** : PUT **remplace** la ressource visée : sur la liste `interfaces`, toutes les interfaces absentes du corps seraient supprimées du modèle (Loopback100/101, et refus pour les interfaces physiques) : le PUT se fait sur `interface=<nom>`, jamais sur la liste, ou alors avec PATCH.
- **6b** : les sessions NETCONF/RESTCONF passent par `dmiauthd`, qui exige un utilisateur autorisé au niveau 15 (`aaa authorization exec default local`) : un compte de privilège 1 est authentifié (pas de 401) mais refusé (403).
- **6c** : avec le datastore candidate, l'`<edit-config>` vise `candidate`, puis `<commit>` applique les deux objets **atomiquement** (tout ou rien), avec `<lock>` contre les modifications concurrentes ; sans lui, `running` est modifié au fil de l'eau, et une erreur sur la route laisserait la Loopback créée.
- **Pièges** : `Content-Type` manquant (415) ; oublier `enabled: true` (interface créée en shutdown) ; `xmltodict` renvoie un dict ou une liste selon qu'il y a un ou plusieurs voisins.
</details>
