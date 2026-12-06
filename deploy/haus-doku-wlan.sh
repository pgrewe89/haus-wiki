#!/bin/bash
# Richtet auf dem Pi das WLAN "Haus-Doku" ein: ein eigenes kleines WLAN, über das
# Besucher (z. B. eine Fremdfirma am Schaltschrank) das Haus-Wiki und das Internet erreichen,
# aber nichts im Heimnetz.
#
#   sudo bash /home/claude/haus-wiki/deploy/haus-doku-wlan.sh 'WLAN-PASSWORT'   einrichten
#   sudo bash /home/claude/haus-wiki/deploy/haus-doku-wlan.sh --entfernen       zurücknehmen
# Mehrfach ausführen ist unschädlich (legt alles neu an).
#
# Voraussetzung: Pi hängt per Netzwerkkabel im Heimnetz (eth0, 192.168.188.90).
# Das Heim-WLAN am Pi wird abgeschaltet, der WLAN-Chip macht stattdessen "Haus-Doku" auf.
#
# Abschottung (nftables, eigene Tabelle "haus_doku"):
#   - Auf dem Pi erreichbar: nur Wiki (8080) und DHCP (67).
#     AdGuard Home belegt Port 53 (nicht anfassen!) und bleibt für Besucher gesperrt.
#     NetworkManagers dnsmasq macht nur DHCP (port=0) und gibt öffentliche DNS-Server mit.
#   - Internet: ja (Weiterleitung mit NAT über die Fritzbox). Damit hält das Handy das WLAN
#     für "mit Internet" und schaltet nicht auf mobile Daten um.
#   - Heimnetz und alle privaten Adressbereiche: gesperrt (Fritzbox, Home Assistant, NAS ...).
#   - Andere Dienste auf dem Pi (Home Assistant, AdGuard-Oberfläche usw.) sind gesperrt.
# Die Codes am Schrank zeigen auf http://192.168.188.90:8080 - das ist die eigene Adresse
# des Pi und funktioniert deshalb auch aus dem Haus-Doku-WLAN.
set -euo pipefail

SSID="Haus-Doku"
VERBINDUNG="haus-doku"
HEIM_WLAN="netplan-wlan0-PGHB"
DISPATCHER="/etc/NetworkManager/dispatcher.d/90-haus-doku"
DNSMASQ_CONF="/etc/NetworkManager/dnsmasq-shared.d/haus-doku.conf"

[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo ausführen."; exit 1; }

if [ "${1:-}" = "--entfernen" ]; then
    nmcli connection delete "$VERBINDUNG" 2>/dev/null || true
    rm -f "$DISPATCHER" "$DNSMASQ_CONF"
    nft delete table inet haus_doku 2>/dev/null || true
    nmcli connection modify "$HEIM_WLAN" connection.autoconnect yes
    nmcli connection up "$HEIM_WLAN" || true
    echo "Haus-Doku entfernt, Heim-WLAN wieder an."
    exit 0
fi

PASSWORT="${1:-}"
[ ${#PASSWORT} -ge 8 ] || { echo "Aufruf: sudo bash $0 'WLAN-PASSWORT' (mind. 8 Zeichen)"; exit 1; }
ip -4 addr show eth0 | grep -q "192.168.188.90/" || { echo "eth0 hat nicht 192.168.188.90 - abgebrochen."; exit 1; }

# 0. NetworkManager-dnsmasq nur für DHCP (Port 53 ist auf dem Pi schon belegt)
mkdir -p "$(dirname "$DNSMASQ_CONF")"
cat > "$DNSMASQ_CONF" <<'CONF'
# Haus-Doku: nur DHCP, öffentliche DNS-Server (siehe deploy/haus-doku-wlan.sh im Haus-Wiki)
port=0
dhcp-option=option:dns-server,9.9.9.9,1.1.1.1
CONF

# 1. Firewall-Regeln, die bei jedem Start von Haus-Doku geladen werden
cat > "$DISPATCHER" <<'DISP'
#!/bin/sh
# Lädt die Abschottung für das WLAN Haus-Doku (siehe ~/haus-wiki/deploy/haus-doku-wlan.sh).
[ "$CONNECTION_ID" = "haus-doku" ] || exit 0
case "$2" in
  up)
    nft delete table inet haus_doku 2>/dev/null
    nft -f - <<'NFT'
table inet haus_doku {
  chain eingang {
    type filter hook input priority -10; policy accept;
    iifname != "wlan0" accept
    ct state established,related accept
    udp dport 67 accept
    tcp dport 8080 accept
    icmp type echo-request accept
    drop
  }
  chain weiterleiten {
    type filter hook forward priority -10; policy accept;
    # Besucher -> nur öffentliche Adressen (Internet), nie Heimnetz oder andere private Netze
    iifname "wlan0" ip daddr { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16, 100.64.0.0/10, 224.0.0.0/4 } drop
    iifname "wlan0" meta nfproto ipv6 drop
    iifname "wlan0" accept
    # Zurück zu Besuchern nur Antworten auf ihre eigenen Verbindungen
    oifname "wlan0" ct state established,related accept
    oifname "wlan0" drop
  }
}
NFT
    ;;
  down)
    nft delete table inet haus_doku 2>/dev/null
    ;;
esac
exit 0
DISP
chmod 755 "$DISPATCHER"

# 2. Heim-WLAN am Pi abschalten (Pi bleibt per Kabel erreichbar)
nmcli connection modify "$HEIM_WLAN" connection.autoconnect no || true
nmcli connection down "$HEIM_WLAN" 2>/dev/null || true

# 3. Haus-Doku als Zugangspunkt (2,4 GHz, WPA2) mit eigenem Adressbereich 10.42.0.0/24
nmcli connection delete "$VERBINDUNG" 2>/dev/null || true
nmcli connection add type wifi ifname wlan0 con-name "$VERBINDUNG" ssid "$SSID" \
    connection.autoconnect yes \
    802-11-wireless.mode ap 802-11-wireless.band bg \
    wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp \
    wifi-sec.psk "$PASSWORT" wifi-sec.pmf disable \
    ipv4.method shared ipv4.addresses 10.42.0.1/24 ipv6.method disabled
nmcli connection up "$VERBINDUNG"

sleep 2
echo
nft list table inet haus_doku >/dev/null && echo "Abschottung aktiv." || echo "WARNUNG: Abschottung NICHT geladen!"
nmcli -f NAME,DEVICE,STATE connection show --active
echo
echo "Fertig. WLAN \"$SSID\" ist an. Test: Handy verbinden, http://192.168.188.90:8080 öffnen."
