"""Erzeugt die QR-Codes für den Schaltschrank (Vorlagen zum Drucken der Aufkleber).

Aufruf:  python3 werkzeuge/codes.py [ausgabeordner]      (Standard: codes-ausgabe/)
Benötigt zusätzlich: segno (pip install segno). Nur zum Erzeugen der Codes nötig,
nicht für das Wiki selbst und nicht auf dem Pi.

Erzeugt:
  schild.svg        Hinweisschild für die Schranktür: WLAN + Doku öffnen (A6)
  doku.svg/.png     QR-Code zur Startseite des Wikis
  etiketten.svg     Bogen mit einem kleinen Code je BMK (A4), zum Ausschneiden/Abgleich
  einzeln/<BMK>.svg/.png  je Element ein Code mit BMK darunter, z. B. für den Etikettendrucker

Die Codes enthalten die Adresse aus wiki.yaml ("adresse") und den Kurzlink /G/<BMK>/.
Die Kurzlinks erzeugt build.py; sie bleiben stabil, auch wenn sich Seiten im Wiki ändern.
"""
import html
import io
import sys
from pathlib import Path

import segno

sys.path.insert(0, str(Path(__file__).parent))
import daten  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent

ETIKETT_QR_MM = 12      # Kantenlänge des QR-Codes auf einem Geräte-Etikett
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
    teile.append(text(49, 64, "Im Hausnetz nicht nötig.", 3.2, "normal", "start"))
    # 2. Doku
    teile.append(text(10, 86, "2. Doku öffnen", 4.6, "bold", "start"))
    teile.append(qr_pfad(qr(adresse.upper() + "/"), 10, 89, 34))
    teile.append(text(49, 99, "Startseite mit dem", 3.2, "normal", "start"))
    teile.append(text(49, 103.5, "Schaltplan.", 3.2, "normal", "start"))
    teile.append(text(49, 110, adresse.replace("http://", ""), 3.2, "bold", "start"))
    # Hinweis Geräte-Codes
    teile.append(text(b / 2, 133, "Tipp: Die kleinen Codes an den Geräten", 3.3))
    teile.append(text(b / 2, 137.5, "führen direkt zur jeweiligen Geräteseite.", 3.3))
    return svg(b, h, "\n".join(teile))


def etikett(code_text, bmk, kante=ETIKETT_QR_MM):
    """Einzelnes Etikett: Code + BMK darunter."""
    hoehe = kante + 4.5
    inhalt = qr_pfad(qr(code_text), 0, 0, kante) + text(kante / 2, kante + 3.6, bmk, 3.4, "bold")
    return svg(kante, hoehe, inhalt)


def bogen(eintraege, kante=ETIKETT_QR_MM):
    """A4-Bogen mit allen Etiketten im Raster, Schnittlinien hellgrau."""
    b, h, rand = 210, 297, 10
    zelle_b, zelle_h = kante + 8, kante + 9
    spalten = int((b - 2 * rand) // zelle_b)
    teile = [text(rand, rand - 2, "Geräte-Codes Haus-Wiki – Kurzlink /G/<BMK>/", 3.5, "bold", "start")]
    for i, (code_text, bmk, bez) in enumerate(eintraege):
        x = rand + (i % spalten) * zelle_b
        y = rand + 2 + (i // spalten) * zelle_h
        teile.append(f'<rect x="{x}" y="{y}" width="{zelle_b}" height="{zelle_h}" fill="none" '
                     f'stroke="#ccc" stroke-width="0.2"/>')
        teile.append(qr_pfad(qr(code_text), x + 4, y + 1, kante))
        teile.append(text(x + zelle_b / 2, y + kante + 4.6, bmk, 3.2, "bold"))
        teile.append(f"<title>{html.escape(bmk + ' ' + (bez or ''))}</title>")
    return svg(b, h, "\n".join(teile))


def png(code_text, ziel):
    puffer = io.BytesIO()
    qr(code_text).save(puffer, kind="png", scale=20, border=2)
    ziel.write_bytes(puffer.getvalue())


def main():
    aus = Path(sys.argv[1]) if len(sys.argv) > 1 else WURZEL / "codes-ausgabe"
    d = daten.lade(WURZEL)
    adresse = (d["wiki"].get("adresse") or "").rstrip("/")
    if not adresse:
        sys.exit("wiki.yaml: 'adresse' fehlt")
    # Großgeschrieben passt die Adresse in den Alphanumerik-Modus: kleinerer Code, gleiche Wirkung.
    basis = adresse.upper()
    wlan = d["wiki"].get("wlan_qr")  # wird gesetzt, sobald das WLAN eingerichtet ist (nicht im Repo)

    (aus / "einzeln").mkdir(parents=True, exist_ok=True)
    (aus / "schild.svg").write_text(schild(adresse, wlan), encoding="utf-8")
    (aus / "doku.svg").write_text(svg(40, 40, qr_pfad(qr(basis + "/"), 0, 0, 40)), encoding="utf-8")
    png(basis + "/", aus / "doku.png")

    eintraege = []
    for a in d["anlagen"].values():
        for bmk, e in sorted(a["elemente"].items(), key=lambda kv: (kv[1].get("blatt") or 0, kv[0])):
            c = daten.code(bmk)
            inhalt = f"{basis}/G/{c}"
            eintraege.append((inhalt, bmk, e.get("bezeichnung")))
            (aus / "einzeln" / f"{c}.svg").write_text(etikett(inhalt, bmk), encoding="utf-8")
            png(inhalt, aus / "einzeln" / f"{c}.png")
    (aus / "etiketten.svg").write_text(bogen(eintraege), encoding="utf-8")
    print(f"{len(eintraege)} Geräte-Codes + Schild -> {aus}")
    print(f"Beispiel: {eintraege[0][0]}  (QR Version {qr(eintraege[0][0]).version}, {qr(eintraege[0][0]).mode})")


if __name__ == "__main__":
    main()
