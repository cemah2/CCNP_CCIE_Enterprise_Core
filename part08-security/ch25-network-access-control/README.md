# Chapitre 25 — Secure Network Access Control

| | |
|---|---|
| 📖 **Livre** | Chapitre 25 « Secure Network Access Control » (p. 736-777) |
| 🎯 **Blueprint ENCOR v1.2** | 5.4 « Describe the components of network security design : threat defense, endpoint security, next-generation firewall, TrustSec and MACsec, network access control with 802.1X, MAB, and WebAuth » |
| 🏷️ **Tags** | 🎯 tout le chapitre (description) · 📘 configuration 802.1X / MAB / ISE (le blueprint demande de décrire, le lab te fait pratiquer) |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 5 h (dont ≈ 1 h 30 de démarrage et d'installation d'ISE) · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | ISE 16 Go + Catalyst 9000v 18 Go + Windows 11 6 Go + 4 IOL ≈ **42 Go** : **à faire seul** (WIN11 facultatif) |
| ✅ **Prérequis** | Chapitres 5 (trunks), 20 (RADIUS, EAP, ISE) |

> La moitié du chapitre décrit des produits (Talos, Secure Endpoint, Umbrella, Secure Firewall…) : elle se travaille en tableaux et exercices. L'autre moitié, le contrôle d'accès, se pratique sur un vrai Catalyst 9000v avec ISE : 802.1X depuis un IOL (EAP-MD5) et depuis Windows (PEAP), MAB pour une imprimante et une caméra, VLAN renvoyés par ISE. TrustSec et MACsec ne peuvent pas fonctionner sur ces images : ils restent en description (défi D3 pour TrustSec).

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Décrire une conception de sécurité orientée menaces (avant, pendant, après une attaque) et le rôle de chaque produit Cisco Secure cité par le livre.
- Décrire 802.1X (supplicant, authenticator, serveur), les méthodes EAP et le chaînage EAP.
- Configurer 802.1X et MAB sur un switch avec ISE, avec des VLAN dynamiques.
- Décrire WebAuth (locale, centrale), FlexAuth et IBNS 2.0.
- Décrire TrustSec (classification, propagation, application) et MACsec (descendant, montant).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Network Security Design for Threat Defense | 738-741 | §4.1 · Ex. E1 |
| Next-Generation Endpoint Security : Talos, Secure Malware Analytics, Secure Endpoint (AMP), Secure Client, Umbrella | 741-746 | §4.2 · Ex. E2 |
| Secure Web Appliance (avant, pendant, après) · Secure Email · Secure IPS · Secure Firewall · FMC | 746-753 | §4.2 · Ex. E2, E3 |
| Secure Network Analytics (Stealthwatch) · Secure Cloud Analytics | 753-756 | §4.2 · Ex. E2 |
| Cisco Identity Services Engine (ISE) | 756-758 | Lab 1.1 |
| Network Access Control : 802.1x | 758-760 | §4.3 · Lab 1.2, 1.3 · Tickets T1, T2, T6 |
| EAP Methods · EAP Chaining | 760-762 | §4.4 · Lab 2.2 · Ex. E4, E5 |
| MAC Authentication Bypass (MAB) | 762-764 | Lab 2.1 · Tickets T3, T4, T5 |
| Web Authentication : locale, centrale avec ISE | 764-766 | §4.5 · Ex. E6 |
| Enhanced Flexible Authentication (FlexAuth) · IBNS 2.0 | 766 | Lab 1.3 · Défi D1 |
| Cisco TrustSec : classification, propagation, application | 766-772 | §4.6 · Défi D3 · Ex. E7 |
| MACsec : Downlink, Uplink | 772-776 | §4.7 · Ex. E8 |

## 3. La topologie

![Topologie du chapitre 25](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| SW1 (Catalyst 9000v) | authenticator | Vlan99 172.16.99.101 · ports Gi1/0/1-4 contrôlés · Gi1/0/5 ISE · Gi1/0/8 trunk |
| R1 | passerelle et DHCP des VLAN 10 (DATA), 30 (SERVERS), 40 (GUEST), 99 (MGMT) · NTP | .254 de chaque VLAN |
| ISE | serveur d'authentification | 172.16.30.10/24, passerelle .254 |
| PC1 (IOL) | supplicant IOS, EAP-MD5, utilisateur `bob` | DHCP |
| WIN11 | supplicant Windows, PEAP-MSCHAPv2, utilisatrice `alice` | DHCP |
| PRN1, CAM1 (IOL) | terminaux sans supplicant (MAB) | DHCP |

**État de départ** : VLAN, trunk, passerelles, DHCP et NTP en place. Les ports d'accès sont dans le VLAN 10, sans aucun contrôle.

```bash
python3 scripts/lab.py build part08-security/ch25-network-access-control
```

Démarre R1 et ISE d'abord (ISE met 30 à 60 min la première fois), puis SW1, puis les terminaux.

> ⚠️ **EVE-NG et les trames EAPOL.** Les ponts Linux qui relient les nœuds ne transmettent pas, par défaut, l'adresse 01:80:C2:00:00:03 utilisée par 802.1X. Sur le serveur EVE-NG, une fois le lab démarré :
>
> ```bash
> for f in /sys/class/net/vnet*/bridge/group_fwd_mask; do echo 8 | sudo tee "$f" >/dev/null; done
> ```
>
> (à refaire après chaque redémarrage du lab ; la valeur 8 autorise seulement EAPOL).

## 4. Les concepts en schémas

### 4.1 Défendre avant, pendant, après

| Phase | Objectif | Exemples |
|---|---|---|
| Avant | découvrir, appliquer la politique, durcir | contrôle d'accès (ISE, 802.1X), pare-feu, segmentation |
| Pendant | détecter, bloquer, défendre | IPS, filtrage web et DNS, antivirus réseau |
| Après | délimiter, contenir, remédier | analyse rétrospective (AMP), analyse de flux (Stealthwatch) |

### 4.2 Les produits du livre

| Produit (nom actuel / ancien) | Rôle |
|---|---|
| Talos | renseignement sur les menaces de Cisco, alimente tous les produits |
| Secure Malware Analytics (Threat Grid) | bac à sable d'analyse de fichiers suspects |
| Secure Endpoint (AMP) | protection des terminaux, analyse rétrospective, trajectoire des fichiers |
| Secure Client (AnyConnect) | VPN d'accès distant, posture, supplicant 802.1X, modules (Umbrella, NVM…) |
| Umbrella | sécurité DNS et proxy cloud : bloque les domaines malveillants avant la connexion |
| Secure Web Appliance (WSA) | proxy web : filtrage d'URL, réputation, antimalware |
| Secure Email (ESA) | passerelle de messagerie : spam, hameçonnage, malwares |
| Secure IPS (FirePOWER NGIPS) | prévention d'intrusion avec contexte (applications, utilisateurs, vulnérabilités) |
| Secure Firewall (NGFW) | pare-feu de nouvelle génération : contrôle applicatif, IPS, URL, malwares |
| Secure Firewall Management Center (FMC) | gestion centralisée des NGFW et NGIPS |
| Secure Network Analytics (Stealthwatch) | analyse comportementale des flux NetFlow internes |
| Secure Cloud Analytics (Stealthwatch Cloud) | même analyse pour le cloud public et en SaaS |
| ISE | contrôle d'accès : identité, profilage, posture, invités, TrustSec, TACACS+ |

### 4.3 802.1X

```mermaid
sequenceDiagram
    participant S as Supplicant (PC1)
    participant A as Authenticator (SW1)
    participant R as Serveur (ISE)
    A->>S: EAPOL : EAP-Request Identity
    S->>A: EAP-Response Identity (bob)
    A->>R: RADIUS Access-Request (EAP encapsulé)
    R-->>A: Access-Challenge (méthode EAP)
    A-->>S: EAP-Request (MD5, PEAP…)
    S->>A: EAP-Response
    A->>R: Access-Request
    R->>A: Access-Accept + VLAN 10
    A->>S: EAP-Success, port autorisé dans le VLAN 10
```

Avant l'authentification, le port ne laisse passer que l'EAPOL (et éventuellement CDP / STP). Sans supplicant, le port attend, puis passe à la méthode suivante (MAB).

### 4.4 Méthodes EAP

| Méthode | Certificats | À retenir |
|---|---|---|
| EAP-MD5 | aucun | hachage du mot de passe, pas d'authentification mutuelle : déconseillée |
| EAP-TLS | serveur **et** client | la plus sûre, la plus lourde à déployer |
| PEAP | serveur seulement | tunnel TLS puis méthode interne : EAP-MSCHAPv2 (la plus courante), EAP-GTC, EAP-TLS |
| EAP-FAST | facultatifs (PAC) | tunnel établi avec un *Protected Access Credential* |
| EAP-TTLS | serveur | tunnel TLS, méthodes internes variées |
| EAP chaining (EAP-FASTv2, TEAP) | — | authentifie la **machine et l'utilisateur** dans la même session |

### 4.5 MAB, WebAuth et ordre des méthodes

| Méthode | Principe | Usage |
|---|---|---|
| MAB | l'adresse MAC sert d'identifiant (facile à usurper) | imprimantes, caméras, téléphones sans supplicant |
| WebAuth locale (LWA) | portail sur le switch, identifiants vérifiés par RADIUS | petits déploiements |
| WebAuth centrale (CWA) | MAB d'abord, ISE redirige vers son portail (URL + ACL de redirection), puis CoA | invités, BYOD |
| FlexAuth | plusieurs méthodes sur un même port : `authentication order` et `priority` | ports banalisés |
| IBNS 2.0 | politiques de contrôle (`policy-map type control subscriber`) avec événements, classes et actions | remplace les commandes `authentication …` historiques |

### 4.6 TrustSec

```mermaid
flowchart LR
    C["Classification<br/>SGT attribué à l'entrée<br/>(ISE dynamique ou statique)"] --> P["Propagation<br/>en ligne (CMD, SGT dans la trame)<br/>ou SXP (TCP 64999)"]
    P --> E["Application<br/>SGACL à la sortie<br/>(matrice source × destination)"]
```

La politique porte sur des **groupes** (SGT de 16 bits), pas sur des adresses. En SD-Access, le SGT voyage dans l'en-tête VXLAN-GPO (chapitre 23).

### 4.7 MACsec

| | Descendant (switch ↔ terminal) | Montant (switch ↔ switch) |
|---|---|---|
| Norme | 802.1AE | 802.1AE |
| Clés | MKA (802.1X-2010), clés issues de l'authentification 802.1X | MKA ou Cisco SAP, clés statiques possibles |
| Chiffrement | saut par saut, AES-GCM, en ligne (matériel) | idem |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Préparer ISE (📖 Cisco ISE)

Dans l'interface d'ISE (`https://172.16.30.10`, depuis WIN11 ou un poste qui joint le VLAN 30) :

1. **Administration > Network Resources > Network Devices > Add** : `SW1`, adresse 172.16.99.101, RADIUS, secret `NetCorpRadius1`.
2. **Administration > Identity Management > Groups** : groupe d'utilisateurs `EMPLOYEES` ; groupe d'équipements (Endpoint Identity Group) `PRINTERS`.
3. **Identities > Users** : `bob` / `NetCorpBob1` et `alice` / `NetCorpAlice1`, dans `EMPLOYEES`.
4. **Policy > Policy Elements > Results > Authorization > Authorization Profiles** : `AP-VLAN10`, `AP-VLAN30`, `AP-VLAN40` (*Access Accept*, *VLAN* = 10, 30, 40).
5. **Results > Authentication > Allowed Protocols > Default Network Access** : vérifie que *EAP-MD5* et *PEAP* (EAP-MSCHAPv2) sont autorisés, ainsi que *Process Host Lookup* (MAB).
6. **Policy > Policy Sets > Default** : règle d'authentification MAB avec *If User not found : CONTINUE* ; règles d'autorisation :

| Règle | Condition | Profil |
|---|---|---|
| Employés | IdentityGroup : User Identity Groups : EMPLOYEES | AP-VLAN10 |
| Imprimantes | IdentityGroup : Endpoint Identity Groups : PRINTERS | AP-VLAN30 |
| Inconnus MAB | Wired_MAB | AP-VLAN40 |

### Lab 1.2 — RADIUS sur SW1 (📖 802.1x)

```
aaa new-model
aaa authentication login CONSOLE none
radius server ISE1
 address ipv4 172.16.30.10 auth-port 1812 acct-port 1813
 key NetCorpRadius1
aaa group server radius ISE-RADIUS
 server name ISE1
 ip radius source-interface Vlan99
aaa authentication dot1x default group ISE-RADIUS
aaa authorization network default group ISE-RADIUS
aaa accounting dot1x default start-stop group ISE-RADIUS
aaa server radius dynamic-author
 client 172.16.30.10 server-key NetCorpRadius1
radius-server vsa send authentication
dot1x system-auth-control
line con 0
 login authentication CONSOLE
```

> `aaa new-model` change le mode d'authentification de **toutes** les lignes : la liste `CONSOLE none` garde la console ouverte pour le lab (et pour `lab.py`). En production, la console aussi s'authentifie (chapitre 26).

`test aaa group ISE-RADIUS bob NetCorpBob1 new-code` doit répondre *User successfully authenticated*.

### Lab 1.3 — Le port et le supplicant (📖 FlexAuth)

1. Sur Gi1/0/1 à 4 : `authentication port-control auto`, ordre et priorité `dot1x` puis `mab`, `mab`, `dot1x pae authenticator`, `dot1x timeout tx-period 10`, réauthentification fournie par le serveur.
2. Sur PC1 : profil EAP `EAP-MD5`, identifiants `bob`, `dot1x pae supplicant` sur e0/0.
3. `show access-session`, `show access-session interface Gi1/0/1 details`, puis `show ip interface brief` sur PC1.
4. `show running-config interface Gi1/0/1`, puis `authentication display new-style` : la configuration est traduite en IBNS 2.0. Repère la `policy-map type control subscriber` créée. (`authentication display legacy` revient à l'affichage historique tant que tu n'as rien modifié.)

<details>
<summary>💡 Solution</summary>

SW1 :
```
interface range GigabitEthernet1/0/1 - 4
 authentication host-mode single-host
 authentication order dot1x mab
 authentication priority dot1x mab
 authentication port-control auto
 authentication periodic
 authentication timer reauthenticate server
 mab
 dot1x pae authenticator
 dot1x timeout tx-period 10
```
PC1 :
```
dot1x system-auth-control
eap profile EAP-MD5
 method md5
dot1x credentials BOB
 username bob
 password 0 NetCorpBob1
interface Ethernet0/0
 dot1x pae supplicant
 dot1x credentials BOB
 dot1x supplicant eap profile EAP-MD5
```
</details>

Validation : `python3 scripts/lab.py check part08-security/ch25-network-access-control --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — MAB et VLAN dynamiques (📖 MAB)

1. Relève la MAC de PRN1 (`show interfaces Ethernet0/0`) et ajoute-la dans ISE (**Context Visibility > Endpoints**, ou **Identities > Endpoints**) dans le groupe `PRINTERS`.
2. Fais `shutdown` / `no shutdown` sur Gi1/0/3 et Gi1/0/4. PRN1 doit obtenir une adresse du VLAN 30, CAM1 (inconnue) une adresse du VLAN 40.
3. Combien de temps le port attend-il 802.1X avant de passer à MAB ? Comment le réduire, et quel risque cela comporte-t-il ?

### Lab 2.2 — Windows en PEAP (📖 EAP Methods)

Sur WIN11 : démarre le service **Configuration automatique de réseau câblé** (*Wired AutoConfig*, `dot3svc`), active l'authentification IEEE 802.1X sur la carte, méthode **PEAP** avec EAP-MSCHAPv2, identifiants `alice`. Pour le lab, décoche la validation du certificat serveur (ISE utilise un certificat auto-signé) : quel risque cela représente-t-il en production ?

### Lab 2.3 — Changement d'autorisation (CoA)

Dans ISE, **Context Visibility > Endpoints**, sélectionne CAM1 et ajoute-la au groupe `PRINTERS`, puis lance un **CoA** (*Reauth*) depuis **Operations > RADIUS > Live Sessions**. CAM1 passe-t-elle dans le VLAN 30 sans débrancher le câble ? Quel rôle joue `aaa server radius dynamic-author` ?

Toute la solution des équipements est dans [`lab/solutions/`](lab/solutions/).

## 7. Niveau 3 — défis

**D1 — IBNS 2.0 à la main.** Réécris la politique du port en IBNS 2.0 (class-map et policy-map de type *control subscriber*) pour que, si ISE est injoignable, le port soit placé dans un VLAN critique (VLAN 10) au lieu d'être bloqué.

**D2 — Mode monitor.** Le déploiement d'un 802.1X se fait en trois phases. Laquelle utilise `authentication open` et pourquoi ? Teste-la sur Gi1/0/4.

**D3 — TrustSec.** Dans ISE, attribue le SGT `Employees` (4) aux employés et `Printers` (10) aux imprimantes. Sur SW1, `cts role-based enforcement` : que montre `show cts role-based sgt-map all` ? Pourquoi l'application des SGACL demande-t-elle aussi de provisionner SW1 en TrustSec (PAC, *cts credentials*) ?

<details>
<summary>✅ Pistes</summary>

- **D1** : `class-map type control subscriber match-all AAA_SVR_DOWN` (`match result-type aaa-timeout`), puis dans la policy-map, sur `authentication-failure` : `authorize`, `activate service-template CRITICAL_VLAN` (`service-template CRITICAL_VLAN` / `vlan 10`). Appliquer avec `service-policy type control subscriber` sur le port.
- **D2** : le mode *monitor* (ou *open*) : tout le trafic passe même en cas d'échec, on observe les journaux ISE avant de bloquer. Puis *low impact* (ACL de pré-authentification), puis *closed*.
- **D3** : le SGT appris par l'authentification apparaît pour l'adresse du terminal. Pour télécharger la matrice des SGACL, le switch doit s'authentifier lui-même auprès d'ISE (équipement TrustSec, PAC, `cts authorization list`). Sur cette image virtuelle, l'application réelle peut ne pas fonctionner : le but est de comprendre les étapes.
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | lien PC1 – SW1 | `eapol` ; colonne `eap.code`, `eap.type` | `shutdown`/`no shutdown` de Gi1/0/1 | EAPOL-Start (du supplicant), EAP-Request/Identity (du switch), EAP-Response/Identity (bob), MD5-Challenge, EAP-Success ; tout vers 01:80:C2:00:00:03 |
| W2 | lien ISE – SW1 | `radius` ; colonnes `radius.code`, `radius.User_Name` | même action | Access-Request (User-Name, NAS-Port-Id, Called/Calling-Station-Id, EAP-Message), Access-Challenge (×n), Access-Accept avec **Tunnel-Type 13**, Tunnel-Medium-Type 6, Tunnel-Private-Group-ID 10 ; puis Accounting-Request Start (UDP 1813) |
| W3 | même point, pendant le MAB de PRN1 | `radius.Service_Type == 10` | shut/no shut de Gi1/0/3 | User-Name = MAC, Service-Type = Call-Check (10), pas d'EAP-Message ; Accept avec VLAN 30 |
| W4 | même point, pendant le CoA | `radius.code == 43 \|\| radius.code == 44 \|\| radius.code == 45` (CoA-Request/ACK/NAK) | CoA Reauth depuis ISE | CoA-Request d'ISE **vers** SW1 (UDP 1700) avec Acct-Session-Id / Calling-Station-Id, CoA-ACK ; puis une nouvelle authentification MAB et un Accept avec le nouveau VLAN |
| W5 | lien WIN11 – SW1 | `eapol && tls` | reconnexion de WIN11 | Dans PEAP : Client Hello / Server Hello / Certificate (le certificat d'ISE, en clair !) puis échanges chiffrés (MSCHAPv2 à l'intérieur) ; comparer avec le MD5 de PC1, entièrement en clair |

> **Procédure.** Si rien ne passe en `eapol`, vérifie le `group_fwd_mask` des ponts EVE-NG (encadré de la section 3). Les captures RADIUS se lisent mieux avec le secret partagé renseigné dans Wireshark (*Préférences → Protocols → RADIUS → Shared Secret*) : les attributs chiffrés (User-Password, MS-MPPE keys) deviennent lisibles.

## 9. Exercices papier

**E1 — Phases.** Classe : IPS, analyse rétrospective des fichiers, contrôle d'accès 802.1X, analyse de flux, filtrage DNS.

**E2 — Produits.** Quel produit : a) bloque un domaine malveillant avant toute connexion ; b) analyse un fichier inconnu en bac à sable ; c) repère un poste interne qui exfiltre des données d'après NetFlow ; d) gère plusieurs NGFW ?

**E3 — NGFW.** Qu'ajoute un pare-feu de nouvelle génération à un pare-feu à états ?

**E4 — EAP.** Méthode adaptée : a) entreprise avec PKI déployée sur tous les postes ; b) entreprise sans certificats clients ; c) machine et utilisateur authentifiés ensemble ?

**E5 — PEAP.** Quelle partie est chiffrée, et par quoi ?

**E6 — CWA.** Remets dans l'ordre : redirection vers le portail, MAB, CoA, identification de l'invité, nouvelle autorisation.

**E7 — TrustSec.** Les trois étapes, et deux façons de propager un SGT ?

**E8 — MACsec.** Que protège MACsec, et sur quelle portée ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : avant : 802.1X ; pendant : IPS, filtrage DNS ; après : analyse rétrospective, analyse de flux.
- **E2** : a) Umbrella ; b) Secure Malware Analytics ; c) Secure Network Analytics ; d) FMC.
- **E3** : visibilité et contrôle des applications, IPS intégré, filtrage d'URL, protection antimalware, identité des utilisateurs.
- **E4** : a) EAP-TLS ; b) PEAP (EAP-MSCHAPv2) ; c) EAP chaining (EAP-FASTv2 ou TEAP).
- **E5** : la méthode interne (identifiants) circule dans un tunnel TLS ouvert avec le certificat du serveur.
- **E6** : MAB → redirection vers le portail → identification de l'invité → CoA → nouvelle autorisation.
- **E7** : classification, propagation, application ; en ligne (SGT dans la trame, Cisco Meta Data) ou par SXP.
- **E8** : confidentialité et intégrité des trames Ethernet, saut par saut (entre deux équipements voisins).
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**, ISE configuré.

```bash
python3 scripts/lab.py push  part08-security/ch25-network-access-control solutions
python3 scripts/lab.py break part08-security/ch25-network-access-control T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Plus aucun terminal ne s'authentifie ; ISE affiche des erreurs pour SW1. » | ⭐⭐ |
| **T2** | « PC1 se retrouve dans le VLAN invités. » | ⭐⭐ |
| **T3** | « L'imprimante et la caméra se retrouvent dans le VLAN des postes. » | ⭐⭐⭐ |
| **T4** | « L'imprimante n'a plus de réseau ; la caméra fonctionne. » | ⭐ |
| **T5** | « La caméra est bien autorisée (VLAN 40), mais n'obtient pas d'adresse. » | ⭐⭐ |
| **T6** | « PC1 n'a plus de réseau ; ISE affiche des échecs d'authentification pour bob. » | ⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : clé RADIUS différente sur SW1 (`NetCorpRadius9`). ISE rejette les requêtes (*shared secret*). Correction : `key NetCorpRadius1` sous `radius server ISE1`.
- **T2** : 802.1X désactivé sur Gi1/0/1 (`no dot1x pae authenticator`) : seul MAB reste, PC1 est inconnu → VLAN 40. Correction : `dot1x pae authenticator`.
- **T3** : `aaa authorization network` supprimé : SW1 ignore les VLAN renvoyés par ISE. Correction : `aaa authorization network default group ISE-RADIUS`.
- **T4** : `no mab` sur Gi1/0/3 : sans supplicant ni MAB, le port reste non autorisé. Correction : `mab`.
- **T5** : la sous-interface du VLAN 40 de R1 est éteinte : plus de DHCP ni de passerelle invités. Correction : `no shutdown` sur e0/0.40.
- **T6** : mauvais mot de passe dans les identifiants de PC1. Correction : `password 0 NetCorpBob1` sous `dot1x credentials BOB`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part08-security/ch25-network-access-control
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 25` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Les trois phases d'une défense contre les menaces ?
2. Rôle de Talos, Umbrella, Secure Endpoint, Stealthwatch ?
3. Les trois rôles 802.1X, et quel protocole entre chacun ?
4. Que laisse passer un port avant authentification ?
5. EAP-MD5, EAP-TLS, PEAP : différences ?
6. Qu'est-ce que le chaînage EAP ?
7. Pourquoi MAB est-il moins sûr que 802.1X ?
8. Différence entre `authentication order` et `authentication priority` ?
9. Qu'est-ce que CoA ?
10. Les trois étapes de TrustSec ?
11. MACsec descendant ou montant ?

<details>
<summary>✅ Réponses</summary>

1. Avant, pendant, après une attaque.
2. Talos : renseignement sur les menaces. Umbrella : sécurité DNS et proxy cloud. Secure Endpoint : protection et analyse rétrospective des terminaux. Stealthwatch : analyse comportementale des flux.
3. Supplicant ↔ authenticator : EAPOL. Authenticator ↔ serveur : RADIUS (EAP encapsulé).
4. Seulement l'EAPOL (plus quelques protocoles de contrôle) ; pas de trafic utilisateur.
5. MD5 : pas de certificat ni d'authentification mutuelle. TLS : certificats client et serveur. PEAP : certificat serveur et tunnel TLS pour une méthode interne.
6. Authentifier la machine et l'utilisateur dans une même session EAP (EAP-FASTv2, TEAP).
7. L'adresse MAC est facile à usurper : aucun secret n'est vérifié.
8. L'ordre fixe la séquence d'essai ; la priorité décide quelle méthode reprend la main si une méthode plus prioritaire se présente ensuite.
9. Change of Authorization : ISE modifie à chaud la session d'un terminal (réauthentification, nouveau VLAN, déconnexion).
10. Classification, propagation, application.
11. Descendant : switch ↔ terminal (clés via 802.1X / MKA). Montant : switch ↔ switch.
</details>

**Checklist** — je sais :

- [ ] situer chaque produit Cisco Secure du livre ;
- [ ] configurer RADIUS, 802.1X et MAB sur un switch ;
- [ ] configurer ISE pour renvoyer des VLAN selon l'identité ;
- [ ] expliquer les méthodes EAP, WebAuth, FlexAuth et IBNS 2.0 ;
- [ ] décrire TrustSec et MACsec.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 24 — Network Assurance](../../part07-architecture/ch24-network-assurance/README.md)
- 📚 [Partie VIII — vue d'ensemble](../README.md)
- ➡️ [Chapitre 26 — Network Device Access Control and Infrastructure Security](../ch26-device-security/README.md)
- 🔗 TrustSec et MACsec reviennent dans le module Δ v1.2.

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**. L'item 5.4 est « describe » ; la partie écrite vaut la moitié des points. La partie configurée reste sur SW1 (pas de changement côté ISE). Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part08-security/ch25-network-access-control solutions` (ISE allumé).

**Partie A — Décrire (10 min, par écrit)**

1. Le flux complet d'une authentification 802.1X PEAP : messages EAPOL côté poste, messages RADIUS côté serveur, et où le VLAN est décidé puis appliqué.
2. Les trois phases de TrustSec avec, pour chacune, le mécanisme ou la commande IOS associée ; puis la différence entre MACsec downlink et uplink.
3. Trois produits de défense contre les menaces et la question à laquelle chacun répond (« où le fichier est-il analysé ? », « qui bloque le domaine ? », « qui voit le trafic chiffré ? »).

**Partie B — Configurer SW1 (15 min)**

4. **Résilience** : si ISE ne répond plus (3 essais, 10 s), les ports contrôlés doivent autoriser les terminaux **déjà en cours d'authentification et les nouveaux** dans le VLAN 10 (VLAN critique) ; quand ISE revient, les sessions sont réinitialisées. Temps de mise à l'écart du serveur : 5 min.
5. **Port Gi1/0/6** (nouveau, poste + téléphone IP sur le même port) : 802.1X puis MAB, mode **multi-domain**, VLAN voix 20, réauthentification périodique imposée par le serveur, et les terminaux qui ne répondent pas à 802.1X **sans** MAC connue doivent finir dans le VLAN 40 (invités).
6. **Journalisation** : les succès et échecs 802.1X/MAB doivent apparaître dans le journal (`show logging`).
7. Test : `show access-session` montre toujours PC1, WIN11, PRN1 et CAM1 autorisés ; `show aaa servers` montre ISE *UP* ; `show running-config interface Gi1/0/6` conforme.

**Contraintes**

- C1 : ne pas toucher aux ports Gi1/0/1-4 (hors les commandes globales de l'exigence 4).
- C2 : aucune modification dans ISE.
- C3 : pas de `authentication open` (mode monitor) : le port 6 reste fermé tant que rien n'est autorisé.

**Grille (10 points)** : partie A (5 : 2 + 2 + 1) · VLAN critique + dead-criteria + reinitialize (2) · port Gi1/0/6 (2) · journalisation et tests (1).

```bash
python3 scripts/lab.py check part08-security/ch25-network-access-control --level 4
```

<details>
<summary>✅ Corrigé</summary>

**A1** : EAPOL-Start → EAP-Request/Identity → EAP-Response/Identity (encapsulée par le switch dans un RADIUS Access-Request) → ISE répond Access-Challenge (EAP-Request PEAP : tunnel TLS, certificat serveur) → échanges chiffrés MSCHAPv2 → Access-Accept avec EAP-Success **et** les attributs Tunnel-Type/Medium/Private-Group-ID → le switch envoie EAP-Success au poste et place le port dans le VLAN reçu (décidé par ISE, appliqué par le switch grâce à `aaa authorization network`).
**A2** : classification (SGT attribué par ISE à l'authentification, ou `cts role-based sgt-map` statique) ; propagation (inline tagging `cts manual` / `cts dot1x` sur le lien, ou SXP `cts sxp enable` quand le chemin ne tague pas) ; application (SGACL téléchargées d'ISE, `cts role-based enforcement`). MACsec downlink : poste ↔ port, clés par 802.1X/MKA ; uplink : switch ↔ switch, clés MKA à clé pré-partagée (ou SAP).
**A3** : Secure Malware Analytics (sandbox), Umbrella (DNS), Secure Network Analytics (NetFlow + ETA), Secure Endpoint (sur le poste), Secure Firewall (en coupure)…

```
! SW1 — exigence 4
radius-server dead-criteria time 10 tries 3
radius-server deadtime 5
interface range GigabitEthernet1/0/1 - 4 , GigabitEthernet1/0/6
 authentication event server dead action authorize vlan 10
 authentication event server dead action authorize voice
 authentication event server alive action reinitialize
! exigence 5
interface GigabitEthernet1/0/6
 switchport mode access
 switchport access vlan 10
 switchport voice vlan 20
 authentication host-mode multi-domain
 authentication order dot1x mab
 authentication priority dot1x mab
 authentication port-control auto
 authentication periodic
 authentication timer reauthenticate server
 authentication event no-response action authorize vlan 40
 mab
 dot1x pae authenticator
 dot1x timeout tx-period 10
 spanning-tree portfast
! exigence 6
logging buffered 64000 informational
(dot1x logging enabled par défaut ; vérifier %DOT1X-5-SUCCESS / %MAB-5-SUCCESS dans show logging)
```

- **Exigence 4** : `dead-criteria` définit quand le serveur est déclaré mort, `deadtime` combien de temps on cesse de l'interroger ; `authorize vlan` ouvre le port en VLAN critique **pour les nouvelles sessions** ; `reinitialize` ré-authentifie tout le monde au retour d'ISE. C1 autorise ces commandes sur les ports 1-4 parce qu'elles sont la résilience demandée.
- **Exigence 5** : en multi-domain, un hôte DATA et un hôte VOICE par port ; le « no-response → VLAN 40 » ne concerne que l'absence totale de réponse EAPOL **après** échec MAB (ordre dot1x puis mab) ; avec MAB qui « continue » dans ISE, CAM1 aurait de toute façon reçu le VLAN 40 par ISE : deux mécanismes, deux cas (ISE joignable ou non).
- **Piège** : `authentication open` (C3) rend le port transparent avant autorisation : utile en phase de déploiement (mode monitor, défi D2), interdit ici.
</details>
