# MakerSpace Bonn Styleguide

Überarbeitungsentwurf (Version 2026-11) des Styleguides des MakerSpace Bonn e.V., auf Basis der Version vom 15.02.2026.

**Online lesen:** https://makerspacebonn.github.io/msb-styleguide/

Oben in der Navigation blendet der Schalter „Änderungen zeigen“ alle Hinweise auf Änderungen gegenüber der Vorversion ein oder aus.

## Inhalt

| Pfad | Was |
|---|---|
| `index.html` | Der Styleguide (gebaut, eigenständig, Logos eingebettet) |
| `styleguide-2026-11-entwurf.pdf` | Druckfassung (A4) |
| `logos/` | Logo horizontal mit/ohne Claim, vertikal, Linienlogo (Werbemittel), Cube – jeweils Farbe, Negativ, Weiß, Schwarz (SVG und PNG). Dateinamen beginnen mit `makerspace-bonn-`. `makerspace-bonn-logos.zip` enthält alle und wird von `src/build.py` erzeugt |
| `src/template.html` | Quelle des Styleguides – **hier bearbeiten** |
| `src/build.py` | Baut `index.html` (Logos einbetten, Kontrasttabelle berechnen, Hell/Dunkel-Palette erzeugen und prüfen; bricht ab, wenn eine Farbrolle unter den WCAG-Kontrast fällt) |
| `src/logo_svgs.py` | Baut die Logo-SVGs (Signet aus `logos/makerspace-bonn-cube-farbe.svg`, Wortmarke aus Montserrat, Proportionen nach dem alten Guide) |
| `src/logo_pngs.mjs` | Rendert aus jeder `logos/*.svg` das PNG daneben |
| `src/versionen.json` | Versionen mit Datum, Uhrzeit und Beschreibung (Quelle für Titel, Navigation, Fuß und Änderungsprotokoll) |
| `src/test_build.py` | Tests für die Versionslogik |
| `.githooks/pre-commit` | Prüft vor jedem Commit: Tests, Kontraste, Versionseintrag, `index.html` aktuell |

## Ändern

1. `src/template.html` bearbeiten.
2. `python3 src/build.py` ausführen.
3. Vor dem Commit die Version eintragen: `python3 src/build.py --version "Was sich geändert hat"`. Das legt eine neue Version an (Jahr-Monat.Nummer, z. B. 2026-11.7) mit Datum und Uhrzeit. Wer danach noch etwas ändert, ruft es vor dem Commit einfach noch einmal auf: Dann wird die offene Version aktualisiert, keine neue angelegt.
4. Optional PDF neu erzeugen: `index.html` im Browser öffnen → Drucken → Als PDF sichern (Schalter vorher nach Wunsch setzen).

Einmalig pro Klon: `git config core.hooksPath .githooks`. Dann verweigert Git den Commit, wenn eine Änderung keine Version hat oder `index.html` nicht neu gebaut ist.

Für den Druck die SVGs verwenden. Die PNGs entstehen aus den SVGs. Logos neu bauen:

```bash
uv run --with fonttools --with uharfbuzz --with picosvg python src/logo_svgs.py   # braucht Montserrat (Variable Font) in ~/Library/Fonts
node src/logo_pngs.mjs
```

Die Wortmarke ist aus Montserrat Bold (Name) und Medium (Claim) nachgebaut; eine Vektor-Originaldatei gab es nicht. Die Cube-SVGs sind die Quelle des Signets und werden nicht generiert.
