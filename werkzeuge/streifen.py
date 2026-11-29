"""Erzeugt Beschriftungsstreifen zum Aufkleben über die Reiheneinbaugeräte.

Aufruf:  python3 werkzeuge/streifen.py [ausgabeordner]      (Standard: codes-ausgabe/)
Benötigt nur das, was das Wiki ohnehin braucht (PyYAML). Ergebnis: streifen.svg (A4 quer).

Woher die Maße kommen: aus dem Schaltschrank-Ansichtsblatt der .qet (bei der Verteilung Blatt 5).
Dort ist jedes Gerät ein Rechteck; 10 Einheiten Breite = 1 TE. Geräte mit gleicher Höhe
in derselben Spalte bilden eine Hutschienen-Reihe; jede Reihe wird ein Streifen.
Je Feld: BMK und der Kurztext aus dem Feld "etikett" der Element-YAML.
Breiten, die keine ganzen TE sind, meldet das Skript als Hinweis (nachmessen).
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import daten  # noqa: E402
import qet  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
TE_MM = 17.5            # Teilungseinheit nach DIN 43880
EINHEIT_JE_TE = 10      # in der Schaltschrankansicht: 10 Einheiten = 1 TE
HOEHE_MM = 14           # Höhe eines Streifens
SCHRIFT = "DejaVu Sans, Arial, Helvetica, sans-serif"
# Diese Arten sitzen nicht auf der Hutschiene oder haben eigene Beschriftung.
OHNE_STREIFEN = {"zaehler", "klemmenblock", "kabel", "klemmleiste"}


def text(x, y, inhalt, groesse, gewicht="normal", anker="middle", farbe="#000"):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-family="{SCHRIFT}" font-size="{groesse}" '
            f'font-weight="{gewicht}" text-anchor="{anker}" fill="{farbe}">{html.escape(inhalt)}</text>')


def _breite(zeile, groesse):
    return len(zeile) * 0.64 * groesse


def umbrechen(kurz, max_breite, start=2.6, minimum=1.8, max_zeilen=2):
    groesse = start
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
        if passt or groesse <= minimum:
            return zeilen[:max_zeilen], groesse, passt
        groesse = round(groesse - 0.1, 2)


def reihen(anlage):
    """Liste von Reihen; jede Reihe: Liste von (bmk, x_einheiten, breite_einheiten), links nach rechts."""
    ansicht = [b["nr"] for b in anlage["cfg"].get("blaetter", []) if b.get("ansicht")]
    blatt = next((b for b in anlage["plan"] if b["nr"] in ansicht), None)
    if not blatt:
        return []
    # Geräte: Rechtecke mit Gerätehöhe; die BMK-Beschriftung steht oben im Rechteck oder knapp
    # darüber und beginnt ein paar Einheiten links bis rechts von dessen linker Kante.
    rechtecke = [r for r in blatt["rechtecke"] if r[3] >= 40 and r[2] <= 60]
    geraete = []
    for t in blatt["texte"]:
        bmk = qet.bmk_normal(t["zeilen"][0])
        e = anlage["elemente"].get(bmk) if bmk else None
        if not e or e.get("art") in OHNE_STREIFEN:
            continue
        passend = [r for r in rechtecke if r[1] - 20 <= t["y"] <= r[1] + 5 and r[0] - 6 <= t["x"] < r[0] + r[2]]
        if not passend:
            continue
        x, y, b, h = min(passend, key=lambda r: (abs(r[0] - t["x"]), abs(r[1] - t["y"])))
        geraete.append((bmk, x, y, b, h))
    # Spalten = große Rechtecke (Schrankfelder), in denen die Geräte liegen
    felder = sorted([r for r in blatt["rechtecke"] if r[2] >= 100 and r[3] >= 150], key=lambda r: r[0])

    def feld(x):
        for i, f in enumerate(felder):
            if f[0] <= x < f[0] + f[2]:
                return i
        return -1

    gruppen = {}
    for bmk, x, y, b, h in geraete:
        schluessel = next((k for k in gruppen if k[0] == feld(x) and abs(k[1] - y) <= 10), (feld(x), y))
        gruppen.setdefault(schluessel, []).append((bmk, x, b))
    aus = []
    for _, liste in sorted(gruppen.items()):
        liste.sort(key=lambda g: g[1])
        start = liste[0][1]
        aus.append([(bmk, x - start, b) for bmk, x, b in liste])
    return aus


def streifen_svg(anlage, reihen_liste):
    b_seite, h_seite, rand = 297, 210, 12
    teile = [text(rand, 9, f"Beschriftungsstreifen {anlage['cfg'].get('name', '')} · 1 TE = {TE_MM} mm · "
                           "in 100 % drucken, an den grauen Linien schneiden", 3.2, "bold", "start")]
    y = rand + 4
    warnungen = []
    for reihe in reihen_liste:
        laenge = max(x + b for _, x, b in reihe) / EINHEIT_JE_TE * TE_MM
        if rand + laenge > b_seite - rand:
            warnungen.append(f"Reihe ab {reihe[0][0]} ist länger als die Seite")
        teile.append(f'<rect x="{rand}" y="{y}" width="{laenge:.2f}" height="{HOEHE_MM}" fill="none" '
                     f'stroke="#888" stroke-width="0.25"/>')
        for bmk, x, b in reihe:
            te = b / EINHEIT_JE_TE
            fx = rand + x / EINHEIT_JE_TE * TE_MM
            fb = te * TE_MM
            e = anlage["elemente"][bmk]
            ganz = abs(te - round(te)) < 0.01
            teile.append(f'<g><title>{html.escape(bmk + " " + (e.get("bezeichnung") or ""))} · {te:g} TE</title>'
                         f'<line x1="{fx:.2f}" y1="{y}" x2="{fx:.2f}" y2="{y + HOEHE_MM}" stroke="#888" stroke-width="0.25"/>')
            kurz = e.get("etikett") or ""
            zeilen, groesse = [], 0
            if kurz:
                zeilen, groesse, passt = umbrechen(kurz, fb - 1.4, start=3.0 if fb > 30 else 2.6)
                if not passt:
                    warnungen.append(f"{bmk}: Kurztext passt nicht")
            # BMK + Kurztext senkrecht mittig im Feld
            gesamt = 3.6 + len(zeilen) * (groesse + 0.7)
            oben = y + (HOEHE_MM - gesamt) / 2
            teile.append(text(fx + fb / 2, oben + 3.0, bmk, 3.6 if fb > 15 else 3.2, "bold"))
            for i, z in enumerate(zeilen):
                teile.append(text(fx + fb / 2, oben + 3.6 + (i + 1) * (groesse + 0.7), z, groesse))
            if not ganz:
                warnungen.append(f"{bmk}: Breite laut Plan {te:g} TE, bitte nachmessen")
            teile.append("</g>")
        y += HOEHE_MM + 6
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{b_seite}mm" height="{h_seite}mm" '
           f'viewBox="0 0 {b_seite} {h_seite}">\n<rect width="100%" height="100%" fill="#fff"/>\n'
           + "\n".join(teile) + "\n</svg>\n")
    return svg, warnungen


KABEL_B_MM = 38           # passt in den Kabelhalter (werkzeuge/halter.py, 40 mm lang)


def kabel_svg(anlage):
    """A4-Bogen mit Kabel-Schildchen (38 x 14 mm): BMK + Kurztext."""
    b_seite, h_seite, rand = 210, 297, 15
    kabel = sorted((bmk, e) for bmk, e in anlage["elemente"].items() if e.get("art") == "kabel")
    spalten = int((b_seite - 2 * rand) // KABEL_B_MM)
    teile = [text(rand, 10, f"Kabel-Schildchen {anlage['cfg'].get('name', '')} · {KABEL_B_MM} × {HOEHE_MM} mm · "
                           "in 100 % drucken", 3.2, "bold", "start")]
    for i, (bmk, e) in enumerate(kabel):
        x = rand + (i % spalten) * KABEL_B_MM
        y = rand + (i // spalten) * HOEHE_MM
        teile.append(f'<rect x="{x}" y="{y}" width="{KABEL_B_MM}" height="{HOEHE_MM}" fill="none" '
                     f'stroke="#888" stroke-width="0.25"/>')
        zeilen, groesse, _ = umbrechen(e.get("etikett") or "", KABEL_B_MM - 1.4, start=2.8)
        gesamt = 3.6 + len(zeilen) * (groesse + 0.7)
        oben = y + (HOEHE_MM - gesamt) / 2
        teile.append(text(x + KABEL_B_MM / 2, oben + 3.0, bmk, 3.6, "bold"))
        for j, z in enumerate(zeilen):
            teile.append(text(x + KABEL_B_MM / 2, oben + 3.6 + (j + 1) * (groesse + 0.7), z, groesse))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{b_seite}mm" height="{h_seite}mm" '
            f'viewBox="0 0 {b_seite} {h_seite}">\n<rect width="100%" height="100%" fill="#fff"/>\n'
            + "\n".join(teile) + "\n</svg>\n"), len(kabel)


def main():
    aus = Path(sys.argv[1]) if len(sys.argv) > 1 else WURZEL / "codes-ausgabe"
    aus.mkdir(parents=True, exist_ok=True)
    d = daten.lade(WURZEL)
    for aid, a in d["anlagen"].items():
        rl = reihen(a)
        if not rl:
            continue
        svg, warnungen = streifen_svg(a, rl)
        (aus / f"streifen-{aid}.svg").write_text(svg, encoding="utf-8")
        for r in rl:
            print(" | ".join(f"{bmk} {b / EINHEIT_JE_TE:g}TE" for bmk, _, b in r))
        ksvg, n = kabel_svg(a)
        if n:
            (aus / f"kabel-{aid}.svg").write_text(ksvg, encoding="utf-8")
            print(f"{n} Kabel-Schildchen -> {aus / f'kabel-{aid}.svg'}")
        for w in warnungen:
            print("HINWEIS", w)
        print(f"-> {aus / f'streifen-{aid}.svg'}")


if __name__ == "__main__":
    main()
