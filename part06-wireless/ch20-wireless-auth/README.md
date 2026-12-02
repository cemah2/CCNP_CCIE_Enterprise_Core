# Chapitre 20 — Authenticating Wireless Clients

| | |
|---|---|
| 📖 **Livre** | Chapitre 20 « Authenticating Wireless Clients » (p. 590-607) |
| 🎯 **Blueprint ENCOR v1.2** | — (domaine Wireless retiré de la v1.2 ; 802.1X et RADIUS restent au programme côté filaire, chapitre 25) |
| 🏷️ **Tags** | 📘 tout le chapitre |
| ⏱️ **Durée** | Lecture ≈ 1 h 30 · Labs ≈ 4 h (dont ≈ 1 h d'installation d'ISE) |
| 🖥️ **Ressources EVE-NG** | lab partagé + **ISE 3.4** (4 vCPU, 16 Go) ≈ 21 Go |
| ✅ **Prérequis** | Chapitre 19 terminé |

> Le livre configure la sécurité sur un **9800** (profils, AAA method lists, parameter maps) ; le lab la refait sur **AireOS 8.7** et le §4.5 donne la correspondance. **WPA3 / SAE** n'existe qu'à partir d'AireOS 8.10 : sur ton vWLC 8.7, on l'étudie seulement sur papier. Sans client Wi-Fi, l'authentification 802.1X se teste avec la commande AireOS `test aaa radius`, qui fait envoyer une vraie requête RADIUS par le WLC.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Décrire l'authentification ouverte et ses usages.
- Comparer WPA, WPA2 et WPA3 en mode personnel (PSK, SAE) et entreprise (802.1X).
- Décrire les rôles 802.1X (supplicant, authenticator, serveur d'authentification), l'EAP et la poignée de main en 4 temps.
- Configurer un serveur RADIUS et un WLAN WPA2-Enterprise, et tester l'authentification.
- Configurer un WLAN WPA2-PSK.
- Décrire les variantes de WebAuth (LWA, CWA) et configurer une WebAuth locale avec un compte invité.

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Open Authentication | 593-595 | §4.1 · Lab 1.1 |
| Authenticating with Pre-Shared Key (WPA, WPA2, WPA3, SAE) | 595-597 | §4.2 · Lab 2.1 · Ex. E2, E3 · Ticket T3 |
| Authenticating with EAP (802.1X, EAPOL, clés PMK / PTK / GTK) | 597-600 | §4.3 · Ex. E4, E5 |
| Configuring EAP-Based Authentication with External RADIUS Servers | 600-602 | Lab 1.2, 1.3, 1.4 · Tickets T1, T2, T5, T6 |
| Verifying EAP-Based Authentication Configuration | 602-603 | Lab 1.4 · §11 |
| Authenticating with WebAuth (LWA, CWA) | 603-606 | §4.4 · Lab 2.2 · Ticket T4 |

## 3. La topologie

![Topologie du lab sans-fil](lab/topology.svg)

**État de départ** : solution du chapitre 19, plus le nœud ISE démarré et installé (Lab 1.2).

```bash
python3 scripts/lab.py push part06-wireless/ch20-wireless-auth initial
```

| Élément | Valeur |
|---|---|
| ISE | 172.16.30.10/24, passerelle 172.16.30.254, DNS 172.16.99.254, NTP 172.16.99.254, domaine netcorp.local |
| Secret RADIUS | `NetCorpRadius1` (WLC1 et WLC2) |
| Utilisateur 802.1X | `alice` / `NetCorpAlice1` (base interne d'ISE) |
| Clé PSK du WLAN 2 | `NetCorpDevices24` |
| Invité WebAuth | `guest1` / `NetCorpGuest1` (base locale de WLC2, l'ancre) |

## 4. Les concepts en schémas

### 4.1 Les familles d'authentification

| Méthode | Qui authentifie ? | Chiffrement radio | Usage |
|---|---|---|---|
| Ouverte | personne | aucun (sauf OWE / Enhanced Open) | invités, souvent suivie d'une WebAuth |
| WPA*x*-Personnel (PSK, SAE) | l'AP / le WLC, avec la clé partagée | oui | petits sites, objets connectés |
| WPA*x*-Entreprise (802.1X / EAP) | un serveur RADIUS | oui, clés propres à chaque client | entreprise |
| WebAuth | une page web (WLC ou ISE) | dépend de la couche 2 | invités, charte d'utilisation |

### 4.2 WPA, WPA2, WPA3

| | WPA | WPA2 | WPA3 |
|---|---|---|---|
| Chiffrement | TKIP (RC4) | AES-CCMP | AES-CCMP / GCMP |
| Personnel | PSK | PSK | **SAE** (résiste aux attaques par dictionnaire hors ligne, *forward secrecy*) |
| Entreprise | 802.1X | 802.1X | 802.1X (mode 192 bits en option) |
| Trames de gestion protégées (PMF) | non | optionnel | obligatoire |

### 4.3 802.1X et EAP

```mermaid
sequenceDiagram
    participant S as Supplicant (client)
    participant A as Authenticator (AP + WLC)
    participant R as Serveur d'authentification (ISE)
    S->>A: Association (accès bloqué sauf EAPOL)
    A->>S: EAP-Request Identity
    S->>A: EAP-Response Identity (EAPOL)
    A->>R: RADIUS Access-Request (EAP encapsulé)
    R-->>A: Access-Challenge … (méthode EAP : PEAP, EAP-TLS…)
    R->>A: Access-Accept + PMK
    Note over S,A: Poignée de main en 4 temps (EAPOL-Key) : ANonce · SNonce + MIC · GTK + MIC · MIC → PTK et GTK installées
    S->>A: Trafic chiffré autorisé
```

La méthode EAP (LEAP, EAP-FAST, PEAP, EAP-TLS, EAP-TTLS, EAP-SIM) se choisit sur le serveur et le client ; le WLC n'est qu'un relais. PMK → PTK (unicast) ; GMK → GTK (broadcast et multicast).

### 4.4 WebAuth

| Variante | Où est la page ? | Où sont les comptes ? |
|---|---|---|
| LWA, base interne | WLC | WLC (comptes locaux, *lobby ambassador*) |
| LWA, base externe | WLC | RADIUS ou LDAP |
| LWA, redirection externe | serveur web externe | selon le serveur |
| LWA *passthrough* | WLC | aucun : l'utilisateur accepte une charte |
| CWA | ISE (portail invités) | ISE |

Avec une ancre invités (chapitre 19), la WebAuth est faite par l'**ancre** ; la sécurité du WLAN doit être identique sur l'ancre et le foreign.

### 4.5 Le livre (9800) et le lab (AireOS)

| Catalyst 9800 | AireOS 8.7 |
|---|---|
| Security > AAA > Servers/Groups (serveur RADIUS, groupe) | `config radius auth add …` |
| AAA Method List (dot1x → groupe) | `config wlan radius_server auth add <wlan> <index>` |
| WLAN > Security > Layer 2 : WPA2, AKM 802.1X ou PSK | `config wlan security wpa akm 802.1x / psk …` |
| WebAuth parameter map + WLAN Layer 3 Web Policy | `config wlan security web-auth enable <wlan>` (paramètres globaux `config custom-web …`) |
| Policy profile (VLAN) | interface du WLAN |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Lire la sécurité actuelle

`show wlan summary`, puis `show wlan 1`, `show wlan 2`, `show wlan 3`. Repère pour chacun : WPA / WPA2, 802.1X, PSK, Web Based Authentication. Le WLAN 3 est-il ouvert ? Le WLAN 1 utilise-t-il un serveur RADIUS ?

### Lab 1.2 — Installer ISE

1. Démarre le nœud ISE ; à la console, entre `setup` et réponds avec les valeurs du §3 (nom d'hôte `ise`, compte admin et mot de passe de ton choix). L'installation prend 30 à 60 min.
2. Depuis un poste sur le VLAN 30 ou 99 (un Windows du lab par exemple), ouvre `https://172.16.30.10`.
3. **Administration > Network Resources > Network Devices > Add** : WLC1 (172.16.99.21) et WLC2 (172.16.99.22), *RADIUS Authentication Settings*, secret `NetCorpRadius1`.
4. **Administration > Identity Management > Identities > Users > Add** : `alice` / `NetCorpAlice1`.
5. Le *policy set* par défaut suffit (protocoles autorisés incluant PAP, base interne, règle d'autorisation de base). Vérifie qu'une règle d'autorisation accorde *PermitAccess* aux utilisateurs authentifiés.

### Lab 1.3 — Déclarer le serveur RADIUS sur les WLC

```
config radius auth add 1 172.16.30.10 1812 ascii NetCorpRadius1
config radius acct add 1 172.16.30.10 1813 ascii NetCorpRadius1
show radius summary
ping 172.16.30.10
```

### Lab 1.4 — WLAN 1 en WPA2-Enterprise et test

```
config wlan disable 1
config wlan radius_server auth add 1 1
config wlan radius_server acct add 1 1
config wlan enable 1
show wlan 1
test aaa radius username alice password NetCorpAlice1 wlan-id 1
test aaa show radius
```

Le résultat doit être *Success* ; dans ISE, **Operations > RADIUS > Live Logs** montre la requête. Recommence avec un mauvais mot de passe : que voit-on des deux côtés ?

## 6. Lab niveau 2 — autonome

### Lab 2.1 — WLAN 2 en WPA2-PSK

Sur les deux WLC : WLAN 2 en WPA2-AES avec gestion de clé PSK seule (802.1X désactivé), clé ASCII `NetCorpDevices24`.

<details>
<summary>💡 Solution</summary>

```
config wlan disable 2
config wlan security wpa akm 802.1x disable 2
config wlan security wpa akm psk enable 2
config wlan security wpa akm psk set-key ascii NetCorpDevices24 2
config wlan enable 2
show wlan 2
```
</details>

### Lab 2.2 — WebAuth locale pour les invités

Sur l'ancre (WLC2) **et** sur WLC1 : WebAuth sur le WLAN 3 (couche 2 ouverte). Sur WLC2 seulement : compte invité `guest1` valable 24 h pour le WLAN 3.

<details>
<summary>💡 Solution</summary>

Sur les deux WLC :
```
config wlan disable 3
config wlan security web-auth enable 3
config wlan enable 3
```
Sur WLC2 :
```
config netuser add guest1 NetCorpGuest1 wlan 3 userType guest lifetime 86400 description Invite-salon
show netuser summary
```
</details>

## 7. Niveau 3 — défis

**D1 — Passthrough.** Remplace la WebAuth par une simple acceptation de charte sur le WLAN 3. Sur quels WLC faut-il le faire ? Remets ensuite la WebAuth.

**D2 — Secours RADIUS.** Ajoute un second serveur RADIUS (index 2, 172.16.30.11, inexistant). Dans quel ordre les serveurs sont-ils interrogés ? Que montre `show radius summary` après un `test aaa radius` si ISE est arrêté ?

**D3 — Comptes invités centralisés.** Avec dix ancres, maintenir les comptes invités sur chaque WLC devient pénible. Quelle variante du livre choisir, et quels éléments faut-il dans ISE ?

<details>
<summary>✅ Pistes</summary>

- **D1** : `config wlan security web-passthrough enable 3` sur l'ancre **et** sur le foreign (sécurité identique). Retour : `config wlan security web-auth enable 3`.
- **D2** : par index croissant (1 puis 2) ; les compteurs de délais et de retransmissions augmentent. Un serveur injoignable est marqué hors service pendant un temps.
- **D3** : CWA (ou LWA avec base RADIUS) : portail invités ISE, comptes invités et sponsors dans ISE.
</details>

## 8. Wireshark

| # | Point de capture | Ce qu'il faut trouver |
|---|---|---|
| W1 | SW1 e0/3 (ISE), filtre `radius`, pendant `test aaa radius` | Access-Request (User-Name, NAS-IP-Address 172.16.99.21, Called-Station-Id avec le SSID) puis Access-Accept |
| W2 | même point, mauvais mot de passe | Access-Reject |
| W3 | même point, après le ticket T1 ou T5 | requêtes absentes, ou sans réponse |

Astuce : *Edit > Preferences > Protocols > RADIUS > Shared Secret* = `NetCorpRadius1` pour voir le mot de passe en clair dans la capture (PAP).

## 9. Exercices papier

**E1 — Ouvert.** Pourquoi un WLAN ouvert est-il souvent combiné à autre chose ?

**E2 — Personnel ou entreprise ?** a) 200 imprimantes sans 802.1X ; b) 3 000 portables d'employés ; c) un café avec charte d'utilisation.

**E3 — SAE.** Quelle attaque WPA2-PSK subit-il que WPA3-SAE empêche ?

**E4 — Rôles.** Qui joue chaque rôle 802.1X dans le lab ?

**E5 — Clés.** À quoi servent PMK, PTK et GTK ? Quel message de la poignée de main transporte la GTK ?

**E6 — Méthode EAP.** Où configure-t-on PEAP ou EAP-TLS ?

**E7 — WebAuth.** Quelle variante pour : a) des comptes invités sur ISE ; b) une simple charte à accepter ; c) quelques comptes locaux sur un WLC isolé ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : il n'authentifie ni ne chiffre rien : on lui ajoute une WebAuth (ou on le réserve aux invités, isolés).
- **E2** : a) WPA2/WPA3-Personnel (ou PSK par terminal avec ISE) ; b) Entreprise (802.1X) ; c) ouvert + WebAuth passthrough.
- **E3** : la capture de la poignée de main puis l'attaque par dictionnaire hors ligne ; SAE apporte aussi la confidentialité persistante.
- **E4** : supplicant = client (absent du lab ; le WLC le simule avec `test aaa radius`), authenticator = WLC (avec ses AP), serveur = ISE.
- **E5** : PMK = clé maître issue de l'EAP (ou de la PSK) ; PTK = clés unicast ; GTK = clés broadcast et multicast. Le message 3.
- **E6** : sur le serveur RADIUS et dans le supplicant ; jamais sur le WLC.
- **E7** : a) CWA ; b) LWA passthrough ; c) LWA avec base interne.
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**, ISE configuré.

```bash
python3 scripts/lab.py push  part06-wireless/ch20-wireless-auth solutions
python3 scripts/lab.py break part06-wireless/ch20-wireless-auth T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « `test aaa radius` sur WLC1 ne donne aucun résultat ; ISE ne voit rien arriver. » | ⭐ |
| **T2** | « WLC1 joint ISE (ping OK), mais les requêtes RADIUS restent sans réponse et ISE ne voit rien. » | ⭐⭐⭐ |
| **T3** | « Les terminaux du WLAN NETCORP-DEVICES (connectés à WLC1) demandent un identifiant au lieu de la clé. » | ⭐⭐ |
| **T4** | « Les invités n'ont plus à saisir d'identifiant : une simple page « Accepter » s'affiche. » | ⭐⭐ |
| **T5** | « WLC1 et WLC2 ne joignent plus ISE ; le reste du réseau fonctionne. » | ⭐⭐ |
| **T6** | « Sur WLC1, les requêtes RADIUS du WLAN 1 ne partent plus vers le serveur prévu. » | ⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : serveur RADIUS 1 désactivé sur WLC1. Correction : `config radius auth enable 1`.
- **T2** : une ACL sur R1 (e0/0.30 sortant) bloque UDP 1812. Correction : `no ip access-group FILTRE-SERVEURS out` sous l'interface (puis supprimer l'ACL).
- **T3** : le WLAN 2 de WLC1 est repassé en 802.1X. Correction : `psk enable` et `802.1x disable` (WLAN désactivé).
- **T4** : WLC2 (l'ancre) est passé en `web-passthrough` : la sécurité ne correspond plus à celle de WLC1. Correction : `config wlan security web-auth enable 3`.
- **T5** : le port d'ISE (SW1 e0/3) est dans le VLAN 31. Correction : `switchport access vlan 30`.
- **T6** : le WLAN 1 de WLC1 n'a plus de serveur propre et utilise les serveurs globaux. Correction : `config wlan radius_server auth add 1 1` (WLAN désactivé).
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part06-wireless/ch20-wireless-auth            # tout
python3 scripts/lab.py check part06-wireless/ch20-wireless-auth --level 1  # sans ISE
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 20` (20 questions, corrigé immédiat ; `--examen` pour le chrono). Sorties à savoir lire : [`lab/expected-outputs.md`](lab/expected-outputs.md).

1. Avantage et danger de l'authentification ouverte ?
2. Modes personnel et entreprise : différence ?
3. Pourquoi éviter WPA (TKIP) et les modes mixtes ?
4. Qu'apporte SAE ?
5. Les trois rôles 802.1X ?
6. Que transporte EAPOL, et entre qui ?
7. Les quatre messages de la poignée de main ?
8. Où choisit-on la méthode EAP ?
9. Les variantes de LWA ?
10. Qu'est-ce que la CWA ?

<details>
<summary>✅ Réponses</summary>

1. Simple pour les invités, mais sans authentification ni chiffrement.
2. Personnel : une clé partagée par tous ; entreprise : chaque utilisateur s'authentifie auprès d'un serveur RADIUS (802.1X).
3. TKIP est faible ; un WLAN n'est jamais plus sûr que la suite la plus faible activée.
4. Un échange de clé qui empêche l'attaque par dictionnaire hors ligne, et la confidentialité persistante.
5. Supplicant, authenticator, serveur d'authentification.
6. L'EAP (et les clés EAPOL-Key) entre le client et l'authenticator ; RADIUS le transporte jusqu'au serveur.
7. ANonce ; SNonce + MIC ; GTK + MIC ; MIC (confirmation).
8. Sur le serveur RADIUS et le client.
9. Base interne, base externe (RADIUS, LDAP), redirection externe, passthrough.
10. Central Web Authentication : portail et comptes sur ISE.
</details>

**Checklist** — je sais :

- [ ] expliquer ouvert, PSK, SAE et 802.1X ;
- [ ] configurer un serveur RADIUS et un WLAN 802.1X, puis tester avec `test aaa radius` ;
- [ ] configurer un WLAN WPA2-PSK ;
- [ ] configurer une WebAuth locale avec un compte invité sur l'ancre ;
- [ ] traduire une configuration 9800 (method list, parameter map) en AireOS.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 19 — Roaming and Location Services](../ch19-roaming-location/README.md)
- ➡️ [Chapitre 21 — Troubleshooting Wireless Connectivity](../ch21-wireless-troubleshooting/README.md)
- 🔗 802.1X et RADIUS côté filaire : chapitre 25 (*Secure Network Access Control*).
