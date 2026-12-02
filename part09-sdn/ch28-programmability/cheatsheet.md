# Cheatsheet — Chapitre 28 : Network Programmability

## REST

CRUD : POST (créer) · GET (lire) · PUT (remplacer) / PATCH (modifier) · DELETE.
Codes : 200 OK · 201 Created · 204 No Content · 400 Bad Request · 401 Unauthorized · 403 Forbidden · 404 Not Found · 500 Server Error.
En-têtes : `Accept`, `Content-Type`, `Authorization` / `X-Auth-Token`.

## YANG, NETCONF, RESTCONF

YANG = modèle (ouvert : IETF, OpenConfig ; natif : Cisco-IOS-XE-native, -oper).

| | NETCONF | RESTCONF |
|---|---|---|
| Transport | SSH, TCP 830 | HTTPS 443 |
| Format | XML | JSON ou XML |
| Opérations | get, get-config, edit-config, copy-config, delete-config, lock, unlock, close-session, kill-session | GET, POST, PUT, PATCH, DELETE |
| Datastores | running, candidate, startup | running |

Couches NETCONF : contenu → opérations → messages (rpc / rpc-reply) → transport.

## IOS XE

```
aaa new-model
aaa authentication login default local
aaa authorization exec default local
username api privilege 15 algorithm-type scrypt secret <mdp>
ip http secure-server
ip http authentication local
netconf-yang
restconf
show netconf-yang status · show netconf-yang sessions · show platform software yang-management process
```

## Clients

```bash
curl -sk -u api:<mdp> -H "Accept: application/yang-data+json" https://R1/restconf/data/ietf-interfaces:interfaces
python3 restconf_get.py · restconf_loopback.py create|patch|delete
python3 netconf_get.py caps|config|ospf · netconf_edit.py [delete]
```
URL RESTCONF : `https://<hôte>/restconf/data/<module>:<conteneur>/<liste>=<clé>`.

## API des contrôleurs

- Catalyst Center : `POST /dna/system/api/v1/auth/token` (Basic) → jeton → `GET /dna/intent/api/v1/network-device` avec `X-Auth-Token` (le livre utilise les anciens chemins `/api/system/v1/auth/token`, `/api/v1/network-device`).
- SD-WAN Manager : `POST /j_security_check` (j_username, j_password, form-urlencoded) → cookie `JSESSIONID` → `GET /dataservice/client/token` (X-XSRF-TOKEN) → `GET /dataservice/device`.

## Python

`"""docstring"""` · `# commentaire` · `x = "texte"` / `42` / `True` · liste `[...]` · dictionnaire `{"clé": valeur}` · `import module` · `def f(a):` … `return` · `for … in …:` · `if …:` · f-string `f"{x}"`.

## Sécurité des API

HTTPS · moindre privilège · jetons courts · secrets hors du code · certificats vérifiés · ACL de gestion · journalisation, limitation de débit.
