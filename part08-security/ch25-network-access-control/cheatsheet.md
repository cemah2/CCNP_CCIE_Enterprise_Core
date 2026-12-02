# Cheatsheet — Chapitre 25 : Secure Network Access Control

## Défense et produits

Avant (contrôle d'accès, pare-feu, segmentation) · pendant (IPS, filtrage web et DNS) · après (analyse rétrospective, analyse de flux).

Talos (renseignement) · Secure Malware Analytics / Threat Grid (bac à sable) · Secure Endpoint / AMP (terminaux, rétrospectif) · Secure Client / AnyConnect (VPN, posture, supplicant) · Umbrella (DNS, proxy cloud) · Secure Web Appliance / WSA · Secure Email / ESA · Secure IPS / NGIPS · Secure Firewall / NGFW · FMC (gestion) · Secure Network Analytics / Stealthwatch (flux) · Secure Cloud Analytics · ISE (identité, profilage, posture, invités, TrustSec, TACACS+).

## 802.1X et EAP

Supplicant —EAPOL— authenticator —RADIUS— serveur. Port non autorisé = EAPOL seulement.

| EAP | Certificats | Note |
|---|---|---|
| MD5 | aucun | pas mutuel, déconseillé |
| TLS | client + serveur | le plus sûr |
| PEAP | serveur | interne : MSCHAPv2, GTC, TLS |
| FAST | PAC | tunnel sans certificat obligatoire |
| TTLS | serveur | tunnel TLS |
| Chaining (FASTv2, TEAP) | — | machine + utilisateur |

MAB (MAC = identifiant) · LWA (portail sur le switch) · CWA (MAB → redirection ISE → CoA) · FlexAuth (`order` / `priority`) · IBNS 2.0 (`policy-map type control subscriber`).

## Switch (Catalyst)

```
aaa new-model
radius server ISE1
 address ipv4 172.16.30.10 auth-port 1812 acct-port 1813
 key <secret>
aaa group server radius ISE-RADIUS
 server name ISE1
 ip radius source-interface Vlan99
aaa authentication dot1x default group ISE-RADIUS
aaa authorization network default group ISE-RADIUS      ! VLAN / ACL renvoyés par ISE
aaa accounting dot1x default start-stop group ISE-RADIUS
aaa server radius dynamic-author                         ! CoA (UDP 1700)
 client 172.16.30.10 server-key <secret>
dot1x system-auth-control
interface Gi1/0/1
 authentication order dot1x mab
 authentication priority dot1x mab
 authentication port-control auto
 mab
 dot1x pae authenticator
 dot1x timeout tx-period 10
show access-session [interface Gi1/0/1 details] · show aaa servers · test aaa group ISE-RADIUS <u> <p> new-code
authentication display new-style        ! conversion en IBNS 2.0
```

## Supplicant IOS

```
eap profile EAP-MD5 / method md5
dot1x credentials BOB / username bob / password 0 <mdp>
interface e0/0 / dot1x pae supplicant / dot1x credentials BOB / dot1x supplicant eap profile EAP-MD5
```

## TrustSec et MACsec

TrustSec : classification (SGT par ISE ou statique) → propagation (en ligne CMD ou SXP TCP 64999) → application (SGACL à la sortie). MACsec 802.1AE : chiffrement saut par saut, clés MKA ; descendant (terminal) ou montant (switch ↔ switch).

EVE-NG : `echo 8 > /sys/class/net/<pont>/bridge/group_fwd_mask` pour laisser passer l'EAPOL.
