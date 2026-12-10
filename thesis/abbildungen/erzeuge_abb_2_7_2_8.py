"""Erzeugt Abb. 2.7 (Embeddings lernen) und Abb. 2.8 (Kontextvektoren) als SVG, PNG und PDF.
Rein grafisch, je Abbildung zwei Zustände; Erklärung steht in der Bildunterschrift. Positionen schematisch.
Aufruf aus thesis/: python3 abbildungen/erzeuge_abb_2_7_2_8.py (braucht cairosvg)."""
import random
from pathlib import Path
import cairosvg

BASIS = Path(__file__).resolve().parent.parent
OR, BL, GR, RD = '#e8a33d', '#4a7bbf', '#3c8c5a', '#c0504d'
W, H = 760, 300


def svg(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            '<defs><marker id="pf" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#555"/></marker></defs>'
            f'<rect width="{W}" height="{H}" fill="#fff"/>{body}</svg>')


def rahmen(x):
    return f'<rect x="{x}" y="20" width="300" height="260" rx="10" fill="#f3f6fb" stroke="#c9d3e3"/>'


def pfeil():
    return '<line x1="345" y1="150" x2="415" y2="150" stroke="#555" stroke-width="3" marker-end="url(#pf)"/>'


def p(x, y, c, r=8, extra=''):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" {extra}/>'


def gruppe(cx, cy, n, rnd, streu=22):
    return [(cx + rnd.uniform(-streu, streu), cy + rnd.uniform(-streu, streu)) for _ in range(n)]


# ---------- Abb. 2.7: vor dem Training zufällig, nach dem Training nach Bedeutung gruppiert
rnd = random.Random(7)
farben = [BL] * 5 + [GR] * 5 + [OR] * 5
b = rahmen(20) + rahmen(440) + pfeil()
for c in farben:
    b += p(rnd.uniform(45, 295), rnd.uniform(45, 255), c)
for c, (cx, cy) in [(BL, (530, 85)), (GR, (680, 120)), (OR, (560, 220))]:
    for x, y in gruppe(cx, cy, 5, rnd):
        b += p(x, y, c)
A = svg(b)

# ---------- Abb. 2.8: ein Vektor je Token, danach ein Vektor je Vorkommen
rnd = random.Random(3)
b = rahmen(20) + rahmen(440) + pfeil()
blau, gruen = gruppe(95, 85, 5, rnd, 24), gruppe(245, 215, 5, rnd, 24)
for ox in (0, 420):   # gleiche Gruppen in beiden Zuständen
    b += ''.join(p(x + ox, y, BL) for x, y in blau) + ''.join(p(x + ox, y, GR) for x, y in gruen)
b += p(170, 150, OR, 11)
# rechts: früherer Ort blass, zwei Vorkommen in den Gruppen
b += p(590, 150, OR, 11, 'fill-opacity="0.25"')
for x, y in [(548, 108), (632, 192)]:
    b += f'<line x1="590" y1="150" x2="{x}" y2="{y}" stroke="{OR}" stroke-width="2" stroke-dasharray="5,4"/>'
    b += p(x, y, OR, 11)
C = svg(b)

for name, s in [('abb_2_7_embeddings_lernen', A), ('abb_2_8_kontextvektoren', C)]:
    (BASIS / 'abbildungen' / f'{name}.svg').write_text(s, encoding='utf-8')
    cairosvg.svg2pdf(bytestring=s.encode(), write_to=str(BASIS / 'latex' / 'figures' / f'{name}.pdf'))
    cairosvg.svg2png(bytestring=s.encode(), write_to=str(BASIS / 'abbildungen' / f'{name}.png'), scale=2)
