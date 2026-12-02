#!/usr/bin/env bash
# Lab Open vSwitch du chapitre 27 — à lancer sur la toolbox (Ubuntu), avec sudo.
#   sudo ./ovs-lab.sh up        construit le lab (bridge OVS + 4 espaces de noms réseau)
#   sudo ./ovs-lab.sh check     teste les pings attendus
#   sudo ./ovs-lab.sh exam      vérifie le lab chronométré du README (§14)
#   sudo ./ovs-lab.sh break T1  injecte une panne (T1 à T4)
#   sudo ./ovs-lab.sh reveal T1 affiche la panne (spoiler)
#   sudo ./ovs-lab.sh down      supprime tout
#
# Topologie :  h1 (VLAN 10) ─┐
#              h2 (VLAN 10) ─┼─ br-lab (OVS) ── trunk 10,20 ── r1 (routeur « on a stick », sous-interfaces .10 et .20)
#              h3 (VLAN 20) ─┘
set -euo pipefail

BR=br-lab
HOSTS="h1:10:172.16.10.11 h2:10:172.16.10.12 h3:20:172.16.20.11"

need_root() { [[ $EUID -eq 0 ]] || { echo "Lance ce script avec sudo." >&2; exit 1; }; }
need_ovs()  { command -v ovs-vsctl >/dev/null || { echo "Installe d'abord Open vSwitch : sudo apt install openvswitch-switch" >&2; exit 1; }; }

up() {
  modprobe 8021q 2>/dev/null || true   # sous-interfaces VLAN de r1
  # OVS_DATAPATH=netdev : datapath en espace utilisateur (si le module noyau openvswitch est absent, ex. dans un conteneur)
  ovs-vsctl --may-exist add-br "$BR" ${OVS_DATAPATH:+-- set bridge "$BR" datapath_type="$OVS_DATAPATH"}
  ip link set "$BR" up
  for h in $HOSTS; do
    IFS=: read -r name vlan ip <<<"$h"
    ip netns add "$name" 2>/dev/null || true
    ip link add "$name-eth0" type veth peer name "$name-p" 2>/dev/null || true
    ip link set "$name-eth0" netns "$name" 2>/dev/null || true
    ovs-vsctl --may-exist add-port "$BR" "$name-p" tag="$vlan"
    ip link set "$name-p" up
    ip -n "$name" addr flush dev "$name-eth0"
    ip -n "$name" addr add "$ip/24" dev "$name-eth0"
    ip -n "$name" link set "$name-eth0" up
    ip -n "$name" link set lo up
    ip -n "$name" route replace default via "${ip%.*}.254"
  done
  ip netns add r1 2>/dev/null || true
  ip link add r1-eth0 type veth peer name r1-p 2>/dev/null || true
  ip link set r1-eth0 netns r1 2>/dev/null || true
  ovs-vsctl --may-exist add-port "$BR" r1-p trunks=10,20
  ip link set r1-p up
  ip -n r1 link set r1-eth0 up
  ip -n r1 link set lo up
  for v in 10 20; do
    ip -n r1 link add link r1-eth0 name "r1-eth0.$v" type vlan id "$v" 2>/dev/null || true
    ip -n r1 addr flush dev "r1-eth0.$v"
    ip -n r1 addr add "172.16.$v.254/24" dev "r1-eth0.$v"
    ip -n r1 link set "r1-eth0.$v" up
  done
  ip netns exec r1 sysctl -qw net.ipv4.ip_forward=1
  echo "Lab OVS prêt. Essaie : sudo ovs-vsctl show · sudo ip netns exec h1 ping -c2 172.16.20.11"
}

down() {
  for n in h1 h2 h3 h4 r1; do ip netns del "$n" 2>/dev/null || true; done
  docker rm -f c1 >/dev/null 2>&1 || true
  ovs-vsctl --if-exists del-br "$BR"
  echo "Lab OVS supprimé."
}

ping_ok() { ip netns exec "$1" ping -c 2 -W 1 "$2" >/dev/null 2>&1; }

check() {
  local good=0 total=0
  t() {  # t <hôte> <cible> <attendu ok|ko> <libellé>
    total=$((total + 1))
    if ping_ok "$1" "$2"; then res=ok; else res=ko; fi
    if [[ $res == "$3" ]]; then good=$((good + 1)); echo "  ✔ $4"; else echo "  ✘ $4"; fi
  }
  t h1 172.16.10.12 ok "h1 → h2 (même VLAN 10, commuté par OVS)"
  t h1 172.16.10.254 ok "h1 → sa passerelle r1 (VLAN 10)"
  t h3 172.16.20.254 ok "h3 → sa passerelle r1 (VLAN 20, trunk)"
  t h1 172.16.20.11 ok "h1 → h3 (routage inter-VLAN par r1)"
  t h2 172.16.20.11 ok "h2 → h3 (routage inter-VLAN par r1)"
  echo "Score : $good/$total"
}

exam() {
  local good=0 total=0
  e() { total=$((total + 1)); if eval "$2" >/dev/null 2>&1; then good=$((good + 1)); echo "  ✔ $1"; else echo "  ✘ $1"; fi; }
  e "Ex. 1 : h4 existe, port h4-p en tag=30"            "[[ \$(ovs-vsctl get port h4-p tag) == 30 ]]"
  e "Ex. 1 : h4 = 172.16.30.11/24"                        "ip -n h4 addr show h4-eth0 | grep -q '172.16.30.11/24'"
  e "Ex. 2 : trunk r1-p autorise 10,20,30"                "[[ \$(ovs-vsctl get port r1-p trunks | tr -d '[] ') == 10,20,30 ]]"
  e "Ex. 2 : r1-eth0.30 = 172.16.30.254"                  "ip -n r1 addr show r1-eth0.30 | grep -q '172.16.30.254/24'"
  e "Ex. 2 : h4 → h1 routé par r1"                        "ping_ok h4 172.16.10.11"
  e "Ex. 3 : h3 ne joint plus h4 (flux OpenFlow drop)"     "! ping_ok h3 172.16.30.11"
  e "Ex. 3 : h1 joint toujours h4"                        "ping_ok h1 172.16.30.11"
  e "Ex. 4 : miroir m-exam vers mon0"                     "ovs-vsctl list mirror | grep -q 'name.*m-exam' && ovs-vsctl list-ports br-lab | grep -qx mon0"
  e "Ex. 5 : conteneur c1 joignable depuis h2 (VLAN 10)"  "ping_ok h2 172.16.10.21"
  e "C2 : h1, h2, h3 toujours corrects"                   "ping_ok h1 172.16.10.12 && ping_ok h1 172.16.20.11"
  echo "Score examen : $good/$total"
}

# Pannes encodées pour ne pas les lire par hasard (reveal pour les voir)
declare -A FAULT=(
  [T1]="b3ZzLXZzY3RsIHNldCBwb3J0IGgyLXAgdGFnPTIw"
  [T2]="b3ZzLXZzY3RsIHNldCBwb3J0IHIxLXAgdHJ1bmtzPTEw"
  [T3]="aXAgbmV0bnMgZXhlYyByMSBzeXNjdGwgLXF3IG5ldC5pcHY0LmlwX2ZvcndhcmQ9MA=="
  [T4]="aXAgLW4gaDEgYWRkciBmbHVzaCBkZXYgaDEtZXRoMCAmJiBpcCAtbiBoMSBhZGRyIGFkZCAxNzIuMTYuMTAuMTEvMTYgZGV2IGgxLWV0aDAgJiYgaXAgLW4gaDEgcm91dGUgcmVwbGFjZSBkZWZhdWx0IHZpYSAxNzIuMTYuMTAuMjU0"
)

case "${1:-}" in
  up) need_root; need_ovs; up ;;
  down) need_root; need_ovs; down ;;
  check) need_root; check ;;
  exam) need_root; need_ovs; exam ;;
  break) need_root; need_ovs; f=${FAULT[${2:-}]:-}; [[ -n $f ]] || { echo "Ticket inconnu (T1 à T4)"; exit 1; }
         bash -c "$(base64 -d <<<"$f")"; echo "Panne ${2} injectée. Lis l'énoncé dans le README et dépanne !" ;;
  reveal) f=${FAULT[${2:-}]:-}; [[ -n $f ]] || { echo "Ticket inconnu (T1 à T4)"; exit 1; }; base64 -d <<<"$f"; echo ;;
  *) sed -n '2,10p' "$0"; exit 1 ;;
esac
