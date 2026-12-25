"""Baut die Logo-SVGs (horizontal mit/ohne Claim, vertikal; je Farbe, Negativ, Weiß, Schwarz) nach logos/.

Signet: Geometrie aus logos/makerspace-bonn-cube-farbe.svg (unverändert). Wortmarke: Montserrat Bold (Name) und Medium (Claim),
als Outlines mit Kerning. Dazu das Linienlogo für Werbemittel (Cube und Name auf einer Zeile). Proportionen nach dem alten Styleguide V2026-02-15 (S. 9-12); Maße in Pixeln der
früheren Logo-PNGs (horizontal 1044x318, vertikal 417x650), die diesem Guide entsprechen.

Aufruf: uv run --with fonttools --with uharfbuzz --with picosvg python src/logo_svgs.py [Montserrat-VariableFont_wght.ttf]
Danach die PNGs neu rendern: node src/logo_pngs.mjs
"""
import io
import pathlib
import re
import sys

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'logos'
VF = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / 'Library/Fonts/Montserrat-VariableFont_wght.ttf'

FARBEN = {'farbe': ('#1E1C19', '#5EB130'), 'negativ': ('#FFFFFF', '#5EB130'),
          'weiss': ('#FFFFFF', '#FFFFFF'), 'schwarz': ('#1E1C19', '#1E1C19')}  # (Schrift, Signet): Tinte, Markengrün
NAME_W, CLAIM_W = 700, 500  # Bold, Medium (alter Guide S. 9)
CLAIM = 'Eine offene Werkstatt für Bonn. Für alle.'

_fonts = {}


def font(wght):
    if wght not in _fonts:
        buf = io.BytesIO()
        instantiateVariableFont(TTFont(VF), {'wght': wght}).save(buf)
        data = buf.getvalue()
        _fonts[wght] = (TTFont(io.BytesIO(data)), hb.Font(hb.Face(data)))
    return _fonts[wght]


def setzen(text, wght, size, ls):
    """Glyphen mit Kerning und Laufweite ls (px): [(glyph, x in Font-Einheiten)], Skalierung, Font."""
    tt, hbf = font(wght)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbf, buf, {'kern': True, 'liga': False})
    namen = tt.getGlyphOrder()
    s = size / tt['head'].unitsPerEm
    x, out = 0, []
    glyphen = list(zip(buf.glyph_infos, buf.glyph_positions))
    for i, (info, pos) in enumerate(glyphen):
        out.append((namen[info.codepoint], x))
        x += pos.x_advance + (ls / s if i < len(glyphen) - 1 else 0)
    return out, s, tt


def tinte(text, wght, size, ls):
    """Tintenbox in px, y nach oben: (xmin, ymin, xmax, ymax)."""
    out, s, tt = setzen(text, wght, size, ls)
    gs, b = tt.getGlyphSet(), None
    for g, x in out:
        bp = BoundsPen(gs)
        gs[g].draw(TransformPen(bp, (1, 0, 0, 1, x, 0)))
        if bp.bounds:
            b = bp.bounds if b is None else (min(b[0], bp.bounds[0]), min(b[1], bp.bounds[1]),
                                             max(b[2], bp.bounds[2]), max(b[3], bp.bounds[3]))
    return tuple(v * s for v in b)


def einpassen(text, wght, box):
    """Schriftgröße aus der Tintenhöhe, Laufweite aus der Tintenbreite von box (x0, y0, x1, y1, Pixel inklusive)."""
    x0, y0, x1, y1 = box
    b = tinte(text, wght, 100, 0)
    size = 100 * (y1 - y0 + 1) / (b[3] - b[1])
    b = tinte(text, wght, size, 0)
    return size, ((x1 - x0 + 1) - (b[2] - b[0])) / (len(setzen(text, wght, size, 0)[0]) - 1)


def pfad(text, wght, size, ls, links, oben):
    """SVG-Pfad, Tinte beginnt bei (links, oben); y nach unten."""
    out, s, tt = setzen(text, wght, size, ls)
    gs = tt.getGlyphSet()
    b = tinte(text, wght, size, ls)
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.2f}'.rstrip('0').rstrip('.'))
    for g, x in out:
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, links - b[0] + x * s, oben + b[3])))
    return pen.getCommands()


def blocksatz(text, wght, size, ls, box):
    """Zeile im Blocksatz: erstes Wort bündig mit box[0], letztes mit box[2], gleiche Wortabstände dazwischen.
    Gemeinsame Grundlinie, Tintenoberkante der Zeile bei box[1]."""
    liste = text.split(' ')
    grundlinie = box[1] + tinte(text, wght, size, ls)[3]
    boxen = [tinte(w, wght, size, ls) for w in liste]
    abstand = ((box[2] + 1 - box[0]) - sum(b[2] - b[0] for b in boxen)) / (len(liste) - 1)
    x, teile = box[0], []
    for w, b in zip(liste, boxen):
        teile.append(pfad(w, wght, size, ls, x, grundlinie - b[3]))
        x += (b[2] - b[0]) + abstand
    return ' '.join(teile)


SIGNET = (OUT / 'makerspace-bonn-cube-farbe.svg').read_text()
SIGNET_VB = [float(v) for v in re.search(r'viewBox="([^"]+)"', SIGNET).group(1).split()]
SIGNET_G = re.sub(r' fill="#[0-9A-Fa-f]+"', '', re.search(r'<g transform=.*</g>\s*</g>', SIGNET, re.S).group(0))


def signet(x0, y0, x1, y1):
    s = min((x1 - x0) / SIGNET_VB[2], (y1 - y0) / SIGNET_VB[3])
    dx = x0 + ((x1 - x0) - SIGNET_VB[2] * s) / 2
    dy = y0 + ((y1 - y0) - SIGNET_VB[3] * s) / 2
    return f'<g class="signet" transform="translate({dx:.3f},{dy:.3f}) scale({s:.5f})">{SIGNET_G}</g>'


def schreiben(name, boxen, teile, label):
    """Ein SVG je Farbversion; viewBox eng um alle Boxen (Pixel inklusive), ohne Schutzraum."""
    x0, y0 = min(b[0] for b in boxen), min(b[1] for b in boxen)
    x1, y1 = max(b[2] for b in boxen) + 1, max(b[3] for b in boxen) + 1
    for f, (schrift, marke) in FARBEN.items():
        (OUT / f'makerspace-bonn-{name}-{f}.svg').write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.2f} {y0:.2f} {x1 - x0:.2f} {y1 - y0:.2f}" '
            f'role="img" aria-label="{label}">\n<style>.schrift{{fill:{schrift}}}.signet{{fill:{marke}}}</style>\n'
            + '\n'.join([signet(*boxen[0])] + [f'<path class="schrift" d="{d}"/>' for d in teile]) + '\n</svg>\n')


# Horizontal mit Claim (alter Guide S. 9): Abstand Cube -> Name = Y, Name -> Claim = 1/2 Y, Claim so breit wie der Name.
CUBE_H = (0, 1, 279, 316)
NAME_H = (326, 116, 1041, 185)
CLAIM_H = (326, 192, 1042, 217)
ns, nls = einpassen('MakerSpace Bonn', NAME_W, NAME_H)
cs, cls = einpassen(CLAIM, CLAIM_W, CLAIM_H)
schreiben('logo-h', [CUBE_H, NAME_H, CLAIM_H], [
    blocksatz('MakerSpace Bonn', NAME_W, ns, nls, NAME_H),
    blocksatz(CLAIM, CLAIM_W, cs, cls, CLAIM_H),
], 'MakerSpace Bonn – Eine offene Werkstatt für Bonn. Für alle.')

# Horizontal ohne Claim (alter Guide S. 10), relativ zum Cube (X = Breite, H = Höhe):
# Abstand Cube -> Name 0,162 X (= Y), Name 3,71 X breit, Tintenhöhe inkl. p 0,324 H, mittig zum Cube.
X, H, mitte = CUBE_H[2] - CUBE_H[0], CUBE_H[3] - CUBE_H[1], (CUBE_H[1] + CUBE_H[3]) / 2
links = CUBE_H[2] + 0.162 * X
NAME_OC = (links, mitte - 0.162 * H, links + 3.71 * X, mitte + 0.162 * H)
os_, ols = einpassen('MakerSpace Bonn', NAME_W, NAME_OC)
schreiben('logo-h-ohne-claim', [CUBE_H, NAME_OC],
          [pfad('MakerSpace Bonn', NAME_W, os_, ols, NAME_OC[0], NAME_OC[1])], 'MakerSpace Bonn')

# Vertikal (alter Guide S. 12): Abstand Cube -> Name = Y, Schriftzug so breit wie der Cube.
CUBE_V = (1, 0, 416, 469)
MAKERSPACE_V = (1, 523, 415, 582)
BONN_V = (119, 605, 289, 649)
vs, vls = einpassen('MakerSpace', NAME_W, MAKERSPACE_V)
schreiben('logo-v', [CUBE_V, MAKERSPACE_V, BONN_V], [
    pfad('MakerSpace', NAME_W, vs, vls, *MAKERSPACE_V[:2]),
    pfad('Bonn', NAME_W, vs, vls, *BONN_V[:2]),
], 'MakerSpace Bonn')

print(f'Name {ns:.1f} px, Claim {cs:.1f} px, ohne Claim {os_:.1f} px, vertikal {vs:.1f} px -> {OUT}')

# Linienlogo (Werbemittel, z. B. Kugelschreiber): Cube und Name auf einer Zeile.
# Signet in mittlerer Strichstärke (zwischen normal und "fett für klein": Balken 110 statt 88 von 1000 Breite),
# Höhe 1,2 x (Oberkante Versal bis Unterkante p), mittig zur Versalhöhe; Abstand Signet -> Name so weit wie zwischen „MakerSpace“ und „Bonn“; Laufweite +2 %.
from picosvg.svg import SVG  # noqa: E402
from picosvg.svg_pathops import union  # noqa: E402
from picosvg.svg_types import SVGPath  # noqa: E402

_kontur = 0.022 * SIGNET_VB[2] / 0.26458333  # Konturbreite in den lokalen Einheiten der Signet-Pfade
_pico = SVG.fromstring(SIGNET.replace('fill="#5EB130"', f'fill="#5EB130" stroke="#5EB130" stroke-width="{_kontur:.4f}" '
                                      'stroke-linejoin="miter" stroke-miterlimit="4"')).topicosvg()
_teile = [SVGPath(d=e.get('d')) for e in _pico.svg_root.iter() if e.tag.endswith('path')]
SIGNET_MITTEL = SVGPath.from_commands(union([t.as_cmd_seq() for t in _teile], ['nonzero'] * len(_teile)))
_mb = SIGNET_MITTEL.bounding_box()

GROESSE, LAUFWEITE = 100, 2
versal = tinte('M', NAME_W, GROESSE, 0)[3]
zeile = tinte('MakerSpace Bonn', NAME_W, GROESSE, LAUFWEITE)
grundlinie = 200
hoehe = 1.2 * (versal - zeile[1])
breite = hoehe * _mb.w / _mb.h
mitte_l = grundlinie - versal / 2
s = hoehe / _mb.h
CUBE_L = (0, mitte_l - hoehe / 2, breite, mitte_l + hoehe / 2)
_w = lambda t: (lambda b: b[2] - b[0])(tinte(t, NAME_W, GROESSE, LAUFWEITE))
wortabstand = _w('MakerSpace Bonn') - _w('MakerSpace') - _w('Bonn')  # Tinte e -> Tinte B
links_l = breite + wortabstand
NAME_L = (links_l, grundlinie - zeile[3], links_l + zeile[2] - zeile[0], grundlinie - zeile[1])
name_l = pfad('MakerSpace Bonn', NAME_W, GROESSE, LAUFWEITE, NAME_L[0], NAME_L[1])
x0, y0, x1, y1 = 0, min(CUBE_L[1], NAME_L[1]), NAME_L[2], max(CUBE_L[3], NAME_L[3])
for f, (schrift, marke) in FARBEN.items():
    (OUT / f'makerspace-bonn-logo-linie-{f}.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.2f} {y0:.2f} {x1 - x0:.2f} {y1 - y0:.2f}" '
        f'role="img" aria-label="MakerSpace Bonn">\n<style>.schrift{{fill:{schrift}}}.signet{{fill:{marke}}}</style>\n'
        f'<path class="signet" transform="translate({-_mb.x * s:.3f},{CUBE_L[1] - _mb.y * s:.3f}) scale({s:.5f})" d="{SIGNET_MITTEL.d}"/>\n'
        f'<path class="schrift" d="{name_l}"/>\n</svg>\n')
print(f'Linienlogo {(x1 - x0) / (y1 - y0):.1f}:1, Abstand {wortabstand:.1f} (vorher {0.4 * versal:.1f})')
