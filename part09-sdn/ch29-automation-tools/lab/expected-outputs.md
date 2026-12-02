# Chapitre 29 — Sorties de référence annotées

État : `lab/solutions/` (applets EEM sur R1, playbooks 03 et 04 appliqués aux trois routeurs).

---

## 1. `show event manager policy registered` — R1 (Labs 1.1-2.1)

```
No.  Class     Type    Event Type          Trap  Time Registered           Name
1    applet    user    syslog              Off   Tue Dec  2 10:02:11 2026  LOOP1               ► détecteur syslog : motif sur un message
 pattern {Interface Loopback1, changed state to administratively down}
 period 1.000
 action 1.0 cli command "enable"
 action 2.0 cli command "configure terminal"
 ...
2    applet    user    cli                 Off   Tue Dec  2 10:05:40 2026  BACKUP-CONFIG       ► détecteur cli : intercepte une commande tapée
 pattern {write mem.*} sync yes                                                               ► sync yes : l'applet décide (_exit_status) si la commande s'exécute ensuite
3    applet    user    timer watchdog      Off   Tue Dec  2 10:20:03 2026  OSPF-WATCH          ► périodique : toutes les 60 s
 time 60.000
4    applet    user    none                Off   Tue Dec  2 10:11:52 2026  PING-TOOLBOX        ► event none : lancé à la main (event manager run)
```

► Classes du livre : **applet** (CLI, déclaratif) et **script** (Tcl, `event manager policy … type user`). Détecteurs fréquents à l'examen : `syslog`, `cli`, `timer` (watchdog/cron/countdown), `none`, `interface` (compteurs), `snmp`, `track`, `ipsla`, `routing`.

## 2. `debug event manager action cli` — R1 pendant `shutdown` de Loopback1 (Lab 1.1)

```
%LINK-5-CHANGED: Interface Loopback1, changed state to administratively down          ► l'événement
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : CTL : cli_open called.                        ► l'applet ouvre un vty virtuel
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : OUT : R1>
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : IN  : R1>enable                               ► action 1.0 : sans « enable », les commandes suivantes échouent
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : IN  : R1#configure terminal
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : IN  : R1(config)#interface Loopback1
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : IN  : R1(config-if)#no shutdown
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : IN  : R1(config-if)#end
%LINK-3-UPDOWN: Interface Loopback1, changed state to up
%HA_EM-6-LOG: LOOP1 : EEM LOOP1 : Loopback1 remise en service                           ► action 6.0 syslog (priorité notifications = 5)
%HA_EM-6-LOG: LOOP1 : DEBUG(cli_lib) : : CTL : cli_close called.
```

► Les actions s'exécutent dans l'ordre **alphanumérique** des étiquettes (1.0, 2.0, … 10.0 vient **avant** 2.0 si l'on écrit « 10.0 » et « 2.0 » : d'où les étiquettes 1.0, 1.1, 1.2…). Le lab 1.1 est l'exemple « auto-réparation » du livre.

## 3. `show event manager environment` et `/srv/tftp/` — Lab 1.2

```
R1# show event manager environment
No.  Name                          Value
1    tftpserver                    tftp://192.168.250.10/                              ► event manager environment tftpserver tftp://…
```
```
R1# write memory
Building configuration...
[OK]
%HA_EM-6-LOG: BACKUP-CONFIG : Sauvegarde envoyee vers tftp://192.168.250.10/R1-backup.cfg   ► $_info_routername = R1
```
```
toolbox$ ls -l /srv/tftp/
-rw-rw-rw- 1 tftp tftp 4123 Dec  2 10:06 R1-backup.cfg                                     ► fichier créé (le serveur TFTP doit autoriser la création : option --create)
```

► `file prompt quiet` évite la question « Address or name of remote host ? » qui bloquerait l'applet. Variables intégrées utiles : `$_event_pub_time`, `$_cli_msg`, `$_syslog_msg`, `$_info_routername`.

## 4. `event manager run PING-TOOLBOX` — Lab 1.3

```
R1# event manager run PING-TOOLBOX
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 192.168.250.10, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 1/1/2 ms                        ► action puts "$_cli_result" : la sortie de la commande précédente
```

## 5. `show logging | include OSPF-WATCH` — Lab 2.1 (R1 e0/2 coupée)

```
%HA_EM-4-LOG: OSPF-WATCH : EEM OSPF-WATCH : seulement 1 voisin(s) OSPF FULL                 ► priorité warnings = 4 ; $nb extrait par regexp "= ([0-9]+)"
```

► Structures de contrôle des applets : `if/elseif/else/end`, `while`, `foreach`, `regexp`, `increment`, `set`, `string …` : un vrai petit langage, sans Tcl.

## 6. `ansible-inventory --graph` et `ansible-playbook 03_baseline.yml` — toolbox (Labs 2.2, 2.3)

```
@all:
  |--@ungrouped:
  |--@routers:                                                                               ► groupe → group_vars/routers.yml
  |  |--R1
  |  |--R2
  |  |--R3
```

```
PLAY [Configuration de base NetCorp] ********************************************************

TASK [NTP et syslog vers la toolbox] ********************************************************
changed: [R2]
changed: [R1]
changed: [R3]                                                                                ► premier passage : les lignes manquaient

TASK [Bannière MOTD] ************************************************************************
changed: [R1]
changed: [R2]
changed: [R3]

PLAY RECAP ************************************************************************************
R1  : ok=2  changed=2  unreachable=0  failed=0  skipped=0  rescued=0  ignored=0
R2  : ok=2  changed=2  ...
R3  : ok=2  changed=2  ...
```
```
# second passage
TASK [NTP et syslog vers la toolbox] ********************************************************
ok: [R1]
ok: [R2]
ok: [R3]                                                                                     ► IDEMPOTENCE : l'état voulu est déjà là, rien n'est renvoyé (changed=0)
PLAY RECAP : R1 : ok=2 changed=0 …
```

► `--check --diff` : exécution à blanc qui montre les lignes qui seraient ajoutées (`+ ntp server 192.168.250.10`). Vocabulaire du livre : **inventaire** (hôtes, groupes), **playbook** (YAML, liste de *plays*), **play** (hôtes + tâches), **tâche** (un **module** avec ses arguments), **variables**, **modèles** Jinja2, **rôles**, **handlers**. Ansible est **sans agent** : SSH (ici `network_cli`) et Python… sur la station de contrôle seulement pour les équipements réseau.

## 7. `ansible-playbook 04_loopbacks.yml` puis `show running-config interface Loopback100` — Lab 2.4

```
TASK [Loopback depuis le modele Jinja2] *****************************************************
changed: [R2] => {"commands": ["interface Loopback100", "description Gere par Ansible", "ip address 10.100.2.1 255.255.255.255"]}   ► {{ router_id }} = 2 rendu par le modèle
```
```
R3# show running-config interface Loopback100
interface Loopback100
 description Gere par Ansible
 ip address 10.100.3.1 255.255.255.255                                                       ► une variable d'inventaire différente par hôte
```

## 8. `ansible-playbook 05_backup.yml` et `ls backups/` — Lab 2.5

```
TASK [Sauvegarde de la running-config] ******************************************************
ok: [R1] => {"backup_path": "backups/R1_config.2026-12-02@10:31:02"}                          ► module ios_config, option backup: yes
```
```
toolbox$ ls backups/
R1_config.2026-12-02@10:31:02  R2_config.2026-12-02@10:31:02  R3_config.2026-12-02@10:31:02
toolbox$ diff backups/R1_config.* /srv/tftp/R1-backup.cfg | head                              ► la sauvegarde Ansible et la sauvegarde EEM : même contenu, deux outils
```

## 9. Erreurs typiques — pour les tickets

```
fatal: [R2]: UNREACHABLE! => {"msg": "ssh connection failed: ssh connect failed: Timeout"}      ► réseau / SSH : vérifier ssh ansible@10.255.255.2 à la main (T1)
fatal: [R2]: FAILED! => {"msg": "Authentication failed."}                                       ► mot de passe : ANSIBLE_NET_PASS ou compte (T2)
ERROR! couldn't resolve module/action 'cisco.ios.ios_config'                                     ► collection absente : ansible-galaxy collection install cisco.ios (T3)
%HA_EM-3-FMPD_ERROR: Error executing applet LOOP1 statement 2.0                                  ► une action cli a échoué : souvent « enable » manquant ou prompt inattendu (T4)
```
