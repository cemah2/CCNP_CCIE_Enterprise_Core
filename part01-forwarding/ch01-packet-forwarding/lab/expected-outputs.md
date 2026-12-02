# Chapitre 1 — Sorties de référence annotées

État : `lab/solutions/` chargé (niveaux 1 et 2 terminés). Les adresses MAC IOL (`aabb.cc00.xxxx`) et les compteurs diffèrent chez toi ; la **structure** et les champs annotés (►) ne doivent pas différer. Chaque sortie est numérotée pour être citée depuis le README (« 👀 sortie n° 3 »).

---

## 1. `show vlan brief` — SW2

```
VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Et1/2, Et1/3, Et2/0, Et2/1     ► ports non configurés : VLAN 1 par défaut
                                                Et2/2, Et2/3, Et3/0, Et3/1
                                                Et3/2, Et3/3
10   DATA                             active    Et0/1, Et0/3                   ► ports d'ACCÈS seulement
20   VOICE                            active    Et0/2
30   SERVERS                          active    Et1/1
100  TRANSIT-R1                       active                                   ► aucun port d'accès : VLAN transporté par les trunks
999  NATIVE-UNUSED                    active
1002 fddi-default                     act/unsup                                ► réservés, non supprimables
1003 token-ring-default               act/unsup
1004 fddinet-default                  act/unsup
1005 trnet-default                    act/unsup
```

► Les trunks (Et0/0, Et1/0) n'apparaissent **jamais** dans cette colonne : `show vlan brief` ne liste que les ports d'accès. Un trunk « disparu » de cette sortie est normal ; un port d'accès qui y manque est un problème.

## 2. `show interfaces trunk` — SW2

```
Port        Mode             Encapsulation  Status        Native vlan
Et0/0       on               802.1q         trunking      999          ► bloc 1 : mode « on » = switchport mode trunk ; natif 999
Et1/0       on               802.1q         trunking      999

Port        Vlans allowed on trunk
Et0/0       10,20,100                                                   ► bloc 2 : la liste CONFIGURÉE (allowed vlan)
Et1/0       30,100

Port        Vlans allowed and active in management domain
Et0/0       10,20,100                                                   ► bloc 3 : ceux de la liste qui EXISTENT sur ce switch
Et1/0       30,100

Port        Vlans in spanning tree forwarding state and not pruned
Et0/0       10,20,100                                                   ► bloc 4 : ceux qui passent VRAIMENT (STP forwarding)
Et1/0       30,100
```

► Lecture de dépannage : un VLAN présent au bloc 2 mais absent au bloc 3 n'existe pas localement (ticket T4). Présent au bloc 3 mais absent au bloc 4 : bloqué par STP (chapitre 2). Le VLAN natif n'a pas besoin d'être dans la liste pour que les trames non étiquetées passent, mais il doit l'être pour que le VLAN 999 soit « transporté » : ici il n'y a aucun hôte dedans, c'est voulu.

## 3. `show interfaces Ethernet0/1 switchport` — SW2 (extrait)

```
Name: Et0/1
Switchport: Enabled
Administrative Mode: static access                  ► configuré : switchport mode access
Operational Mode: static access                     ► effectif (un port « dynamic » montrerait trunk ou access selon la négociation)
Administrative Trunking Encapsulation: negotiate
Operational Trunking Encapsulation: native
Negotiation of Trunking: Off                        ► DTP coupé par le mode access
Access Mode VLAN: 10 (DATA)                         ► le VLAN d'accès et son nom
Trunking Native Mode VLAN: 1 (default)              ► sans effet sur un port d'accès
Administrative Native VLAN tagging: enabled
Voice VLAN: none
...
```

Pour un trunk (Et0/0), on lirait `Administrative Mode: trunk`, `Operational Mode: trunk`, `Trunking Native Mode VLAN: 999 (NATIVE-UNUSED)` et, plus bas, `Trunking VLANs Enabled: 10,20,100`.

## 4. `show mac address-table dynamic` — SW2 (après des pings PC1 → PC2 et PC4 → PC1)

```
          Mac Address Table
-------------------------------------------

Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
  10    aabb.cc00.0300    DYNAMIC     Et0/1     ► PC1, appris sur son port d'accès
  10    aabb.cc00.0100    DYNAMIC     Et0/0     ► SVI 10 de SW1 : MAC de SW1 apprise sur le TRUNK
  20    aabb.cc00.0400    DYNAMIC     Et0/2     ► PC2
  20    aabb.cc00.0100    DYNAMIC     Et0/0     ► la MÊME MAC de SW1, dans le VLAN 20 : une entrée par VLAN
  30    aabb.cc00.0600    DYNAMIC     Et1/1     ► PC4
  30    aabb.cc00.0200    DYNAMIC     Et1/0     ► R1 (sous-interface .30), apprise sur le trunk vers R1
 100    aabb.cc00.0200    DYNAMIC     Et1/0     ► R1 (.100) : même MAC physique, VLAN 100
 100    aabb.cc00.0100    DYNAMIC     Et0/0     ► SVI 100 de SW1
Total Mac Addresses for this criterion: 8
```

► Toutes les SVI de SW1 partagent une seule MAC (celle du châssis), tout comme les sous-interfaces de R1 : c'est pourquoi la même adresse revient dans plusieurs VLAN. La table est indexée par **(VLAN, MAC)**, pas par MAC seule. Une MAC qui change de port toutes les secondes (« flapping ») est le symptôme d'une boucle (chapitre 2).

## 5. `show ip interface brief | exclude unassigned` — SW1

```
Interface              IP-Address      OK? Method Status                Protocol
Ethernet0/1            10.2.101.101    YES NVRAM  up                    up        ► port routé : no switchport
Vlan10                 172.16.10.254   YES NVRAM  up                    up        ► SVI up/up : VLAN existe ET au moins un port actif dans ce VLAN
Vlan20                 172.16.20.254   YES NVRAM  up                    up
Vlan100                10.1.101.101    YES NVRAM  up                    up
```

► Une SVI `up/down` = VLAN inexistant localement, ou aucun port (accès ou trunk autorisant ce VLAN) en état forwarding. `administratively down` = `shutdown` oublié.

## 6. `show ip route | begin Gateway` — SW1

```
Gateway of last resort is 10.2.101.2 to network 0.0.0.0

S*    0.0.0.0/0 [1/0] via 10.2.101.2                                   ► route par défaut statique (S*), AD 1
      10.0.0.0/8 is variably subnetted, 5 subnets, 2 masks
C        10.1.101.0/24 is directly connected, Vlan100                  ► C = connecté (AD 0) : la SVI 100
L        10.1.101.101/32 is directly connected, Vlan100                ► L = l'adresse locale de l'interface (/32)
C        10.2.101.0/24 is directly connected, Ethernet0/1
L        10.2.101.101/32 is directly connected, Ethernet0/1
S        10.255.255.2/32 [1/0] via 10.2.101.2                          ► statique vers la Lo0 de R2 (niveau 2)
      172.16.0.0/16 is variably subnetted, 6 subnets, 2 masks
C        172.16.10.0/24 is directly connected, Vlan10
L        172.16.10.254/32 is directly connected, Vlan10
C        172.16.20.0/24 is directly connected, Vlan20
L        172.16.20.254/32 is directly connected, Vlan20
S        172.16.30.0/24 [1/0] via 10.1.101.1                           ► le VLAN 30 est derrière R1 : statique
S        172.16.31.0/24 [1/0] via 10.1.101.1
S     203.0.113.0/24 [1/0] via 10.255.255.2                            ► statique RÉCURSIVE : next-hop non connecté (voir sortie 7)
```

## 7. `show ip cef 203.0.113.1 detail` — SW1 (route récursive)

```
203.0.113.0/24, epoch 0
  recursive via 10.255.255.2                   ► la RIB dit « via 10.255.255.2 » : CEF doit résoudre ce next-hop
    recursive via 10.2.101.2                   ► … qui est lui-même joint via 10.2.101.2
      attached to Ethernet0/1                  ► … directement connecté : la récursion s'arrête ici
```

Comparer avec `show ip cef 172.16.30.14 detail` : `172.16.30.0/24 … nexthop 10.1.101.1 Vlan100` (un seul niveau). Et avec `show ip cef 172.16.10.11` : `172.16.10.11/32 … attached to Vlan10` une fois l'ARP résolu, sinon l'entrée **n'existe pas** et c'est `172.16.10.0/24 attached to Vlan10` (entrée *glean*) qui répond.

## 8. `show adjacency Vlan100 detail` — SW1

```
Protocol Interface                 Address
IP       Vlan100                   10.1.101.1(7)                      ► (7) = nombre de références à cette adjacence (routes qui l'utilisent)
                                   0 packets, 0 bytes
                                   epoch 0
                                   sourced in sev-epoch 0
                                   Encap length 14                    ► 14 octets = l'en-tête Ethernet complet pré-calculé
                                   AABBCC000200AABBCC0001000800       ► MAC dest (R1) + MAC source (SW1) + EtherType 0800
                                   L2 destination address byte offset 0
                                   L2 destination address byte length 6
                                   Link-type after encap: ip
                                   ARP
```

► C'est la **réécriture L2** toute prête : CEF n'a plus qu'à coller ces 14 octets devant le paquet. L'IOL n'incrémente pas toujours les compteurs de paquets de l'adjacence (commutation logicielle) : ne t'y fie pas.

## 9. `show ip arp` — R1

```
Protocol  Address          Age (min)  Hardware Addr   Type   Interface
Internet  10.1.101.1              -   aabb.cc00.0200  ARPA   Ethernet0/0.100     ► « - » = l'adresse du routeur lui-même
Internet  10.1.101.101            3   aabb.cc00.0100  ARPA   Ethernet0/0.100     ► SW1, appris il y a 3 min (expire à 240 min par défaut)
Internet  172.16.30.14            1   aabb.cc00.0600  ARPA   Ethernet0/0.30      ► PC4
Internet  172.16.30.254           -   aabb.cc00.0200  ARPA   Ethernet0/0.30
Internet  172.16.31.254           -   aabb.cc00.0200  ARPA   Ethernet0/0.30      ► l'adresse secondaire, même MAC
```

Une entrée `Incomplete` signifie que la requête ARP est partie sans réponse : VLAN natif ou allowed mal réglé sur le chemin (tickets T1, T3), ou hôte éteint.

## 10. `show interfaces status` — SW2

```
Port      Name               Status       Vlan       Duplex  Speed Type
Et0/0     TRUNK vers SW1 e0/ connected    trunk        auto   auto unknown    ► « trunk » dans la colonne Vlan
Et0/1     ACCESS PC1 VLAN 10 connected    10           auto   auto unknown
Et0/2     ACCESS PC2 VLAN 20 connected    20           auto   auto unknown
Et0/3     ACCESS PC3 VLAN 10 connected    10           auto   auto unknown
Et1/0     TRUNK vers R1 e0/0 connected    trunk        auto   auto unknown
Et1/1     ACCESS PC4 VLAN 30 connected    30           auto   auto unknown
Et1/2                        notconnect   1            auto   auto unknown    ► rien de branché
...
```

► Ticket T5 : PC3 est `connected` mais la colonne Vlan dit **20** au lieu de 10. Un port `err-disabled` apparaîtrait ici aussi (chapitre 3).

## 11. `traceroute 203.0.113.1` — PC1 (niveau 2, lab 2.5)

```
Type escape sequence to abort.
Tracing the route to 203.0.113.1
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.10.254 1 msec 0 msec 0 msec        ► SW1 (SVI 10) : premier saut, TTL 1
  2 10.2.101.2 1 msec 1 msec *                ► R2 répond avec l'adresse de l'interface d'ENTRÉE (e0/0), pas la Lo2
```

► Ticket T6 : sans la statique 172.16.30.0/24 sur SW1, un `traceroute 172.16.30.14` depuis PC1 montre `172.16.10.254`, `10.2.101.2`, `10.2.101.101`, `10.2.101.2`… jusqu'à 30 sauts : boucle de routage entre SW1 (défaut vers R2) et R2 (route vers SW1).
