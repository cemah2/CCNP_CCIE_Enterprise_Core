# Chapitre 11 — Sorties de référence annotées

État : `lab/solutions/` (eBGP R1-R2 et R4-R5, maillage iBGP du FAI, agrégats IPv4 et IPv6 `summary-only` sur R1, MP-BGP IPv6 R1-R2).

---

## 1. `show bgp ipv4 unicast summary` — R2

```
BGP router identifier 10.255.255.2, local AS number 64501
BGP table version is 14, main routing table version 14
6 network entries using 1488 bytes of memory
...
Neighbor        V           AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd
10.1.2.1        4        65001     142     139       14    0    0 02:01:33        1        ► un NOMBRE = Established ; 1 préfixe reçu (l'agrégat /16)
10.2.3.3        4        64501     140     141       14    0    0 02:00:10        0        ► iBGP (même AS) : 0 préfixe reçu de R3 (il ne ré-annonce pas les routes iBGP)
10.3.4.4        4        64501     141     142       14    0    0 01:59:58        2        ► 2 préfixes de R5 via R4
```

► États possibles dans la dernière colonne : `Idle`, `Idle (Admin)`, `Connect`, `Active`, `OpenSent`, `OpenConfirm`, ou un nombre. **Active** ne veut pas dire « ça marche » : c'est « j'essaie d'ouvrir TCP » (Lab 2.7). `V 4` = version BGP, `TblVer` = version de table (doit être identique partout en régime stable), `InQ/OutQ` à 0.

## 2. `show tcp brief` — R1 (qui a initié ?)

```
TCB       Local Address               Foreign Address             (state)
7F3A2B10  10.1.2.1.179                10.1.2.2.33521              ESTAB         ► R1 écoute sur 179 : c'est R2 (port éphémère 33521) qui a OUVERT la connexion
```

► Les deux routeurs tentent d'ouvrir ; la collision est résolue en faveur du **RID le plus élevé**. Celui qui a le port 179 en local est le serveur de cette session.

## 3. `show bgp ipv4 unicast neighbors 10.1.2.2` — R1 (extrait)

```
BGP neighbor is 10.1.2.2,  remote AS 64501, external link                ► external = eBGP
  BGP version 4, remote router ID 10.255.255.2
  BGP state = Established, up for 02:01:33
  Last read 00:00:12, last write 00:00:40, hold time is 180, keepalive interval is 60 seconds   ► négociés : plus petit hold time des deux OPEN
  Neighbor sessions:
    1 active, is not multisession capable (disabled)
  Neighbor capabilities:
    Route refresh: advertised and received(new)                          ► RFC 2918 : clear … soft in sans copie locale
    Four-octets ASN Capability: advertised and received
    Address family IPv4 Unicast: advertised and received                 ► la famille activée (activate)
    Enhanced Refresh Capability: advertised and received
  Message statistics:
                                 Sent       Rcvd
    Opens:                          1          1
    Notifications:                  0          0                         ► > 0 = sessions coupées sur erreur (ticket T1)
    Updates:                        6          3
    Keepalives:                   131        131
  ...
  For address family: IPv4 Unicast
  ...
  1 accepted prefixes
  ...
  Connection state is ESTAB, I/O status: 1, unread input bytes: 0
Local host: 10.1.2.1, Local port: 179                                   ► TCP : notre côté
Foreign host: 10.1.2.2, Foreign port: 33521
...
Datagrams (max data segment is 1460 bytes):
...
External BGP neighbor may be up to 1 hop away.                           ► TTL eBGP par défaut : 1 → Lab 2.6 (ebgp-multihop)
```

## 4. `show bgp ipv4 unicast` — R5 (« Internet »)

```
BGP table version is 9, local router ID is 10.255.255.5
Status codes: s suppressed, d damped, h history, * valid, > best, i - internal, ...
Origin codes: i - IGP, e - EGP, ? - incomplete

     Network          Next Hop            Metric LocPrf Weight Path
 *>  172.16.0.0       10.4.5.4                               0 64501 65001 i      ► l'agrégat de R1 ; Path lu de GAUCHE (voisin direct) à DROITE (origine 65001)
 *>  192.0.2.0        0.0.0.0                  0         32768 i                  ► local (network sans mask : masque classful /24 déduit)
 *>  198.51.100.0     0.0.0.0                  0         32768 i                  ► local : next-hop 0.0.0.0, weight 32768, origine i
 *>  203.0.113.0      0.0.0.0                  0         32768 ?                  ► ? = redistribute connected (Lab 2.4) : origine incomplete
```

► `*` valide, `>` meilleur, `i` en 3e colonne = appris en iBGP (ici absent : R5 n'a que de l'eBGP). Avant le `summary-only`, R5 voyait aussi les trois /24 avec le même AS_PATH.

## 5. `show bgp ipv4 unicast 172.16.0.0/16` — R5 (atomic aggregate)

```
BGP routing table entry for 172.16.0.0/16, version 9
Paths: (1 available, best #1, table default)
  Advertised to update-groups:
     1
  Refresh Epoch 1
  64501 65001, (aggregated by 65001 10.255.255.1)                       ► AGGREGATOR : AS et RID du routeur qui a agrégé
    10.4.5.4 from 10.4.5.4 (10.255.255.4)                               ► next-hop (R4, eBGP : réécrit à chaque saut eBGP)
      Origin IGP, metric 0, localpref 100, valid, external, atomic-aggregate, best    ► ATOMIC_AGGREGATE : de l'information de chemin a pu être perdue
      rx pathid: 0, tx pathid: 0x0
```

## 6. `show bgp ipv4 unicast` — R1 avec `aggregate-address … summary-only`

```
     Network          Next Hop            Metric LocPrf Weight Path
 *>  172.16.0.0/16    0.0.0.0                            32768 i                  ► l'agrégat, local
 s>  172.16.10.0/24   0.0.0.0                  0         32768 i                  ► s = SUPPRESSED : toujours dans la table, plus annoncé
 s>  172.16.20.0/24   0.0.0.0                  0         32768 i
 s>  172.16.30.0/24   0.0.0.0                  0         32768 i
 *>  198.51.100.0     10.1.2.2                               0 64501 64502 i
 *>  203.0.113.0      10.1.2.2                               0 64501 64502 ?
```

`show ip route 172.16.0.0 255.255.0.0` sur R1 : `B 172.16.0.0/16 [200/0] via 0.0.0.0, Null0` — route de rejet de l'agrégat, AD **200** (BGP local, traité comme iBGP).

## 7. Lab 2.2 — AS_SET vu de R5 (`show bgp ipv4 unicast 172.16.0.0/12`)

```
  64501 {65001}, (aggregated by 64501 10.255.255.2)                     ► {65001} = AS_SET : ensemble NON ordonné des AS des composants
    10.4.5.4 from 10.4.5.4 (10.255.255.4)
      Origin IGP, metric 0, localpref 100, valid, external, best          ► plus d'atomic-aggregate : l'information de chemin est conservée
```

► Sans `as-set`, le Path était `64501` seul : si R1 recevait ce /12, il ne verrait pas son propre AS et pourrait l'accepter (boucle possible). Avec `as-set`, R1 **refuse** le /12 (son AS 65001 apparaît dans le chemin) : `show bgp ipv4 unicast neighbors 10.1.2.2 advertised-routes` sur R2 le montre pourtant annoncé.

## 8. `show bgp ipv6 unicast` — R2 (MP-BGP)

```
     Network          Next Hop            Metric LocPrf Weight Path
 *>  2001:DB8:16::/48 2001:DB8:1:2::1                         0 65001 i           ► l'agrégat IPv6 de R1
 *>  2001:DB8:ABCD::/48
                       ::                        0         32768 i                ► local : next-hop ::
 *>  2001:DB8:FFFF::2/128
                       ::                        0         32768 i
```

`show ipv6 route bgp` : `B 2001:DB8:16::/48 [20/0] via FE80::1, Ethernet0/0` — dans la RIB, le next-hop est la **link-local** transportée dans MP_REACH_NLRI (W4), pas l'adresse globale de la session.

## 9. Lab 2.6 — session entre loopbacks sans `ebgp-multihop` (R1)

```
R1# show bgp ipv4 unicast summary | include 10.255.255.2
10.255.255.2    4        64501       0       0        1    0    0 00:03:12 Active           ► TCP n'aboutit pas

R1# debug ip bgp
BGP: 10.255.255.2 open active, local address 10.255.255.1
BGP: 10.255.255.2 open failed: Connection timed out; remote host not responding      ► TTL 1 expiré sur R2 avant d'atteindre l'application (ou SYN silencieusement jeté)
BGP: 10.255.255.2 Active open failed - update-source Loopback0 is not reachable… (selon l'image)

R1# show bgp ipv4 unicast neighbors 10.255.255.2 | include External|hops
External BGP neighbor may be up to 1 hop away.                                      ► la cause : 1 saut autorisé, il en faut 2
```

Après `ebgp-multihop 2` des deux côtés : `External BGP neighbor may be up to 2 hops away.` et la session passe `Established`. Dans `show bgp ipv4 unicast 198.51.100.0`, les deux chemins ont le même AS_PATH, MED, origine, et c'est le **dernier critère** qui tranche (adresse de voisin la plus basse : 10.1.2.2 < 10.255.255.2).

## 10. Journal : NOTIFICATION (ticket T1 / Lab 2.7 c)

```
%BGP-3-NOTIFICATION: sent to neighbor 10.1.2.1 2/2 (peer in wrong AS) 2 bytes FD35          ► code 2 = OPEN Message Error, sous-code 2 = Bad Peer AS
%BGP-5-NBR_RESET: Neighbor 10.1.2.1 reset (BGP Notification sent)
%BGP-5-ADJCHANGE: neighbor 10.1.2.1 Down BGP Notification sent
%BGP_SESSION-5-ADJCHANGE: neighbor 10.1.2.1 IPv4 Unicast topology base removed from session  BGP Notification sent
```

► Autres codes utiles : `6/2 Administrative Shutdown` (neighbor shutdown), `4 Hold Timer Expired` (plus de keepalive), `3 UPDATE Message Error`. Une NOTIFICATION prouve que TCP **fonctionne** ; un état Active prouve le contraire.
