"""Profils créateurs : liste, enregistrement et assistant de création (questions en français).

  python -m motivy_local.profils creer      # assistant en ligne de commande
  python -m motivy_local.profils lister

Le même enregistrement est exposé à Claude Code, Antigravity et Grok Build (outils MCP motivy_list_profiles et
motivy_save_profile) : l'IA mène l'entretien dans le chat, éventuellement après avoir analysé 2 ou 3 vidéos de
référence, puis enregistre le profil et son guide de plans.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from . import config as _cfg

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "publisher" / "videos"))
import profil as _moteur

DOSSIER = _cfg.DOSSIER / "profils"
COULEUR = re.compile(r"^#[0-9a-fA-F]{6}$")

GUIDE_MODELE = """# Guide de plans : {nom}

Ce guide est lu par l'IA avant chaque montage. Écris-le comme tu l'expliquerais à un monteur.

## Ce que je veux
- {aime}

## Ce que je refuse
- {refuse}

## Rythme
- Un visuel toutes les 5 à 8 secondes, sur les phrases qui s'y prêtent.
- Je reste à l'écran : pas plus de {part} % de la vidéo en scènes plein écran, {max_s} s maximum chacune.

## Références
- {references}
"""


def slug(texte: str) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "profil"


def lister() -> list[dict[str, Any]]:
    return [{"nom": n, "dossier": d, "profil": _moteur.charger(n)} for n, d in _moteur.lister().items()]


def valider(p: dict[str, Any]) -> list[str]:
    err = []
    for k, v in (p.get("couleurs") or {}).items():
        if k != "halo" and not COULEUR.match(str(v)):
            err.append(f"couleur « {k} » : format #rrggbb attendu, pas {v!r}")
    for role, f in (p.get("polices") or {}).items():
        if role not in _moteur.ROLES_POLICES:
            err.append(f"polices.{role} : rôle inconnu (titre, texte, accent, serif, mono)")
        elif not isinstance(f, str) or "/" in f or "\\" in f or Path(f).suffix.lower() not in _moteur.EXTENSIONS_POLICES:
            err.append(f"polices.{role} : nom de fichier .ttf, .otf, .woff ou .woff2 attendu (sans dossier)")
    st = (p.get("sous_titres") or {}).get("style")
    if st and st not in ("cou", "cote", "deux_cotes"):
        err.append("sous_titres.style : « cou », « cote » ou « deux_cotes »")
    r = p.get("regles") or {}
    if "zoom_max" in r and not 1.0 <= float(r["zoom_max"]) <= 2.0:
        err.append("regles.zoom_max entre 1.0 et 2.0")
    if "habillage_max_part" in r and not 0 < float(r["habillage_max_part"]) <= 1:
        err.append("regles.habillage_max_part entre 0 et 1")
    return err


def enregistrer(nom: str, profil: dict[str, Any], guide: str = "") -> dict[str, Any]:
    """Écrit ~/.motivy/profils/<nom>/profil.json (+ guide.md). Les clés absentes gardent les valeurs par défaut."""
    erreurs = valider(profil)
    if erreurs:
        raise ValueError("Profil refusé : " + " ; ".join(erreurs))
    d = DOSSIER / slug(nom)
    (d / "avatar").mkdir(parents=True, exist_ok=True)
    propre = {k: v for k, v in profil.items() if not k.startswith("_")}
    propre.setdefault("nom", nom)
    # Une mise à jour partielle (formulaire de l'application) ne doit pas effacer polices, mode sombre, consignes
    ancien = d / "profil.json"
    if ancien.exists():
        try:
            for k, v in json.loads(ancien.read_text(encoding="utf-8")).items():
                if k in ("polices", "couleurs_sombre", "instructions", "logo") and k not in propre:
                    propre[k] = v
        except (OSError, ValueError):
            pass
    (d / "profil.json").write_text(json.dumps(propre, ensure_ascii=False, indent=2), encoding="utf-8")
    if guide.strip():
        (d / "guide.md").write_text(guide.strip() + "\n", encoding="utf-8")
    return {"nom": d.name, "dossier": str(d), "profil": _moteur.charger(d.name)}


TAILLE_POLICE_MAX = 15 * 1024 * 1024


def ajouter_police(nom: str, role: str, source: str | None = None, contenu: bytes | None = None,
                   fichier: str | None = None) -> dict[str, Any]:
    """Charge une police dans un profil : la copie dans polices/ et la déclare pour le rôle donné.

    Rôles : titre, texte, accent, serif, mono. `source` est un chemin de fichier ; sinon `contenu` + `fichier`.
    """
    if role not in _moteur.ROLES_POLICES:
        raise ValueError("Rôle de police : " + ", ".join(_moteur.ROLES_POLICES))
    d = DOSSIER / slug(nom)
    if not (d / "profil.json").exists():
        raise ValueError(f"Profil introuvable dans {DOSSIER} : {nom}")
    if source:
        src = Path(source).expanduser()
        if not src.is_file():
            raise ValueError(f"Fichier introuvable : {source}")
        contenu, fichier = src.read_bytes(), src.name
    if not contenu or not fichier:
        raise ValueError("Fournis un fichier de police")
    fichier = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(fichier).name)
    if Path(fichier).suffix.lower() not in _moteur.EXTENSIONS_POLICES:
        raise ValueError("Formats acceptés : .ttf, .otf, .woff, .woff2")
    if len(contenu) > TAILLE_POLICE_MAX:
        raise ValueError("Police trop lourde (15 Mo maximum)")
    signatures = (b"\x00\x01\x00\x00", b"OTTO", b"wOFF", b"wOF2", b"true")
    if not contenu.startswith(signatures):
        raise ValueError("Ce fichier n'est pas une police valide")
    (d / "polices").mkdir(exist_ok=True)
    (d / "polices" / fichier).write_bytes(contenu)
    p = json.loads((d / "profil.json").read_text(encoding="utf-8"))
    p.setdefault("polices", {})[role] = fichier
    (d / "profil.json").write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"nom": d.name, "role": role, "fichier": fichier, "polices": p["polices"]}


def ajouter_logo(nom: str, source: str | None = None, contenu: bytes | None = None, fichier: str | None = None) -> dict[str, Any]:
    """Charge le logo du profil (png, svg, jpg, webp ; 5 Mo maximum) dans logo/ et le déclare."""
    d = DOSSIER / slug(nom)
    if not (d / "profil.json").exists():
        raise ValueError(f"Profil introuvable : {nom}")
    if source:
        src = Path(source).expanduser()
        if not src.is_file():
            raise ValueError(f"Fichier introuvable : {source}")
        contenu, fichier = src.read_bytes(), src.name
    if not contenu or not fichier:
        raise ValueError("Fournis un fichier de logo")
    fichier = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(fichier).name)
    ext = Path(fichier).suffix.lower()
    if ext not in _moteur.EXTENSIONS_LOGO:
        raise ValueError("Formats acceptés : .png, .svg, .jpg, .webp")
    if len(contenu) > 5 * 1024 * 1024:
        raise ValueError("Logo trop lourd (5 Mo maximum)")
    entetes = {".png": b"\x89PNG", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8", ".webp": b"RIFF"}
    if ext == ".svg":
        if b"<svg" not in contenu[:2000].lower():
            raise ValueError("Ce fichier n'est pas un SVG")
    elif not contenu.startswith(entetes[ext]):
        raise ValueError("Ce fichier n'est pas une image valide")
    (d / "logo").mkdir(exist_ok=True)
    for ancien in (d / "logo").iterdir():
        if not ancien.stem.endswith("_white"):  # variante claire pour les fonds sombres : elle reste
            ancien.unlink()
    (d / "logo" / fichier).write_bytes(contenu)
    p = json.loads((d / "profil.json").read_text(encoding="utf-8"))
    p["logo"] = fichier
    (d / "profil.json").write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"nom": d.name, "logo": fichier}


def retirer_police(nom: str, role: str) -> dict[str, Any]:
    d = DOSSIER / slug(nom)
    f = d / "profil.json"
    if not f.exists():
        raise ValueError(f"Profil introuvable : {nom}")
    p = json.loads(f.read_text(encoding="utf-8"))
    p.get("polices", {}).pop(role, None)
    f.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"nom": d.name, "polices": p.get("polices", {})}


def _q(question: str, defaut: str = "") -> str:
    r = input(f"{question}{f' [{defaut}]' if defaut else ''} : ").strip()
    return r or defaut


def assistant() -> None:
    print("Création de ton profil Motivy : 14 questions, Entrée pour garder la valeur proposée.\n")
    nom = _q("1. Ton nom (affiché en fin de vidéo)")
    signature = _q("2. Ta signature (site ou @compte)", "")
    principale = _q("3. Ta couleur principale (#rrggbb)", "#111111")
    accent = _q("4. Ta couleur d'accent sur fond sombre (#rrggbb)", "#ffffff")
    st = _q("5. Sous-titres : « cou » (centrés sous le menton) ou « cote » (à côté de la tête)", "cou")
    oblique = _q("6. Textes ou éléments penchés autorisés ? (oui/non)", "non").lower().startswith("o")
    zoom = _q("7. Zoom maximum sur ton visage (1.0 = aucun, 1.26 = léger)", "1.26")
    emojis = _q("8. Nombre maximum d'animations d'emojis par vidéo", "5")
    part = _q("9. Part maximum de la vidéo en scènes plein écran (en %)", "50")
    aime = _q("10. Ce que tu aimes voir dans tes montages (une phrase)", "des illustrations et des maquettes animées")
    refuse = _q("    Et ce que tu refuses (une phrase)", "les effets agressifs")
    fond_sombre = _q("11. Ta couleur de fond en mode sombre (#rrggbb)", "#0a0a0a")
    instructions = _q("12. Tes consignes de montage en une phrase (facultatif)", "")
    polices = {r: _q(f"13. Police « {r} » : chemin d'un fichier .ttf/.otf/.woff2 (Entrée pour passer)", "") for r in _moteur.ROLES_POLICES}
    logo = _q("14. Ton logo : chemin d'un fichier .png/.svg (Entrée pour passer)", "")
    p = {"nom": nom, "signature": signature,
         "couleurs": {"principale": principale, "accent": accent, "fond": "#ffffff", "sombre": "#0a0a0a",
                      "halo": "rgba(255,255,255,.06)"},
         "couleurs_sombre": {"principale": accent, "fond": fond_sombre, "texte": "#f6f4f1", "surface": "#14161a"},
         "instructions": instructions,
         "sous_titres": {"style": st, "y": None},
         "regles": {"oblique": oblique, "zoom_max": float(zoom), "emojis_max": int(emojis),
                    "habillage_max_s": 10, "habillage_max_part": int(part) / 100}}
    guide = GUIDE_MODELE.format(nom=nom or "moi", aime=aime, refuse=refuse, part=part, max_s=10,
                                references="(liens de 2 ou 3 vidéos dont tu aimes le style)")
    r = enregistrer(nom or "moi", p, guide)
    for role, chemin in polices.items():
        if chemin:
            try:
                ajouter_police(r["nom"], role, source=chemin)
            except ValueError as exc:
                print(f"  Police « {role} » ignorée : {exc}")
    if logo:
        try:
            ajouter_logo(r["nom"], source=logo)
        except ValueError as exc:
            print(f"  Logo ignoré : {exc}")
    print(f"\nProfil enregistré : {r['dossier']}")
    print("Ajoute tes sprites d'avatar dans avatar/ (closed, ah, oh, ee, shock en .png) si tu en as.")
    print(f"Pour l'utiliser par défaut : profil = \"{r['nom']}\" dans {_cfg.FICHIER}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "creer":
        assistant()
    else:
        for x in lister():
            print(f"{x['nom']}\t{x['dossier']}")
