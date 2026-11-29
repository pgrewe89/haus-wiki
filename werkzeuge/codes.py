"""Erzeugt die QR-Codes für den Schaltschrank (Vorlagen zum Drucken der Aufkleber).

Aufruf:  python3 werkzeuge/codes.py [ausgabeordner]      (Standard: codes-ausgabe/)
Benötigt zusätzlich: segno (pip install segno). Nur zum Erzeugen der Codes nötig,
nicht für das Wiki selbst und nicht auf dem Pi.

Erzeugt:
  schild.svg        Hinweisschild für die Schranktür: WLAN + Doku öffnen (A6)
  doku.svg/.png     QR-Code zur Startseite des Wikis
  nur mit --geraete-codes (zurzeit nicht genutzt, Beschriftung macht werkzeuge/streifen.py):
  etiketten.svg     Bogen mit einem kleinen Code je BMK (A4)
  einzeln/<BMK>.svg/.png  je Element ein Code mit BMK darunter

Die Codes enthalten die Adresse aus wiki.yaml ("adresse") und den Kurzlink /G/<BMK>/.
Die Kurzlinks erzeugt build.py; sie bleiben stabil, auch wenn sich Seiten im Wiki ändern.
"""
import html
import io
import os
import sys
from pathlib import Path

import segno

sys.path.insert(0, str(Path(__file__).parent))
import daten  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent

# Geräte-Etikett: genau 1 TE breit (Teilungseinheit Reiheneinbaugerät, 17,5 mm), damit die
# Codes im Raster der Hutschiene nebeneinander passen. QR 15 mm -> Modul ca. 0,5 mm.
ETIKETT_B_MM = 17.5
ETIKETT_H_MM = 27      # QR + BMK + zwei Zeilen Kurztext ("etikett" in der Element-YAML)
ETIKETT_QR_MM = 15
KURZ_SCHRIFT_MM = 2.3  # ca. 6,5 pt; wird bei Bedarf bis 1,8 mm verkleinert
SCHRIFT = "DejaVu Sans, Arial, Helvetica, sans-serif"


def qr(text):
    # Fehlerkorrektur M: verträgt Kratzer/Schmutz im Schrank, bleibt trotzdem klein.
    return segno.make_qr(text, error="m", boost_error=False)


def qr_pfad(code, x, y, kante):
    """QR-Code als SVG-<path> an (x, y) mit Kantenlänge kante (inkl. 2 Module Rand)."""
    matrix = list(code.matrix_iter(border=2))
    n = len(matrix)
    m = kante / n
    teile = []
    for zi, zeile in enumerate(matrix):
        si = 0
        while si < n:
            if zeile[si]:
                start = si
                while si < n and zeile[si]:
                    si += 1
                teile.append(f"M{x + start * m:.3f} {y + zi * m:.3f}h{(si - start) * m:.3f}v{m:.3f}h{-(si - start) * m:.3f}z")
            else:
                si += 1
    return f'<rect x="{x}" y="{y}" width="{kante}" height="{kante}" fill="#fff"/><path d="{"".join(teile)}" fill="#000"/>'


def svg(breite, hoehe, inhalt):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{breite}mm" height="{hoehe}mm" '
            f'viewBox="0 0 {breite} {hoehe}">\n<rect width="100%" height="100%" fill="#fff"/>\n{inhalt}\n</svg>\n')


def text(x, y, inhalt, groesse, gewicht="normal", anker="middle"):
    return (f'<text x="{x}" y="{y}" font-family="{SCHRIFT}" font-size="{groesse}" font-weight="{gewicht}" '
            f'text-anchor="{anker}">{html.escape(inhalt)}</text>')


def schild(adresse, wlan):
    """A6-Hinweisschild. wlan: Inhalt des WLAN-QR-Codes oder None (Platzhalter)."""
    b, h = 105, 148
    teile = [
        f'<rect x="3" y="3" width="{b - 6}" height="{h - 6}" rx="3" fill="none" stroke="#000" stroke-width="0.6"/>',
        text(b / 2, 16, "Dokumentation Haustechnik", 6.2, "bold"),
        text(b / 2, 23, "Schaltpläne, Geräte, Datenblätter – digital", 3.6),
    ]
    # 1. WLAN
    teile.append(text(10, 35, "1. WLAN verbinden", 4.6, "bold", "start"))
    if wlan:
        teile.append(qr_pfad(qr(wlan), 10, 38, 34))
    else:
        teile.append('<rect x="10" y="38" width="34" height="34" fill="none" stroke="#888" '
                     'stroke-width="0.4" stroke-dasharray="2 1.5"/>')
        teile.append(text(27, 54, "folgt", 3.6))
    teile.append(text(49, 48, "WLAN „Haus-Doku“", 3.6, "normal", "start"))
    teile.append(text(49, 54, "Code mit der Handy-", 3.2, "normal", "start"))
    teile.append(text(49, 58.5, "Kamera scannen.", 3.2, "normal", "start"))
    teile.append(text(49, 64, "Mit Internetzugang.", 3.2, "normal", "start"))
    # 2. Doku
    teile.append(text(10, 86, "2. Doku öffnen", 4.6, "bold", "start"))
    teile.append(qr_pfad(qr(adresse.upper() + "/"), 10, 89, 34))
    teile.append(text(49, 99, "Startseite mit dem", 3.2, "normal", "start"))
    teile.append(text(49, 103.5, "Schaltplan.", 3.2, "normal", "start"))
    teile.append(text(49, 110, adresse.replace("http://", ""), 3.2, "bold", "start"))
    # Hinweis Geräte-Codes
    teile.append(text(b / 2, 133, "Die Kennzeichen über den Geräten (z. B. -4F3)", 3.3))
    teile.append(text(b / 2, 137.5, "stehen genauso im Schaltplan.", 3.3))
    return svg(b, h, "\n".join(teile))


def _breite(zeile, groesse):
    """Grobe Textbreite in mm für eine serifenlose Schrift (Mittelwert je Zeichen)."""
    return len(zeile) * 0.64 * groesse


def umbrechen(kurz, max_breite=ETIKETT_B_MM - 1.0, max_zeilen=2):
    """Kurztext auf max. 2 Zeilen umbrechen; Schrift wird verkleinert, bis es passt."""
    groesse = KURZ_SCHRIFT_MM
    while True:
        zeilen, akt = [], ""
        for wort in kurz.split():
            probe = f"{akt} {wort}".strip()
            if _breite(probe, groesse) <= max_breite or not akt:
                akt = probe
            else:
                zeilen.append(akt)
                akt = wort
        zeilen.append(akt)
        passt = len(zeilen) <= max_zeilen and all(_breite(z, groesse) <= max_breite for z in zeilen)
        if passt or groesse <= 1.8:
            return zeilen[:max_zeilen], groesse, passt
        groesse = round(groesse - 0.1, 2)


def etikett_inhalt(code_text, bmk, kurz=None, x=0, y=0):
    """Etikett 1 TE breit: Code oben mittig, BMK darunter, darunter bis zu 2 Zeilen Kurztext."""
    rand = (ETIKETT_B_MM - ETIKETT_QR_MM) / 2
    teile = [qr_pfad(qr(code_text), x + rand, y + 0.6, ETIKETT_QR_MM),
             text(x + ETIKETT_B_MM / 2, y + ETIKETT_QR_MM + 4.0, bmk, 3.6, "bold")]
    if kurz:
        zeilen, groesse, _ = umbrechen(kurz)
        for i, z in enumerate(zeilen):
            teile.append(text(x + ETIKETT_B_MM / 2, y + ETIKETT_QR_MM + 7.0 + i * (groesse + 0.5), z, groesse))
    return "".join(teile)


def etikett(code_text, bmk, kurz=None):
    """Einzelnes Etikett als eigene Datei, z. B. für den Etikettendrucker."""
    return svg(ETIKETT_B_MM, ETIKETT_H_MM, etikett_inhalt(code_text, bmk, kurz))


def bogen(eintraege):
    """A4-Bogen: Etiketten lückenlos im TE-Raster (17,5 mm), Schnittlinien hellgrau.
    In 100 % drucken (nicht "an Seite anpassen"), sonst stimmt die Breite nicht."""
    b, h, rand = 210, 297, 17.5
    spalten = int((b - 2 * rand) // ETIKETT_B_MM)
    teile = [text(rand, 12, "Geräte-Codes Haus-Wiki · je Etikett 1 TE (17,5 mm) · in 100 % drucken",
                  3.2, "bold", "start")]
    for i, (code_text, bmk, bez, kurz) in enumerate(eintraege):
        x = rand + (i % spalten) * ETIKETT_B_MM
        y = rand + (i // spalten) * ETIKETT_H_MM
        teile.append(f'<g><title>{html.escape(bmk + " " + (bez or ""))}</title>'
                     f'<rect x="{x}" y="{y}" width="{ETIKETT_B_MM}" height="{ETIKETT_H_MM}" fill="none" '
                     f'stroke="#bbb" stroke-width="0.15"/>{etikett_inhalt(code_text, bmk, kurz, x, y)}</g>')
    return svg(b, h, "\n".join(teile))


def png(code_text, ziel):
    puffer = io.BytesIO()
    qr(code_text).save(puffer, kind="png", scale=20, border=2)
    ziel.write_bytes(puffer.getvalue())


def main():
    argumente = [a for a in sys.argv[1:] if not a.startswith("--")]
    geraete_codes = "--geraete-codes" in sys.argv  # kleine QR-Etiketten je Gerät (zurzeit nicht genutzt)
    aus = Path(argumente[0]) if argumente else WURZEL / "codes-ausgabe"
    d = daten.lade(WURZEL)
    adresse = (d["wiki"].get("adresse") or "").rstrip("/")
    if not adresse:
        sys.exit("wiki.yaml: 'adresse' fehlt")
    # Großgeschrieben passt die Adresse in den Alphanumerik-Modus: kleinerer Code, gleiche Wirkung.
    basis = adresse.upper()
    # WLAN-Code: Passwort nie ins Repo. Aufruf z. B. HAUS_DOKU_WLAN='passwort' python3 werkzeuge/codes.py
    pw = os.environ.get("HAUS_DOKU_WLAN")
    wlan = f"WIFI:T:WPA;S:Haus-Doku;P:{pw};;" if pw else None

    aus.mkdir(parents=True, exist_ok=True)
    (aus / "schild.svg").write_text(schild(adresse, wlan), encoding="utf-8")
    (aus / "doku.svg").write_text(svg(40, 40, qr_pfad(qr(basis + "/"), 0, 0, 40)), encoding="utf-8")
    png(basis + "/", aus / "doku.png")
    print(f"Schild + Doku-Code -> {aus}")
    if not geraete_codes:
        return

    (aus / "einzeln").mkdir(parents=True, exist_ok=True)
    eintraege = []
    for a in d["anlagen"].values():
        for bmk, e in sorted(a["elemente"].items(), key=lambda kv: (kv[1].get("blatt") or 0, kv[0])):
            c = daten.code(bmk)
            inhalt = f"{basis}/G/{c}"
            kurz = e.get("etikett")
            if kurz and not umbrechen(kurz)[2]:
                print(f"WARNUNG {bmk}: Kurztext „{kurz}“ passt nicht auf 2 Zeilen, bitte kürzen")
            eintraege.append((inhalt, bmk, e.get("bezeichnung"), kurz))
            (aus / "einzeln" / f"{c}.svg").write_text(etikett(inhalt, bmk, kurz), encoding="utf-8")
            png(inhalt, aus / "einzeln" / f"{c}.png")
    (aus / "etiketten.svg").write_text(bogen(eintraege), encoding="utf-8")
    print(f"{len(eintraege)} Geräte-Codes + Schild -> {aus}")


if __name__ == "__main__":
    main()
