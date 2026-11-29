"""Erzeugt 3D-Druckdateien (STL) für Schildhalter am Schaltschrank.

Aufruf:  python3 werkzeuge/halter.py [ausgabeordner]      (Standard: codes-ausgabe/halter/)
Benötigt zusätzlich: manifold3d, trimesh (pip install manifold3d trimesh). Nur zum Erzeugen,
nicht für das Wiki und nicht auf dem Pi.

Zwei Bauformen für Papierstreifen 14 mm hoch:
  geraete-<n>TE.stl     Halter über einer Hutschiene, volle Schienenbreite (auch leere Schienen, für
                        Nachrüstung); je Breite eine Datei, so oft drucken wie angegeben. Der Streifen
                        (werkzeuge/streifen.py) wird VON OBEN eingeschoben.
                        Je Ende 1,5 mm Wand, der Halter ist also 3,5 mm länger als der Streifen.
                        Rückseite flach, mit doppelseitigem Klebeband aufkleben.
                        Druck STEHEND (liegt in der STL schon so): Unterkante aufs Bett, Schlitz
                        oben offen. Keine Überhänge; Brim 3-5 mm empfohlen (schmale Standfläche).
  kabel.stl             Kabelhalter für ein Kabel-Schildchen (38 x 14 mm), Einschub von der Seite.
                        Auf der Rückseite zwei Querrillen für Kabelbinder bis 4,8 mm Breite.
                        Druck flach auf der Rückseite, ohne Stützmaterial (Lippen 1,2 mm, Rillen
                        als 5-mm-Brücken).
0,2 mm Schichthöhe, PETG oder PLA.
"""
import sys
from pathlib import Path

import manifold3d as m3d
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import daten  # noqa: E402
import streifen  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent

# ---- Maße in mm (bei Bedarf hier anpassen) -------------------------------------------
STREIFEN_H = streifen.HOEHE_MM      # Höhe des Papierstreifens (14 mm)
SPIEL = 0.6                         # Luft für das Papier in der Breite (gesamt)
SCHLITZ = 0.7                       # Spalt für Papier (+ ggf. Klarsichtfolie)
WAND = 2.0                          # Seitenwand
LIPPE = 1.2                         # so weit greifen die Lippen über den Streifenrand
BODEN = 1.2                         # Rückwand (Geräte-Halter)
DECKE = 1.0                         # Dicke der Lippen oben
ANSCHLAG = 1.2                      # geschlossene Stirnseite links

KABEL_LAENGE = 40.0                 # Kabelhalter: Länge außen
KABEL_BODEN = 2.8                   # dickere Rückwand für die Kabelbinder-Rillen
BINDER_B = 5.0                      # Rille für Kabelbinder bis 4,8 mm
BINDER_T = 1.6                      # Rillentiefe
BINDER_ABSTAND = 8.0                # Rillenmitte vom Ende

INNEN = STREIFEN_H + SPIEL
BREITE = INNEN + 2 * WAND


def hohlraum(boden):
    """Querschnitt des Einschubs (y = Breite, z = Höhe): Schlitz für das Papier + Sichtfenster.
    Die Lippen über dem Schlitz (1,2 mm) sind kurze Überhänge, ohne Stützmaterial druckbar."""
    z_schlitz = boden + SCHLITZ
    z_oben = z_schlitz + DECKE
    schlitz = [(WAND, boden), (BREITE - WAND, boden), (BREITE - WAND, z_schlitz), (WAND, z_schlitz)]
    fenster = [(WAND + LIPPE, z_schlitz - 0.01), (BREITE - WAND - LIPPE, z_schlitz - 0.01),
               (BREITE - WAND - LIPPE, z_oben + 1), (WAND + LIPPE, z_oben + 1)]
    return m3d.CrossSection([schlitz]) + m3d.CrossSection([fenster])


def leiste(laenge, boden):
    """Halter: Block minus Einschub; x = Länge, y = Breite, z = Höhe. Links geschlossen (Anschlag)."""
    z_oben = boden + SCHLITZ + DECKE
    block = m3d.Manifold.cube([laenge, BREITE, z_oben])
    einschub = hohlraum(boden).extrude(laenge - ANSCHLAG + 1)          # Länge entlang z
    einschub = einschub.transform([[0, 0, 1, ANSCHLAG], [1, 0, 0, 0], [0, 1, 0, 0]])  # -> x, y, z
    return block - einschub


# Geräte-Halter (stehend, Einschub von oben)
G_ENDE = 1.5        # Wand an beiden Enden
G_LUFT = 0.5        # Luft für den Streifen in der Länge
G_UNTEN = 1.2       # Boden unter dem Streifen
G_HINTEN = 1.2      # Rückwand (Klebefläche)
G_VORNE = 1.0       # Lippen vorne


def geraetehalter(streifen_laenge):
    """x = Länge, y = Tiefe (0 = Rückseite), z = Höhe (0 = Unterkante, liegt auf dem Druckbett)."""
    laenge = streifen_laenge + G_LUFT + 2 * G_ENDE
    tiefe = G_HINTEN + SCHLITZ + G_VORNE
    hoehe = G_UNTEN + STREIFEN_H + 0.3
    block = m3d.Manifold.cube([laenge, tiefe, hoehe])
    schlitz = m3d.Manifold.cube([laenge - 2 * G_ENDE, SCHLITZ, hoehe]).translate([G_ENDE, G_HINTEN, G_UNTEN])
    fenster = m3d.Manifold.cube([laenge - 2 * (G_ENDE + LIPPE), G_VORNE + 1, hoehe]).translate(
        [G_ENDE + LIPPE, G_HINTEN + SCHLITZ - 0.01, G_UNTEN + LIPPE])
    return block - schlitz - fenster, (laenge, tiefe, hoehe)


def kabelhalter():
    k = leiste(KABEL_LAENGE, KABEL_BODEN)
    for x in (BINDER_ABSTAND, KABEL_LAENGE - BINDER_ABSTAND):
        rille = m3d.Manifold.cube([BINDER_B, BREITE + 2, BINDER_T]).translate([x - BINDER_B / 2, -1, 0])
        k = k - rille
    return k


def speichern(koerper, pfad):
    mesh = koerper.to_mesh()
    t = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    assert t.is_watertight, pfad
    t.export(pfad)
    return t


def main():
    aus = Path(sys.argv[1]) if len(sys.argv) > 1 else WURZEL / "codes-ausgabe" / "halter"
    aus.mkdir(parents=True, exist_ok=True)
    d = daten.lade(WURZEL)
    for alt in aus.glob("geraete-*.stl"):
        alt.unlink()
    # Ein Halter je Hutschiene über die volle Breite; gleiche Breiten -> eine Datei, mehrfach drucken.
    anzahl = {}
    for a in d["anlagen"].values():
        for r in streifen.reihen(a):
            te = r["laenge"] / streifen.EINHEIT_JE_TE
            anzahl.setdefault(te, []).append(r["name"])
    for te, namen in sorted(anzahl.items()):
        laenge = te * streifen.TE_MM
        name = f"geraete-{te:g}TE.stl"
        koerper, (l, t_, h) = geraetehalter(laenge)
        speichern(koerper, aus / name)
        print(f"{name}: {len(namen)}x drucken, Streifen {laenge:.1f} mm, Halter {l:.1f} x {t_:.1f} x {h:.1f} mm (L x T x H)")
    t = speichern(kabelhalter(), aus / "kabel.stl")
    print(f"kabel.stl: {KABEL_LAENGE:.1f} x {BREITE:.1f} x {t.bounds[1][2]:.1f} mm")


if __name__ == "__main__":
    main()
