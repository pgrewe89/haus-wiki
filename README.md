# Haus-Wiki

Zentrale, interaktive Dokumentation der Haustechnik. Läuft lokal auf dem Raspberry Pi im Heimnetz, ohne Cloud.
Einstieg ist der klickbare Schaltplan; jedes Element führt zu Kenndaten, Gerätetyp, Dokumenten und offenen Punkten.

## Grundprinzipien

- **Daten und Darstellung getrennt.** Alles Inhaltliche steht in YAML-Dateien. Die Website in `site/` wird daraus erzeugt und nie von Hand bearbeitet.
- **BMK verknüpft alles.** Jedes Element hat ein Betriebsmittelkennzeichen nach DIN EN 81346 (z. B. `-4F3`). Dateiname = BMK ohne Minus (`4F3.yaml`).
- **Schaltpläne im QElectroTech-Format.** Die `.qet`-Datei ist die einzige Quelle der Zeichnung. `werkzeuge/render.py` zeichnet daraus die SVG-Pläne; QElectroTech selbst wird nicht gebraucht, kann die Datei aber jederzeit öffnen.
- **Status je Element und je Wert:** `geprueft` (vor Ort oder per Dokument bestätigt), `ungeprueft` (aus dem Plan übernommen), `fehlt` (Angabe fehlt noch).
- **Keine geratenen Werte.** Was unklar ist, kommt unter `offene_punkte` und erscheint auf der Prüfliste.

## Ordner

```
wiki.yaml                 Titel, Repo-Link, Liste der Anlagen
offene-punkte.yaml        Prüfpunkte ohne festes Gerät
CHANGELOG.md              Was sich je Ausbaustufe geändert hat
anlagen/<anlage>/
  anlage.yaml             Name, Ort, Blätter
  plan/                   .qet-Quelle (+ ursprünglicher PDF-Plan zum Nachschlagen)
  elemente/<BMK>.yaml     ein Element pro Datei
typen/<typ>/typ.yaml      Gerätetyp (Hersteller, Modell) + Datenblätter im selben Ordner
dokumente/<anlage>/<BMK>/ Fotos, Messprotokolle zu einem Element
code/                     Software, z. B. ESPHome-YAML
werkzeuge/                build.py, render.py, check.py, qet_import.py, Vorlagen, CSS/JS
deploy/                   systemd-Benutzerdienste für den Pi (Webserver, Update-Timer)
site/                     erzeugte Website (nicht in Git)
```

## Ein Element pflegen

Beispiel `anlagen/verteilung/elemente/4F3.yaml`:

```yaml
bmk: "-4F3"
bezeichnung: "Vorsicherung Wallbox"
art: leitungsschutzschalter
blatt: 4
status: ungeprueft
werte:
  bemessung: { wert: "B25A", status: ungeprueft }
typ: null                 # Verweis auf typen/<id>, z. B. abb-s201
seriennummer: null
einbaudatum: null
links: []                 # - { titel: Weboberfläche, url: "http://..." }
etikett: "Wallbox"        # Kurztext auf dem Beschriftungsstreifen am Schrank
dokumente: []             # - { titel: Foto, datei: foto.jpg }  (liegt in dokumente/verteilung/4F3/)
offene_punkte:
  - "Bemessung B25A gegen Zuleitung -4W2 prüfen."
```

Nach der Prüfung vor Ort: Wert korrigieren, `status: geprueft` setzen, erledigten Punkt löschen.

## Pflege der Pläne

Pläne und Daten pflegt Claude. Jede Änderung kommt als Pull Request mit Vorher/Nachher-Bildern
der betroffenen Blätter; nach der Freigabe („passt“) wird gemergt und der Pi übernimmt sie automatisch.

Ablauf einer Planänderung:

1. `.qet` unter `anlagen/<anlage>/plan/` bearbeiten (Elemente, Leiter, Texte).
2. `python3 werkzeuge/qet_import.py anlagen/<anlage>` legt YAML-Dateien für neue BMK an (bestehende bleiben unberührt).
3. `python3 werkzeuge/check.py` zeigt Abweichungen zwischen Plan und Daten.
4. `python3 werkzeuge/build.py` und Sichtprüfung der Blätter.

## Codes am Schaltschrank

Die Doku ist rein digital; am Schrank hängen nur Codes, die hinführen:

- **Hinweisschild** an der Tür: QR-Code fürs WLAN „Haus-Doku“ (für Fremdfirmen) und QR-Code zur Startseite.
- **Beschriftungsstreifen** über den Geräten: BMK + Kurztext (`etikett` in der Element-YAML), je Feld so breit wie das
  Gerät (TE aus der Schaltschrankansicht). Jede Hutschiene bekommt einen Streifen über die volle Breite, auch leere Schienen. Erzeugt mit `python3 werkzeuge/streifen.py`, dazu Kabel-Schildchen.
- **3D-gedruckte Halter** zum Einschieben der Streifen: `python3 werkzeuge/halter.py` erzeugt STL-Dateien
  (je Hutschiene ein gleich breiter Halter über die volle Schienenbreite zum Aufkleben, auch für spätere Nachrüstung; Streifen von oben einschieben, stehend drucken mit Brim; dazu ein Kabelhalter für Kabelbinder). Braucht zusätzlich `manifold3d` und `trimesh`.
- Kurzlinks `/G/<BMK>/` gibt es weiterhin (z. B. für spätere Geräte-Codes, `codes.py --geraete-codes`).

Die Codes enthalten `adresse` aus `wiki.yaml`. Kurzlinks erzeugt `build.py`; die Codes selbst
`python3 werkzeuge/codes.py` (braucht zusätzlich `segno`, nur zum Erzeugen; WLAN-Code fürs Schild mit `HAUS_DOKU_WLAN='passwort'` davor). Ein neues Element bekommt
automatisch einen Kurzlink; aufgeklebte Codes bleiben gültig, solange `adresse` gleich bleibt.

**WLAN „Haus-Doku“:** Der Pi hängt per Kabel im Heimnetz und macht mit seinem WLAN-Chip ein eigenes
kleines WLAN auf. Darüber erreicht man das Wiki und das Internet, aber nichts im Heimnetz.
Einrichten bzw. entfernen (einmalig, braucht sudo):

```
sudo bash /home/claude/haus-wiki/deploy/haus-doku-wlan.sh 'WLAN-PASSWORT'
sudo bash /home/claude/haus-wiki/deploy/haus-doku-wlan.sh --entfernen
```

Das Passwort steht nicht im Repo; es steckt nur im WLAN-Code auf dem Schild.

## Bauen

```
python3 werkzeuge/check.py     # Widersprüche anzeigen
python3 werkzeuge/build.py     # Website nach site/ erzeugen
```

Benötigt: Python 3, PyYAML, Jinja2. Sonst nichts.

## Einrichtung auf dem Pi

Läuft auf `claude-pi` als Benutzerdienste (systemd `--user`), ohne sudo. Benötigt nur git, python3-yaml und python3-jinja2.

```
# Lesezugriff per Deploy-Key (nur lesen), Host-Alias in ~/.ssh/config:
#   Host github-haus-wiki / HostName github.com / User git / IdentityFile ~/.ssh/haus_wiki_deploy
git clone github-haus-wiki:pgrewe89/haus-wiki.git ~/haus-wiki
cd ~/haus-wiki && python3 werkzeuge/build.py

# Webserver auf Port 8080 und Aktualisierung alle 10 Minuten (git pull + bauen)
mkdir -p ~/.config/systemd/user && cp deploy/haus-wiki-* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now haus-wiki-web.service haus-wiki-update.timer

# Damit die Dienste ohne Anmeldung laufen (einmalig; auf claude-pi bereits aktiv)
loginctl enable-linger $USER
```

Danach ist das Wiki unter `http://<pi-adresse>:8080/` erreichbar (zurzeit http://192.168.188.90:8080/).
