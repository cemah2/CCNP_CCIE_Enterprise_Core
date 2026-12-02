# Chapitre 26 — Sorties de référence annotées

État : `lab/solutions/` (PACL/VACL sur SW1 ; R1 avec secrets scrypt, niveaux de privilège, SSH, AAA TACACS+, CoPP, durcissement ; R4 pare-feu par zones).

---

## 1. `show vlan access-map` et `show vlan filter` — SW1 (Lab 1.1)

```
Vlan access-map "VACL-DATA"  10
  Match clauses:
    ip  address: VACL-PC3-PC1                                                       ► l'ACL SÉLECTIONNE (permit = « correspond »)
  Action:
    drop                                                                            ► c'est l'access-map qui décide
Vlan access-map "VACL-DATA"  20
  Match clauses:
    ip  address: VACL-ALL
  Action:
    forward

VLAN Map VACL-DATA is filtering VLANs:
  10                                                                                ► vlan filter … vlan-list 10 ; s'applique au trafic commuté DANS le VLAN (et au trafic routé entrant/sortant)
```

► Ordre d'évaluation (section « Interaction ») : à l'entrée, PACL du port puis VACL du VLAN puis ACL routée (RACL) ; à la sortie, RACL puis VACL. Une PACL ne s'applique qu'en entrée d'un port L2.

## 2. `show running-config | include enable|username|password` — R1 (Lab 1.2)

```
service password-encryption
enable secret 9 $9$3b1kQ7Lx…                                                          ► type 9 = scrypt (recommandé) ; type 8 = PBKDF2-SHA256 ; type 5 = MD5 (ancien)
username admin privilege 15 secret 9 $9$aF3…
username noc privilege 5 secret 9 $9$Zp8…
security passwords min-length 10
```

► Avant : `enable password 7 0822455D0A16` — type 7 = brouillage Vigenère réversible en quelques secondes ; type 0 = clair. `service password-encryption` ne protège que de la lecture par-dessus l'épaule. Un `enable secret` l'emporte toujours sur un `enable password`.

## 3. `show privilege` et `show running-config | include privilege` — R1 (Lab 1.3)

```
R1> show privilege
Current privilege level is 5                                                        ► noc est entré avec son niveau (username … privilege 5)
R1> configure terminal
R1(config)# interface Ethernet0/0
R1(config-if)# shutdown
R1(config-if)# router ospf 1
                ^
% Invalid input detected at '^' marker.                                             ► non autorisé au niveau 5 : la commande n'existe pas pour lui
```

```
privilege interface level 5 shutdown
privilege interface level 5 ip address                                              ► autorise « ip address » (et implicitement « ip ») en mode interface
privilege configure level 5 interface                                               ► … mais il faut aussi le chemin : configure terminal → interface
privilege exec level 5 configure terminal
```

► Les niveaux (0, 1, 15 et 2-14 personnalisables) sont rigides ; les vues (`parser view`, RBAC) ou l'autorisation de commandes par TACACS+ sont plus souples (défi D1).

## 4. `show ssh`, `show users` et `show line vty 0` — R1 (Lab 1.4)

```
Connection Version Mode Encryption  Hmac         State                 Username
0          2.0     IN   aes256-ctr  hmac-sha2-256 Session started      admin         ► SSHv2 seulement (ip ssh version 2) ; chiffrement négocié
```

```
    Line       User       Host(s)              Idle       Location
   0 con 0                idle                 00:00:00
*  2 vty 0     admin      idle                 00:00:12 172.16.99.11                 ► la source : PC2, VLAN 99 (seul autorisé par VTY-MGMT)
```

```
   Tty Line Typ     Tx/Rx    A Modem  Roty AccO AccI  Uses  Noise Overruns  Int
*    2    2 VTY              -    -      -    -    1     3      0    0/0       -   ► AccI = 1 : access-class entrant (ACL VTY-MGMT)
Line 2, Location: "", Type: ""
...
Timeouts:      Idle EXEC    Idle Session   Modem Answer  Session   Dispatch
                00:10:00        never                        none     not set        ► exec-timeout 10 0
Absolute timeout 60 minutes                                                          ► absolute-timeout 60 : coupe même une session active
Allowed input transports are ssh.                                                    ► transport input ssh
```

► Depuis PC1 : `% Connection refused by remote host` (ACL) ; en Telnet depuis PC2 : refusé (transport). Le journal de R1 : `%SEC-6-IPACCESSLOGNP: list VTY-MGMT denied 0 172.16.10.11 -> 0.0.0.0, 1 packet` (ligne `deny any log`).

## 5. `show tacacs` et `debug aaa authentication` — R1 (Lab 2.2)

```
Tacacs+ Server -  public :
               Server name: ISE1
               Server address: 172.16.30.10
               Server port: 49                                                      ► TACACS+ = TCP 49, tout le corps chiffré (RADIUS : UDP 1812/1813, seul le mot de passe)
               Socket opens:          3
               Socket closes:         3
               Socket aborts:         0
               Socket errors:         0
               Socket Timeouts:       0
               Failed Connect Attempts: 0
               Total Packets Sent:    9
               Total Packets Recv:    9
```

```
AAA/AUTHEN/LOGIN (00000021): Pick method list 'VTY'                                  ► la liste appliquée à la ligne
TPLUS: Queuing AAA Authentication request 33 for processing
TPLUS(00000021)/0/NB_WAIT/7F1A…: Started 5 sec timeout
TPLUS(00000021)/0/NB_WAIT: socket event 2
TPLUS: processing authentication reply, status 1 (PASS)                              ► ISE a répondu PASS
```

► ISE éteint : `TPLUS … timed out` après 5 s par serveur, puis `AAA/AUTHEN: fallback to method local` : la connexion de `admin` aboutit, mais **après le délai** (`tacacs server … timeout`). Sans la méthode `local` en secours, on se verrouille dehors : d'où la liste `CONSOLE none` du lab.

## 6. `show policy-map type inspect zone-pair sessions` — R4 (Lab 2.1)

```
policy exists on zp ZP-IN-OUT
  Zone-pair: ZP-IN-OUT
  Service-policy inspect : PM-INSIDE-ANY

    Class-map: CM-INSIDE-ANY (match-any)
      Match: protocol tcp
      Match: protocol udp
      Match: protocol icmp
      Inspect
        Established Sessions
         Session ID 0x0000001A (172.16.10.11:8)=>(198.51.100.1:0) icmp SIS_OPEN      ► session créée à l'aller : le retour est autorisé automatiquement (stateful)
          Created 00:00:04, Last heard 00:00:01
          Bytes sent (initiator:responder) [400:400]
    Class-map: class-default (match-any)
      Match: any
      Drop
        12 packets, 960 bytes                                                       ► ce qui ne correspond à aucune classe : jeté (et journalisé avec « drop log »)
```

► Règles ZBFW : trafic entre deux zones sans zone-pair = **jeté** ; trafic dans une même zone = autorisé ; la zone **self** (le routeur lui-même) est autorisée par défaut tant qu'aucune zone-pair ne l'implique ; une interface hors zone ne parle qu'aux interfaces hors zone (sauf `zone security default`, défi D3). Actions : `inspect` (stateful), `pass` (sans état, à configurer dans les deux sens), `drop`.

## 7. Journal ZBFW — R4 (R5 tente d'entrer)

```
%FW-6-DROP_PKT: Dropping icmp session 10.4.5.5:8 172.16.10.11:0 on zone-pair ZP-OUT-IN class class-default due to  DROP action found in policy-map with ip ident 0   ► OUTSIDE → INSIDE : rien n'autorise
%FW-6-SESS_AUDIT_TRAIL_START: (target:class)-(ZP-OUT-DMZ:CM-WEB-DMZ):Start http session: initiator (10.4.5.5:38012) -- responder (172.16.31.11:80)   ► OUTSIDE → DMZ HTTP : inspecté, autorisé
```

## 8. `show policy-map control-plane` — R1 (Lab 2.3)

```
 Control Plane

  Service-policy input: CoPP

    Class-map: CM-COPP-ICMP (match-all)
      1203 packets, 1251120 bytes
      5 minute offered rate 98000 bps, drop rate 90000 bps
      Match: access-group name ACL-COPP-ICMP
      police:
          cir 8000 bps, bc 1500 bytes
        conformed 31 packets, 32240 bytes; actions:
          transmit
        exceeded 1172 packets, 1218880 bytes; actions:                              ► le ping de 200 × 1000 octets : l'excédent est jeté AVANT le CPU
          drop
    Class-map: CM-COPP-MGMT (match-all)
      ...
      police:
          cir 64000 bps, bc 2000 bytes
        conformed 412 packets ...  transmit
        exceeded 0 packets ...  drop                                                 ► 0 : le débit de gestion est largement suffisant
    Class-map: CM-COPP-UNDESIRABLE (match-any)
      Match: access-group name ACL-COPP-UNDESIRABLE
      drop                                                                          ► Telnet, UDP 1434 (Slammer) : jetés sans police
    Class-map: class-default (match-any)
      ...
      police:
          cir 16000 bps, bc 1500 bytes
```

► CoPP protège le **processeur** (plan de contrôle) : la politique est appliquée sous `control-plane` / `service-policy input`, avec des policers, jamais `priority`. Le trafic de transit (plan de données) n'y passe pas. Piège classique : mettre les protocoles de routage dans une classe trop stricte.

## 9. `show ip interface Ethernet0/1 | include redirects|unreachables|Proxy` et `show login` — R1 (Lab 2.4)

```
  ICMP redirects are never sent                                                      ► no ip redirects
  ICMP unreachables are never sent                                                   ► no ip unreachables (attention : casse PMTUD si trop large ; ici, interface externe)
  ICMP mask replies are never sent
  Proxy ARP is disabled                                                              ► no ip proxy-arp
```

```
     A default login delay of 1 second is applied.
     Quiet-Mode is enabled.                                                          ► login block-for 120 attempts 3 within 60
     All failed login is logged.
     Router enabled to watch for login Attacks.
     If more than 3 login failures occur in 60 seconds or less,
     logins will be disabled for 120 seconds.
```

► Liste de durcissement du livre : `no cdp run` (ou par interface), `no ip http server` / `ip http secure-server` seulement si nécessaire, `no service pad`, `no service config`, `service tcp-keepalives-in/out`, bannières, `no ip source-route`, `no ip bootp server`, sessions chiffrées (SSH, SNMPv3), horodatage NTP, journalisation centralisée.
