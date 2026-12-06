# Änderungen

Jede Ausbaustufe bekommt hier einen kurzen Eintrag. Die einzelnen Änderungen stehen zusätzlich in der Git-Historie.

## Vorbereitung Zählerplatz-Umbau (29.11.2026)

- Prüfliste: drei neue Punkte zum Umbau vor dem Westnetz-Termin am 03.12.2026 (Typen der Vaillant-Wärmepumpe, §14a-Anbindung per EEBus/Relais, Dokumentation von RfZ und APZ nach dem Einbau).
- Noch keine Änderung am Schaltplan: RfZ, APZ und die Steuerleitung werden eingezeichnet, sobald sie verbaut sind.
- 230-V-Versorgung RfZ/APZ: Ölflex hinter der 6,3-A-Feinsicherung im DEHN -1F2 (Entscheidung Pascal, 29.11.2026).
- -1P1 (Z1, links): EMH 1 EMH00 1666 1869; -1P3 (Z2, rechts): EMH 1 EMH00 1666 1863; beide eHZB Zweirichtungszähler, gesetzt 03.12.2026, Fotos hinterlegt, **geprüft**.
- -1F2: eingebaut (Statusanzeige grün), Foto hinterlegt, **geprüft**.
- Alter efr-Zähler: Endstände 1.8.0 = 2700 kWh, 2.8.0 = 5271 kWh, Fotos bei -1P1.
- -1F2: Abgänge für RfZ/APZ eingetragen (2 Steckklemmen N/L, kein PE, laut Aufdruck), **geprüft**.

## WLAN „Haus-Doku“ (29.11.2026)

- Streifen liegen auf dem Bogen ohne Abstand untereinander: ein Schnitt zwischen zwei Streifen reicht.
- -3P1 PV-Smartmeter ist nur **vorgesehen**: im Plan gestrichelt und grau, in der Schrankansicht ohne Füllung; auf dem Streifen „Reserve Smartmeter“. Neues Feld `eingebaut: false` in der Element-YAML.
- -2P1 (Shelly) sitzt **hinter dem FI -2F1**, nicht daneben: in der Schrankansicht ins -2F1-Feld verlegt, der Platz links davon bleibt frei; auf dem Streifen stehen beide Kennzeichen und Kurztexte.
- Energiezähler-Symbole (Victron, Shelly): Adern reichen jetzt bis an den Kasten (vorher kleine Lücke).
- Druckkorrektur `streifen.py --massstab=…` und 100-mm-Prüfmaß auf den Bögen.
- Beschriftungsstreifen zum Aufkleben über die Geräte: `werkzeuge/streifen.py` liest alle Hutschienen (auch leere, für Nachrüstung) und Gerätebreiten (TE) aus der Schaltschrankansicht (Blatt 5); je Feld BMK + Kurztext aus dem neuen Feld `etikett`.
- Kabel-Schildchen (38 × 14 mm) für alle Kabel, ebenfalls aus `streifen.py`.
- 3D-Druck-Halter `werkzeuge/halter.py` (STL): Halter je Hutschiene über die volle Schienenbreite (12 TE, eine STL für alle Reihen) zum Aufkleben (Streifen von oben einschieben, stehend gedruckt), Kabelhalter mit Rillen für Kabelbinder.
- Kleine QR-Codes je Gerät nicht mehr im Standard (nur noch mit `codes.py --geraete-codes`); das Schild verweist stattdessen auf die Kennzeichen.

- Pi hängt jetzt per Netzwerkkabel unter 192.168.188.90; Wiki und Geräte-Codes geprüft.
- `deploy/haus-doku-wlan.sh`: richtet am Pi das WLAN „Haus-Doku“ ein. Besucher erreichen das Wiki und das Internet, aber nichts im Heimnetz und keine anderen Dienste auf dem Pi.

## QR-Codes für den Schaltschrank (28.11.2026)

- Kurzlinks je Element: `/G/<BMK>/` (z. B. http://192.168.188.90:8080/G/4F3/) leitet auf die Geräteseite weiter. Die Codes am Schrank zeigen nur auf diese Kurzlinks und bleiben gültig, auch wenn sich Seiten im Wiki ändern.
- `wiki.yaml`: neue Angabe `adresse` (Adresse des Wikis, steckt in den Codes).
- Neues Werkzeug `werkzeuge/codes.py`: erzeugt das Hinweisschild für die Schranktür (WLAN + Doku öffnen), den Doku-Code und je BMK ein Etikett genau 1 TE breit (17,5 mm, Code 15 mm) mit Beschriftung. Braucht zusätzlich `segno`, nur zum Erzeugen, nicht auf dem Pi.
- `check.py` meldet, wenn ein Kurzlink über mehrere Anlagen nicht eindeutig ist.
- Prüfliste: feste IP des Pi (erledigt) und WLAN „Haus-Doku“ (wartet auf Netzwerkkabel am Pi) ergänzt.

## Prüfung vor Ort: Blatt 2 Wärmepumpe (28.11.2026)

- -2F1 FI Typ B: ABB F204 B, 40 A, 30 mA, **geprüft**.
- -2F2: ABB S203 C16, **geprüft**; dort wird die Spannung für das Smartmeter abgegriffen.
- -2F3: Widerspruch geklärt, es ist ein **C16** (ABB S201 C16). Beschreibung im Plan von "B16A" auf "C16A" korrigiert.
- -2P1: kein Victron EM540, sondern ein **Shelly 3EM-63 Gen3** (in Home Assistant "WP Stromzähler"). Symbol im Plan ersetzt, Hinweis "Spannung von -2F2" ergänzt.
- Neuer Gerätetyp `shelly-3em-63-gen3`; Fotos hinterlegt.

## Prüfung vor Ort: Blatt 1 Einspeisung (28.11.2026)

- Hausanschlusskasten bekommt das BMK -1F0: NH00-Sicherungen 50A (EFEN gL/gI), laut Foto vom 28.11.2026 **geprüft**; Foto hinterlegt.
- -1W1: NYM-J 5x16 mm² vom HAK zum Schienensystem des Zählerschranks, **geprüft**.
- Einbauort: Zählerschrank und HAK im Keller, Technikraum.
- -1F1 SLS-Schalter: ABB S751/3-E35 (35 A, 25 kA) per Foto bestätigt, **geprüft**; Foto hinterlegt.
- -1F2 Überspannungsschutz: DEHNshield ZP Basic 909 396 per Foto bestätigt (Gerätedaten **geprüft**), noch nicht eingebaut; Fotos hinterlegt.
- -1P1 und -1P3 (Z1, Z2): Zählersetzung durch Westnetz am 03.12.2026 vermerkt. Bisheriger Zähler (efr, Nr. 1 EFR23 7510 0152) in der Prüfliste vermerkt.
- -1P2 ESS-Smartmeter: Carlo Gavazzi EM540 (im Plan "Victron EM540"), SN KX0630161001A, **geprüft**; neuer Gerätetyp `carlo-gavazzi-em540`; Foto hinterlegt.
- -1F3, -1F4: Siemens 5SG7133 (D02, 63 A) mit D02-Sicherungen 32 A, **geprüft** (Bestätigung Pascal); neuer Gerätetyp `siemens-5sg7133`; Foto hinterlegt.
- -1S1, -1S2: Hager SH363N 63 A per Foto **geprüft**; -1X1 Klemmblock (L1–L3, N, PE) **geprüft**, Hersteller fehlt noch; Fotos hinterlegt.
- -1W2 (PEN im HAK → PAS) und -1W3 (Überspannungsschutz → PAS): NYY-J 1x16 mm², Anfang und Ende eingetragen, **geprüft** (Angabe Pascal). PAS im Heizungsraum, Erdung über Kreuzerder.

## Pi-Einrichtung (27.10.2026)

- Wiki läuft auf `claude-pi` unter http://192.168.188.90:8080/ und aktualisiert sich alle 10 Minuten von `main`.
- `deploy/` auf Benutzerdienste ohne sudo umgestellt (Python-Webserver statt Caddy), Anleitung im README angepasst.

## Stufe 1: Hauptverteilung (27.10.2026)

- Grundgerüst: YAML-Daten je BMK, Gerätetypen, Generator `werkzeuge/build.py`, Prüfung `werkzeuge/check.py`.
- Schaltplan "Elektroverteilung 2026" übernommen: QElectroTech-Datei unter `anlagen/verteilung/plan/`, der ursprüngliche PDF-Plan liegt daneben zum Nachschlagen.
- Eigener Renderer `werkzeuge/render.py`: zeichnet alle Blätter direkt aus der .qet als SVG. Kein QElectroTech und kein PDF-Export mehr nötig; abgeglichen gegen den PDF-Plan.
- Alle 5 Blätter klickbar (Einspeisung, Wärmepumpe, Photovoltaik, Haus 1, Schaltschrankansicht). Die Klickflächen kommen aus den Positionen in der .qet-Datei.
- 41 Elemente angelegt, alle mit Status **ungeprüft**. Bezeichnungen aus der BMK-Legende (Blatt 5), Werte aus den Feldern der .qet-Datei.
- 7 Gerätetypen angelegt (ABB S201, S203, F204 B, S751/3-E35, Hager SH363N, Victron EM540, DEHN 909396), noch ohne Datenblätter.
- Prüfliste mit den ersten Widersprüchen aus dem Plan, u. a. -2F3 (C16A oder B16A?), -1P3 (BMK ohne Minus), -4F3/-4W2 (B25A an 5x2,5 mm²).
- Einrichtung auf dem Pi vorbereitet: `deploy/` mit systemd-Timer und Caddy-Konfiguration.
- Automatische Prüfung bei jedem Pull Request (GitHub Actions: `check.py` und `build.py`).
