"""Profil créateur : tout ce qui fait le style d'un créateur, au lieu de valeurs codées en dur dans le moteur.

Un profil est un dossier `profils/<nom>/` (fourni en exemple dans le dépôt) ou `~/.motivy/profils/<nom>/` (ceux de
l'utilisateur, prioritaires) qui contient :
  - profil.json : couleurs, polices, instructions, sous-titres, règles, avatar, sons (voir DEFAUT ci-dessous pour toutes les clés) ;
  - guide.md    : le guide de plans (rythme, types de scènes, ce que le créateur aime ou refuse), lu par l'IA ;
  - polices/    : facultatif, fichiers de polices (.ttf .otf .woff .woff2) déclarés dans profil.json « polices » ;
  - avatar/     : facultatif, sprites closed, ah, oh, ee, shock (.png) de l'avatar animé.
Un projet choisit son profil avec "profil": "<nom>". Sans profil : DEFAUT (sobre, noir et blanc).
"""
import copy
import json
import os
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINES = [Path(os.environ.get('MOTIVY_HOME') or Path.home() / '.motivy') / 'profils', ICI.parents[1] / 'profils']


def asset(categorie, nom):
    fichier = ICI / 'assets' / categorie / nom
    donnees = os.environ.get('MOTIVY_DATA_DIR')
    if fichier.exists() or not donnees:
        return fichier
    return Path(donnees) / 'assets' / categorie / nom


DEFAUT = {
    'nom': '',
    'signature': '',
    'couleurs': {'principale': '#111111', 'accent': '#ffffff', 'fond': '#ffffff', 'sombre': '#0a0a0a',
                 'halo': 'rgba(255,255,255,.06)'},
    # Mode sombre facultatif (carrousels) : surcharge de couleurs ; mêmes clés + texte, surface
    'couleurs_sombre': {},
    # Polices chargées par l'utilisateur : role -> nom de fichier dans polices/ du profil.
    # Rôles : titre, texte, accent, serif, mono (voir ROLES_POLICES).
    'polices': {},
    'logo': '',                                          # fichier dans logo/ du profil (png, svg, jpg, webp)
    'instructions': '',                                  # consignes libres, lues par l'IA avant chaque montage
    'sous_titres': {'style': 'cou', 'y': None},          # cou | cote | deux_cotes ; y en px pour forcer la hauteur
    'visage': {'rapport_tete': 1.45},                    # hauteur de la tête / largeur (place des sous-titres « cou »)
    'regles': {'oblique': False,                         # texte ou élément penché autorisé ?
               'zoom_max': 1.26,                         # pas de zoom plus serré que ça sur le visage
               'emojis_max': 5,                          # animations d'emojis par vidéo (un groupe compte pour 1)
               'habillage_max_s': 10,                    # durée max d'une scène plein écran
               'habillage_max_part': 0.5,                # part max de la vidéo couverte par des scènes plein écran
               'scenes_icones_max': 99,                  # scènes blanches à icônes au trait par vidéo (exemple strict : 1)
               'plans_reels_min': 0},                    # vrais plans minimum (exemple strict : 2)
    'flou_fond': 'auto',                                 # auto | 0 | force (sigma)
    'sons': 'externe',                                   # externe (vrais sons via real-sfx) | interne (synthétisés)
    'avatar': 'avatar',                                  # dossier des sprites, relatif au profil
    'voix': 'pro',
}


def _fusion(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _fusion(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def dossier(nom):
    for r in RACINES:
        if nom and (r / nom / 'profil.json').exists():
            return r / nom
    return None


def charger(nom=None):
    """Profil fusionné avec DEFAUT ; ajoute '_dossier' (chemin) et '_guide' (texte du guide.md, s'il existe)."""
    d = dossier(nom)
    p = _fusion(DEFAUT, json.loads((d / 'profil.json').read_text(encoding='utf-8')) if d else {})
    p['_dossier'] = str(d) if d else ''
    g = d / 'guide.md' if d else None
    p['_guide'] = g.read_text(encoding='utf-8') if g and g.exists() else ''
    return p


ROLES_POLICES = ('titre', 'texte', 'accent', 'serif', 'mono')
EXTENSIONS_POLICES = ('.ttf', '.otf', '.woff', '.woff2')


def polices(p):
    """Polices du profil qui existent sur le disque : {role: Path}."""
    if not p.get('_dossier'):
        return {}
    base = Path(p['_dossier']) / 'polices'
    out = {}
    for role, f in (p.get('polices') or {}).items():
        fichier = base / str(f)
        if role in ROLES_POLICES and fichier.is_file() and fichier.parent == base:
            out[role] = fichier
    return out


# role -> (famille CSS, graisses pour une police variable)
FAMILLES = {'titre': 'MT', 'texte': 'MX', 'accent': 'MA', 'serif': 'MS', 'mono': 'MM'}


def css_polices(p):
    """@font-face des polices du profil (familles MT, MX, MA, MS, MM). Une police variable couvre 100-900."""
    css = []
    for role, f in polices(p).items():
        fmt = {'.ttf': 'truetype', '.otf': 'opentype', '.woff': 'woff', '.woff2': 'woff2'}[f.suffix.lower()]
        css.append(f"@font-face{{font-family:{FAMILLES[role]};src:url({f.as_uri()}) format('{fmt}');font-weight:100 900;font-style:normal}}")
    return ''.join(css)


def injecter_polices(page, p):
    """Ajoute les polices du profil à un calque HTML : « texte » remplace Inter (famille G), « titre » sert aux grands titres."""
    f = polices(p)
    if not f:
        return page
    css = css_polices(p)
    if 'texte' in f:
        css += 'html,body{font-family:MX,G,sans-serif}'
    if 'titre' in f:
        css += '.suj .t,.fin .big,.cta,.pillk,.btn,.gt,.gl{font-family:MT,G,sans-serif}'
    if 'mono' in f:
        css += '.mono{font-family:MM,ui-monospace,Consolas,monospace}'
    return page.replace('</style>', css + '</style>', 1)


EXTENSIONS_LOGO = ('.png', '.svg', '.jpg', '.jpeg', '.webp')


def logo(p, sombre=False):
    """Chemin du logo du profil, s'il existe.

    Sur fond sombre, la variante claire « _white » du même dossier est préférée (même règle que les visuels classiques).
    """
    if not p.get('_dossier') or not p.get('logo'):
        return None
    base = Path(p['_dossier']) / 'logo'
    f = base / str(p['logo'])
    clair = f.with_name(f.stem + '_white' + f.suffix)
    if sombre and clair.is_file():
        f = clair
    return f if f.is_file() and f.parent == base else None


def palette(p):
    """Les couleurs du profil au format attendu par le calque."""
    c = p['couleurs']
    return dict(couleur=c['principale'], accent=c['accent'], fond=c['fond'], sombre=c['sombre'], halo=c['halo'])


def avatar(p):
    if not p.get('_dossier'):
        return None
    d = Path(p['_dossier']) / p.get('avatar', 'avatar')
    return d if (d / 'closed.png').exists() else None


def lister():
    vus = {}
    for r in RACINES:
        if r.exists():
            for d in sorted(r.iterdir()):
                if (d / 'profil.json').exists() and d.name not in vus:
                    vus[d.name] = str(d)
    return vus
