"""Serveur MCP (stdio JSON-RPC 2.0) pour piloter Motivy depuis Grok Build, Antigravity (Gemini) et Claude Code.

Expose les 3 moteurs Motivy (Montage Vidéo, Visuels, Carrousels Panoramiques) ainsi que le Radar Discord.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PYTHON_DIR = Path(__file__).resolve().parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from motivy_local import workspace

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "motivy-mcp", "version": "1.0.0"}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "motivy_list_projects",
        "description": "Liste tous les projets de montage vidéo dans vidéos/ avec l'état de chaque étape (voix, transcription, plan, plans, musique, calque, assemblage, contrôle).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "motivy_get_project",
        "description": "Retourne la configuration complète (projet.json), scenes.py et les statuts d'un projet vidéo donné.",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string", "description": "Nom du dossier projet dans vidéos/"}},
            "required": ["slug"],
        },
    },
    {
        "name": "motivy_create_video_project",
        "description": "Crée un nouveau projet de montage vidéo Motivy (moteur motion, style du profil créateur) à partir de la vidéo face caméra et du script.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Titre du projet"},
                "video_paths": {"type": "array", "items": {"type": "string"}, "description": "Chemins absolus des vidéos filmées sur le PC"},
                "plage": {"type": "array", "items": {"type": "number"}, "description": "[début, fin] en secondes : quand une prise contient plusieurs vidéos (un projet par sujet, même rush)"},
                "style_mode": {"type": "string", "enum": ["motion"], "default": "motion",
                               "description": "motion = moteur VALIDÉ de Roger (reprises, mots derrière la tête, emojis, icônes, captures web). Suivre publisher/videos/GUIDE_MONTAGE_AGENT.md."},
                "sfx_level": {"type": "string", "enum": ["sobre", "equilibre", "dynamique"], "default": "sobre"},
                "format": {"type": "string", "enum": ["9:16", "16:9"], "default": "9:16"},
                "script": {"type": "string", "description": "Script parlé de référence"},
                "palette": {"type": "string", "enum": ["orange", "roger", "codebox"], "default": "orange"},
                "look": {"type": "string", "enum": ["cinema", "net", "film", "sombre", "lumineux", "naturel"], "default": "cinema"},
                "photo_paths": {"type": "array", "items": {"type": "string"}},
                "voiceover_path": {"type": "string"},
                "music_path": {"type": "string"},
                "slug": {"type": "string", "description": "Slug optionnel du dossier"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "motivy_run_video_steps",
        "description": "Lance des étapes. Mode motion : analyse (voix, phrases, transcription, reprises), rendu (contrôle des règles + montage), verification, miniature. Peut attendre quelques secondes ou rendre un job_id suivi par motivy_job_status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "steps": {"type": "array", "items": {"type": "string"}, "description": "Liste d'étapes à exécuter (vide = toutes)"},
                "redo": {"type": "array", "items": {"type": "string"}, "description": "Étapes à recalculer même si déjà présentes"},
                "wait_seconds": {"type": "number", "default": 5.0, "description": "Secondes à attendre avant de retourner le statut"},
            },
            "required": ["slug"],
        },
    },
    {
        "name": "motivy_job_status",
        "description": "Consulte la progression et les derniers logs d'un job vidéo lancé via motivy_run_video_steps.",
        "inputSchema": {
            "type": "object",
            "properties": {"job_id": {"type": "string"}},
            "required": ["job_id"],
        },
    },
    {
        "name": "motivy_get_transcript",
        "description": "Lit le script de référence, les mots horodatés de chaque prise (transcript_*.json) et plan.json pour préparer les coupes (blocks/exclude) et les habillages scenes.py.",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string"}},
            "required": ["slug"],
        },
    },
    {
        "name": "motivy_update_video_config",
        "description": "Met à jour le projet. Mode motion : patch du projet moteur (publisher/videos/projets/<slug>.json) avec les clés script, parties (évènements du plan), medias, face {supprimer, miroir, visage, corrections}. Autres modes : projet.json (blocks, exclude, fix, look, palette, blur, music, script, cams, cam_order).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "patch": {"type": "object", "description": "Clés de projet.json à modifier"},
            },
            "required": ["slug", "patch"],
        },
    },
    {
        "name": "motivy_list_assets",
        "description": "Liste les photos détourées (images/detoures/), styles visuels, gabarits, formats, palettes vidéo et thèmes de carrousels.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "motivy_render_visual",
        "description": "Génère un visuel de publication PNG haute résolution via graphic_engine.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Titre (accepte **gras**, ==surligné==, __accent__)"},
                "subtitle": {"type": "string", "default": ""},
                "style_slug": {"type": "string", "default": "editorial", "description": "editorial (clair) ou editorial_sombre : polices et couleurs du profil ; ou un style classique (amber_studio, ...)"},
                "platform": {"type": "string", "enum": ["portrait_post", "square_post", "story_vertical"], "default": "portrait_post"},
                "layout": {"type": "string", "enum": ["classic", "hook", "features", "split", "editorial", "trio", "affiche", "etiquettes"], "default": "classic", "description": "trio : cards au format \"SIGLE|légende\" ; affiche : photo en fond + titre bas + contacts ; etiquettes : titre centré (*mot* en boîte) + objet + bulles"},
                "cards": {"type": "array", "items": {"type": "string"}},
                "bubbles": {"type": "array", "items": {"type": "string"}},
                "accent_color": {"type": "string"},
                "avatar_path": {"type": "string", "description": "Nom de fichier dans images/ ou images/detoures/"},
                "series": {"type": "string"},
                "series_number": {"type": "integer"},
                "brand_name": {"type": "string", "description": "Nom affiché (sinon le nom de la configuration)"},
                "brand_title": {"type": "string", "description": "Titre professionnel du surtitre (vide = aucun)"},
                "signature": {"type": "string", "description": "Site ou @ en pied de visuel (sinon celle de la configuration)"},
                "cta": {"type": "string", "description": "Texte du bouton d'appel (vide = pas de bouton)"},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "Jusqu'à 4 étiquettes (styles cyber_dark, editorial_orange)"},
                "objet3d": {"type": "string", "description": "Objet 3D (icône Fluent Emoji 3D, nom anglais) : light bulb, rocket, laptop, brain, puzzle piece, trophy, shield, globe showing europe-africa..."},
                "image": {"type": "string", "description": "Chemin d'une photo en fond (gabarit affiche)"},
                "contacts": {"type": "array", "items": {"type": "string"}, "description": "Site, e-mail, réseaux (gabarit affiche)"},
                "etiquettes": {"type": "array", "items": {"type": "string"}, "description": "Bulles autour de l'objet (gabarit etiquettes)"},
                "qr": {"type": "boolean", "default": False},
            },
            "required": ["title"],
        },
    },
    {
        "name": "motivy_render_carousel",
        "description": "Génère un carrousel panoramique continu (slides PNG 1080x1350 + PDF LinkedIn) via carousel_panorama.py.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec": {
                    "type": "object",
                    "description": "Spécification du carrousel : {mode?: 'clair|sombre', profil?: nom du profil (sinon celui de la configuration : polices et couleurs), slides: [{type?: 'cover|step|stat|quote|cta', kicker?, title, text?, items?: [{icon?, label, text?}] (3 max), chips?: [..] (cover), stat?: {value, unit?, label}, cta?, photo?}]}. Design éditorial : dans title, *mot* passe en serif italique de la couleur principale. Icônes : check bolt shield chart spark layers code globe mic film lock clock user star arrow. Exemple : {\"mode\":\"sombre\",\"slides\":[{\"type\":\"cover\",\"kicker\":\"Astuce\",\"title\":\"Mon *titre*\",\"text\":\"Une phrase.\"},{\"title\":\"Étape *un*\",\"items\":[\"Point A\",\"Point B\"]},{\"type\":\"cta\",\"title\":\"Parlons-en\",\"cta\":\"Écris-moi\"}]}. Avancé (design classique) : theme, nav, handle, slides avec head/body en HTML. nom et signature viennent de la configuration.",
                },
                "prefix": {"type": "string", "description": "Préfixe de nommage des fichiers générés"},
            },
            "required": ["spec"],
        },
    },
    {
        "name": "motivy_get_radar_alerts",
        "description": "Récupère les dernières publications repérées par le radar Motivy (créateurs suivis), avec l'idée générée s'il y a une clé API.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 10}},
        },
    },
    {
        "name": "motivy_get_rules",
        "description": "Lit le profil du créateur (couleurs, sous-titres, règles), son guide de plans et le guide du moteur. À lire avant tout montage.",
        "inputSchema": {"type": "object", "properties": {"profil": {"type": "string", "description": "nom du profil (sinon celui de la configuration)"}}},
    },
    {
        "name": "motivy_radar_add",
        "description": "Ajoute un créateur à suivre dans le radar (réseau : youtube, tiktok, instagram ou x ; adresse https de son profil ou de sa chaîne).",
        "inputSchema": {"type": "object", "properties": {"nom": {"type": "string"}, "reseau": {"type": "string", "enum": ["youtube", "tiktok", "instagram", "x"]},
                                                         "url": {"type": "string"}}, "required": ["nom", "reseau", "url"]},
    },
    {
        "name": "motivy_radar_scan",
        "description": "Lance le radar maintenant : nouvelles publications des créateurs suivis, alerte Discord si le webhook est configuré. Sert d'inspiration, jamais à copier.",
        "inputSchema": {"type": "object", "properties": {"essai": {"type": "boolean", "default": False}}},
    },
    {
        "name": "motivy_list_profiles",
        "description": "Liste les profils créateurs disponibles (exemples du dépôt et profils de l'utilisateur).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "motivy_save_profile",
        "description": ("Enregistre un profil créateur après un entretien avec l'utilisateur (ou l'analyse de 2-3 vidéos de référence). "
                        "profil : {nom, signature, couleurs:{principale, accent, fond, sombre, halo}, sous_titres:{style: cou|cote|deux_cotes}, "
                        "regles:{oblique, zoom_max, emojis_max, habillage_max_s, habillage_max_part}, flou_fond, sons}. "
                        "couleurs_sombre:{principale, fond, texte, surface}, instructions (consignes libres). guide : le guide de plans en Markdown (ce qu'il aime, refuse, rythme, références). "
                        "Pendant l'entretien, demander AUSSI : les polices (titres, texte, accents, serif, mono : puis motivy_add_font), le logo (motivy_add_logo), les couleurs claires et sombres, et ses consignes de montage. Demander confirmation avant d'enregistrer."),
        "inputSchema": {"type": "object", "properties": {"nom": {"type": "string"}, "profil": {"type": "object"}, "guide": {"type": "string"}},
                        "required": ["nom", "profil"]},
    },
    {
        "name": "motivy_add_font",
        "description": ("Charge un fichier de police (.ttf, .otf, .woff, .woff2) dans un profil créateur pour un rôle : "
                        "titre (grands titres), texte (courant et sous-titres), accent, serif (touches éditoriales), mono (chiffres, étiquettes). "
                        "Elle est ensuite utilisée par les carrousels et par le montage vidéo. Le profil doit exister dans ~/.motivy/profils."),
        "inputSchema": {"type": "object", "properties": {
            "profil": {"type": "string", "description": "nom du profil"},
            "role": {"type": "string", "enum": ["titre", "texte", "accent", "serif", "mono"]},
            "chemin": {"type": "string", "description": "chemin absolu du fichier de police"}},
            "required": ["profil", "role", "chemin"]},
    },
    {
        "name": "motivy_list_templates",
        "description": "Liste les modèles de carrousels et de visuels (fournis et personnels) avec leurs champs à remplir. Les modèles sont des formats réutilisables et partageables en fichier JSON.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "motivy_render_template",
        "description": "Rend un modèle avec les valeurs des champs (celles non données gardent leur valeur par défaut). Le profil créateur (polices, couleurs, logo) s'applique automatiquement.",
        "inputSchema": {"type": "object", "properties": {"modele": {"type": "string", "description": "id du modèle"},
                                                         "valeurs": {"type": "object", "description": "{cle: valeur} des champs"},
                                                         "prefix": {"type": "string"}}, "required": ["modele"]},
    },
    {
        "name": "motivy_save_template",
        "description": ("Enregistre un modèle personnel : {id?, nom, description, type: carrousel|visuel, champs: [{cle, label, defaut, type: texte|image|objet3d}], "
                        "spec: demande de rendu avec des {{cle}} à remplacer}. Pas de HTML ni de chemin de fichier dans la spec. Le fichier ~/.motivy/modeles/<id>.json se partage tel quel."),
        "inputSchema": {"type": "object", "properties": {"modele": {"type": "object"}}, "required": ["modele"]},
    },
    {
        "name": "motivy_add_logo",
        "description": "Charge le logo d'un profil créateur (.png, .svg, .jpg, .webp, 5 Mo max). Il remplace la pastille d'initiale dans les carrousels et les visuels. Une variante claire, nommée comme le logo avec « _white » avant l'extension et posée dans le même dossier, sert sur les fonds sombres.",
        "inputSchema": {"type": "object", "properties": {"profil": {"type": "string"}, "chemin": {"type": "string", "description": "chemin absolu du fichier"}},
                        "required": ["profil", "chemin"]},
    },
    {
        "name": "motivy_render_contact_sheet",
        "description": "Génère une planche contact ffmpeg (tile 4x3) du rendu vidéo final (ou de aroll.mp4) et la renvoie en image pour contrôle visuel.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "source": {"type": "string", "enum": ["auto", "final", "aroll"], "default": "auto"},
            },
            "required": ["slug"],
        },
    },
    {
        "name": "motivy_delete_project",
        "description": "Supprime un dossier projet dans vidéos/ (ex. projet de test).",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string"}},
            "required": ["slug"],
        },
    },
    {
        "name": "motivy_search_sfx",
        "description": "Liste les bruitages locaux disponibles (media-use sfx) et recherche des bruitages gratuits CC0/CC-BY sur Openverse Audio.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "default": "", "description": "Mot-clé (ex: whoosh, click, glitch, crowd)"},
                "limit": {"type": "integer", "default": 6},
            },
        },
    },
    {
        "name": "motivy_download_sfx",
        "description": "Télécharge un effet sonore trouvé sur Openverse dans la bibliothèque personnelle de Motivy.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "filename": {"type": "string"},
                "attribution": {"type": "string", "default": ""},
            },
            "required": ["url", "filename"],
        },
    },
    {
        "name": "motivy_generate_sfx",
        "description": "Génère un effet sonore dans la bibliothèque personnelle de Motivy avec le module facultatif Earshot.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "Description en anglais du bruitage voulu (ou sound id)"},
                "filename": {"type": "string", "default": "", "description": "Nom du fichier de sortie (ex: desk-tap.wav)"},
                "dur": {"type": "number", "description": "Durée souhaitée en secondes (optionnelle)"},
                "seed": {"type": "integer", "description": "Graine aléatoire pour varier la prise (optionnelle)"},
                "sound": {"type": "string", "default": "", "description": "ID explicite du catalogue Earshot (optionnel)"},
            },
            "required": ["description"],
        },
    },
    {
        "name": "motivy_inspect_audio",
        "description": "Mesure les métriques audio (LUFS, crête dBFS, enveloppe, spectre, durée) d'un SFX, d'une voix off ou d'un rendu MP4 avec Earshot measure.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "audio_path": {"type": "string", "description": "Chemin absolu du fichier audio ou vidéo"},
            },
            "required": ["audio_path"],
        },
    },
]


def dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "motivy_radar_add":
        from motivy_local import radar
        return radar.ajouter(args["nom"], args["reseau"], args["url"])
    if name == "motivy_radar_scan":
        from motivy_local import radar
        return radar.scanner(essai=bool(args.get("essai")))
    if name == "motivy_list_profiles":
        from motivy_local import profils
        return [{"nom": x["nom"], "dossier": x["dossier"]} for x in profils.lister()]
    if name == "motivy_save_profile":
        from motivy_local import profils
        r = profils.enregistrer(args["nom"], args.get("profil") or {}, args.get("guide", ""))
        return {"nom": r["nom"], "dossier": r["dossier"]}
    if name == "motivy_list_templates":
        from motivy_local import modeles
        return modeles.lister()
    if name == "motivy_render_template":
        return workspace.render_template(args["modele"], args.get("valeurs"), args.get("prefix"))
    if name == "motivy_save_template":
        from motivy_local import modeles
        return modeles.enregistrer(args["modele"])
    if name == "motivy_add_logo":
        from motivy_local import profils
        return profils.ajouter_logo(args["profil"], source=args["chemin"])
    if name == "motivy_add_font":
        from motivy_local import profils
        return profils.ajouter_police(args["profil"], args["role"], source=args["chemin"])
    if name == "motivy_list_projects":
        return workspace.list_projects()
    if name == "motivy_get_project":
        return workspace.get_project(args["slug"])
    if name == "motivy_create_video_project":
        return workspace.create_video_project(
            name=args["name"],
            video_paths=args.get("video_paths", []),
            fmt=args.get("format", "9:16"),
            script=args.get("script", ""),
            palette=args.get("palette", "orange"),
            look=args.get("look", "cinema"),
            slug=args.get("slug"),
            style_mode=args.get("style_mode", "motion"),
            plage=args.get("plage"),
            sfx_level=args.get("sfx_level", "sobre"),
            photo_paths=args.get("photo_paths"),
            voiceover_path=args.get("voiceover_path"),
            music_path=args.get("music_path"),
        )
    if name == "motivy_run_video_steps":
        return workspace.start_video_job(
            slug=args["slug"],
            steps=args.get("steps"),
            redo=args.get("redo"),
            wait_seconds=float(args.get("wait_seconds", 5.0)),
        )
    if name == "motivy_job_status":
        return workspace.get_job(args["job_id"])
    if name == "motivy_get_transcript":
        return workspace.get_transcript(args["slug"])
    if name == "motivy_update_video_config":
        return workspace.update_video_config(args["slug"], args["patch"])
    if name == "motivy_list_assets":
        return workspace.list_assets()
    if name == "motivy_render_visual":
        return workspace.render_visual(**args)
    if name == "motivy_render_carousel":
        return workspace.render_carousel(args["spec"], args.get("prefix"))
    if name == "motivy_get_radar_alerts":
        return workspace.get_radar_alerts(int(args.get("limit", 10)))
    if name == "motivy_get_rules":
        return workspace.get_rules(args.get("profil"))
    if name == "motivy_render_contact_sheet":
        return workspace.render_contact_sheet(args["slug"], args.get("source", "auto"))
    if name == "motivy_delete_project":
        return workspace.delete_project(args["slug"])
    if name == "motivy_search_sfx":
        return workspace.search_openverse_sfx(args.get("query", ""), int(args.get("limit", 6)))
    if name == "motivy_download_sfx":
        return workspace.download_openverse_sfx(args["url"], args["filename"], args.get("attribution", ""))
    if name == "motivy_generate_sfx":
        return workspace.generate_earshot_sfx(
            description=args["description"],
            filename=args.get("filename", ""),
            dur=args.get("dur"),
            seed=args.get("seed"),
            sound=args.get("sound", ""),
        )
    if name == "motivy_inspect_audio":
        return workspace.inspect_audio_earshot(args["audio_path"])
    raise ValueError(f"Outil inconnu : {name}")


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None

    try:
        if method == "initialize":
            result = {
                "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments") or {}
            try:
                out = dispatch_tool(tool_name, tool_args)
                content: list[dict[str, Any]] = [
                    {"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}
                ]
                img_path = None
                if isinstance(out, dict):
                    img_path = out.get("preview_path") or out.get("file_path")
                if img_path and tool_name in {"motivy_render_visual", "motivy_render_carousel", "motivy_render_contact_sheet"}:
                    b64 = workspace.encode_preview_image_b64(img_path)
                    if b64:
                        content.append({"type": "image", "data": b64, "mimeType": "image/jpeg"})
                result = {"content": content, "isError": False}
            except Exception as exc:
                result = {
                    "content": [{"type": "text", "text": f"Erreur {tool_name} : {exc}"}],
                    "isError": True,
                }
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

        return {"jsonrpc": "2.0", "id": req_id, "result": result}
    except Exception as exc:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}}


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
