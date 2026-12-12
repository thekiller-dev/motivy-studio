"""Branche Motivy sur l'IA de l'utilisateur (OpenCode, Claude Code, Antigravity et/ou Grok Build) : serveur MCP + skill de montage.

  python -m motivy_local.brancher_ia                # branche l'IA choisie dans ~/.motivy/config.toml (clé « ia »)
  python -m motivy_local.brancher_ia --essai        # montre ce qui serait fait, sans rien écrire
  python -m motivy_local.brancher_ia --ia opencode  # ne considère que cet assistant, quel que soit le réglage

« ia = "auto" » branche tous les assistants installés ; « ia = "opencode" » (ou claude, antigravity, cursor) branche le seul
assistant choisi et ne touche pas aux configurations des autres.

Motivy ne se connecte jamais à un compte Claude, Gemini ou Grok : c'est l'IA de l'utilisateur qui appelle les outils
Motivy. Les fichiers existants sont fusionnés (on n'efface pas les autres serveurs MCP de l'utilisateur).

Grok Build (ancien nom : Cursor) garde le dossier ~/.cursor pour sa configuration et ses skills.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SERVEUR = RACINE / "python" / "motivy_mcp.py"
SKILL = RACINE / "skills" / "motivy-montage"
ENTREE = {"command": sys.executable, "args": ["-u", str(SERVEUR)], "env": {"PYTHONIOENCODING": "utf-8"}}
if lanceur := os.environ.get("MOTIVY_MCP_COMMAND"):
    ENTREE.update(command=lanceur, args=["--mcp"])

# Assistants reconnus (clé, nom affiché). « auto » branche tout ce qui est installé parmi eux.
ASSISTANTS = {"claude": "Claude Code", "antigravity": "Antigravity", "cursor": "Grok Build", "opencode": "OpenCode"}


def _ecrire_json(fichier: Path, donnees: dict, essai: bool) -> None:
    if essai:
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    if fichier.exists():
        shutil.copy(fichier, fichier.with_suffix(fichier.suffix + ".avant_motivy"))
    fichier.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")


def _fusion_json(fichier: Path, essai: bool) -> str:
    donnees = {}
    if fichier.exists():
        try:
            donnees = json.loads(fichier.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            return f"{fichier} illisible : non modifié (ajoute « motivy » à la main)"
    donnees.setdefault("mcpServers", {})["motivy"] = ENTREE
    _ecrire_json(fichier, donnees, essai)
    return f"MCP motivy -> {fichier}"


def _skill(dossier: Path, essai: bool) -> str:
    cible = dossier / "motivy-montage"
    if not essai:
        shutil.copytree(SKILL, cible, dirs_exist_ok=True)
    return f"skill motivy-montage -> {cible}"


def grok_build_present(maison: Path | None = None) -> bool:
    """Grok Build (ancien nom : Cursor) est installé pour cet utilisateur.

    Le dossier de config reste ~/.cursor. Sur un faux profil (les tests), seul ce dossier compte :
    le PATH et le dossier d'installation Windows ne sont regardés que pour le vrai profil.
    """
    maison = maison or Path.home()
    if (maison / ".cursor").exists():
        return True
    if maison != Path.home():
        return False
    if shutil.which("cursor"):
        return True
    local = os.environ.get("LOCALAPPDATA")
    return bool(local and (Path(local) / "Programs" / "cursor" / "Cursor.exe").exists())


# ── OpenCode : ~/.config/opencode/opencode.json (mcp.servers) et ~/.config/opencode/skills ──

def dossier_opencode(maison: Path | None = None) -> Path:
    """Dossier de configuration d'OpenCode (~/.config/opencode, ou $XDG_CONFIG_HOME/opencode)."""
    maison = maison or Path.home()
    xdg = os.environ.get("XDG_CONFIG_HOME") if maison == Path.home() else None
    return (Path(xdg) if xdg and Path(xdg).is_absolute() else maison / ".config") / "opencode"


def _fichier_opencode(dossier: Path) -> Path:
    """Le fichier de configuration globale qu'OpenCode lit et réécrit : opencode.json, ou opencode.jsonc s'il est seul."""
    jsonc = dossier / "opencode.jsonc"
    return jsonc if jsonc.exists() and not (dossier / "opencode.json").exists() else dossier / "opencode.json"


def opencode_present(maison: Path | None = None) -> bool:
    """OpenCode est installé pour cet utilisateur. Sur un faux profil (les tests), seul le dossier de configuration compte."""
    maison = maison or Path.home()
    return dossier_opencode(maison).is_dir() or (maison == Path.home() and bool(shutil.which("opencode")))


def _opencode_entree() -> dict:
    """Le serveur « motivy » au format d'OpenCode."""
    entree = {"type": "local", "command": [ENTREE["command"], *ENTREE["args"]]}
    if ENTREE.get("env"):
        entree["environment"] = ENTREE["env"]
    return entree


def opencode_branche(maison: Path | None = None) -> bool:
    """Le serveur « motivy » est déclaré dans la configuration globale d'OpenCode."""
    try:
        texte = _fichier_opencode(dossier_opencode(maison)).read_text(encoding="utf-8")
    except OSError:
        return False
    try:
        mcp = json.loads(texte or "{}").get("mcp")
    except ValueError:
        # JSONC : seule la commande d'OpenCode sait le réécrire sans en perdre les commentaires.
        return bool(re.search(r'"motivy"\s*:', texte))
    if not isinstance(mcp, dict):
        return False
    serveurs = mcp.get("servers")
    return (isinstance(serveurs, dict) and "motivy" in serveurs) or "motivy" in mcp


def _fusion_opencode(dossier: Path, essai: bool) -> str:
    """Ajoute le serveur « motivy » à opencode.json (mcp.servers) : les autres réglages et serveurs ne sont pas touchés."""
    fichier = dossier / "opencode.json"
    donnees = {}
    if fichier.exists():
        try:
            donnees = json.loads(fichier.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            donnees = None
        if not isinstance(donnees, dict):
            return f"{fichier} illisible : non modifié (ajoute « motivy » à la main)"
    elif (dossier / "opencode.jsonc").exists():
        return f"MCP motivy -> OpenCode non écrit : {dossier / 'opencode.jsonc'} est au format JSONC " \
               "(ajoute « motivy » avec la commande « opencode mcp add motivy --global -- … »)"
    mcp = donnees.get("mcp")
    if not isinstance(mcp, dict):
        mcp = donnees["mcp"] = {}
    serveurs = mcp.get("servers")
    if not isinstance(serveurs, dict):
        serveurs = mcp["servers"] = {}
    serveurs["motivy"] = _opencode_entree()
    _ecrire_json(fichier, donnees, essai)
    return f"MCP motivy -> {fichier}"


def _brancher_opencode(maison: Path, essai: bool) -> list[str]:
    dossier = dossier_opencode(maison)
    fichier = _fichier_opencode(dossier)
    fait = None
    opencode = shutil.which("opencode") if maison == Path.home() else None
    if opencode:
        # La commande d'OpenCode préserve le reste de la configuration, y compris au format JSONC.
        cmd = [opencode, "mcp", "add", "--global", "motivy"]
        for nom, valeur in (ENTREE.get("env") or {}).items():
            cmd += ["--env", f"{nom}={valeur}"]
        cmd += ["--", ENTREE["command"], *ENTREE["args"]]
        if essai:
            fait = f"MCP motivy -> OpenCode : {' '.join(cmd)}"
        else:
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            except (OSError, subprocess.SubprocessError):
                r = None
            if r is not None and r.returncode == 0 and opencode_branche(maison):
                fait = f"MCP motivy -> OpenCode ({fichier})"
    if fait is None:
        fait = _fusion_opencode(dossier, essai)
    return [fait, _skill(dossier / "skills", essai)]


def _brancher_assistant(cle: str, maison: Path, essai: bool) -> list[str]:
    faits = []
    if cle == "claude":
        # Claude Code : commande officielle si elle existe, sinon le fichier ~/.claude.json
        claude = shutil.which("claude")
        if claude and maison == Path.home():
            cmd = [claude, "mcp", "add", "--scope", "user", "motivy", "--", ENTREE["command"], *ENTREE["args"]]
            if not essai:
                subprocess.run([claude, "mcp", "remove", "--scope", "user", "motivy"], capture_output=True)
                r = subprocess.run(cmd, capture_output=True, text=True)
                faits.append("MCP motivy -> Claude Code" + ("" if r.returncode == 0 else f" (échec : {r.stderr.strip()[:200]})"))
            else:
                faits.append("MCP motivy -> Claude Code : " + " ".join(cmd))
        elif (maison / ".claude").exists() or (maison / ".claude.json").exists():
            faits.append(_fusion_json(maison / ".claude.json", essai))
        if (maison / ".claude").exists():
            faits.append(_skill(maison / ".claude" / "skills", essai))
    elif cle == "antigravity":
        # Antigravity / Gemini CLI
        if (maison / ".gemini").exists():
            faits.append(_fusion_json(maison / ".gemini" / "config" / "mcp_config.json", essai))
            faits.append(_skill(maison / ".gemini" / "skills", essai))
    elif cle == "cursor":
        # Grok Build (ancien nom : Cursor) : ~/.cursor/mcp.json et ~/.cursor/skills
        if grok_build_present(maison):
            faits.append(_fusion_json(maison / ".cursor" / "mcp.json", essai))
            faits.append(_skill(maison / ".cursor" / "skills", essai))
    elif cle == "opencode":
        if opencode_present(maison):
            faits += _brancher_opencode(maison, essai)
    return faits


def choix_ia() -> str:
    """Assistant choisi dans ~/.motivy/config.toml (clé « ia ») : « auto » ou une clé d'ASSISTANTS.

    Une valeur absente ou inconnue vaut « auto ».
    """
    from . import config
    choix = str(config.lire().get("ia") or "").strip().lower()
    return choix if choix in ASSISTANTS else "auto"


def brancher(essai: bool = False, maison: Path | None = None, choix: str | None = None) -> list[str]:
    """Branche les assistants choisis (« auto » : tous ceux qui sont installés ; sans choix : le réglage « ia »)."""
    maison = maison or Path.home()
    choix = choix or choix_ia()
    if choix != "auto" and choix not in ASSISTANTS:
        raise ValueError(f"IA inconnue : {choix}. Choisis auto, {', '.join(ASSISTANTS)}.")
    faits = []
    for cle in list(ASSISTANTS) if choix == "auto" else [choix]:
        faits += _brancher_assistant(cle, maison, essai)
    if not faits:
        faits.append(
            "Ni Claude Code, ni Antigravity, ni Grok Build, ni OpenCode trouvés : installe l'un d'eux, puis relance cette commande."
            if choix == "auto" else
            f"{ASSISTANTS[choix]} n'a pas été trouvé sur cet ordinateur : installe-le, puis relance cette commande."
        )
    return faits


def retirer(maison: Path | None = None) -> list[str]:
    """Débranche Motivy : retire l'entrée « motivy » des configurations MCP et le skill (le reste n'est pas touché)."""
    maison = maison or Path.home()
    faits = []
    if shutil.which("claude") and maison == Path.home():
        subprocess.run([shutil.which("claude"), "mcp", "remove", "--scope", "user", "motivy"], capture_output=True)
    for f in (maison / ".claude.json", maison / ".gemini" / "config" / "mcp_config.json", maison / ".cursor" / "mcp.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if "motivy" in (d.get("mcpServers") or {}):
            del d["mcpServers"]["motivy"]
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
            faits.append(f"MCP motivy retiré de {f}")
    # OpenCode : mcp.servers.motivy (et mcp.motivy, l'ancien format)
    fichier = dossier_opencode(maison) / "opencode.json"
    try:
        d = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = None
    mcp = d.get("mcp") if isinstance(d, dict) else None
    if isinstance(mcp, dict):
        retire = mcp.pop("motivy", None) is not None
        serveurs = mcp.get("servers")
        if isinstance(serveurs, dict) and serveurs.pop("motivy", None) is not None:
            retire = True
        if retire:
            fichier.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
            faits.append(f"MCP motivy retiré de {fichier}")
    for d in (
        maison / ".claude" / "skills" / "motivy-montage",
        maison / ".gemini" / "skills" / "motivy-montage",
        maison / ".cursor" / "skills" / "motivy-montage",
        dossier_opencode(maison) / "skills" / "motivy-montage",
    ):
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
            faits.append(f"skill retiré : {d}")
    return faits or ["Rien à retirer."]


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--retirer" in args:
        lignes = retirer()
    else:
        if "--ia" in args and args.index("--ia") + 1 >= len(args):
            sys.exit("Précise l'assistant après --ia : auto, " + ", ".join(ASSISTANTS))
        try:
            lignes = brancher(essai="--essai" in args, choix=args[args.index("--ia") + 1] if "--ia" in args else None)
        except ValueError as exc:
            sys.exit(str(exc))
    for ligne in lignes:
        print(ligne)