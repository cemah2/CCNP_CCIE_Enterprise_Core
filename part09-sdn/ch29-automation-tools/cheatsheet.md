# Cheatsheet — Chapitre 29 : Automation Tools

## EEM

```
event manager environment tftpserver tftp://192.168.250.10/
event manager applet NOM
 event syslog pattern "<regex>" [period 1]
 event cli pattern "<regex>" sync yes|no [skip no]
 event timer watchdog time 60 | cron cron-entry "0 * * * *"
 event none                                   ! puis : event manager run NOM
 action 1.0 cli command "enable"
 action 2.0 cli command "show ip ospf neighbor | count FULL"
 action 3.0 regexp "= ([0-9]+)" "$_cli_result" match nb
 action 4.0 if $nb lt 2
 action 5.0  syslog priority warnings msg "…$nb…"
 action 6.0 end
 action 7.0 mail server <ip> to <adresse> from <adresse> subject "…" body "…"
show event manager policy registered · show event manager history events · debug event manager action cli
tclsh flash:script.tcl
```
Ordre des actions : alphanumérique (1.0, 1.5, 10.0, 2.0). Variables : `$_cli_result`, `$_info_routername`, variables d'environnement.

## Outils

| | Puppet | Chef | Ansible | SaltStack |
|---|---|---|---|---|
| Architecture | serveur + agents | serveur + clients | station de contrôle | master + minions |
| Langage | Puppet DSL | Ruby DSL | YAML | YAML |
| Termes | modules, manifests | cookbooks, recipes | playbooks, plays | pillars, grains |
| Sans agent | Puppet Bolt | — | oui | Salt SSH |

## Ansible

```yaml
# group_vars/routers.yml
ansible_connection: ansible.netcommon.network_cli
ansible_network_os: cisco.ios.ios
ansible_user: ansible
```
```yaml
- name: Exemple
  hosts: routers
  gather_facts: false
  tasks:
    - cisco.ios.ios_command: {commands: [show ip ospf neighbor]}
      register: out
    - cisco.ios.ios_config:
        lines: ["ntp server 192.168.250.10"]
        save_when: modified
    - cisco.ios.ios_config: {src: templates/loopback100.j2}
```
```bash
ansible-inventory --graph · ansible-playbook pb.yml [--check --diff] [-l R2] [-v]
ansible routers -m cisco.ios.ios_command -a "commands='show clock'"
ansible-galaxy collection install cisco.ios
```
Idempotence : second passage → `changed=0`. Jinja2 : `{{ variable }}`, `{% for %}`, `{% if %}`.
