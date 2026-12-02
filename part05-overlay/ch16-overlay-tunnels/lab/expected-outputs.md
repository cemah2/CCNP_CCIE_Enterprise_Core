# Chapitre 16 — Sorties de référence annotées

État : `lab/solutions/` (Tunnel12 GRE over IPsec en mode transport vers l'agence 1, Tunnel14 VTI IPsec vers l'agence 2, OSPF dans les tunnels, IKEv1 pré-partagé).

---

## 1. `show interfaces Tunnel12` — R1 (extrait)

```
Tunnel12 is up, line protocol is up                                                 ► up/up même si le pair n'existe pas… sauf avec keepalive (Lab 1.2)
  Hardware is Tunnel
  Description: Overlay vers 100.64.2.2
  Internet address is 172.31.12.1/24
  MTU 17916 bytes, BW 100 Kbit/sec, DLY 50000 usec,                                 ► BW 100 kb/s par défaut : OSPF lui donne un coût élevé (1000 avec la référence par défaut)
     reliability 255/255, txload 1/255, rxload 1/255
  Encapsulation TUNNEL, loopback not set
  Keepalive set (5 sec), retries 3                                                  ► keepalive GRE : 3 × 5 s sans réponse → line protocol down
  Tunnel linestate evaluation up
  Tunnel source 100.64.1.1 (Ethernet0/0), destination 100.64.2.2                    ► les adresses UNDERLAY (publiques)
   Tunnel Subblocks:
      src-track:
         Tunnel12 source tracking subblock associated with Ethernet0/0
          Set of tunnels with source Ethernet0/0, 2 members (includes iterators), on interface <OK>
  Tunnel protocol/transport GRE/IP                                                  ► GRE/IP = GRE ; IPSEC/IP = VTI (Tunnel14)
    Key disabled, sequencing disabled
    Checksumming of packets disabled
  Tunnel TTL 255, Fast tunneling enabled
  Tunnel transport MTU 1476 bytes                                                   ► 1500 − 24 (20 IP + 4 GRE) ; avec IPsec, l'overhead monte, d'où ip mtu 1400
  Tunnel transmit bandwidth 8000 (kbps)
  Tunnel receive bandwidth 8000 (kbps)
  Tunnel protection via IPSec (profile "PROF-GRE")                                  ► la ligne qui dit « chiffré »
```

► `show ip interface Tunnel12 | include MTU` → `MTU is 1400 bytes` : la MTU IP configurée, utilisée par OSPF (doit être identique des deux côtés) et par la fragmentation **avant** encapsulation (Lab 1.5).

## 2. `traceroute 172.17.10.1 source Loopback1` — R1 (Lab 1.3)

```
  1 172.31.12.2 2 msec 1 msec 1 msec                                                ► UN seul saut : R3 (l'underlay) est invisible, le TTL interne n'est décrémenté qu'à la sortie du tunnel
```

► Dans la capture W1, le paquet interne garde son TTL ; c'est l'en-tête externe (TTL 255) que R3 décrémente.

## 3. Journal du Lab 1.4 (routage récursif)

```
%TUN-5-RECURDOWN: Tunnel12 temporarily disabled due to recursive routing            ► la destination du tunnel (100.64.2.2) est apprise… PAR le tunnel
%LINEPROTO-5-UPDOWN: Line protocol on Interface Tunnel12, changed state to down
%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on Tunnel12 from FULL to DOWN, Neighbor Down: Interface down or detached
%LINEPROTO-5-UPDOWN: Line protocol on Interface Tunnel12, changed state to up       ► le tunnel remonte (plus de route via lui), OSPF reconverge, la route revient… et ça recommence
```

► Boucle : OSPF annonce 100.64.2.0/30 (coût 10 par le tunnel contre la statique par défaut), R1 route alors les paquets GRE vers 100.64.2.2 **dans** le tunnel, qui s'effondre. Règle : l'underlay (adresses publiques, route par défaut) et l'overlay (IGP dans le tunnel) ne se mélangent jamais ; l'IGP ne tourne que sur le LAN et le tunnel.

## 4. `ping … size 1401 df-bit` — R1 (Lab 1.5)

```
R1# ping 172.17.10.1 source Loopback1 size 1400 df-bit
!!!!!                                                                               ► 1400 octets passent
R1# ping 172.17.10.1 source Loopback1 size 1401 df-bit
M.M.M                                                                               ► M = « could not fragment » : le routeur refuse (DF) et renvoie ICMP type 3 code 4 avec la MTU du tunnel
```

► Sans `ip mtu 1400`, un paquet de 1 500 octets serait accepté puis **fragmenté après encapsulation** (1 524 > 1 500 sur le lien) : deux fragments à réassembler par le pair, et un PMTUD aveugle pour l'hôte.

## 5. `show crypto isakmp sa` — R1 (IKEv1, Lab 2.1)

```
IPv4 Crypto ISAKMP SA
dst             src             state          conn-id status
100.64.2.2      100.64.1.1      QM_IDLE           1001 ACTIVE                       ► QM_IDLE = phase 1 terminée (main mode), prêt pour les quick modes
100.64.4.4      100.64.1.1      QM_IDLE           1002 ACTIVE
```

► États transitoires de dépannage : `MM_NO_STATE` (aucune réponse : filtrage UDP 500, mauvaise adresse de pair), `MM_KEY_EXCH` (politique acceptée, clé pré-partagée différente → ticket T3), puis `QM_IDLE`. `debug crypto isakmp` donne la raison exacte (`no policy match`, `pre-shared key mismatch`).

## 6. `show crypto ipsec sa peer 100.64.2.2` — R1 (extrait)

```
interface: Tunnel12
    Crypto map tag: Tunnel12-head-0, local addr 100.64.1.1                          ► le profil génère une crypto map « head » implicite

   protected vrf: (none)
   local  ident (addr/mask/prot/port): (100.64.1.1/255.255.255.255/47/0)            ► le trafic protégé = le GRE (proto 47) entre les deux adresses publiques
   remote ident (addr/mask/prot/port): (100.64.2.2/255.255.255.255/47/0)
   current_peer 100.64.2.2 port 500
     PERMIT, flags={origin_is_acl,}
    #pkts encaps: 1864, #pkts encrypt: 1864, #pkts digest: 1864                     ► compteurs à comparer des deux côtés : encaps ici = decaps en face
    #pkts decaps: 1859, #pkts decrypt: 1859, #pkts verify: 1859
    #pkts compressed: 0, #pkts decompressed: 0
    #pkts not compressed: 0, #pkts compr. failed: 0
    #pkts not decompressed: 0, #pkts decompress failed: 0
    #send errors 0, #recv errors 0

     local crypto endpt.: 100.64.1.1, remote crypto endpt.: 100.64.2.2
     plaintext mtu 1422, path mtu 1500, ip mtu 1500, ip mtu idb Ethernet0/0
     current outbound spi: 0x3A7F2B1C(981015324)                                    ► SPI sortant : à retrouver dans la capture ESP (W3)
     PFS (Y/N): N, DH group: none

     inbound esp sas:
      spi: 0x5C21D9E4(1545656804)
        transform: esp-256-aes esp-sha256-hmac ,
        in use settings ={Transport, }                                              ► mode TRANSPORT : pas de second en-tête IP, GRE fournit déjà l'encapsulation
        conn id: 2001, flow_id: SW:1, sibling_flags 80000040, crypto map: Tunnel12-head-0
        sa timing: remaining key lifetime (k/sec): (4607998/2985)                   ► renouvellement avant 3600 s ou 4 608 000 ko
        IV size: 16 bytes
        replay detection support: Y
        Status: ACTIVE(ACTIVE)
     outbound esp sas:
      spi: 0x3A7F2B1C(981015324)
        ...
        in use settings ={Transport, }
```

► Pour Tunnel14 (VTI) : `in use settings ={Tunnel, }`, identités `0.0.0.0/0.0.0.0/0/0` (toute la VTI est protégée, pas d'ACL), et `show interfaces Tunnel14 | include protocol` → `Tunnel protocol/transport IPSEC/IP`.

## 7. `show crypto session` — R1 (la vue de synthèse)

```
Crypto session current status

Interface: Tunnel12
Profile: (none)
Session status: UP-ACTIVE
Peer: 100.64.2.2 port 500
  Session ID: 0
  IKEv1 SA: local 100.64.1.1/500 remote 100.64.2.2/500 Active                       ► IKEv1 (ou « IKEv2 SA » après le Lab 2.4)
  IPSEC FLOW: permit 47 host 100.64.1.1 host 100.64.2.2                             ► GRE over IPsec : le flux protégé est le GRE
        Active SAs: 2, origin: crypto map                                           ► 2 SA = une par sens

Interface: Tunnel14
Session status: UP-ACTIVE
Peer: 100.64.4.4 port 500
  IKEv1 SA: local 100.64.1.1/500 remote 100.64.4.4/500 Active
  IPSEC FLOW: permit ip 0.0.0.0/0.0.0.0 0.0.0.0/0.0.0.0                             ► VTI : tout ce qui est routé dans Tunnel14
        Active SAs: 2, origin: crypto map
```

► `UP-IDLE` = IKE établi mais aucun flux IPsec (rien n'est routé dans le tunnel) ; `DOWN-NEGOTIATING` = en cours ; `DOWN` = rien.

## 8. `show crypto ikev2 sa detailed` — R1 après le Lab 2.4 (Tunnel14 en IKEv2)

```
 IPv4 Crypto IKEv2  SA

Tunnel-id Local                 Remote                fvrf/ivrf            Status
1         100.64.1.1/500        100.64.4.4/500        none/none            READY        ► READY = IKE_SA établie (4 messages)
      Encr: AES-CBC, keysize: 256, PRF: SHA256, Hash: SHA256, DH Grp:14, Auth sign: PSK, Auth verify: PSK
      Life/Active Time: 86400/312 sec                                                  ► durée de vie IKEv2 par défaut : 24 h (IKEv1 : 1 h)
      CE id: 1004, Session-id: 4
      Status Description: Negotiation done
      Local spi: 1F2E3D4C5B6A7980       Remote spi: 0A1B2C3D4E5F6071
      Local id: 100.64.1.1
      Remote id: 100.64.4.4
      Local req msg id:  2              Remote req msg id:  0
      ...
      DPD configured for 0 seconds, retry 0                                            ► DPD à activer explicitement (crypto ikev2 dpd)
      NAT-T is not detected
      Child sa: local selector  0.0.0.0/0 - 255.255.255.255/65535
                remote selector 0.0.0.0/0 - 255.255.255.255/65535                      ► VTI : sélecteurs « tout »
                ESP spi in/out: 0x7E8F9A0B/0x1C2D3E4F
```

## 9. Journal : tickets classiques

```
%CRYPTO-6-IKMP_MODE_FAILURE: Processing of Main mode failed with peer at 100.64.2.2      ► politique ISAKMP sans correspondance (chiffrement, hash, groupe DH) : T6
%CRYPTO-4-IKMP_BAD_MESSAGE: IKE message from 100.64.2.2 failed its sanity check or is malformed   ► clé pré-partagée différente : T3
%CRYPTO-6-IKMP_NOT_ENCRYPTED: IKE packet from 100.64.2.2 was not encrypted and it should've been
%CRYPTO-4-RECVD_PKT_NOT_IPSEC: Rec'd packet not an IPSEC packet (ip) vrf/dest_addr= /100.64.1.1, src_addr= 100.64.2.2, prot= 47   ► un côté chiffre, l'autre non : tunnel protection manquante
```

► Transform set différent (T4) : phase 1 OK (`QM_IDLE`), mais `show crypto ipsec sa` sans SA, et `debug crypto ipsec` : `IPSEC(ipsec_process_proposal): proposal does not match`.
