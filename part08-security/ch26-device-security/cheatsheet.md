# Cheatsheet — Chapitre 26 : Device Access Control and Infrastructure Security

## ACL

Standard 1-99 / 1300-1999 (source, près de la destination) · étendue 100-199 / 2000-2699 (près de la source) · nommée (entrées numérotées). Première correspondance, deny implicite.
```
ip access-list extended NOM
 10 deny tcp any any eq telnet
 20 permit ip any any
interface e0/1 / ip access-group NOM in            ! RACL ou PACL (port L2)
vlan access-map VACL 10 / match ip address ACL / action drop
vlan access-map VACL 20 / match ip address TOUT / action forward
vlan filter VACL vlan-list 10
```
Entrée : PACL → VACL → RACL.

## Mots de passe, comptes, privilèges

Types : 0 clair · 5 MD5 · 7 réversible · **8** PBKDF2-SHA-256 · **9** scrypt.
```
enable algorithm-type scrypt secret <mdp>
username admin privilege 15 algorithm-type scrypt secret <mdp>
service password-encryption
security passwords min-length 10
login block-for 120 attempts 3 within 60
privilege exec level 5 configure terminal
privilege configure level 5 interface
privilege interface level 5 shutdown
show privilege
```

## Lignes et SSH

```
ip domain name netcorp.local
crypto key generate rsa modulus 2048
ip ssh version 2
ip access-list standard VTY-MGMT / permit 172.16.99.0 0.0.0.255 / deny any log
line vty 0 4
 access-class VTY-MGMT in
 transport input ssh
 login local                     ! ou login authentication <liste AAA>
 exec-timeout 10 0
 absolute-timeout 60
line vty 5 15 / transport input none
show ip ssh · show ssh · show users
```

## AAA

TACACS+ : TCP 49, tout chiffré, AAA séparés, autorisation des commandes. RADIUS : UDP 1812/1813, mot de passe chiffré, authentification + autorisation combinées.
```
aaa new-model
tacacs server ISE1 / address ipv4 172.16.30.10 / key <secret>
aaa group server tacacs+ ISE-TACACS / server name ISE1 / ip tacacs source-interface Loopback0
aaa authentication login VTY group ISE-TACACS local
aaa authorization exec VTY group ISE-TACACS local
aaa authorization commands 15 VTY group ISE-TACACS local if-authenticated
aaa accounting exec VTY start-stop group ISE-TACACS
line vty 0 4 / login authentication VTY / authorization exec VTY
show tacacs · show aaa servers · test aaa group ISE-TACACS <u> <p> new-code
```

## Pare-feu par zones

Même zone : OK · zone ↔ hors zone : bloqué · sans zone-pair : bloqué · self sans zone-pair : OK. `inspect` (avec état) · `pass` (un sens) · `drop [log]`.
```
zone security INSIDE
class-map type inspect match-any CM / match protocol tcp
policy-map type inspect PM / class type inspect CM / inspect / class class-default / drop log
zone-pair security ZP source INSIDE destination OUTSIDE / service-policy type inspect PM
interface Gi1 / zone-member security INSIDE
show zone security · show zone-pair security · show policy-map type inspect zone-pair sessions
```

## CoPP

```
class-map match-all CLASS-CoPP-ICMP / match access-group name ACL-CoPP-ICMP
policy-map POLICY-CoPP / class CLASS-CoPP-ICMP / police 8000 conform-action transmit exceed-action drop
control-plane / service-policy input POLICY-CoPP
show policy-map control-plane
```

## Durcissement

`no cdp run` (ou par interface) · `service tcp-keepalives-in/out` · `no ip redirects` · `no ip proxy-arp` · `no service config` · `no mop enabled` · `no service pad` · `no ip http server`.
