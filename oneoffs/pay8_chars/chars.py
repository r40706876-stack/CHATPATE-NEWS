"""8वें वेतन आयोग रील के लिए: अम्मा (people2d की लॉक डिज़ाइन) + रमेश (नया पोस्टमैन साथी, उसी puppet नाप में).
हर पोज़ 680x1040 पारदर्शी PNG — गोलू/भैया के hd फ़्रेम वाला ही आकार."""
import sys, os
sys.path.insert(0, os.environ.get('GDS_LIFE', 'core/gds_life'))
from gfx import *
from gfx import eye, mouth
from people2d import amma_head2, amma_body, _face, AM_SK
import cairocffi as cairo
import gfx, people2d
# ── गोलू/भैया वाली शैली: पतली लाइन, सपाट रंग, छोटा सिर ──
_ST, _LIN, _RAD = gfx.stroke, gfx.lin, gfx.rad
def _st(c, col, w, a=1): _ST(c, col, w * .62, a)
def _flat(stops):
    cs = [gfx.rgb(s[1]) for s in stops]; av = "#%02x%02x%02x" % tuple(int(255 * sum(x[i] for x in cs) / len(cs)) for i in range(3))
    return [(o, gfx.mix(col, av, .72), a) for o, col, a in stops]
def _lin(x0, y0, x1, y1, stops): return _LIN(x0, y0, x1, y1, _flat(stops))
def _rad(cx, cy, r0, r1, stops, cx1=None, cy1=None): return _RAD(cx, cy, r0, r1, _flat(stops), cx1, cy1)
for m in (gfx, people2d): m.stroke, m.lin, m.rad = _st, _lin, _rad
stroke, lin, rad = _st, _lin, _rad
def small_head(c, fn, e, k=.85):
    c.save(); c.translate(171, 238); c.scale(k, k); c.translate(-171, -238); fn(c, e); c.restore()
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
os.makedirs(OUT, exist_ok=True)
RM_SK, RM_HI, RM_SH = "#EBB07E", "#F5C79C", "#CF9060"
KH1, KH2 = "#CDB27A", "#B39860"

def laddoo(c, x, y, r=11):
    ell(c, x, y, r, r); c.set_source(rad(x - 3, y - 3, 1, r, [(0, "#FFD36A", 1), (1, "#E59A22", 1)])); c.fill_preserve(); stroke(c, INK, 2)
    for k in range(5):
        ell(c, x - 5 + (k * 7) % 11, y - 4 + (k * 5) % 9, 1.4, 1.4); fill(c, "#B8741A"); c.fill()

def ladoo_box(c, x, y):
    rr(c, x - 34, y - 12, 68, 34, 6); c.set_source(lin(x, y - 12, x, y + 22, [(0, "#F26B3A", 1), (1, "#C9471F", 1)])); c.fill_preserve(); stroke(c, INK, 3)
    for i in range(3): laddoo(c, x - 18 + i * 18, y - 14, 9)

def ramesh_head(c, e, ink=INK):
    e = dict(e); e["lidc"] = RM_HI
    _face(c, RM_SK, RM_HI, RM_SH, ink)
    # काले घने बाल, बाईं माँग
    c.move_to(96, 140); c.curve_to(88, 88, 120, 58, 175, 56); c.curve_to(228, 58, 254, 92, 246, 140)
    c.curve_to(236, 106, 214, 92, 186, 94); c.curve_to(160, 82, 132, 90, 118, 104); c.curve_to(106, 116, 100, 128, 96, 140); c.close_path()
    c.set_source(lin(171, 56, 171, 140, [(0, "#2B2220", 1), (1, "#16110F", 1)])); c.fill_preserve(); stroke(c, ink, 3)
    c.move_to(140, 66); c.curve_to(150, 74, 152, 84, 148, 94); stroke(c, "#4A3C36", 3, .8)
    sh = 12 * e["turn"]
    for i, bx in enumerate((136, 199)):
        x = bx + sh * .62; by = 118 - 6 * e["brow_up"]; s = e["brow_sad"]
        pts = [(x - 14, by + 5 + 5 * s), (x - 2, by - s), (x + 13, by + 3 - 11 * s)] if i == 0 else [(x - 14, by + 3 - 11 * s), (x - 2, by - s), (x + 13, by + 5 + 5 * s)]
        smooth(c, pts); stroke(c, "#1E1614", 7)
    for bx in (136, 199): eye(c, bx + sh * .62, 144, e, ink)
    nx = 169 + sh
    smooth(c, [(nx, 152), (nx + 6, 168), (nx - 1, 172)]); stroke(c, "#8E5236", 3.2)
    mouth(c, nx, 198, e, ink)
    if e["blush"] > 0:
        for x in (118, 220): ell(c, x, 176, 11, 6); fill(c, "#D9785E", .4 * e["blush"]); c.fill()

def ramesh_body(c, ink=INK, arms=None, box=None):
    for sg in (-1, 1):   # पैंट + जूते
        x = 170 + sg * 30
        rr(c, x - 24, 380, 48, 100, 10); c.set_source(lin(x, 380, x, 480, [(0, KH2, 1), (1, "#8C703C", 1)])); c.fill_preserve(); stroke(c, ink, 3)
        rr(c, x - 28 + sg * 4, 474, 56, 18, 8); fill(c, "#2E2420"); c.fill_preserve(); stroke(c, ink, 2.5)
    rr(c, 95, 239, 148, 160, 30)
    c.set_source(lin(95, 239, 243, 399, [(0, KH1, 1), (1, KH2, 1)])); c.fill_preserve(); stroke(c, ink, 4)
    c.move_to(170, 246); c.line_to(170, 396); stroke(c, "#8C703C", 2.5)
    for y in (280, 315, 350): c.arc(176, y, 3.5, 0, TAU); fill(c, "#5A4520"); c.fill()
    for sg in (-1, 1):   # जेबें
        x = 170 + sg * 38
        rr(c, x - 20, 276, 40, 34, 5); stroke(c, "#8C703C", 2.5); c.move_to(x - 20, 288); c.line_to(x + 20, 288); stroke(c, "#8C703C", 2.5)
    rr(c, 196, 254, 34, 16, 4); fill(c, "#B3262B"); c.fill()   # लाल नेम-पट्टी
    L, R = arms or ([(105, 259), (92, 312), (125, 352)], [(235, 259), (250, 312), (212, 352)])
    for pts in (L, R): arm(c, pts, skin=RM_SK, sleeve=KH1)
    rr(c, 150, 211, 38, 43, 10); outline_fill(c, RM_SK, ink, 3)
    if box: ladoo_box(c, *box)

def render(name, fn):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 680, 1040); c = cairo.Context(s)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.translate(0, 18); c.scale(2, 2); fn(c); s.write_to_png(f'{OUT}/{name}.png')

SM = E(smile=.85, lower=.5, blush=.6, lid=.2); LA = E(closed=1, smile=1, open=.7, blush=.8)
NT = E(smile=.25); GIVE_R = [(235, 259), (262, 290), (300, 296)]; GIVE_L = [(105, 259), (78, 290), (40, 296)]
FEED_L = [(105, 259), (70, 236), (44, 196)]
# अम्मा
render('am_smile', lambda c: (amma_body(c), small_head(c, amma_head2, SM)))
render('am_proud', lambda c: (amma_body(c), small_head(c, amma_head2, LA)))
render('am_feed', lambda c: (amma_body(c, arms=(FEED_L, [(235, 259), (250, 312), (208, 352)])), small_head(c, amma_head2, E(smile=.95, lower=.6, blush=.8, lid=.25, turn=-.3)), laddoo(c, 44, 186, 12)))
# रमेश
render('rm_give', lambda c: (ramesh_body(c, arms=(GIVE_L, [(235, 259), (250, 312), (212, 352)]), box=(34, 282)), small_head(c, ramesh_head, E(smile=.9, lower=.5, blush=.5, turn=-.25))))
render('rm_laugh', lambda c: (ramesh_body(c), small_head(c, ramesh_head, LA)))
render('rm_smile', lambda c: (ramesh_body(c), small_head(c, ramesh_head, SM)))
render('rm_work', lambda c: (ramesh_body(c, arms=([(105, 259), (110, 310), (150, 330)], [(235, 259), (230, 310), (190, 330)])), small_head(c, ramesh_head, NT)))
# डेमो शीट
import glob
from PIL import Image
fs = sorted(glob.glob(f'{OUT}/*.png')); sheet = Image.new('RGB', (340 * len(fs), 560), (233, 223, 203))
for i, f in enumerate(fs):
    im = Image.open(f).convert('RGBA').resize((340, 520)); sheet.paste(im, (i * 340, 20), im)
sheet.save(f'{OUT}/sheet.jpg', quality=90)
print('ok', fs)
