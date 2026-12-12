"""Carrousel « éditorial » : une fresque continue de N x 1080 x 1350, dessinée en HTML/CSS/SVG avec les polices
et les couleurs du profil (clair ou sombre).

Ce qui le distingue d'un carrousel classique :
- des objets qui traversent la frontière entre deux slides (sphères en verre, anneaux, courbe de progression),
  ce qui donne envie de glisser ;
- un mot du titre en serif italique (`*mot*`), des chiffres en mono, des cartes en verre avec icônes ;
- des gabarits par type de slide : cover, step, stat, quote, cta.

Spec d'une slide : {type?, kicker?, title, text?, items?, stat?, cta?, photo?}
  - title : `*mot*` passe en serif italique de la couleur principale ;
  - items : liste de textes ou de {icon, label, text} (3 maximum) ;
  - stat  : {value, label} pour une slide de chiffre.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'publisher' / 'videos'))
FONTS = ROOT / 'python' / 'fonts'
SW, SH = 1080, 1350

ICONS = {
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'bolt': '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    'shield': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5L16 9.5"/>',
    'chart': '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    'spark': '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18"/>',
    'layers': '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    'code': '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
    'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    'mic': '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0014 0M12 18v3"/>',
    'film': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 4v16M16 4v16M3 9h5M3 15h5M16 9h5M16 15h5"/>',
    'lock': '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'user': '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    'star': '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
}
NL = chr(10)
ICON_ORDRE = ['spark', 'bolt', 'shield', 'chart', 'layers', 'code', 'globe', 'check']


def icone(nom, taille=34, trait=2):
    return (f'<svg viewBox="0 0 24 24" width="{taille}" height="{taille}" fill="none" stroke="currentColor" '
            f'stroke-width="{trait}" stroke-linecap="round" stroke-linejoin="round">{ICONS.get(nom, ICONS["spark"])}</svg>')


def esc(t):
    return html.escape(str(t or ''), quote=False)


def titre_html(t):
    """Échappe le titre puis transforme *mot* en accent serif italique."""
    return re.sub(r'\*([^*]+)\*', r'<em>\1</em>', esc(t))


def couleurs(profil, mode):
    c = dict(profil.get('couleurs') or {})
    base = {
        'principale': c.get('principale', '#111111'),
        'accent': c.get('accent', '#7cc4ff'),
        'fond': c.get('fond', '#f6f4f1'),
        'texte': c.get('texte', '#0a0a0a'),
        'surface': c.get('surface', '#ffffff'),
    }
    if mode == 'sombre':
        s = profil.get('couleurs_sombre') or {}
        base.update({
            'principale': s.get('principale', base['accent']),
            'fond': s.get('fond', c.get('sombre', '#0a0a0a')),
            'texte': s.get('texte', '#f6f4f1'),
            'surface': s.get('surface', '#14161a'),
        })
    return base


def css_polices(profil, dossier_travail):
    """@font-face : polices du profil si elles existent, sinon celles fournies avec Motivy."""
    import profil as _p
    choisies = _p.polices(profil)
    defauts = {'titre': FONTS / 'Poppins-Black.ttf', 'texte': FONTS / 'PlusJakartaSans.ttf',
               'accent': FONTS / 'PlusJakartaSans.ttf', 'serif': FONTS / 'InstrumentSerif-Italic.ttf',
               'mono': FONTS / 'IBMPlexMono-Medium.ttf'}
    css = []
    (dossier_travail / 'fonts').mkdir(exist_ok=True)
    for role, fam in _p.FAMILLES.items():
        src = choisies.get(role, defauts[role])
        cible = dossier_travail / 'fonts' / f'{role}{src.suffix.lower()}'
        shutil.copy(src, cible)
        fmt = {'.ttf': 'truetype', '.otf': 'opentype', '.woff': 'woff', '.woff2': 'woff2'}[src.suffix.lower()]
        css.append(f"@font-face{{font-family:{fam};src:url(fonts/{cible.name}) format('{fmt}');font-weight:100 900;font-stretch:75% 125%}}")
    return ''.join(css)


CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
:root { --p:PRINC; --a:ACCENT; --bg:FOND; --tx:TEXTE; --sf:SURFACE; --mut:color-mix(in srgb, var(--tx) 58%, transparent);
  --line:color-mix(in srgb, var(--tx) 11%, transparent); --glass:color-mix(in srgb, var(--sf) 72%, transparent); }
body { width:WIDTHpx; height:1350px; overflow:hidden; position:relative; background:var(--bg); color:var(--tx);
  font-family:MX, 'Helvetica Neue', sans-serif; }
.grid { position:absolute; inset:0; background-image:linear-gradient(var(--line) 1px, transparent 1px), linear-gradient(90deg, var(--line) 1px, transparent 1px);
  background-size:108px 108px; mask-image:linear-gradient(180deg, transparent 0%, #000 22%, #000 70%, transparent 100%); opacity:.55; }
.glow { position:absolute; border-radius:50%; filter:blur(90px); opacity:.55; background:radial-gradient(circle, var(--a) 0%, transparent 68%); }
.grain { position:absolute; inset:0; opacity:.10; mix-blend-mode:multiply; pointer-events:none; }
.sombre .grain { mix-blend-mode:screen; opacity:.07; }
.fx { position:absolute; inset:0; width:WIDTHpx; height:1350px; }
.ring { fill:none; stroke:var(--p); stroke-width:2; opacity:.16; }
.path { fill:none; stroke:var(--p); stroke-width:3; stroke-linecap:round; opacity:.9; }
.path.dash { stroke-dasharray:2 14; opacity:.35; }
.orb { position:absolute; border-radius:50%; transform:translate(-50%,-50%);
  background:radial-gradient(circle at 32% 26%, #fff 0%, color-mix(in srgb, var(--a) 70%, #fff) 14%, var(--a) 34%, var(--p) 66%, color-mix(in srgb, var(--p) 55%, #000) 100%);
  box-shadow:inset -18px -26px 50px rgba(0,0,0,.35), inset 14px 16px 36px rgba(255,255,255,.35), 0 40px 80px color-mix(in srgb, var(--p) 40%, transparent); }
.orb::after { content:''; position:absolute; left:16%; top:10%; width:34%; height:20%; border-radius:50%; background:linear-gradient(180deg, rgba(255,255,255,.85), rgba(255,255,255,0)); filter:blur(3px); transform:rotate(-24deg); }
.orb.glass { background:radial-gradient(circle at 30% 24%, rgba(255,255,255,.95) 0%, color-mix(in srgb, var(--sf) 60%, transparent) 30%, color-mix(in srgb, var(--p) 22%, transparent) 78%);
  border:1.5px solid color-mix(in srgb, var(--p) 30%, #fff); box-shadow:inset 0 0 40px rgba(255,255,255,.5), 0 30px 70px color-mix(in srgb, var(--p) 25%, transparent); }
.slide { position:absolute; top:0; width:1080px; height:1350px; }
.top { position:absolute; left:72px; right:72px; top:58px; display:flex; align-items:center; gap:16px; }
.av { width:58px; height:58px; border-radius:50%; background:var(--p); color:var(--bg); display:flex; align-items:center; justify-content:center;
  font-family:MT; font-weight:800; font-size:28px; overflow:hidden; flex:none; border:3px solid var(--sf); box-shadow:0 0 0 1.5px var(--p); }
.av img { width:100%; height:100%; object-fit:cover; }
.who { font-family:MA; font-weight:600; font-size:25px; letter-spacing:-.01em; }
.who small { display:block; font-family:MM; font-weight:500; font-size:16px; color:var(--mut); letter-spacing:.04em; margin-top:2px; }
.count { margin-left:auto; font-family:MM; font-weight:500; font-size:20px; letter-spacing:.08em; color:var(--mut); }
.count b { color:var(--tx); font-weight:700; }
.kicker { display:inline-flex; align-items:center; gap:10px; font-family:MM; font-weight:600; font-size:21px; letter-spacing:.14em; text-transform:uppercase; color:var(--p);
  padding:10px 20px; border-radius:999px; border:1.5px solid color-mix(in srgb, var(--p) 40%, transparent); background:color-mix(in srgb, var(--p) 8%, transparent); }
.kicker::before { content:''; width:9px; height:9px; border-radius:50%; background:var(--a); box-shadow:0 0 0 4px color-mix(in srgb, var(--a) 28%, transparent); }
h1, h2 { font-family:MT; font-weight:700; letter-spacing:-.028em; line-height:1; word-spacing:.04em; }
h1 em, h2 em { font-family:MS; font-style:italic; font-weight:400; color:var(--p); letter-spacing:-.02em; }
h1 { font-size:118px; } h2 { font-size:92px; }
.lead { font-family:MX; font-weight:500; font-size:34px; line-height:1.42; color:color-mix(in srgb, var(--tx) 78%, transparent); }
.chip { display:inline-flex; align-items:center; gap:10px; font-family:MM; font-weight:500; font-size:21px; padding:12px 22px; border-radius:999px;
  background:var(--glass); border:1.5px solid var(--line); backdrop-filter:blur(8px); }
.card { position:absolute; display:flex; align-items:center; gap:22px; padding:22px 30px 22px 22px; border-radius:36px; background:var(--glass);
  border:1.5px solid color-mix(in srgb, var(--p) 18%, transparent); box-shadow:0 26px 60px color-mix(in srgb, var(--tx) 12%, transparent), inset 0 1px 0 rgba(255,255,255,.55);
  backdrop-filter:blur(14px); }
.card .ic { width:74px; height:74px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center;
  background:color-mix(in srgb, var(--p) 14%, transparent); color:var(--p); }
.card b { display:block; font-family:MA; font-weight:700; font-size:31px; letter-spacing:-.02em; }
.card span { display:block; font-family:MX; font-weight:500; font-size:23px; color:var(--mut); margin-top:4px; line-height:1.3; }
.num { font-family:MT; font-weight:800; font-size:250px; line-height:.8; letter-spacing:-.06em; color:transparent; -webkit-text-stroke:3px color-mix(in srgb, var(--p) 55%, transparent); }
.stat { font-family:MT; font-weight:800; font-size:300px; line-height:.85; letter-spacing:-.06em; color:var(--p); }
.stat small { font-family:MS; font-style:italic; font-weight:400; font-size:150px; color:var(--tx); letter-spacing:-.02em; margin-left:10px; }
.quote { font-family:MS; font-style:italic; font-weight:400; font-size:118px; line-height:1.02; letter-spacing:-.025em; }
.quote::before { content:'\\201C'; display:block; font-family:MT; font-style:normal; font-weight:800; font-size:220px; line-height:.6; color:var(--a); }
.btn { display:inline-flex; align-items:center; gap:18px; font-family:MA; font-weight:700; font-size:36px; letter-spacing:-.02em; padding:28px 44px; border-radius:999px;
  background:var(--tx); color:var(--bg); box-shadow:0 24px 50px color-mix(in srgb, var(--tx) 28%, transparent); }
.btn i { width:52px; height:52px; border-radius:50%; background:var(--a); color:#04140b; display:flex; align-items:center; justify-content:center; font-style:normal; }
.dispo { display:inline-flex; align-items:center; gap:14px; font-family:MM; font-weight:600; font-size:23px; letter-spacing:.1em; text-transform:uppercase; color:var(--p); }
.dispo::before { content:''; width:16px; height:16px; border-radius:50%; background:var(--a); box-shadow:0 0 0 7px color-mix(in srgb, var(--a) 30%, transparent), 0 0 24px var(--a); }
.dock { position:absolute; left:72px; right:72px; bottom:54px; display:flex; align-items:center; justify-content:space-between; font-family:MM; font-weight:500; font-size:21px; color:var(--mut); letter-spacing:.04em; }
.dock .sw { display:flex; align-items:center; gap:12px; color:var(--tx); font-weight:600; }
.bars { display:flex; align-items:flex-end; gap:16px; height:200px; }
.bars i { width:54px; border-radius:16px 16px 6px 6px; background:linear-gradient(180deg, var(--a), var(--p)); box-shadow:0 14px 30px color-mix(in srgb, var(--p) 35%, transparent); }
.layers { position:absolute; width:430px; height:430px; transform:rotateX(58deg) rotateZ(-38deg); transform-style:preserve-3d; }
.layers i { position:absolute; inset:0; border-radius:70px; border:2px solid color-mix(in srgb, var(--p) 45%, #fff);
  background:linear-gradient(135deg, color-mix(in srgb, var(--sf) 82%, transparent), color-mix(in srgb, var(--p) 22%, transparent)); box-shadow:0 60px 80px color-mix(in srgb, var(--p) 25%, transparent); }
.layers i:nth-child(1) { transform:translateZ(0); } .layers i:nth-child(2) { transform:translateZ(46px); }
.layers i:nth-child(3) { transform:translateZ(92px); background:linear-gradient(135deg, var(--a), var(--p)); border-color:#fff8; }
img.logo { height:72px; max-width:260px; object-fit:contain; object-position:left center; }
.objet3d { position:absolute; object-fit:contain; filter:drop-shadow(0 50px 50px color-mix(in srgb, var(--p) 35%, transparent)); }
.etiq { position:absolute; display:flex; align-items:center; gap:12px; font-family:MX; font-weight:700; font-size:27px; line-height:1.25; padding:16px 24px; border-radius:22px; max-width:440px;
  background:var(--glass); border:1.5px solid color-mix(in srgb, var(--p) 22%, transparent); box-shadow:0 20px 44px color-mix(in srgb, var(--tx) 14%, transparent); backdrop-filter:blur(12px); }
.etiq i { flex:none; width:34px; height:34px; border-radius:10px; background:var(--tx); color:var(--bg); display:flex; align-items:center; justify-content:center; font-style:normal; }
.cond { font-family:MT; font-weight:800; font-stretch:75%; text-transform:uppercase; letter-spacing:-.01em; line-height:.92; }
.cond em { font-family:MT; font-style:normal; font-weight:800; color:var(--p); letter-spacing:-.01em; }
.photo { position:absolute; object-fit:cover; border-radius:46px; box-shadow:0 40px 80px color-mix(in srgb, var(--tx) 28%, transparent); border:6px solid var(--sf); }
"""


def grain():
    return ('<svg class="grain" width="100%" height="100%"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" stitchTiles="stitch"/>'
            '<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .9 0"/></filter><rect width="100%" height="100%" filter="url(#n)"/></svg>')


def fond(n, avec_objet=(), couvertures=()):
    """Calques continus qui traversent les frontières : grille, lueurs, anneaux, sphères, courbe de progression."""
    w = n * SW
    out = ['<div class="grid"></div>']
    for i in range(n):
        out.append(f'<div class="glow" style="left:{i * SW + 120}px;top:{(i % 2) * 520 - 140}px;width:700px;height:700px"></div>')
    svg = []
    orbs = []
    for i in range(1, n):
        if (i - 1) in avec_objet or i in avec_objet:
            # Du contenu occupe le bord de la slide : une petite perle sur la courbe, jamais une grosse sphère
            for rr in (110, 190, 290):
                svg.append(f'<circle class="ring" cx="{i * SW}" cy="1180" r="{rr}" style="opacity:{.2 - rr / 2000:.2f}"/>')
            orbs.append(f'<div class="orb" style="left:{i * SW}px;top:1180px;width:70px;height:70px"></div>')
            if (i - 1) == 0 and (i - 1) in couvertures:   # la couverture garde sa sphère, à l'intérieur de la slide
                orbs.append(f'<div class="orb" style="left:{SW - 135}px;top:1010px;width:330px;height:330px"></div>')
            continue
        x = i * SW
        y = 1010 if i % 2 else 930
        r = 215 if i % 2 else 165
        for k, rr in enumerate((r + 90, r + 200, r + 330)):
            svg.append(f'<circle class="ring" cx="{x}" cy="{y}" r="{rr}" style="opacity:{.18 - k * .05:.2f}"/>')
        orbs.append(f'<div class="orb{"" if i % 2 else " glass"}" style="left:{x}px;top:{y}px;width:{r * 2}px;height:{r * 2}px"></div>')
    # courbe de progression, avec un point par slide
    d = 'M 0 1180 ' + ' '.join(f'C {i * SW + 330} {1250 - (i % 2) * 70}, {i * SW + 750} {1130 + (i % 2) * 60}, {(i + 1) * SW} 1180' for i in range(n))
    pts = ''.join(f'<circle cx="{i * SW + 72}" cy="1180" r="0"/>' for i in range(n))
    svg.append(f'<path class="path dash" d="{d}"/>')
    return (''.join(out) + f'<svg class="fx" viewBox="0 0 {w} 1350">{"".join(svg)}</svg>' + ''.join(orbs) + pts), w


def entete(i, n, spec, profil):
    nom = spec.get('nom') or profil.get('nom') or ''
    role = spec.get('role') or ''
    avatar = spec.get('_avatar')
    if spec.get('_logo'):
        marque = f'<img class="logo" src="{spec["_logo"]}">'
    else:
        pastille = f'<img src="{avatar}">' if avatar else esc((nom or '?')[:1].upper())
        marque = (f'<div class="av">{pastille}</div><div class="who">{esc(nom)}'
                  f'{f"<small>{esc(role)}</small>" if role else ""}</div>')
    return f'<div class="top">{marque}<div class="count"><b>{i + 1:02d}</b> / {n:02d}</div></div>'


def pied(i, n, spec):
    handle = esc(spec.get('handle') or '')
    suite = '' if i == n - 1 else f'<span class="sw">Glisse {icone("arrow", 26, 2.4)}</span>'
    return f'<div class="dock"><span>{handle}</span>{suite}</div>'


def cartes(items, x, y, largeur, espace=128):
    out = []
    for k, it in enumerate(items[:3]):
        if isinstance(it, str):
            it = {'label': it}
        ic = it.get('icon') or ICON_ORDRE[k % len(ICON_ORDRE)]
        decal = (k % 2) * 64
        out.append(f'<div class="card" style="left:{x + decal}px;top:{y + k * espace}px;width:{largeur}px"><div class="ic">{icone(ic, 36)}</div>'
                   f'<div><b>{esc(it.get("label", ""))}</b>{f"<span>{esc(it.get("text"))}</span>" if it.get("text") else ""}</div></div>')
    return ''.join(out)


def gabarit(i, n, s, spec):
    t = s.get('type') or ('cover' if i == 0 else 'cta' if i == n - 1 else 'step')
    x0 = i * SW
    kick = f'<div class="kicker" style="margin-bottom:34px">{esc(s["kicker"])}</div>' if s.get('kicker') else ''
    texte = f'<p class="lead" style="margin-top:30px;max-width:{720 if t != "cta" else 840}px">{esc(s["text"])}</p>' if s.get('text') else ''
    photo = ''
    if s.get('_photo'):
        photo = f'<img class="photo" src="{s["_photo"]}" style="left:{s.get("photo_x", 560)}px;top:{s.get("photo_y", 640)}px;width:{s.get("photo_w", 420)}px;height:{s.get("photo_h", 520)}px">'
    if t == 'cover':
        corps = (f'<div style="position:absolute;left:72px;top:190px;width:900px">{kick}<h1>{titre_html(s.get("title"))}</h1>{texte}</div>'
                 f'<div class="layers" style="left:520px;top:800px"><i></i><i></i><i></i></div>')
        chips = s.get('chips') or []
        corps += (f'<div style="position:absolute;left:72px;top:840px;width:420px;display:flex;flex-direction:column;align-items:flex-start;gap:14px">'
                  + ''.join(f'<span class="chip">{esc(c)}</span>' for c in chips[:4]) + '</div>')
    elif t == 'stat':
        st = s.get('stat') or {}
        corps = (f'<div style="position:absolute;left:72px;top:190px;width:900px">{kick}<h2>{titre_html(s.get("title"))}</h2></div>'
                 f'<div style="position:absolute;left:72px;top:560px"><div class="stat">{esc(st.get("value"))}<small>{esc(st.get("unit"))}</small></div>'
                 f'<p class="lead" style="margin-top:28px;max-width:640px">{esc(st.get("label") or s.get("text"))}</p></div>'
                 f'<div class="bars" style="position:absolute;left:500px;top:760px">'
                 + ''.join(f'<i style="height:{h}px"></i>' for h in (70, 110, 90, 150, 200)) + '</div>')
    elif t == 'quote':
        corps = (f'<div style="position:absolute;left:72px;top:230px;width:900px">{kick}<div class="quote">{titre_html(s.get("title"))}</div>'
                 f'{f"<p class=lead style=margin-top:40px>— {esc(s.get("text"))}</p>" if s.get("text") else ""}</div>')
    elif t == 'cta':
        corps = (f'<div style="position:absolute;left:72px;top:210px;width:900px"><div class="dispo" style="margin-bottom:38px">{esc(s.get("kicker") or "Disponible")}</div>'
                 f'<h1 style="font-size:118px">{titre_html(s.get("title"))}</h1>{texte}</div>'
                 f'<div style="position:absolute;left:72px;top:880px"><span class="btn">{esc(s.get("cta") or "Écris-moi")}<i>{icone("arrow", 30, 2.6)}</i></span></div>')
    elif t == 'objet':
        lead_centre = f'<p class="lead" style="margin:24px auto 0;max-width:700px">{esc(s["text"])}</p>' if s.get('text') else ''
        corps = (f'<div style="position:absolute;left:72px;right:72px;top:170px;text-align:center"><h2 class="cond" style="font-size:112px">{titre_html(s.get("title")).replace(NL, "<br>")}</h2>'
                 f'{lead_centre}</div>'
                 + (f'<img class="objet3d" src="{s["_objet"]}" style="left:{(SW - 440) // 2}px;top:650px;width:440px;height:440px">' if s.get('_objet') else '')
                 + ''.join(f'<div class="etiq" style="{"left:72px" if k % 2 == 0 else "right:72px"};top:{530 if k % 2 == 0 else 1110}px"><i>{icone("arrow", 20, 3)}</i>{esc(e)}</div>'
                           for k, e in enumerate((s.get('etiquettes') or [])[:2])))
    elif t == 'numero':
        num = s.get('number') or f'{i:02d}'
        corps = (f'<div class="num" style="position:absolute;right:72px;top:120px;font-size:300px">{esc(num)}</div>'
                 f'<div style="position:absolute;left:72px;top:430px;width:900px">{kick}<h2 class="cond" style="font-size:132px">{titre_html(s.get("title"))}</h2>{texte}</div>'
                 + (f'<img class="objet3d" src="{s["_objet"]}" style="left:560px;top:800px;width:430px;height:430px">' if s.get('_objet') else ''))
    else:  # step
        num = s.get('number') or f'{i:02d}'
        corps = (f'<div class="num" style="position:absolute;left:62px;top:130px">{esc(num)}</div>'
                 f'<div style="position:absolute;left:72px;top:395px;width:920px">{kick}<h2>{titre_html(s.get("title"))}</h2>{texte}</div>'
                 + cartes(s.get('items') or [], 72, 800 if not s.get('text') else 850, 640, 112))
    return f'<div class="slide" style="left:{x0}px">{entete(i, n, spec, {})}{corps}{photo}{pied(i, n, spec)}</div>'


JS_CHEVAUCHEMENT = """() => {
  const sel = 'h1,h2,.lead,.kicker,.card,.etiq,.chip,.btn,.panneau,.bubble,.objet,.objet3d,.stat,.num,.quote,.trio,.pied,.dock,.top,.dispo,.bars,.layers,.photo';
  const els = [...document.querySelectorAll(sel)].filter(e => e.offsetWidth > 0);
  const nom = e => e.className && typeof e.className === 'string' ? e.className.split(' ')[0] || e.tagName.toLowerCase() : e.tagName.toLowerCase();
  const out = [];
  for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
    const a = els[i], b = els[j];
    if (a.contains(b) || b.contains(a)) continue;
    const r = a.getBoundingClientRect(), q = b.getBoundingClientRect();
    const w = Math.min(r.right, q.right) - Math.max(r.left, q.left), h = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
    if (w > 12 && h > 12) out.push(nom(a) + ' / ' + nom(b) + ' (' + Math.round(w) + 'x' + Math.round(h) + ')');
  }
  return out;
}"""


def grille(fichiers, c, sortie, colonnes=3):
    """Planche de présentation : toutes les slides côte à côte, comme on les montre sur un portfolio."""
    from PIL import Image
    t = 440
    mini = [Image.open(f).convert('RGB').resize((t, int(t * SH / SW))) for f in fichiers]
    cols = min(colonnes, len(mini))
    lignes = -(-len(mini) // cols)
    marge, ecart = 60, 18
    fond_rgb = tuple(int(c['fond'].lstrip('#')[k:k + 2], 16) for k in (0, 2, 4))
    planche = Image.new('RGB', (2 * marge + cols * t + (cols - 1) * ecart, 2 * marge + lignes * mini[0].height + (lignes - 1) * ecart), fond_rgb)
    for k, m in enumerate(mini):
        planche.paste(m, (marge + (k % cols) * (t + ecart), marge + (k // cols) * (m.height + ecart)))
    planche.save(sortie, quality=90)


def build(spec_path, out_dir, prefix):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    import profil as _p

    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    slides = spec['slides']
    n = len(slides)
    mode = 'sombre' if spec.get('mode') == 'sombre' else 'clair'
    profil = _p.charger(spec.get('profil'))
    out_dir = Path(out_dir).resolve()
    work = out_dir / f'.{prefix}_build'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    # Portrait du créateur (détouré) s'il existe
    avatar = Path.home() / '.motivy' / 'avatar' / 'photo.png'
    if avatar.exists():
        shutil.copy(avatar, work / 'avatar.png')
        spec['_avatar'] = 'avatar.png'
    spec.setdefault('nom', profil.get('nom'))
    import icones3d
    logo = _p.logo(profil, mode == 'sombre')
    if logo:
        shutil.copy(logo, work / f'logo{logo.suffix.lower()}')
        spec['_logo'] = f'logo{logo.suffix.lower()}'
    for i, s in enumerate(slides):
        if s.get('objet3d'):
            o = icones3d.objet(s['objet3d'])
            if o:
                shutil.copy(o, work / f'o{i}.png')
                s['_objet'] = f'o{i}.png'
        if s.get('photo'):
            src = (spec_path.parent / s['photo']).resolve()
            if src.exists():
                shutil.copy(src, work / f'p{i}{src.suffix}')
                s['_photo'] = f'p{i}{src.suffix}'

    c = couleurs(profil, mode)
    fond_html, width = fond(n, {i for i, s in enumerate(slides) if s.get('_objet') or s.get('items') or s.get('chips')},
                            {i for i, s in enumerate(slides) if (s.get('type') or ('cover' if i == 0 else '')) == 'cover'})
    corps = ''.join(gabarit(i, n, s, spec) for i, s in enumerate(slides))
    # l'en-tête a besoin du profil : on le réinjecte ici (nom, rôle)
    css = css_polices(profil, work) + CSS.replace('WIDTH', str(width)).replace('PRINC', c['principale']).replace(
        'ACCENT', c['accent']).replace('FOND', c['fond']).replace('TEXTE', c['texte']).replace('SURFACE', c['surface'])
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>'
           f'<body class="{mode}">{fond_html}{grain()}{corps}</body></html>')
    (work / 'index.html').write_text(doc, encoding='utf-8')

    pano = work / 'pano.png'
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': width, 'height': SH})
        pg.goto((work / 'index.html').as_uri())
        pg.wait_for_timeout(900)
        controle = pg.evaluate(JS_CHEVAUCHEMENT)
        (out_dir / f'{prefix}_controle.json').write_text(json.dumps(controle, ensure_ascii=False), encoding='utf-8')
        pg.screenshot(path=str(pano))
        b.close()
    img = Image.open(pano).convert('RGB')
    files = []
    for i in range(n):
        f = out_dir / f'{prefix}_slide_{i + 1}.png'
        img.crop((i * SW, 0, (i + 1) * SW, SH)).save(f)
        files.append(f)
    pdf = out_dir / f'{prefix}.pdf'
    pages = [Image.open(f).convert('RGB') for f in files]
    pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=150)
    img.resize((width // 3, SH // 3)).save(out_dir / f'{prefix}_apercu.jpg', quality=90)
    grille(files, c, out_dir / f'{prefix}_grille.jpg')
    shutil.rmtree(work, ignore_errors=True)
    print('\n'.join(str(f) for f in files + [pdf]), file=sys.stderr)
