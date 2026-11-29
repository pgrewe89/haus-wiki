#!/bin/bash
# Richtet auf dem Pi das WLAN "Haus-Doku" ein: ein eigenes kleines WLAN, über das
# Besucher (z. B. eine Fremdfirma am Schaltschrank) NUR das Haus-Wiki erreichen.
#
#   sudo bash haus-doku-wlan.sh 'WLAN-PASSWORT'      einrichten
#   sudo bash haus-doku-wlan.sh --entfernen          alles zurücknehmen
#
# Voraussetzung: Pi hängt per Netzwerkkabel im Heimnetz (eth0, 192.168.188.90).
# Das Heim-WLAN am Pi wird abgeschaltet, der WLAN-Chip macht stattdessen "Haus-Doku" auf.
#
# Abschottung (nftables, eigene Tabelle "haus_doku"):
#   - Geräte im Haus-Doku-WLAN erreichen nur den Pi auf Port 8080 (Wiki), dazu DHCP und DNS.
#   - Keine Weiterleitung: kein Heimnetz, keine Fritzbox, kein Internet.
#   - Andere Dienste auf dem Pi (Home Assistant usw.) sind aus diesem WLAN gesperrt.
# Die Codes am Schrank zeigen auf http://192.168.188.90:8080 - das ist die eigene Adresse
# des Pi und funktioniert deshalb auch aus dem Haus-Doku-WLAN.
set -euo pipefail

SSID="Haus-Doku"
VERBINDUNG="haus-doku"
HEIM_WLAN="netplan-wlan0-PGHB"
DISPATCHER="/etc/NetworkManager/dispatcher.d/90-haus-doku"

[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo ausführen."; exit 1; }

if [ "${1:-}" = "--entfernen" ]; then
    nmcli connection delete "$VERBINDUNG" 2>/dev/null || true
    rm -f "$DISPATCHER"
    nft delete table inet haus_doku 2>/dev/null || true
    nmcli connection modify "$HEIM_WLAN" connection.autoconnect yes
    nmcli connection up "$HEIM_WLAN" || true
    echo "Haus-Doku entfernt, Heim-WLAN wieder an."
    exit 0
fi

PASSWORT="${1:-}"
[ ${#PASSWORT} -ge 8 ] || { echo "Aufruf: sudo bash $0 'WLAN-PASSWORT' (mind. 8 Zeichen)"; exit 1; }
ip -4 addr show eth0 | grep -q "192.168.188.90/" || { echo "eth0 hat nicht 192.168.188.90 - abgebrochen."; exit 1; }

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
    udp dport { 53, 67 } accept
    tcp dport { 53, 8080 } accept
    icmp type echo-request accept
    drop
  }
  chain weiterleiten {
    type filter hook forward priority -10; policy accept;
    iifname "wlan0" drop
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
    wifi-sec.psk "$PASSWORT" \
    ipv4.method shared ipv4.addresses 10.42.0.1/24 ipv6.method disabled
nmcli connection up "$VERBINDUNG"

sleep 2
echo
nft list table inet haus_doku >/dev/null && echo "Abschottung aktiv." || echo "WARNUNG: Abschottung NICHT geladen!"
nmcli -f NAME,DEVICE,STATE connection show --active
echo
echo "Fertig. WLAN \"$SSID\" ist an. Test: Handy verbinden, http://192.168.188.90:8080 öffnen."
