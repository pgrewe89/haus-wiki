"""Erzeugt 3D-Druckdateien (STL) für Schildhalter am Schaltschrank.

Aufruf:  python3 werkzeuge/halter.py [ausgabeordner]      (Standard: codes-ausgabe/halter/)
Benötigt zusätzlich: manifold3d, trimesh (pip install manifold3d trimesh). Nur zum Erzeugen,
nicht für das Wiki und nicht auf dem Pi.

Zwei Bauformen mit gleichem Einschub-Profil (Papierstreifen 14 mm hoch, von der Seite einschieben):
  geraete-<reihe>.stl   Halter über einer Hutschienen-Reihe, so lang wie die Reihe (TE aus
                        der Schaltschrankansicht, wie werkzeuge/streifen.py). Rückseite flach,
                        wird mit doppelseitigem Klebeband aufgeklebt.
  kabel.stl             Kabelhalter für ein Kabel-Schildchen (38 x 14 mm). Auf der Rückseite zwei
                        Querrillen für Kabelbinder bis 4,8 mm Breite.

Druck: flach auf der Rückseite liegend, ohne Stützmaterial, 0,2 mm Schichthöhe, PETG oder PLA.
Überhänge: nur die Lippen (1,2 mm) und die Rillendecken als kurze Brücken (5 mm).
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
    for aid, a in d["anlagen"].items():
        for reihe in streifen.reihen(a):
            laenge = max(x + b for _, x, b in reihe) / streifen.EINHEIT_JE_TE * streifen.TE_MM
            name = f"geraete-{reihe[0][0].lstrip('-')}-bis-{reihe[-1][0].lstrip('-')}.stl"
            t = speichern(leiste(laenge, BODEN), aus / name)
            print(f"{name}: {laenge:.1f} x {BREITE:.1f} x {t.bounds[1][2]:.1f} mm")
    t = speichern(kabelhalter(), aus / "kabel.stl")
    print(f"kabel.stl: {KABEL_LAENGE:.1f} x {BREITE:.1f} x {t.bounds[1][2]:.1f} mm")


if __name__ == "__main__":
    main()
