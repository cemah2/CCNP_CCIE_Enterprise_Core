# Chapitre 25 — Sorties de référence annotées

État : `lab/solutions/` (SW1 Catalyst 9000v authenticator, ISE serveur RADIUS, PC1 en EAP-MD5, WIN11 en PEAP, PRN1/CAM1 en MAB avec VLAN dynamiques).

---

## 1. `show aaa servers` — SW1 (extrait)

```
RADIUS: id 1, priority 1, host 172.16.30.10, auth-port 1812, acct-port 1813, hostname ISE1
     State: current UP, duration 3620s, previous duration 0s                        ► UP : le serveur répond ; DEAD après « radius-server deadtime » si plus de réponse
     Dead: total time 0s, count 0
     Platform State from SMD: current UP, duration 3620s, previous duration 0s
     SMD Platform Dead: total time 0s, count 0
     Authen: request 42, timeouts 0, failover 0, retransmission 0                   ► timeouts > 0 = clé différente, ACL, ou ISE qui ne connaît pas le NAD (adresse source !)
             Response: accept 31, reject 4, challenge 180                           ► challenge = les allers-retours EAP ; reject = mauvais mot de passe / politique
             Response: unexpected 0, server error 0, incorrect 0, time 12ms
     Author: request 0, timeouts 0, failover 0, retransmission 0
     Account: request 38, timeouts 0, failover 0, retransmission 0
     ...
     Source Interface: Vlan99                                                       ► ip radius source-interface Vlan99 : doit correspondre au « Network Device » déclaré dans ISE
```

► `test aaa group ISE-RADIUS bob NetCorpBob1 new-code` → `User successfully authenticated` valide clé + joignabilité + identité, sans aucun port.

## 2. `show access-session` — SW1

```
Interface                MAC Address    Method  Domain  Status Fg  Session ID
--------------------------------------------------------------------------------------------
Gi1/0/1                  aabb.cc00.0300 dot1x   DATA    Auth       AC106365000000120005F3A1      ► PC1 : 802.1X, domaine DATA, authentifié
Gi1/0/2                  0050.5600.1a2b dot1x   DATA    Auth       AC1063650000001300062B77      ► WIN11 : PEAP
Gi1/0/3                  aabb.cc00.0500 mab     DATA    Auth       AC106365000000140006A1C2      ► PRN1 : MAB (pas de supplicant)
Gi1/0/4                  aabb.cc00.0600 mab     DATA    Auth       AC1063650000001500071D09      ► CAM1 : MAB, inconnue d'ISE → VLAN invités
```

► Statuts possibles : `Auth`, `Unauth` (échec : accès refusé ou VLAN d'échec), `Running` (en cours). Méthode `dot1x` puis `mab` = l'ordre configuré (`authentication order dot1x mab`) ; le passage à MAB attend l'expiration des tentatives 802.1X (tx-period × max-reauth-req).

## 3. `show access-session interface GigabitEthernet1/0/3 details` — SW1 (MAB, VLAN dynamique)

```
            Interface:  GigabitEthernet1/0/3
               IIF-ID:  0x1A2B3C4D
          MAC Address:  aabb.cc00.0500
         IPv6 Address:  Unknown
         IPv4 Address:  172.16.30.21                                                ► DHCP dans le VLAN 30 : le VLAN renvoyé par ISE
            User-Name:  aa-bb-cc-00-05-00                                           ► en MAB, l'identité est la MAC (format selon la configuration ISE/NAD)
               Status:  Authorized
               Domain:  DATA
       Oper host mode:  single-host                                                 ► un seul hôte par port (multi-auth / multi-domain pour un téléphone + PC)
     Oper control dir:  both
      Session timeout:  N/A
    Common Session ID:  AC106365000000140006A1C2
      Acct Session ID:  0x00000010
               Handle:  0x9B000014
       Current Policy:  POLICY_Gi1/0/3                                              ► IBNS 2.0 : la policy-map type control subscriber générée

Local Policies:
        Service Template: DEFAULT_LINKSEC_POLICY_SHOULD_SECURE (priority 150)
      Security Policy:  Should Secure                                               ► MACsec « should secure » : actif seulement si le pair le supporte

Server Policies:
          Vlan Group:  Vlan: 30                                                     ► l'attribut RADIUS Tunnel-Private-Group-ID = 30 (W2)

Method status list:
       Method           State
       dot1x            Stopped                                                     ► 802.1X a expiré (pas de supplicant)…
       mab              Authc Success                                               ► … et MAB a réussi (MAC connue d'ISE, groupe PRINTERS)
```

► Pour CAM1 (Gi1/0/4) : `Vlan Group: Vlan: 40`, et côté ISE la règle « Inconnus MAB » (*Wired_MAB*) a répondu : le journal **Operations > RADIUS > Live Logs** montre l'*Authorization Profile* appliqué, c'est la commande décisive côté serveur.

## 4. `show dot1x interface GigabitEthernet1/0/1 details` — SW1

```
Dot1x Info for GigabitEthernet1/0/1
-----------------------------------
PAE                       = AUTHENTICATOR                                           ► le rôle du switch (le PC est SUPPLICANT, ISE l'AUTHENTICATION SERVER)
QuietPeriod               = 60
ServerTimeout             = 0
SuppTimeout               = 30
ReAuthMax                 = 2
MaxReq                    = 2
TxPeriod                  = 10                                                      ► dot1x timeout tx-period 10 : délai entre deux Request/Identity ; détermine le temps avant MAB
```

► Temps avant MAB ≈ TxPeriod × (MaxReq + 1) = 10 × 3 = 30 s (le défaut 30 × 3 = 90 s). Réduire tx-period accélère MAB mais peut faire manquer un supplicant lent (Lab 2.1, étape 3).

## 5. `show running-config interface GigabitEthernet1/0/1` après `authentication display new-style` — SW1

```
interface GigabitEthernet1/0/1
 switchport access vlan 10
 switchport mode access
 access-session host-mode single-host
 access-session port-control auto                                                   ► la syntaxe IBNS 2.0 : « access-session » remplace « authentication »
 mab
 dot1x pae authenticator
 dot1x timeout tx-period 10
 service-policy type control subscriber POLICY_Gi1/0/1                              ► toute la logique (ordre, priorité, échecs) vit dans une policy-map
```

► `show policy-map type control subscriber POLICY_Gi1/0/1` décrit les événements (session-started, authentication-failure, agent-not-found…) et les actions (authenticate using dot1x priority 10, authenticate using mab priority 20). FlexAuth = cette flexibilité (ordre, repli, VLAN critique si ISE est injoignable).

## 6. Attributs RADIUS vus dans Wireshark (W2, W3)

```
Access-Request (SW1 → ISE, UDP 1812)
  User-Name: bob                                   ► en MAB : User-Name = la MAC, Service-Type = Call-Check (10)
  NAS-IP-Address: 172.16.99.101                    ► le NAD tel qu'ISE doit le connaître
  NAS-Port-Id: GigabitEthernet1/0/1
  Called-Station-Id: <MAC du port> ; Calling-Station-Id: <MAC du poste>
  EAP-Message: Response, Identity                  ► l'EAP est transporté dans RADIUS (le switch ne le lit pas)
Access-Challenge (ISE → SW1) : EAP-Message Request MD5-Challenge (ou PEAP/TLS pour WIN11)
Access-Accept (ISE → SW1)
  Tunnel-Type (64) = VLAN (13)                     ► les trois attributs du VLAN dynamique
  Tunnel-Medium-Type (65) = IEEE-802 (6)
  Tunnel-Private-Group-Id (81) = 10
  EAP-Message: Success
```

## 7. CoA (Lab 2.3) — journal SW1 et capture W4

```
%SESSION_MGR-5-COA_REQUEST: Session reauthenticate request from 172.16.30.10 (Common Session ID AC1063650000001500071D09)
%MAB-5-SUCCESS: Authentication successful for client (aabb.cc00.0600) on Interface Gi1/0/4 AuditSessionID …
```

► Le CoA-Request arrive sur **UDP 1700** (`aaa server radius dynamic-author`, même clé) ; sans cette ligne, SW1 répond CoA-NAK et CAM1 reste dans le VLAN 40 jusqu'à la prochaine réauthentification. `show access-session interface Gi1/0/4 details` passe alors à `Vlan: 30` sans toucher au câble.

## 8. Journal : échecs classiques

```
%DOT1X-5-FAIL: Authentication failed for client (aabb.cc00.0300) on Interface Gi1/0/1 AuditSessionID …   ► mot de passe ou méthode EAP refusée (ticket T1)
%RADIUS-4-RADIUS_DEAD: RADIUS server 172.16.30.10:1812,1813 is not responding.                           ► clé différente côté ISE, ou NAD inconnu (adresse source) (ticket T2)
%MAB-5-FAIL: Authentication failed for client (aabb.cc00.0500) on Interface Gi1/0/3                       ► MAC inconnue sans règle « Continue » (ticket T3)
```

► Côté ISE, **Operations > RADIUS > Live Logs** donne la raison exacte (*5400 Authentication failed*, *22056 Subject not found*, *11036 Message-Authenticator mismatch* = clé). C'est la seconde commande décisive de ce chapitre.
