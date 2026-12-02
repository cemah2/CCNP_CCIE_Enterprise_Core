#!/usr/bin/env bash
# =============================================================================
# setup-toolbox.sh — prépare la VM « toolbox » NetCorp (Ubuntu 24.04)
#
#   sudo ./scripts/toolbox/setup-toolbox.sh [--with-pyats]
#
# Installe : outils réseau (tcpdump, tshark, iperf3, nmap, mtr, snmp…),
#            serveurs de lab (rsyslog UDP/514, snmptrapd, nfcapd NetFlow/IPFIX,
#            chrony NTP, tftp), environnement Python (~/.venvs/netcorp) avec
#            netmiko, ncclient, requests, pyyaml, jinja2, ansible-core
#            (+ collections cisco.ios / ansible.netcommon), pyATS en option.
# Idempotent : peut être relancé sans risque.
# =============================================================================
set -euo pipefail

WITH_PYATS=0
[[ "${1:-}" == "--with-pyats" ]] && WITH_PYATS=1

if [[ $EUID -ne 0 ]]; then
  echo "Lance ce script avec sudo." >&2
  exit 1
fi
TARGET_USER="${SUDO_USER:-$USER}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
LAB_NET="192.168.250.0/24"

echo "==> Paquets système"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q \
  git curl jq vim tmux tree unzip \
  python3 python3-venv python3-pip \
  iproute2 iputils-ping traceroute mtr-tiny tcpdump tshark nmap netcat-openbsd \
  iperf3 snmp snmpd snmptrapd snmp-mibs-downloader \
  rsyslog chrony nfdump tftpd-hpa \
  freeradius-utils smcroute

echo "==> syslog : réception UDP/514, un fichier par équipement"
mkdir -p /var/log/netcorp
cat > /etc/rsyslog.d/10-netcorp.conf <<'EOF'
module(load="imudp")
input(type="imudp" port="514" ruleset="netcorp")
template(name="PerHost" type="string" string="/var/log/netcorp/%FROMHOST-IP%.log")
ruleset(name="netcorp") {
  action(type="omfile" dynaFile="PerHost")
  stop
}
EOF
systemctl restart rsyslog

echo "==> SNMP : traps reçus dans /var/log/netcorp/snmptraps.log"
sed -i 's/^mibs :$/# mibs :/' /etc/snmp/snmp.conf 2>/dev/null || true
cat > /etc/snmp/snmptrapd.conf <<'EOF'
authCommunity log,execute,net NETCORP-RO
EOF
mkdir -p /etc/systemd/system/snmptrapd.service.d
cat > /etc/systemd/system/snmptrapd.service.d/override.conf <<'EOF'
[Service]
ExecStart=
ExecStart=/usr/sbin/snmptrapd -Lf /var/log/netcorp/snmptraps.log -f -p /run/snmptrapd.pid
EOF
systemctl daemon-reload
systemctl enable --now snmptrapd

echo "==> NetFlow/IPFIX : nfcapd sur UDP/2055 → /var/cache/nfdump/netcorp"
mkdir -p /var/cache/nfdump/netcorp
cat > /etc/systemd/system/nfcapd-netcorp.service <<'EOF'
[Unit]
Description=nfcapd NetCorp (NetFlow v5/v9/IPFIX sur UDP 2055)
After=network-online.target
[Service]
ExecStart=/usr/bin/nfcapd -p 2055 -w /var/cache/nfdump/netcorp -t 60
Restart=on-failure
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now nfcapd-netcorp || echo "  (nfcapd : vérifie la syntaxe propre à ta version de nfdump : nfcapd -h)"

echo "==> NTP : chrony sert l'heure aux labs"
if ! grep -q "allow ${LAB_NET}" /etc/chrony/chrony.conf; then
  cat >> /etc/chrony/chrony.conf <<EOF

# --- NetCorp : servir l'heure aux équipements des labs
allow ${LAB_NET}
allow 10.0.0.0/8
allow 172.16.0.0/12
local stratum 8
EOF
fi
systemctl restart chrony

echo "==> TFTP : /srv/tftp (sauvegardes de configs, archive)"
mkdir -p /srv/tftp && chmod 777 /srv/tftp
sed -i 's|^TFTP_DIRECTORY=.*|TFTP_DIRECTORY="/srv/tftp"|; s|^TFTP_OPTIONS=.*|TFTP_OPTIONS="--secure --create"|' /etc/default/tftpd-hpa
systemctl restart tftpd-hpa

echo "==> Environnement Python ~/.venvs/netcorp"
sudo -u "$TARGET_USER" bash <<EOF
set -e
python3 -m venv "$TARGET_HOME/.venvs/netcorp"
source "$TARGET_HOME/.venvs/netcorp/bin/activate"
pip install -q --upgrade pip wheel
pip install -q pyyaml jinja2 requests netmiko ncclient xmltodict ttp rich pyang ansible-core
ansible-galaxy collection install -q cisco.ios cisco.iosxe ansible.netcommon ansible.utils || true
if [[ $WITH_PYATS -eq 1 ]]; then pip install -q "pyats[library]"; fi
grep -q 'venvs/netcorp' "$TARGET_HOME/.bashrc" || echo 'source ~/.venvs/netcorp/bin/activate' >> "$TARGET_HOME/.bashrc"
EOF

echo
echo "✔ Toolbox prête."
echo "  - syslog  : UDP/514  → /var/log/netcorp/<ip>.log"
echo "  - traps   : UDP/162  → /var/log/netcorp/snmptraps.log (communauté NETCORP-RO)"
echo "  - NetFlow : UDP/2055 → nfdump -R /var/cache/nfdump/netcorp"
echo "  - NTP     : chrony (réseaux de lab autorisés)"
echo "  - TFTP    : /srv/tftp"
echo "  - Python  : source ~/.venvs/netcorp/bin/activate"
