"""Erzeugt Beschriftungsstreifen zum Aufkleben über die Reiheneinbaugeräte.

Aufruf:  python3 werkzeuge/streifen.py [ausgabeordner]      (Standard: codes-ausgabe/)
Benötigt nur das, was das Wiki ohnehin braucht (PyYAML). Ergebnis: streifen.svg (A4 quer).
Druckt der Drucker trotz 100 % zu klein (Prüfmaß unten auf dem Bogen nachmessen), mit
--massstab=<100 / gemessene mm> ausgleichen, z. B. 97 mm gemessen -> --massstab=1.031.

Woher die Maße kommen: aus dem Schaltschrank-Ansichtsblatt der .qet (bei der Verteilung Blatt 5).
Dort ist jedes Gerät ein Rechteck; 10 Einheiten Breite = 1 TE. Jede Hutschiene wird ein Streifen
über die volle Schienenbreite, auch leere Schienen (für spätere Nachrüstung); freie Plätze bleiben leer.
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
    """Alle Hutschienen-Reihen der Schaltschrankansicht, auch leere (für spätere Nachrüstung).

    Jede Reihe: {"name": Text, "laenge": Breite der Hutschiene in Einheiten,
                 "geraete": [([bmk, ...], x_einheiten ab Schienenanfang, breite_einheiten), ...]}.
    Mehrere BMK auf einem Platz: das erste ist das Gerät auf der Schiene, die weiteren sitzen dahinter.
    Hutschienen sind im Plan flache Rechtecke (ca. 20 hoch, 100-130 breit) innerhalb eines
    Schrankfelds. Geräte, die auf keiner gezeichneten Schiene sitzen, bilden eine eigene Reihe
    mit der Schienenbreite ihres Feldes.
    """
    ansicht = [b["nr"] for b in anlage["cfg"].get("blaetter", []) if b.get("ansicht")]
    blatt = next((b for b in anlage["plan"] if b["nr"] in ansicht), None)
    if not blatt:
        return []
    alle = blatt["rechtecke"]
    felder = sorted([r for r in alle if r[2] >= 100 and r[3] >= 150 and r[1] <= min(f[1] for f in alle if f[3] >= 150)],
                    key=lambda r: r[0])

    def feld(x, y=None):
        for i, f in enumerate(felder):
            if f[0] <= x < f[0] + f[2] and (y is None or f[1] <= y < f[1] + f[3]):
                return i
        return -1

    schienen = sorted([r for r in alle if 100 <= r[2] <= 130 and 15 <= r[3] <= 25 and feld(r[0], r[1]) >= 0],
                      key=lambda r: (feld(r[0]), r[1]))
    # Geräte: Rechtecke mit Gerätehöhe; die BMK-Beschriftung steht oben im Rechteck oder knapp
    # darüber und beginnt ein paar Einheiten links bis rechts von dessen linker Kante.
    rechtecke = [r for r in alle if r[3] >= 40 and r[2] <= 60]
    geraete = []
    bmk_texte = set()
    for t in blatt["texte"]:
        bmk = qet.bmk_normal(t["zeilen"][0])
        e = anlage["elemente"].get(bmk) if bmk else None
        if e:
            bmk_texte.add(id(t))
        if not e or e.get("art") in OHNE_STREIFEN:
            continue
        # Beschriftung über dem Gerät oder darin (z. B. "2P1 dahinter": sitzt hinter einem anderen Gerät)
        passend = [r for r in rechtecke if r[1] - 20 <= t["y"] <= r[1] + r[3] and r[0] - 6 <= t["x"] < r[0] + r[2]]
        if not passend:
            continue
        x, y, b, h = min(passend, key=lambda r: (abs(r[0] - t["x"]), abs(r[1] - t["y"])))
        geraete.append((bmk, x, y, b, h))

    reihen_ = {}   # (feld, y) -> [x0, laenge, geraete]
    for s in schienen:
        reihen_[(feld(s[0]), s[1])] = [s[0], s[2], []]
    gezeichnet = set(reihen_)
    for bmk, x, y, b, h in geraete:
        f = feld(x)
        schiene = next((k for k in reihen_ if k[0] == f and y <= k[1] + 10 <= y + h and
                        reihen_[k][0] <= x < reihen_[k][0] + reihen_[k][1]), None)
        if schiene is None:   # nicht auf einer gezeichneten Schiene: eigene Reihe im Feld
            schiene = next((k for k in reihen_ if k[0] == f and abs(k[1] - y) <= 10 and k not in gezeichnet), None)
            if schiene is None:
                im_feld = [s for s in schienen if feld(s[0]) == f]
                x0 = min((s[0] for s in im_feld), default=x)
                laenge = max((s[2] for s in im_feld), default=b)
                schiene = (f, y)
                reihen_[schiene] = [x0, laenge, []]
        gleich = next((g for g in reihen_[schiene][2] if g[1] == x and g[2] == b), None)
        if gleich:   # mehrere Geräte auf demselben Platz (eins sitzt hinter dem anderen)
            gleich[0].append(bmk)
        else:
            reihen_[schiene][2].append(([bmk], x, b))

    aus = []
    nummer = {}
    for (f, y), (x0, laenge, liste) in sorted(reihen_.items()):
        nummer[f] = nummer.get(f, 0) + 1
        # Beschriftung der Reihe aus dem Plan (z. B. "Photovoltaik" rechts neben dem Feld)
        f_ende = felder[f][0] + felder[f][2]
        in_geraet = lambda t: any(r[0] <= t["x"] < r[0] + r[2] and r[1] <= t["y"] < r[1] + r[3] for r in rechtecke)
        titel = [t["zeilen"][0] for t in blatt["texte"] if id(t) not in bmk_texte and abs(t["y"] - (y + 10)) <= 20
                 and not in_geraet(t)
                 and (x0 <= t["x"] < x0 + laenge or (f_ende <= t["x"] <= f_ende + 60 and feld(t["x"]) < 0))]
        name = " · ".join([f"Feld {f + 1}", f"Reihe {nummer[f]}"] + titel)
        liste.sort(key=lambda g: g[1])
        aus.append({"name": name, "laenge": laenge, "geraete": [(bmks, x - x0, b) for bmks, x, b in liste]})
    return aus


def pruefmass(x, y):
    """100-mm-Linie mit cm-Strichen: nach dem Druck nachmessen, ob wirklich in 100 % gedruckt wurde."""
    teile = [f'<line x1="{x}" y1="{y}" x2="{x + 100}" y2="{y}" stroke="#000" stroke-width="0.3"/>']
    for i in range(11):
        lang = 3 if i in (0, 5, 10) else 1.5
        teile.append(f'<line x1="{x + i * 10}" y1="{y - lang}" x2="{x + i * 10}" y2="{y}" stroke="#000" stroke-width="0.3"/>')
    teile.append(text(x, y + 4, "Prüfmaß: muss genau 100 mm sein, sonst mit --massstab ausgleichen", 2.6, "normal", "start"))
    return "".join(teile)


MASSSTAB = 1.0   # Druckkorrektur, z. B. 1.031 wenn der Drucker trotz 100 % nur 97 % druckt (--massstab=1.031)


def seite(b, h, teile):
    """SVG-Seite in mm; der Inhalt wird mit MASSSTAB vergrößert, die Seite bleibt A4."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{b}mm" height="{h}mm" viewBox="0 0 {b} {h}">\n'
            f'<rect width="100%" height="100%" fill="#fff"/>\n<g transform="scale({MASSSTAB})">\n'
            + "\n".join(teile) + "\n</g>\n</svg>\n")


def streifen_svg(anlage, reihen_liste):
    b_seite, h_seite, rand = 297, 210, 12
    teile = [text(rand, 9, f"Beschriftungsstreifen {anlage['cfg'].get('name', '')} · 1 TE = {TE_MM} mm · "
                           "in 100 % drucken, an den grauen Linien schneiden", 3.2, "bold", "start")]
    y = rand + 4
    warnungen = []
    for r in reihen_liste:
        reihe = r["geraete"]
        laenge = r["laenge"] / EINHEIT_JE_TE * TE_MM
        if rand + laenge > b_seite - rand:
            warnungen.append(f"{r['name']} ist länger als die Seite")
        teile.append(text(rand + laenge + 3, y + HOEHE_MM / 2 + 1.1, r["name"], 2.6, "normal", "start", "#888"))
        teile.append(f'<rect x="{rand}" y="{y}" width="{laenge:.2f}" height="{HOEHE_MM}" fill="none" '
                     f'stroke="#888" stroke-width="0.25"/>')
        for bmks, x, b in reihe:
            bmk = " · ".join(bmks)
            te = b / EINHEIT_JE_TE
            fx = rand + x / EINHEIT_JE_TE * TE_MM
            fb = te * TE_MM
            e = anlage["elemente"][bmks[0]]
            ganz = abs(te - round(te)) < 0.01
            teile.append(f'<g><title>{html.escape(bmk + " " + (e.get("bezeichnung") or ""))} · {te:g} TE</title>'
                         f'<line x1="{fx:.2f}" y1="{y}" x2="{fx:.2f}" y2="{y + HOEHE_MM}" stroke="#888" stroke-width="0.25"/>'
                         f'<line x1="{fx + fb:.2f}" y1="{y}" x2="{fx + fb:.2f}" y2="{y + HOEHE_MM}" stroke="#888" stroke-width="0.25"/>')
            kurz = " · ".join(filter(None, (anlage["elemente"][k].get("etikett") for k in bmks)))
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
        y += HOEHE_MM   # Streifen ohne Abstand: ein Schnitt zwischen zwei Streifen reicht
    teile.append(pruefmass(rand, min(y + 8, h_seite - 8)))
    return seite(b_seite, h_seite, teile), warnungen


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
    teile.append(pruefmass(rand, rand + (len(kabel) // spalten + 1) * HOEHE_MM + 8))
    return seite(b_seite, h_seite, teile), len(kabel)


def main():
    global MASSSTAB
    argumente = [a for a in sys.argv[1:] if not a.startswith("--")]
    for a in sys.argv[1:]:
        if a.startswith("--massstab="):
            MASSSTAB = float(a.split("=", 1)[1])
    aus = Path(argumente[0]) if argumente else WURZEL / "codes-ausgabe"
    aus.mkdir(parents=True, exist_ok=True)
    d = daten.lade(WURZEL)
    for aid, a in d["anlagen"].items():
        rl = reihen(a)
        if not rl:
            continue
        svg, warnungen = streifen_svg(a, rl)
        (aus / f"streifen-{aid}.svg").write_text(svg, encoding="utf-8")
        for r in rl:
            print(f"{r['name']}: {r['laenge'] / EINHEIT_JE_TE:g} TE |",
                  " | ".join(f"{' + '.join(bmks)} {b / EINHEIT_JE_TE:g}TE" for bmks, _, b in r["geraete"]) or "leer")
        ksvg, n = kabel_svg(a)
        if n:
            (aus / f"kabel-{aid}.svg").write_text(ksvg, encoding="utf-8")
            print(f"{n} Kabel-Schildchen -> {aus / f'kabel-{aid}.svg'}")
        for w in warnungen:
            print("HINWEIS", w)
        print(f"-> {aus / f'streifen-{aid}.svg'}")


if __name__ == "__main__":
    main()
