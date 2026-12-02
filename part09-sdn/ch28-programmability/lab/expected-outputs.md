# Chapitre 28 — Sorties de référence annotées

État : `lab/solutions/` (R1 avec compte `api`, HTTPS, NETCONF, RESTCONF ; scripts lancés depuis la toolbox).

---

## 1. `show netconf-yang status` et `show platform software yang-management process` — R1 (Lab 1.1)

```
netconf-yang: enabled
netconf-yang candidate-datastore: disabled                                           ► défi D2 : feature candidate-datastore
netconf-yang side-effect-sync: enabled
netconf-yang ssh port: 830                                                           ► NETCONF = SSH sous-système, TCP 830
netconf-yang turbocli: disabled
```

```
confd            : Running                                                           ► le moteur de modèles YANG (datastore)
nesd             : Running
syncfd           : Running                                                           ► synchronise running-config CLI ↔ datastore
ncsshd           : Running                                                           ► serveur SSH NETCONF (830)
dmiauthd         : Running                                                           ► authentification des sessions API (d'où le compte privilege 15)
nginx            : Running                                                           ► serveur HTTPS de RESTCONF (443)
ndbmand          : Running
pubd             : Running                                                           ► télémétrie (chap. 29/pour aller plus loin)
```

► Juste après `netconf-yang`, plusieurs lignes restent `Not Running` pendant 1 à 2 minutes : patiente avant de conclure à une panne (ticket T4).

## 2. `curl` RESTCONF et codes HTTP — toolbox (Lab 1.2)

```
$ curl -sk -u api:NetCorpApi1 -H "Accept: application/yang-data+json" \
   https://192.168.250.1/restconf/data/Cisco-IOS-XE-native:native/hostname
{
  "Cisco-IOS-XE-native:hostname": "R1"                                               ► JSON : le nom de module préfixe la clé racine
}
$ curl … -w "%{http_code}\n" https://192.168.250.1/restconf/data/n-existe-pas
404                                                                                  ► ressource (URI) inconnue
$ curl -sk -u api:mauvais -o /dev/null -w "%{http_code}\n" https://…/hostname
401                                                                                  ► Unauthorized : identifiants refusés (403 = authentifié mais pas autorisé)
```

| Code | Sens | Quand |
|---|---|---|
| 200 OK | succès avec corps | GET, PATCH avec réponse |
| 201 Created | ressource créée | PUT/POST d'un nouvel objet |
| 204 No Content | succès sans corps | PATCH, DELETE, PUT de remplacement |
| 400 Bad Request | corps/URI mal formé | JSON invalide, nœud YANG inconnu |
| 401 Unauthorized | authentification | mauvais mot de passe |
| 403 Forbidden | autorisation | compte sans privilege 15 (T2) |
| 404 Not Found | URI inconnue | faute de frappe dans le chemin |
| 409 Conflict | conflit d'état | POST d'un objet qui existe déjà |
| 415 Unsupported Media Type | Content-Type | corps envoyé sans `application/yang-data+json` |
| 500 Internal Server Error | côté serveur | processus YANG pas encore prêt |

## 3. `python3 restconf_loopback.py create` puis `patch` — toolbox (Lab 1.3)

```
PUT https://192.168.250.1/restconf/data/ietf-interfaces:interfaces/interface=Loopback100 → HTTP 201 Created
PATCH https://192.168.250.1/restconf/data/ietf-interfaces:interfaces/interface=Loopback100 → HTTP 204 No Content
```

```
R1# show running-config interface Loopback100
interface Loopback100
 description Modifie par PATCH                                                       ► PATCH = fusion : seule la description a changé, l'IP est restée
 ip address 10.100.100.1 255.255.255.255
```

► PUT **remplace** l'objet entier (un PUT sans l'adresse l'aurait supprimée) ; PATCH **fusionne** ; POST **crée** un enfant (409 s'il existe) ; DELETE supprime. Le modèle `ietf-interfaces` (standard IETF) et `Cisco-IOS-XE-native` (natif, calqué sur la CLI) décrivent la même interface : l'un est portable, l'autre complet.

## 4. `python3 restconf_get.py --raw …` — réponse JSON (Lab 1.3)

```json
{
  "Cisco-IOS-XE-native:Loopback": {                                                  ► clé = module:nœud
    "name": 100,
    "description": "Modifie par PATCH",
    "ip": {
      "address": {
        "primary": {
          "address": "10.100.100.1",
          "mask": "255.255.255.255"                                                   ► le modèle natif dit « mask » là où ietf-ip dit « netmask »
        }
      }
    }
  }
}
```

## 5. `python3 formats.py` — JSON / XML / YAML (Lab 1.4)

```json
{"interface": {"name": "Loopback100", "enabled": true, "ipv4": ["10.100.100.1/32"]}}      ► accolades, guillemets doubles, booléen true, liste []
```
```xml
<interface><name>Loopback100</name><enabled>true</enabled><ipv4>10.100.100.1/32</ipv4></interface>   ► balises ouvrantes/fermantes ; les espaces de noms (xmlns) identifient le modèle
```
```yaml
interface:
  name: Loopback100
  enabled: true                                                                      ► indentation significative, pas d'accolades ; « - » pour une liste
  ipv4:
  - 10.100.100.1/32
```

## 6. `python3 netconf_get.py caps` et `ospf` — toolbox (Lab 2.1)

```
urn:ietf:params:netconf:base:1.1                                                     ► version du protocole (encadrement par taille de bloc)
urn:ietf:params:netconf:capability:writable-running:1.0                              ► on peut écrire directement dans running
urn:ietf:params:xml:ns:yang:ietf-interfaces?module=ietf-interfaces&revision=2014-05-08
http://cisco.com/ns/yang/Cisco-IOS-XE-native?module=Cisco-IOS-XE-native&revision=2023-11-01
http://cisco.com/ns/yang/Cisco-IOS-XE-ospf-oper?module=Cisco-IOS-XE-ospf-oper…     ► modèles « -oper » = données d'ÉTAT (get), pas de configuration
```

```xml
<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" message-id="urn:uuid:…">
  <data>
    <ospf-oper-data xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-ospf-oper">
      <ospf-state>…
            <ospf-neighbor>
              <neighbor-id>10.255.255.2</neighbor-id>                                ► R2
              <address>10.1.2.2</address>
              <state>ospf-nbr-full</state>                                           ► FULL
```

► Opérations NETCONF : `<get-config>` (source running/startup/candidate), `<get>` (config + état), `<edit-config>`, `<copy-config>`, `<delete-config>`, `<lock>/<unlock>`, `<commit>` (candidate), `<close-session>`. Le message `<hello>` échange d'abord les capacités.

## 7. `python3 netconf_edit.py` — XML envoyé (Lab 2.2)

```xml
<config xmlns:nc="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">                   ► l'espace de noms = le modèle YANG
    <interface>
      <name>Loopback101</name>
      <description>Cree par NETCONF</description>
      <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
      <enabled>true</enabled>
      <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
        <address><ip>10.101.101.1</ip><netmask>255.255.255.255</netmask></address>
      </ipv4>
    </interface>
  </interfaces>
</config>
```
```
<rpc-reply …><ok/></rpc-reply>                                                       ► succès ; une erreur renverrait <rpc-error> avec error-tag/error-message
```

► `nc:operation="delete"` sur `<interface>` supprime le nœud (erreur si absent ; `remove` ne se plaint pas). Autres opérations : `merge` (défaut), `replace`, `create`.

## 8. Catalyst Center (Lab 2.3) et SD-WAN Manager (Lab 2.4) — étapes

```
POST https://sandboxdnac.cisco.com/dna/system/api/v1/auth/token   (Basic)   → 200 {"Token": "eyJ…"}     ► jeton JWT
GET  https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device  (X-Auth-Token: eyJ…) → 200 {"response": [ {hostname, managementIpAddress, platformId, softwareVersion, reachabilityStatus}, … ]}
```
```
POST https://vmanage/j_security_check  (j_username, j_password, formulaire)  → 200 + cookie JSESSIONID
GET  https://vmanage/dataservice/client/token                                → 200 jeton XSRF (en-tête X-XSRF-TOKEN pour les POST/PUT)
GET  https://vmanage/dataservice/device                                      → 200 {"data": [ {host-name, system-ip, site-id, reachability, device-type}, … ]}
```

► Deux schémas d'authentification d'API vus dans le livre : **jeton porteur** (Catalyst Center : Basic une fois, puis `X-Auth-Token`) et **session + cookie + XSRF** (SD-WAN Manager). Dans les deux cas, l'API « intent » (nord) est REST/JSON ; le sud vers les équipements est NETCONF/RESTCONF/SSH/SNMP.
