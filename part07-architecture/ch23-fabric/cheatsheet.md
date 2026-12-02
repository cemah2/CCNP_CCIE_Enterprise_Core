# Cheatsheet — Chapitre 23 : Fabric Technologies

## SD-Access

Couches : physique · réseau (underlay L3 IS-IS + overlay) · contrôleur (Catalyst Center NCP/NDP + ISE) · gestion (Design, Policy, Provision, Assurance).
Plans : **contrôle LISP** (EID → RLOC, instance-id par VN) · **données VXLAN-GPO** (UDP 4789, VNI, Group Policy ID 16 bits = SGT) · **politique TrustSec** (SGT, SGACL).

| Rôle | Fonction |
|---|---|
| Control plane node | Map-Server / Map-Resolver |
| Edge node | xTR, passerelle anycast, authentification, enregistrement des EID |
| Border node | PxTR vers l'extérieur : interne, par défaut, interne + défaut |
| Intermediate node | underlay seulement |
| WLC de fabric | contrôle sans fil centralisé, données AP → edge en VXLAN |

VN = VRF + instance-id · host pool = sous-réseau + SVI anycast · scalable group = SGT.

```
router lisp
 locator-set RLOC
  IPv4-interface Loopback0 priority 10 weight 10
 service ipv4
  itr map-resolver 10.255.255.10
  itr
  etr map-server 10.255.255.10 key NETCORP-LISP
  etr
  use-petr 10.255.255.13            ! edges
  proxy-etr / proxy-itr <RLOC>      ! border
  map-server / map-resolver         ! control plane node
  encapsulation vxlan               ! données en VXLAN
 instance-id 4099
  service ipv4
   eid-table vrf CORP
   database-mapping 172.16.10.0/24 locator-set RLOC
 site NETCORP                       ! control plane node
  authentication-key NETCORP-LISP
  eid-record instance-id 4099 172.16.0.0/16 accept-more-specifics
show lisp site · show lisp instance-id 4099 ipv4 map-cache · show lisp instance-id 4099 ipv4 database
```
Ports LISP : contrôle UDP 4342, données UDP 4341.

## Catalyst SD-WAN

| Composant | Rôle |
|---|---|
| Validator (vBond) | authentification, NAT (STUN), orientation vers Controller et Manager |
| Manager (vManage) | GUI, modèles, politiques, logiciels, API |
| Controller (vSmart) | OMP : routes, TLOC, clés, politiques |
| Edge (cEdge IOS XE, vEdge) | IPsec + BFD entre sites, routage local |
| vAnalytics | analyses (option) |

TLOC = (system-ip, couleur, encapsulation) · `color … restrict` = tunnels seulement avec la même couleur · VPN 0 transport, VPN 512 gestion, VPN 1-511 service.
AAR (BFD : perte, latence, gigue) · Cloud OnRamp SaaS (meilleure sortie) / IaaS (fabric dans le cloud).

```
show control connections · show orchestrator connections               (contrôleurs)
show sdwan control connections · show sdwan omp peers · show sdwan omp tlocs
show sdwan omp routes vpn 10 · show sdwan bfd sessions · show sdwan certificate serial  (cEdge)
request platform software sdwan root-cert-chain install bootflash:ROOTCA.pem
request platform software sdwan vedge_cloud activate chassis-number <C8K-…> token <token>
```
