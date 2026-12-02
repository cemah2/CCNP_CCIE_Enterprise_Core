# Chapitre 23 — Sorties de référence annotées (lab A : SD-Access reconstruit)

État : `lab/solutions/` (underlay IS-IS, CP1 Map-Server/Map-Resolver, EDGE1/EDGE2 xTR pour CORP et GUEST, BORDER1 PxTR, encapsulation VXLAN si l'image l'accepte). Pour le lab B (SD-WAN), voir [`../sdwan/README.md`](../sdwan/README.md).

---

## 1. `show isis neighbors` — INT1 (underlay)

```
Tag null:
System Id       Type Interface     IP Address      State Holdtime Circuit Id
CP1             L2   Et0/0         10.10.20.10     UP    27       INT1.01            ► l'underlay ne connaît que des RLOC (loopbacks /32) et des liens
BORDER1         L2   Et0/1         10.13.20.13     UP    29       INT1.02
EDGE1           L2   Et0/2         10.11.20.11     UP    24       INT1.03
EDGE2           L2   Et0/3         10.12.20.12     UP    26       INT1.04
```

► `show ip route isis` sur INT1 : uniquement des /32 (10.255.255.x) et des /24 de liens. **Aucun** 172.16.x : les EID vivent dans l'overlay. Catalyst Center automatise exactement cela (LAN Automation : IS-IS, /32 par nœud, MTU 9100).

## 2. `show lisp site` — CP1 (control plane node)

```
LISP Site Registration Information
* = Some locators are down or unreachable
# = Some registrations are sourced by reliable transport

Site Name      Last      Up     Who Last             Inst     EID Prefix
               Register         Registered           ID
NETCORP        never     no     --                   4099     172.16.0.0/16              ► le préfixe « accept-more-specifics » configuré : jamais enregistré lui-même
               00:00:41  yes#   10.255.255.11        4099     172.16.10.0/24             ► EDGE1 a enregistré son host pool CORP (RLOC 10.255.255.11)
               00:00:37  yes#   10.255.255.12        4099     172.16.11.0/24             ► EDGE2
               never     no     --                   4100     172.16.0.0/16
               00:00:52  yes#   10.255.255.12        4100     172.16.40.0/24             ► le VN GUEST : instance-id 4100, même edge, autre table
```

► Instance-id = VN (VRF) ; dans SD-Access, Catalyst Center attribue 4097, 4098… `show lisp site 172.16.10.0/24 instance-id 4099` détaille le RLOC, la priorité/poids et la clé.

## 3. `show lisp instance-id 4099 ipv4 map-cache` — EDGE1 (après un ping PC1 → PC2)

```
LISP IPv4 Mapping Cache for EID-table vrf CORP (IID 4099), 3 entries

0.0.0.0/0, uptime: 01:02:11, expires: never, via static-send-map-request           ► tout ce qui n'est pas connu déclenche un Map-Request
  Negative cache entry, action: send-map-request
172.16.11.0/24, uptime: 00:00:12, expires: 23:59:47, via map-reply, complete       ► appris par Map-Reply : EID → RLOC
  Locator        Uptime    State      Pri/Wgt     Encap-IID
  10.255.255.12  00:00:12  up          10/10        -                               ► le RLOC d'EDGE2 : c'est là que VXLAN enverra les trames
198.51.100.0/24, uptime: 00:04:30, expires: 00:10:30, via map-reply, forward-native  ► hors fabric : « forward-native » → envoyé au PETR (use-petr)
  Encapsulating to proxy ETR
```

► Séquence (W1) : PC1 → EDGE1 (ITR) : cache miss → Map-Request vers le Map-Resolver (CP1) → CP1 transmet à l'ETR enregistré (EDGE2) → EDGE2 répond Map-Reply directement à EDGE1 → EDGE1 encapsule vers 10.255.255.12. Deuxième paquet : plus de signalisation.

## 4. `show lisp instance-id 4099 ipv4 database` — EDGE1

```
LISP ETR IPv4 Mapping Database for EID-table vrf CORP (IID 4099), LSBs: 0x1
Entries total 1, no-route 0, inactive 0

172.16.10.0/24, locator-set RLOC
  Locator        Pri/Wgt  Source     State
  10.255.255.11   10/10   cfg-intf   site-self, reachable                            ► ce que cet edge annonce au Map-Server (database-mapping)
```

## 5. `show lisp instance-id 4099 ipv4` — EDGE1 (extrait : rôle et encapsulation)

```
  Instance ID:                              4099
  Router-lisp ID:                           0
  Locator table:                            default
  EID table:                                vrf CORP                                 ► VN = VRF
  Ingress Tunnel Router (ITR):              enabled
  Egress Tunnel Router (ETR):               enabled                                  ► xTR = ITR + ETR
  Proxy-ITR Router (PITR):                  disabled
  Proxy-ETR Router (PETR):                  enabled RLOCs: 10.255.255.13             ► use-petr : le border par défaut
  ...
  ITR Map-Resolver(s):                      10.255.255.10
  ETR Map-Server(s):                        10.255.255.10 (00:00:41)
  ...
  Encapsulation type:                       vxlan                                    ► Lab 2.3 ; « lisp » (UDP 4341) sinon
```

Sur BORDER1 : `Proxy-ITR Router (PITR): enabled` et `Proxy-ETR Router (PETR): enabled` — le border est PxTR : il **attire** le trafic extérieur vers les EID (PITR, grâce à `map-cache 172.16.0.0/16 map-request` et au routage de 172.16.0.0/16 vers lui côté EXT1) et **sort** le trafic de la fabric (PETR).

## 6. Journal / capture (W2, W3) : LISP puis VXLAN

```
W2 (avant le Lab 2.3) : UDP 4341
  IP 10.255.255.11 → 10.255.255.12 | UDP src 4341? dst 4341 | LISP header (Instance ID 4099) | IP 172.16.10.11 → 172.16.11.11 | ICMP
W3 (après) : UDP 4789
  IP 10.255.255.11 → 10.255.255.12 | UDP dst 4789 | VXLAN header (VNI 4099, flags I) | Ethernet | IP 172.16.10.11 → 172.16.11.11 | ICMP   ► VXLAN transporte la TRAME (MAC-in-UDP)
```

► SD-Access utilise VXLAN-GPO : le champ *Group Policy ID* porte le **SGT** (TrustSec) ; le VNI porte le VN. LISP reste le plan de contrôle (UDP 4342) dans les deux cas.

## 7. Segmentation entre VN (Lab 2.2)

```
PC3# ping 172.16.10.11
.....
Success rate is 0 percent (0/5)
```

```
EDGE2# show lisp instance-id 4100 ipv4 map-cache 172.16.10.11
LISP IPv4 Mapping Cache for EID-table vrf GUEST (IID 4100), 2 entries
172.16.10.0/24, uptime: 00:00:08, expires: 00:00:52, via map-reply, unknown-eid-forward   ► le Map-Server ne connaît PAS 172.16.10.0/24 dans l'instance 4100
  Negative cache entry, action: send-map-request / forward-native
```

► C'est le **plan de contrôle** qui sépare les VN : une requête dans l'instance 4100 ne trouve jamais un EID enregistré dans l'instance 4099. Le plan de données suit (pas de RLOC à joindre). Dans SD-Access, la communication inter-VN passe par un **fusion router** derrière le border.

## 8. Lab B — `show control connections` (Controller) et `show omp peers` (cEdge), extraits

```
vsmart# show control connections
PEER    PEER PEER            SITE  DOMAIN PEER            PRIV  PEER            PUB
TYPE    PROT SYSTEM IP       ID    ID     PRIVATE IP      PORT  PUBLIC IP       PORT  ...  STATE  UPTIME
vbond   dtls 0.0.0.0         0     0      10.0.0.2        12346 10.0.0.2        12346      up     0:02:11:40     ► Validator (vBond) : le point d'entrée
vmanage dtls 10.255.0.1      100   0      10.0.0.1        12346 10.0.0.1        12346      up     0:02:10:55     ► Manager (vManage)
vedge   dtls 10.255.0.11     111   1      10.1.1.11       12366 10.1.1.11       12366      up     0:01:58:03     ► cEdge CE1 : canal DTLS de contrôle
```

```
CE1# show sdwan omp peers
PEER             TYPE    DOMAIN  OVERLAY  SITE   REGION  STATE  UPTIME        R/I/S
10.255.0.3       vsmart  1       1        100    None    up     0:01:57:40    4/2/2        ► OMP : le « BGP » de l'overlay, uniquement avec le Controller (vSmart)
```

► Plans : **contrôle** = DTLS/TLS vers Validator (découverte, UDP 12346), Manager (gestion), Controller (OMP : routes, TLOC, politiques) ; **données** = IPsec entre edges (clés distribuées par OMP, pas d'IKE), BFD dans chaque tunnel pour mesurer perte/latence/gigue (Application-Aware Routing). Les contrôleurs ne voient jamais le trafic utilisateur.
