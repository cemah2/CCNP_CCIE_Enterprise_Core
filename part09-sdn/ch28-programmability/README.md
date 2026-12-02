# Chapitre 28 — Foundational Network Programmability Concepts

| | |
|---|---|
| 📖 **Livre** | Chapitre 28 « Foundational Network Programmability Concepts » (p. 850-891) |
| 🎯 **Blueprint ENCOR v1.2** | 4.6 configurer et vérifier NETCONF et RESTCONF · 5.3 sécurité des API REST · 6.1 Python · 6.2 JSON · 6.3 YANG · 6.4 API de Catalyst Center et de SD-WAN Manager · 6.5 codes de retour et contenu des API REST |
| 🏷️ **Tags** | 🎯 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 4 h |
| 🖥️ **Ressources EVE-NG** | 1 c8000v (4 Go) + 1 IOL · **toolbox** reliée par Cloud1 (Python, ncclient, requests, curl, Postman) |
| ✅ **Prérequis** | [00-setup/03](../../00-setup/03-toolbox-ubuntu.md) (toolbox) · chapitre 23 lab B si tu veux interroger ton SD-WAN Manager |

> Tout ce chapitre se pratique depuis la toolbox contre un vrai Catalyst 8000V. Les scripts du dossier [`scripts/`](scripts/) sont courts et commentés : lis-les avant de les lancer, c'est l'objectif « interpréter un script Python » du blueprint. Les API de Catalyst Center se testent sur le sandbox DevNet décrit par le livre ; celles de SD-WAN Manager sur ton propre Manager du chapitre 23.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`lab/`](lab/) · [`checks.py`](checks.py) · [`scripts/`](scripts/)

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

| # | Point de capture | Ce qu'il faut trouver |
|---|---|---|
| W1 | lien R1 Gi1 – Cloud1, filtre `tcp.port == 443` | poignée de main TLS, puis données chiffrées : le contenu RESTCONF et les identifiants sont invisibles |
| W2 | même lien, filtre `tcp.port == 830` | session SSH : NETCONF voyage chiffré |
| W3 | même lien, pendant le ticket T5 | SYN vers 830 sans réponse (filtré) |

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
