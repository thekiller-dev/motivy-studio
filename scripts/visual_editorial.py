"""Visuel « éditorial » : une image de publication (1080 x 1080, 1350 ou 1920) dans le design des carrousels.

Même système que `carousel_editorial` : polices et couleurs du profil, mode clair (`editorial`) ou sombre
(`editorial_sombre`), sphères en verre, anneaux, plaques empilées, cartes en verre avec icônes, mot de titre en
serif italique (`*mot*`). Cinq gabarits : classic, hook, features, split, editorial.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'publisher' / 'videos'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import carousel_editorial as ce  # noqa: E402

DERNIER_CONTROLE = []
TAILLES = {'square_post': (1080, 1080), 'portrait_post': (1080, 1350), 'story_vertical': (1080, 1920)}
LAYOUTS = ('classic', 'hook', 'features', 'split', 'editorial', 'trio', 'affiche', 'etiquettes')

CSS_VISUEL = """
.v { position:absolute; inset:0; overflow:hidden; }
.v .zone { position:absolute; left:84px; right:84px; }
.v .portrait { position:absolute; object-fit:contain; filter:drop-shadow(0 30px 50px color-mix(in srgb, var(--tx) 30%, transparent)); }
.v .flow { display:flex; flex-direction:column; align-items:flex-start; }
.v .flow .card { position:relative; }
.v .bubble { font-family:MX; font-weight:600; font-size:34px; line-height:1.3; padding:26px 34px; border-radius:34px; max-width:78%; margin-top:18px;
  background:var(--glass); border:1.5px solid color-mix(in srgb, var(--p) 22%, transparent); backdrop-filter:blur(12px); box-shadow:0 22px 50px color-mix(in srgb, var(--tx) 12%, transparent); }
.v .bubble.moi { align-self:flex-end; background:var(--p); color:var(--bg); border-color:transparent; border-bottom-right-radius:10px; }
.v .bubble:not(.moi) { border-bottom-left-radius:10px; }
.v .panneau { flex:1; padding:40px 36px; border-radius:44px; background:var(--glass); border:1.5px solid color-mix(in srgb, var(--p) 20%, transparent);
  box-shadow:0 30px 70px color-mix(in srgb, var(--tx) 12%, transparent), inset 0 1px 0 rgba(255,255,255,.5); backdrop-filter:blur(14px); }
.v .panneau .ic { width:84px; height:84px; border-radius:50%; background:color-mix(in srgb, var(--p) 14%, transparent); color:var(--p); display:flex; align-items:center; justify-content:center; margin-bottom:28px; }
.v .panneau b { display:block; font-family:MA; font-weight:700; font-size:40px; letter-spacing:-.02em; line-height:1.1; }
.v .objet { position:absolute; object-fit:contain; filter:drop-shadow(0 50px 50px color-mix(in srgb, var(--p) 35%, transparent)); }
.v .fond-photo { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.v .voile { position:absolute; inset:0; background:linear-gradient(180deg, transparent 38%, color-mix(in srgb, var(--p) 92%, #000) 78%); }
.v .trio { display:flex; justify-content:space-between; gap:20px; }
.v .trio div { flex:1; text-align:center; }
.v .trio b { display:block; font-family:MT; font-weight:800; font-size:112px; letter-spacing:-.04em; color:var(--p); line-height:1; }
.v .trio span { display:block; margin-top:14px; font-family:MM; font-weight:500; font-size:19px; letter-spacing:.2em; text-transform:uppercase; color:var(--mut); line-height:1.5; }
.v .boite { display:inline-block; background:var(--p); color:var(--bg); padding:6px 30px 14px; border-radius:10px; }
.v .logo-bas { height:70px; max-width:360px; object-fit:contain; }
.v .serie { font-family:MM; font-weight:600; font-size:21px; letter-spacing:.14em; text-transform:uppercase; color:var(--mut); }
.v .pied { position:absolute; left:84px; right:84px; display:flex; align-items:center; justify-content:space-between; font-family:MM; font-weight:500; font-size:22px; color:var(--mut); letter-spacing:.04em; }
"""


def objets(w, h, avec_portrait, variante):
    """Décor : lueurs, anneaux, sphères et plaques, placés selon le format. Renvoie (svg, html)."""
    bas = h - 360 if h >= 1300 else h - 300
    cx = w - 150 if avec_portrait else w - 210
    r = 190 if h < 1300 else 215
    svg = ''.join(f'<circle class="ring" cx="{cx}" cy="{bas}" r="{r + d}" style="opacity:{o}"/>' for d, o in ((90, .18), (200, .12), (330, .07)))
    d = f'M -20 {h - 170} C {w * .25} {h - 90}, {w * .6} {h - 250}, {w + 20} {h - 150}'
    svg += f'<path class="path dash" d="{d}"/>'
    html = (f'<div class="glow" style="left:-120px;top:-160px;width:760px;height:760px"></div>'
            f'<div class="glow" style="right:-200px;top:{h * .45:.0f}px;width:620px;height:620px;opacity:.4"></div>')
    if variante == 'layers':
        html += f'<div class="layers" style="left:{cx - 560}px;top:{bas - 230}px;width:400px;height:400px"><i></i><i></i><i></i></div>'
    if variante != 'aucune':
        html += f'<div class="orb{"" if variante != "verre" else " glass"}" style="left:{cx}px;top:{bas}px;width:{r * 2}px;height:{r * 2}px"></div>'
    return f'<svg class="fx" viewBox="0 0 {w} {h}" style="width:{w}px;height:{h}px">{svg}</svg>', html


def entete(cfg, nom, avatar):
    if cfg.get('_logo'):
        return f'<div class="top"><img class="logo" src="{cfg["_logo"]}"></div>'
    pastille = f'<img src="{avatar}">' if avatar else ce.esc((nom or '?')[:1].upper())
    serie = ''
    if cfg.get('series'):
        num = f" · N°{cfg['series_number']}" if cfg.get('series_number') else ''
        serie = f'<div class="count serie">{ce.esc(cfg["series"])}{ce.esc(num)}</div>'
    role = f'<small>{ce.esc(cfg["brand_title"])}</small>' if cfg.get('brand_title') else ''
    return (f'<div class="top"><div class="av">{pastille}</div><div class="who">{ce.esc(nom)}{role}</div>{serie}</div>')


def corps(cfg, w, h, portrait):
    layout = cfg.get('layout') if cfg.get('layout') in LAYOUTS else 'classic'
    titre = ce.titre_html(cfg.get('title', ''))
    sous = cfg.get('subtitle') or ''
    cartes = cfg.get('cards') or []
    bulles = cfg.get('bubbles') or []
    tags = cfg.get('tags') or []
    cta = (cfg.get('cta') or '').strip()
    large = h >= 1300
    haut = 190
    marge_droite = 'right:84px' if not portrait else 'right:420px'
    sous_html = f'<p class="lead" style="margin-top:30px;max-width:{780 if not portrait else 600}px">{ce.esc(sous)}</p>' if sous else ''
    chips = ''.join(f'<span class="chip">{ce.esc(t)}</span>' for t in tags[:4])
    chips_html = f'<div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:34px">{chips}</div>' if chips else ''
    bouton = (f'<div style="margin-top:{44 if large else 26}px"><span class="btn">{ce.esc(cta)}<i>{ce.icone("arrow", 30, 2.6)}</i></span></div>' if cta else '')

    if layout == 'hook':
        taille = 176 if large else 150
        return (f'<div class="zone" style="top:{haut + 20}px;{marge_droite}"><h1 style="font-size:{taille}px;line-height:.96">{titre}</h1>{sous_html}{bouton}</div>', '')
    if layout == 'features':
        items = ''.join(
            f'<div class="card" style="margin-top:{22 if large else 14}px;margin-left:{(k % 2) * 60}px;width:{680 if not portrait else 560}px"><div class="ic">{ce.icone(ce.ICON_ORDRE[k % 8], 36)}</div>'
            f'<div><b>{ce.esc(c)}</b></div></div>' for k, c in enumerate(cartes[:3]))
        return (f'<div class="zone flow" style="top:{haut}px;{marge_droite}"><h2 style="font-size:{92 if large else 84}px">{titre}</h2>{sous_html}'
                f'<div style="margin-top:34px;width:100%">{items}</div>{bouton}</div>', '')
    if layout == 'split':
        paires = (cartes + ['', ''])[:2]
        panneaux = ''.join(f'<div class="panneau"><div class="ic">{ce.icone(ic, 40)}</div><b>{ce.esc(c)}</b></div>' for ic, c in zip(('shield', 'bolt'), paires) if c)
        return (f'<div class="zone" style="top:{haut}px;right:84px"><h2 style="font-size:{88 if large else 80}px">{titre}</h2>{sous_html}</div>'
                f'<div class="zone" style="top:{h * .47:.0f}px;display:flex;gap:26px;height:{h * .30:.0f}px">{panneaux}</div>', '')
    if layout == 'editorial':
        b = ''.join(f'<div class="bubble{" moi" if k % 2 else ""}">{ce.esc(t)}</div>' for k, t in enumerate(bulles[:2]))
        return (f'<div class="zone flow" style="top:{haut}px;right:84px"><div class="quote" style="font-size:{108 if large else 78}px">{titre}</div>{sous_html}'
                f'<div style="width:100%;display:flex;flex-direction:column;margin-top:30px">{b}</div>{bouton}</div>', '')
    if layout == 'trio':
        colonnes = ''.join(f'<div><b>{ce.esc(c.split("|")[0])}</b><span>{ce.esc(c.split("|")[1] if "|" in c else "")}</span></div>' for c in cartes[:3])
        return (f'<div class="zone" style="top:{haut - 20}px"><div class="trio">{colonnes}</div></div>'
                f'<div class="zone" style="bottom:135px;text-align:center"><div class="lead" style="font-size:36px">{ce.esc(sous)}</div>'
                f'<h2 style="font-size:50px;margin-top:10px;letter-spacing:-.02em">{titre}</h2></div>', '')
    if layout == 'affiche':
        contacts = ''.join(f'<span class="chip" style="background:transparent;color:#fff;border-color:rgba(255,255,255,.4)">{ce.esc(t)}</span>' for t in (cfg.get('contacts') or [])[:3])
        return (f'<div class="zone" style="bottom:150px;right:84px;text-align:center;color:#fff"><div style="font-family:MX;font-weight:600;font-size:32px;opacity:.9">{ce.esc(sous)}</div>'
                f'<h1 class="cond" style="font-size:{104 if large else 92}px;margin-top:14px;color:#fff">{titre.replace("<em>", "<em style=color:#fff;font-style:italic;font-family:MS;font-weight:400;text-transform:none>")}</h1>'
                f'<div style="display:flex;gap:12px;justify-content:center;margin-top:28px">{contacts}</div></div>', '')
    if layout == 'etiquettes':
        et = cfg.get('etiquettes') or cartes
        t_o = int(min(w * .46, h * .28))
        haut_o = h - int(h * .20) - t_o
        pos = [('left:84px', (haut_o - 125) / h), ('right:84px', (haut_o - 125) / h), ('left:50%;transform:translateX(-50%)', (h - int(h * .20) + 26) / h)]
        bulles_html = ''.join(f'<div class="etiq" style="{x};top:{h * y:.0f}px"><i>{ce.icone("arrow", 20, 3)}</i>{ce.esc(t)}</div>' for (x, y), t in zip(pos, et[:3]))
        return (f'<div class="zone" style="top:{haut + 30}px;text-align:center"><h1 class="cond" style="font-size:{124 if large else 108}px">{titre.replace("<em>", "<span class=boite>").replace("</em>", "</span>")}</h1></div>{bulles_html}', '')
    # classic
    return (f'<div class="zone" style="top:{haut}px;{marge_droite}"><h1 style="font-size:{118 if large else 104}px">{titre}</h1>{sous_html}{chips_html}{bouton}</div>', '')


def render(cfg, sortie):
    """cfg : title, subtitle, layout, platform, style_slug (editorial | editorial_sombre), cards, bubbles, tags, cta,
    series, series_number, brand_name, brand_title, signature, accent_color, avatar_path, profil. Écrit un PNG."""
    from playwright.sync_api import sync_playwright
    import profil as _p

    w, h = TAILLES.get(cfg.get('platform'), TAILLES['portrait_post'])
    mode = 'sombre' if cfg.get('style_slug') == 'editorial_sombre' else 'clair'
    profil = _p.charger(cfg.get('profil'))
    sortie = Path(sortie).resolve()
    work = sortie.parent / f'.{sortie.stem}_build'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    c = ce.couleurs(profil, mode)
    if cfg.get('accent_color'):
        c['principale'] = cfg['accent_color']
    portrait_src = cfg.get('avatar_path')
    portrait = None
    if portrait_src and Path(portrait_src).exists():
        shutil.copy(portrait_src, work / 'portrait.png')
        portrait = 'portrait.png'
    import icones3d
    objet = None
    if cfg.get('objet3d'):
        o = icones3d.objet(cfg['objet3d'])
        if o:
            shutil.copy(o, work / 'objet.png')
            objet = 'objet.png'
    image = None
    if cfg.get('image') and Path(cfg['image']).exists():
        shutil.copy(cfg['image'], work / 'image.jpg')
        image = 'image.jpg'
    logo = _p.logo(profil, mode == 'sombre')
    if logo:
        shutil.copy(logo, work / f'logo{logo.suffix.lower()}')
        cfg = dict(cfg, _logo=f'logo{logo.suffix.lower()}')
    nom = cfg.get('brand_name') or profil.get('nom') or ''
    cfg = dict(cfg, brand_name=nom)
    variante = 'aucune' if (objet or cfg.get('layout') in ('affiche',)) else 'layers' if cfg.get('layout', 'classic') == 'classic' else 'verre' if cfg.get('layout') == 'hook' else 'orbe'
    svg, deco = objets(w, h, portrait is not None, variante)
    texte, _ = corps(cfg, w, h, portrait is not None)
    obj = ''
    if objet:
        centre = cfg.get('layout') in ('etiquettes', 'trio')
        lay = cfg.get('layout')
        t_obj = int(min(w * .5, h * .34)) if lay == 'trio' else int(min(w * .46, h * .28)) if lay == 'etiquettes' else int(min(w * .56, h * .34))
        bas_obj = int(h * .24) if lay == 'trio' else int(h * .20) if lay == 'etiquettes' else 170
        obj = f'<img class="objet" src="{objet}" style="left:{(w - t_obj) // 2 if centre else w - t_obj - 70}px;bottom:{bas_obj}px;width:{t_obj}px;height:{t_obj}px">'
    fond_photo = f'<img class="fond-photo" src="{image}"><div class="voile"></div>' if image else ''
    por = f'<img class="portrait" src="{portrait}" style="right:-20px;bottom:90px;height:{int(h * .56)}px;max-width:{int(w * .62)}px">' if portrait else ''
    pied = (f'<div class="pied" style="bottom:54px"><span>{ce.esc(cfg.get("signature") or "")}</span>'
            f'<span>{ce.esc(nom)}</span></div>')
    css = ce.css_polices(profil, work) + ce.CSS.replace('WIDTH', str(w)).replace('PRINC', c['principale']).replace(
        'ACCENT', c['accent']).replace('FOND', c['fond']).replace('TEXTE', c['texte']).replace('SURFACE', c['surface']) + CSS_VISUEL
    css = css.replace('height:1350px', f'height:{h}px')
    avatar = None
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body class="{mode}" style="height:{h}px">'
           f'<div class="grid"></div>{svg}{deco}{ce.grain()}<div class="v">{fond_photo}{entete(cfg, nom, avatar)}{texte}{obj}{por}{pied}</div></body></html>')
    (work / 'index.html').write_text(doc, encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.goto((work / 'index.html').as_uri())
        pg.wait_for_timeout(700)
        global DERNIER_CONTROLE
        DERNIER_CONTROLE = pg.evaluate(ce.JS_CHEVAUCHEMENT)
        pg.screenshot(path=str(sortie))
        b.close()
    shutil.rmtree(work, ignore_errors=True)
    return sortie


if __name__ == '__main__':
    render(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')), sys.argv[2])
