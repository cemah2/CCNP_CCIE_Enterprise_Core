# Cheatsheet — Chapitre 16 : Overlay Tunnels

## GRE

```
interface Tunnel12
 ip address 172.31.12.1 255.255.255.0
 ip mtu 1400                 ! GRE ajoute ≥ 24 octets (plus pour IPsec)
 bandwidth 10000             ! pour les IGP et la QoS
 keepalive 5 3               ! défaut : 10 s, 3 essais
 tunnel source Ethernet0/0   ! ou une loopback
 tunnel destination 100.64.2.2
 tunnel ttl 255              ! TTL externe (défaut 255)
```

- Up/up dès qu'une route mène à la destination (sans keepalive).
- Le TTL d'origine ne baisse que de 1 dans le tunnel : traceroute = 1 saut.
- **Routage récursif** (`%TUN-5-RECURDOWN`) : destination apprise par le tunnel → ne jamais annoncer l'underlay dans l'IGP de l'overlay.

## IPsec

| Élément | Valeurs |
|---|---|
| AH (51) | intégrité + authentification, pas de chiffrement, pas de NAT |
| ESP (50) | chiffrement + intégrité + anti-rejeu, NAT-T |
| Modes | transport (charge utile) · tunnel (paquet entier + nouvel en-tête) |
| À éviter | DES, 3DES, MD5, DH 1/2/5 (refusés par défaut depuis IOS XE 17.11.1) |
| IKE / ISAKMP | UDP 500 |
| IKEv1 | phase 1 main (6) ou aggressive (3) → SA ISAKMP bidirectionnelle ; phase 2 quick (3) → 2 SA IPsec ; durée IKE par défaut 24 h |
| IKEv2 | IKE_SA_INIT + IKE_AUTH = 4 messages ; CREATE_CHILD_SA = 2 ; EAP, anti-DoS, authentification asymétrique ; incompatible avec IKEv1 |

```
crypto isakmp policy 10
 encryption aes 256
 hash sha256
 authentication pre-share
 group 14
crypto isakmp key NETCORP-VPN address 100.64.2.2
crypto ipsec transform-set TS-TRANSPORT esp-aes 256 esp-sha256-hmac
 mode transport
crypto ipsec profile PROF-GRE
 set transform-set TS-TRANSPORT
interface Tunnel12
 tunnel protection ipsec profile PROF-GRE        ! GRE over IPsec
!
interface Tunnel14                                  ! VTI
 tunnel mode ipsec ipv4
 tunnel protection ipsec profile PROF-VTI          ! transform set en mode tunnel
!
! Variante crypto map (interface physique)
ip access-list extended GRE-VPN
 permit gre host 100.64.2.2 host 100.64.1.1
crypto map VPN 10 ipsec-isakmp
 match address GRE-VPN
 set peer 100.64.1.1
 set transform-set TS-TRANSPORT
interface Ethernet0/0
 crypto map VPN
```

Vérification : `show crypto isakmp sa` (QM_IDLE) · `show crypto ipsec sa [peer X]` (#pkts encaps/decaps, SPI, mode) · `show crypto session` · `clear crypto session`.

## Solutions VPN

Site à site IPsec (multi-constructeur) · DMVPN (mGRE + IPsec + NHRP, agence-agence à la demande) · GET VPN (sans tunnel, WAN privé, garde multicast et QoS) · FlexVPN (IKEv2 unifié) · accès distant.

## LISP

| Terme | Sens |
|---|---|
| EID / RLOC | identité de l'hôte / adresse du routeur de site |
| ITR / ETR / xTR | encapsule en sortie / désencapsule en entrée / les deux |
| MS / MR | base EID→RLOC (Map-Register) / reçoit les Map-Request |
| PITR / PETR | entrée depuis / sortie vers les sites non LISP |
| Ports | données UDP 4341 · contrôle UDP 4342 |
| Instance ID | 24 bits, segmentation (VRF) |

## VXLAN

MAC dans IP/UDP · VNI 24 bits (16 M) · UDP 4789 (8472 anciens Linux) · VTEP (interfaces locales + interface IP) · plans de contrôle : multicast, unicast statique, MP-BGP EVPN, LISP.
