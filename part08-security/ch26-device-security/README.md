# Chapitre 26 — Network Device Access Control and Infrastructure Security

| | |
|---|---|
| 📖 **Livre** | Chapitre 26 « Network Device Access Control and Infrastructure Security » (p. 778-825) |
| 🎯 **Blueprint ENCOR v1.2** | 5.1 « Configure and verify device access control : lines and local user authentication, authorization and accounting using AAA » · 5.2 « Configure and verify infrastructure security features : ACLs, CoPP » |
| 🏷️ **Tags** | 🎯 tout le chapitre · 📘 pare-feu par zones (ZBFW) |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 1 c8000v (4 Go) + 7 IOL ≈ 7 Go · + ISE 16 Go si tu fais la partie TACACS+ |
| ✅ **Prérequis** | Chapitres 5 (VLAN, trunks), 25 (AAA, ISE) |

> Le routage est **fourni prêt** : tout le travail porte sur la protection des équipements et des flux. ISE n'est utile que pour TACACS+ (Lab 2.2) ; sans lui, l'authentification retombe sur les comptes locaux, ce qui est justement un comportement à vérifier.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Écrire des ACL standard, étendues et nommées, et les appliquer au bon endroit (RACL, PACL, VACL).
- Choisir le bon type de mot de passe et créer des comptes locaux avec des niveaux de privilège.
- Sécuriser les lignes : ACL vty, `transport input`, SSH, délais d'inactivité.
- Configurer AAA avec TACACS+ et un secours local ; comparer TACACS+ et RADIUS.
- Configurer un pare-feu par zones avec zone *self*.
- Protéger le plan de contrôle avec CoPP et durcir un équipement.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Access Control Lists : numbered standard, extended, named | 781-785 | §4.1 · Ex. E1, E2 |
| Port ACLs (PACLs) and VLAN ACLs (VACLs) · Interaction | 785-788 | §4.2 · Lab 1.1 · Ticket T5 |
| Terminal Lines and Password Protection : types, encryption | 788-790 | §4.3 · Lab 1.2 · Ex. E3 |
| Username and Password Authentication | 790-793 | Lab 1.2 |
| Privilege Levels and Role-Based Access Control | 793-796 | Lab 1.3 |
| Controlling Access to vty Lines with ACLs · Transport Input | 796-800 | Lab 1.4 · Tickets T1, T2 |
| Enabling SSH vty Access · Auxiliary Port · EXEC / Absolute Timeout | 800-803 | Lab 1.4 |
| AAA : TACACS+ · RADIUS | 803-805 | §4.4 · Ex. E4 |
| Configuring and Verifying AAA for Network Device Access Control | 805-809 | Lab 2.2 · Ticket T6 |
| Zone-Based Firewall : self zone, default zone, configuration, vérification | 809-817 | §4.5 · Lab 2.1 · Tickets T3, T4 |
| Control Plane Policing (CoPP) | 817-822 | §4.6 · Lab 2.3 |
| Device Hardening | 822-825 | Lab 2.4 · Ex. E7 |

## 3. La topologie

![Topologie du chapitre 26](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| PC1, PC3 | postes du VLAN 10 | 172.16.10.11, .12 |
| PC2 | poste d'administration | 172.16.99.11 (VLAN 99) |
| SW1 | switch d'accès : PACL, VACL | mgmt 172.16.99.101 |
| R1 | passerelle du siège : lignes, SSH, AAA, CoPP | Lo0 10.255.255.1 · .254 des VLAN 10, 30, 99 · 10.1.4.1 |
| R4 (c8000v) | pare-feu par zones | Gi1 INSIDE 10.1.4.4 · Gi2 OUTSIDE 10.4.5.4 · Gi3 DMZ 172.16.31.254 |
| R5 | FAI / Internet | 10.4.5.5 · Lo1 198.51.100.1 |
| SRV1 | serveur web de la DMZ (`ip http server`) | 172.16.31.11 |
| ISE | TACACS+ (facultatif) | 172.16.30.10 |

**État de départ** : tout se joint ; R1 n'a ni mot de passe, ni SSH, ni AAA ; ses vty n'acceptent que Telnet et n'ont pas de mot de passe ; R4 ne filtre rien.

```bash
python3 scripts/lab.py build part08-security/ch26-device-security --start
```

## 4. Les concepts en schémas

### 4.1 Les ACL

| Type | Numéros | Critères | Placement conseillé |
|---|---|---|---|
| Standard | 1-99, 1300-1999 | adresse source | près de la destination |
| Étendue | 100-199, 2000-2699 | protocole, sources, destinations, ports | près de la source |
| Nommée | nom | standard ou étendue, entrées numérotées modifiables | idem |

Lecture de haut en bas, première correspondance, **deny implicite** à la fin.

### 4.2 RACL, PACL, VACL

```mermaid
flowchart LR
    T["Trame entrant<br/>sur un port L2"] --> P["PACL<br/>(entrée du port)"] --> V["VACL<br/>(VLAN, entrée)"] --> R["RACL entrée<br/>(SVI / interface routée)"]
    R --> RT["Routage"] --> R2["RACL sortie"] --> V2["VACL<br/>(VLAN de sortie)"] --> OUT["Port de sortie"]
```

Une PACL filtre en entrée d'un port de couche 2 ; une VACL filtre **tout** le trafic d'un VLAN, y compris celui qui reste dans le VLAN (actions *forward*, *drop*, *drop log*).

### 4.3 Les mots de passe

| Type | Algorithme | À retenir |
|---|---|---|
| 0 | aucun | en clair |
| 5 | MD5 | ancien `enable secret`, déconseillé |
| 7 | chiffrement réversible (`service password-encryption`) | se casse en quelques secondes |
| 8 | PBKDF2-SHA-256 | recommandé |
| 9 | scrypt | recommandé (`algorithm-type scrypt`) |

Niveaux de privilège : 0 (quelques commandes), 1 (exec utilisateur), 15 (privilégié) ; 2 à 14 personnalisables avec `privilege <mode> level <n> <commande>`.

### 4.4 TACACS+ ou RADIUS

| | TACACS+ | RADIUS |
|---|---|---|
| Transport | TCP 49 | UDP 1812/1813 (1645/1646 historiques) |
| Chiffrement | tout le corps du paquet | mot de passe seulement |
| AAA | authentification, autorisation, traçabilité **séparées** | authentification et autorisation combinées |
| Autorisation des commandes | oui | non |
| Usage | administration des équipements | accès au réseau (802.1X, VPN) |

### 4.5 Pare-feu par zones

```mermaid
flowchart LR
    IN["INSIDE (Gi1)"] -- "ZP-IN-OUT : inspect" --> OUT["OUTSIDE (Gi2)"]
    IN -- "ZP-IN-DMZ : inspect" --> DMZ["DMZ (Gi3)"]
    OUT -- "ZP-OUT-DMZ : inspect HTTP vers SRV1" --> DMZ
    OUT -- "ZP-OUT-SELF : pass ICMP" --> SELF["self (le routeur)"]
```

| Règle | Conséquence |
|---|---|
| Deux interfaces de la même zone | trafic autorisé |
| Interface en zone ↔ interface hors zone | **bloqué** |
| Zones différentes sans zone-pair | bloqué |
| Vers ou depuis *self* sans zone-pair | autorisé |
| Actions | `inspect` (avec état, retours automatiques), `pass` (sans état, un seul sens), `drop` |

### 4.6 CoPP

```mermaid
flowchart LR
    ACL["ACL<br/>(ICMP, gestion, routage…)"] --> CM["class-map"] --> PM["policy-map<br/>police … conform / exceed"] --> CP["control-plane<br/>service-policy input"]
```

Protège le processeur : chaque catégorie de trafic destiné au routeur a son débit maximal ; `class-default` ramasse le reste. On commence en observation (`exceed-action transmit`), puis on durcit.

## 5. Lab niveau 1 — guidé

### Lab 1.1 — PACL et VACL (📖 PACLs and VACLs)

Sur SW1 :
1. **PACL** `PACL-PC1` en entrée d'Et0/1 : interdit Telnet, autorise le reste. Depuis PC1, `telnet 172.16.10.254` doit échouer, `ping 172.16.10.254` réussir.
2. **VACL** `VACL-DATA` sur le VLAN 10 : séquence 10 qui jette l'ICMP de PC3 vers PC1, séquence 20 qui transmet le reste. PC3 ne doit plus pinguer PC1, mais toujours sa passerelle.

<details>
<summary>💡 Solution</summary>

```
ip access-list extended PACL-PC1
 deny tcp any any eq telnet
 permit ip any any
interface Ethernet0/1
 ip access-group PACL-PC1 in
ip access-list extended VACL-PC3-PC1
 permit icmp host 172.16.10.12 host 172.16.10.11
ip access-list extended VACL-ALL
 permit ip any any
vlan access-map VACL-DATA 10
 match ip address VACL-PC3-PC1
 action drop
vlan access-map VACL-DATA 20
 match ip address VACL-ALL
 action forward
vlan filter VACL-DATA vlan-list 10
```

Dans une VACL, l'ACL sert à **sélectionner** le trafic (`permit` = « correspond ») ; c'est l'action de l'access-map qui décide.
</details>

### Lab 1.2 — Mots de passe (📖 Password Types)

Sur R1 : `enable password Faible` puis `show running-config | include enable`. Ajoute `service password-encryption` : quel type apparaît ? Remplace par `enable algorithm-type scrypt secret NetCorpEnable1` (supprime l'`enable password`), `security passwords min-length 10`, et crée `admin` (niveau 15) en scrypt.

### Lab 1.3 — Niveaux de privilège (📖 Privilege Levels)

Crée `noc` au niveau 5, autorisé à entrer en configuration, sur une interface, et à y faire `shutdown`, `no shutdown` et `ip address`. Teste-le plus tard en SSH : `show privilege`, puis essaie `router ospf 1`.

### Lab 1.4 — Les vty (📖 vty Lines, SSH)

1. ACL standard `VTY-MGMT` : seul le VLAN 99 est autorisé (le reste refusé et journalisé).
2. SSH : nom de domaine, clé RSA 2048, version 2.
3. `line vty 0 4` : `access-class VTY-MGMT in`, `transport input ssh`, `login local`, `exec-timeout 10 0`, `absolute-timeout 60` ; `line vty 5 15` : `transport input none`.
4. Depuis PC2 : `ssh -l admin 172.16.99.254` → OK. Depuis PC1 : même commande → refusé. Sur R1 : `show users`, `show ssh`.

Validation : `python3 scripts/lab.py check part08-security/ch26-device-security --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Pare-feu par zones sur R4 (📖 Zone-Based Firewall)

Politique à obtenir :

| Flux | Action |
|---|---|
| INSIDE → OUTSIDE | inspecter TCP, UDP, ICMP |
| INSIDE → DMZ | idem |
| OUTSIDE → DMZ | seulement HTTP vers 172.16.31.11 (inspecté) |
| OUTSIDE → self et self → OUTSIDE | ICMP echo / echo-reply (`pass`) |
| Tout le reste | refusé et journalisé |

Teste : PC1 → 198.51.100.1 (OK), R5 → PC1 (KO), R5 → `telnet 172.16.31.11 80` (*Open*), R5 → `ping 172.16.31.11` (KO). Lis `show policy-map type inspect zone-pair sessions`.

<details>
<summary>💡 Solution (extrait)</summary>

```
zone security INSIDE
zone security OUTSIDE
zone security DMZ
class-map type inspect match-any CM-INSIDE-ANY
 match protocol tcp
 match protocol udp
 match protocol icmp
ip access-list extended ACL-WEB-DMZ
 permit tcp any host 172.16.31.11 eq www
class-map type inspect match-all CM-WEB-DMZ
 match protocol http
 match access-group name ACL-WEB-DMZ
policy-map type inspect PM-INSIDE-ANY
 class type inspect CM-INSIDE-ANY
  inspect
 class class-default
  drop log
zone-pair security ZP-IN-OUT source INSIDE destination OUTSIDE
 service-policy type inspect PM-INSIDE-ANY
interface GigabitEthernet1
 zone-member security INSIDE
```

Le reste (DMZ, self) est dans [`lab/solutions/R4.cfg`](lab/solutions/R4.cfg).
</details>

### Lab 2.2 — AAA avec TACACS+ (📖 Configuring AAA)

1. ISE (facultatif) : **Administration > System > Deployment** → active *Device Admin Service* ; **Work Centers > Device Administration** : équipement R1 (10.255.255.1, secret TACACS `NetCorpTacacs1`), utilisateur `netadmin`, profil shell de privilège 15, règle d'autorisation qui l'attribue.
2. R1 : `aaa new-model`, serveur `ISE1`, groupe `ISE-TACACS` (source Loopback0), listes `VTY` (authentification et autorisation exec : TACACS+ puis local), comptabilité exec et commandes de niveau 15, liste `CONSOLE none` pour la console du lab. Applique les listes sur les vty.
3. Connecte-toi en SSH avec `netadmin` (ISE allumé), puis éteins ISE et connecte-toi avec `admin` : combien de temps faut-il, et pourquoi ?

### Lab 2.3 — CoPP (📖 Control Plane Policing)

Sur R1 : classes ICMP (8 kb/s, excédent jeté), gestion (SSH depuis le VLAN 99, TACACS+, SNMP, NTP ; 64 kb/s), indésirable (Telnet, UDP 1434 : `drop`), et `class-default` (16 kb/s). Depuis PC1 : `ping 172.16.10.254 size 1000 repeat 200 timeout 0`. Que montre `show policy-map control-plane` ?

### Lab 2.4 — Durcissement (📖 Device Hardening)

Sur R1 : désactive CDP, serveurs HTTP, PAD, `service config`, proxy ARP, redirections et inaccessibles ICMP sur l'interface externe (e0/1) ; active les keepalives TCP et `login block-for 120 attempts 3 within 60`. Vérifie avec `show ip interface Ethernet0/1` et `show login`.

Toute la solution est dans [`lab/solutions/`](lab/solutions/).

## 7. Niveau 3 — défis

**D1 — Autorisation des commandes.** Avec ISE, autorise `netadmin` à tout faire sauf `reload` et `write erase` (command set). Côté R1, quelle commande AAA faut-il ajouter, et comment éviter de se bloquer si ISE tombe ?

**D2 — ACL nommée modifiée à chaud.** Insère dans `VTY-MGMT`, **avant** l'entrée existante, une autorisation pour l'hôte 172.16.10.11, sans retaper l'ACL. Puis retire-la.

**D3 — Zone par défaut.** Que se passe-t-il si l'on crée une interface Gi4 sans zone sur R4 ? Comment le *default zone* change-t-il cela ?

<details>
<summary>✅ Pistes</summary>

- **D1** : `aaa authorization commands 15 VTY group ISE-TACACS local if-authenticated` (puis `authorization commands 15 VTY` sur les vty) ; `if-authenticated` ou `local` en dernier recours évitent le blocage. Tester d'abord avec une session ouverte en secours.
- **D2** : `ip access-list standard VTY-MGMT`, `5 permit host 172.16.10.11` ; puis `no 5`. `ip access-list resequence` renumérote.
- **D3** : sans zone, Gi4 ne peut pas échanger de trafic avec les interfaces en zone. Avec `zone security default`, les interfaces sans zone y sont placées et une zone-pair vers ou depuis *default* peut autoriser leurs flux.
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | lien SW1 – R1 | `telnet` puis `ssh` ; *Suivre le flux TCP* | depuis PC2 : `telnet` (état de départ) puis `ssh` | mot de passe lisible caractère par caractère en Telnet ; en SSH : *Key Exchange Init*, Diffie-Hellman, puis tout chiffré (`ssh.encrypted_packet`) |
| W2 | lien ISE – SW1 | `tacplus` | connexion SSH avec netadmin | TCP 49 : START / REPLY (GETUSER, GETPASS) / CONTINUE, puis paquets d'autorisation (AUTHOR) et de comptabilité (ACCT) ; corps chiffré (*Encrypted: Set*) — comparer avec `radius` où seuls User-Password/MPPE sont chiffrés |
| W3 | lien R4 – R5 | `tcp.port == 80 \|\| icmp` | depuis R5 : `telnet 172.16.31.11 80` puis `ping 172.16.31.11` | SYN, SYN-ACK, ACK : la session HTTP passe (inspectée) ; les Echo Request partent et **aucune** réponse ne revient (drop silencieux, pas d'ICMP unreachable) |
| W4 | lien PC1 – SW1 | `icmp` ; *Statistiques → Conversations* | `ping 172.16.10.254 size 1000 repeat 200 timeout 0` | requêtes nombreuses, réponses en partie absentes : CoPP jette l'excédent **avant** le processeur (R1 ne « voit » même pas ces paquets) |
| W5 | lien SW1 – R1 | `tcp.flags.syn == 1 && tcp.port == 22` | 4 tentatives SSH avec un mauvais mot de passe depuis PC2 | après la 3e, plus aucun SYN-ACK pendant 120 s : le mode silencieux de `login block-for` (R1 refuse la connexion TCP) |

> **Procédure.** Pour W2, renseigne la clé TACACS+ dans Wireshark (*Préférences → Protocols → TACACS+ → Encryption key*) : le dialogue devient lisible et montre bien que tout le corps était chiffré.

## 9. Exercices papier

**E1 — Placement.** Où placer une ACL standard qui empêche le réseau 172.16.10.0/24 d'atteindre un serveur, sans le priver du reste ?

**E2 — Ordre.** Une ACL contient `permit ip any any` puis `deny tcp any any eq 23`. Que se passe-t-il pour Telnet ?

**E3 — Types.** Classe du plus faible au plus fort : type 9, type 7, type 0, type 5, type 8.

**E4 — AAA.** Pourquoi TACACS+ pour l'administration et RADIUS pour l'accès au réseau ?

**E5 — Lignes.** Différence entre `exec-timeout` et `absolute-timeout` ? Pourquoi `transport input none` sur les vty inutilisées ?

**E6 — ZBFW.** `inspect` ou `pass` : lequel crée automatiquement le chemin de retour ? Pourquoi un `pass` OUTSIDE → self demande-t-il aussi un `pass` self → OUTSIDE ?

**E7 — Durcissement.** Pourquoi désactiver le proxy ARP et les redirections ICMP sur une interface externe ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : près de la destination (interface de sortie vers le serveur), car une ACL standard ne regarde que la source.
- **E2** : Telnet passe : le `permit ip any any` correspond d'abord.
- **E3** : 0, 7, 5, 8, 9 (8 et 9 sont tous deux recommandés).
- **E4** : TACACS+ sépare les trois A, chiffre tout et autorise chaque commande ; RADIUS combine authentification et autorisation, transporte EAP et les attributs d'accès (VLAN, ACL).
- **E5** : `exec-timeout` coupe après une inactivité ; `absolute-timeout` coupe après une durée totale, active ou non. Pour qu'aucune session ne puisse arriver par ces lignes.
- **E6** : `inspect`. `pass` est sans état : le retour n'est autorisé que si l'autre sens l'est aussi.
- **E7** : le proxy ARP peut faire répondre le routeur à la place d'autres équipements (attaques, tables ARP faussées) ; les redirections révèlent la topologie et peuvent être détournées.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part08-security/ch26-device-security solutions
python3 scripts/lab.py break part08-security/ch26-device-security T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Le poste d'administration n'arrive plus à se connecter en SSH à R1 (connexion refusée). » | ⭐⭐ |
| **T2** | « SSH vers R1 refusé depuis PC2, alors que l'ACL des vty n'a pas changé. » | ⭐ |
| **T3** | « Plus personne n'atteint le serveur web de la DMZ, ni depuis le siège ni depuis Internet. » | ⭐⭐ |
| **T4** | « Le siège n'a plus accès à Internet ; la DMZ fonctionne. » | ⭐ |
| **T5** | « Plus rien ne passe dans le VLAN 10, même vers la passerelle. » | ⭐⭐ |
| **T6** | « Quand ISE est arrêté, plus personne ne se connecte en SSH à R1. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : l'entrée 10 de `VTY-MGMT` autorise 172.16.9.0/24 au lieu de 172.16.99.0/24. Correction : `no 10`, `10 permit 172.16.99.0 0.0.0.255`.
- **T2** : `transport input telnet` sur les vty. Correction : `transport input ssh`.
- **T3** : Gi3 n'est plus membre de la zone DMZ : le trafic entre une interface en zone et une interface hors zone est bloqué. Correction : `zone-member security DMZ`.
- **T4** : la zone-pair INSIDE → OUTSIDE a été supprimée. Correction : la recréer avec `service-policy type inspect PM-INSIDE-ANY`.
- **T5** : la séquence 20 de la VACL est passée en `drop`. Correction : `action forward`.
- **T6** : la liste `VTY` n'a plus de secours local. Correction : `aaa authentication login VTY group ISE-TACACS local`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part08-security/ch26-device-security
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 26` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. ACL standard, étendue, nommée : différences et placement ?
2. Ordre de traitement PACL, VACL, RACL ?
3. Types de mots de passe et lesquels utiliser ?
4. Comment déléguer quelques commandes à un niveau 5 ?
5. Les trois commandes qui protègent les vty ?
6. TACACS+ ou RADIUS : quatre différences ?
7. Pourquoi un secours local dans une liste AAA ?
8. Règles de base du ZBFW (même zone, hors zone, self) ?
9. `inspect`, `pass`, `drop` ?
10. Étapes de configuration de CoPP ?
11. Cinq mesures de durcissement du livre ?

<details>
<summary>✅ Réponses</summary>

1. Standard : source seulement, près de la destination. Étendue : protocole, sources, destinations, ports, près de la source. Nommée : même chose avec un nom et des entrées numérotées modifiables.
2. PACL, puis VACL, puis RACL en entrée ; à la sortie, RACL puis VACL.
3. 0, 5, 7, 8, 9 : utiliser 8 ou 9 (`algorithm-type scrypt` ou `sha256`).
4. `username … privilege 5 …` puis `privilege exec level 5 configure terminal`, `privilege configure level 5 interface`, `privilege interface level 5 …`.
5. `access-class … in`, `transport input ssh`, `login local` (ou une liste AAA) ; plus les délais d'inactivité.
6. TCP 49 / UDP 1812 ; tout chiffré / mot de passe seul ; AAA séparés / combinés ; autorisation des commandes / non.
7. Pour pouvoir se connecter quand les serveurs AAA sont injoignables.
8. Même zone : autorisé. Zone ↔ hors zone : bloqué. Zones différentes sans zone-pair : bloqué. Self sans zone-pair : autorisé.
9. `inspect` : avec état, retour automatique. `pass` : sans état, un sens. `drop` : jeté (`log` en option).
10. ACL, class-maps, policy-map avec `police`, `control-plane` + `service-policy input`.
11. Désactiver CDP/LLDP là où inutiles, keepalives TCP, pas de redirections ICMP, pas de proxy ARP, pas de `service config`, MOP et PAD désactivés.
</details>

**Checklist** — je sais :

- [ ] écrire et placer des ACL, PACL et VACL ;
- [ ] configurer des mots de passe forts, des comptes et des niveaux de privilège ;
- [ ] sécuriser les vty avec une ACL, SSH et des délais ;
- [ ] configurer AAA avec TACACS+ et un secours local ;
- [ ] configurer un pare-feu par zones ;
- [ ] configurer CoPP et durcir un équipement.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 25 — Secure Network Access Control](../ch25-network-access-control/README.md)
- ➡️ [Chapitre 27 — Virtualization](../../part09-sdn/ch27-virtualization/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**, sur **R1 uniquement**. Items 5.1 (lignes, utilisateurs locaux, AAA) et 5.2 (ACL, CoPP) : les deux sont « configure and verify ». Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part08-security/ch26-device-security initial` (R1 sans aucune protection).

**Contexte.** Audit de sécurité : l'accès d'administration de R1 doit être conforme à la politique NetCorp avant la fin de la fenêtre de maintenance.

**Exigences**

1. Secrets : `enable` en **scrypt** (`NetCorpEnable1`), longueur minimale 10, utilisateurs locaux `admin` (niveau 15) et `noc` (niveau 5, autorisé à `show running-config` et à `shutdown`/`no shutdown` d'interface, rien d'autre), tous en scrypt ; aucun mot de passe de type 0 ou 7 dans la configuration.
2. Accès distant : SSH **v2 seulement**, clé RSA 2048, vty 0-4 réservées au VLAN 99 (ACL nommée `VTY-MGMT`, refus journalisé), inactivité 10 min, durée maximale 60 min, bannière de connexion ; vty 5-15 fermées.
3. AAA : authentification et autorisation exec des vty par TACACS+ (`172.16.30.10`, clé `NetCorpTacacs1`, source Lo0) avec **secours local** ; comptabilité des commandes de niveau 15 ; la console ne demande rien (lab).
4. CoPP : ICMP vers le routeur limité à 8 kb/s (excédent jeté) ; gestion (SSH depuis le VLAN 99, TACACS+, NTP, SNMP) à 64 kb/s ; Telnet et UDP 1434 jetés ; reste à 16 kb/s. OSPF ne doit **jamais** être limité.
5. Durcissement : `login block-for 120 attempts 3 within 60`, pas de CDP sur e0/1, serveurs HTTP désactivés, pas de proxy ARP ni de redirections ICMP sur e0/1, keepalives TCP.
6. **Prédictions écrites** : (a) ce que voit PC1 en tentant `ssh 172.16.99.254` ; (b) combien de temps met une connexion `admin` si ISE est éteint, et pourquoi ; (c) ce qu'affiche `show policy-map control-plane` pour la classe ICMP pendant un `ping size 1000 repeat 200 timeout 0`.
7. Tests : SSH `admin` depuis PC2 réussit ; `telnet` depuis PC2 est refusé ; `show login` montre le mode silencieux configuré.

**Contraintes**

- C1 : aucune commande sur SW1, R4, R5.
- C2 : la liste de méthodes `default` ne doit **pas** être utilisée (listes nommées).
- C3 : aucune classe CoPP avec `priority`.

**Grille (10 points)** : secrets et niveaux (2) · SSH/vty/ACL/timeouts (2) · AAA avec secours (2) · CoPP conforme, OSPF protégé (2) · durcissement (1) · prédictions et tests (1).

```bash
python3 scripts/lab.py check part08-security/ch26-device-security --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R1
hostname R1
ip domain-name netcorp.example
security passwords min-length 10
enable algorithm-type scrypt secret NetCorpEnable1
username admin privilege 15 algorithm-type scrypt secret NetCorpAdmin1
username noc privilege 5 algorithm-type scrypt secret NetCorpNoc12
privilege exec level 5 show running-config
privilege exec level 5 configure terminal
privilege configure level 5 interface
privilege interface level 5 shutdown
service password-encryption
banner login ^ Acces reserve - NetCorp ^
crypto key generate rsa modulus 2048
ip ssh version 2
ip access-list standard VTY-MGMT
 permit 172.16.99.0 0.0.0.255
 deny any log
aaa new-model
tacacs server ISE1
 address ipv4 172.16.30.10
 key NetCorpTacacs1
aaa group server tacacs+ ISE-TACACS
 server name ISE1
 ip tacacs source-interface Loopback0
aaa authentication login CONSOLE none
aaa authentication login VTY group ISE-TACACS local
aaa authorization exec VTY group ISE-TACACS local
aaa accounting commands 15 VTY start-stop group ISE-TACACS
line con 0
 login authentication CONSOLE
line vty 0 4
 access-class VTY-MGMT in
 transport input ssh
 login authentication VTY
 authorization exec VTY
 accounting commands 15 VTY
 exec-timeout 10 0
 absolute-timeout 60
line vty 5 15
 transport input none
! CoPP
ip access-list extended ACL-COPP-ICMP
 permit icmp any any
ip access-list extended ACL-COPP-MGMT
 permit tcp 172.16.99.0 0.0.0.255 any eq 22
 permit tcp host 172.16.30.10 eq tacacs any
 permit udp any any eq ntp
 permit udp any any eq snmp
ip access-list extended ACL-COPP-UNDESIRABLE
 permit tcp any any eq telnet
 permit udp any any eq 1434
ip access-list extended ACL-COPP-ROUTING
 permit ospf any any
class-map match-all CM-COPP-ROUTING
 match access-group name ACL-COPP-ROUTING
class-map match-all CM-COPP-ICMP
 match access-group name ACL-COPP-ICMP
class-map match-all CM-COPP-MGMT
 match access-group name ACL-COPP-MGMT
class-map match-any CM-COPP-UNDESIRABLE
 match access-group name ACL-COPP-UNDESIRABLE
policy-map CoPP
 class CM-COPP-ROUTING
 class CM-COPP-UNDESIRABLE
  drop
 class CM-COPP-ICMP
  police 8000 conform-action transmit exceed-action drop
 class CM-COPP-MGMT
  police 64000 conform-action transmit exceed-action transmit
 class class-default
  police 16000 conform-action transmit exceed-action drop
control-plane
 service-policy input CoPP
! Durcissement
login block-for 120 attempts 3 within 60
no ip http server
no ip http secure-server
service tcp-keepalives-in
service tcp-keepalives-out
interface Ethernet0/1
 no cdp enable
 no ip proxy-arp
 no ip redirects
```

- **6a** : `% Connection refused by remote host` et, sur R1, `%SEC-6-IPACCESSLOGNP: list VTY-MGMT denied …` (ACL avant authentification).
- **6b** : ≈ 5 s par serveur TACACS+ (délai par défaut) avant le repli sur `local`, puis connexion acceptée : le secours ne joue que si le serveur ne **répond** pas (un REJECT explicite n'entraîne pas de repli).
- **6c** : compteurs `conformed` faibles, `exceeded … drop` qui grimpent ; le ping voit des `.` intercalés. OSPF, dans sa classe sans police (ou classée avant), n'est jamais touché : vérifie `show ip ospf neighbor` pendant le test.
- **Pièges** : `aaa new-model` tapé avant d'avoir créé un utilisateur et la liste CONSOLE (verrouillage) ; oublier `transport input none` sur vty 5-15 ; une classe CoPP `class-default` sans `police` (le CPU reste exposé) ; `exceed-action drop` sur la classe de gestion pendant une sauvegarde de configuration.
</details>
