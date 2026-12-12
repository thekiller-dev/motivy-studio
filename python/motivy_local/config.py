"""Configuration de l'utilisateur : ~/.motivy/config.toml (créée au premier lancement, modifiable dans l'app).

Rien de personnel n'est codé en dur dans Motivy : dossier de réception, signature, avatar, serveur distant
éventuel, tout passe par ce fichier. Les clés API ne sont JAMAIS ici : elles vont dans le coffre du système
(module keyring, service « motivy »).
"""
from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

DOSSIER = Path(os.environ.get("MOTIVY_HOME") or Path.home() / ".motivy")
DONNEES_STUDIO = Path(os.environ["MOTIVY_DATA_DIR"]) if os.environ.get("MOTIVY_DATA_DIR") else None
PAQUET_DEB = os.environ.get("MOTIVY_DEB") == "1"
FICHIER = DOSSIER / "config.toml"

DEFAUTS = {
    "nom": "",                                          # nom affiché (miniatures, fin de vidéo)
    "profil": "",                                       # profil créateur utilisé par défaut (profils/<nom>)
    "signature": "",                                    # ex. « monsite.com » en fin de vidéo
    "dossier_reception": str(Path.home() / "Videos" / "Motivy"),  # vidéos reçues depuis le téléphone
    "avatar": str(DOSSIER / "avatar"),                  # sprites de l'avatar : closed, ah, oh, ee, shock (.png)
    "ssh_groq": "",                                     # hôte SSH qui détient la clé Groq (facultatif, avancé)
    "leger": False,                                     # machine modeste : pas de flou du décor
    "ia": "auto",  # assistant qui pilote Motivy : auto (tous ceux qui sont installés), opencode, claude, antigravity ou cursor
}

MODELE = """# Configuration de Motivy (modifiable aussi depuis l'application)
nom = ""
# profil créateur par défaut (dossier profils/<nom> ou ~/.motivy/profils/<nom>)
profil = ""
signature = ""
dossier_reception = "{dossier_reception}"
avatar = "{avatar}"
# hôte SSH qui détient la clé Groq (facultatif ; sinon clé dans le coffre du système)
ssh_groq = ""
# machine modeste : true pour désactiver le flou du décor (rendu bien plus rapide)
leger = false
# IA qui pilote Motivy : "auto" (tous les assistants installés), "opencode", "claude", "antigravity" ou "cursor"
ia = "auto"
"""


def lire() -> dict:
    """Configuration fusionnée avec les valeurs par défaut (le fichier est créé s'il n'existe pas)."""
    if not FICHIER.exists():
        DOSSIER.mkdir(parents=True, exist_ok=True)
        FICHIER.write_text(MODELE.format(**{k: str(v).replace("\\", "/") for k, v in DEFAUTS.items()}), encoding="utf-8")
    try:
        donnees = tomllib.loads(FICHIER.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        donnees = {}
    return {**DEFAUTS, **{k: v for k, v in donnees.items() if v not in (None, "")}}


def valeur(cle: str) -> str:
    return str(lire().get(cle, DEFAUTS.get(cle, "")))


CLES_SECRETES = ("discord_webhook", "groq", "pixabay", "anthropic", "gemini")


def _toml(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return '"' + str(v).replace("\\", "/").replace('"', "'") + '"'


def ecrire(maj: dict) -> dict:
    """Met à jour ~/.motivy/config.toml (seulement les clés connues). Renvoie la configuration complète."""
    actuelle = lire()
    for k, v in maj.items():
        if k in DEFAUTS and v is not None:
            actuelle[k] = bool(v) if isinstance(DEFAUTS[k], bool) else str(v).strip()
    lignes = ["# Configuration de Motivy (modifiable aussi depuis l'application)"]
    lignes += [f"{k} = {_toml(actuelle[k])}" for k in DEFAUTS]
    FICHIER.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return lire()


def secrets_presents() -> dict:
    """Quelles clés sont rangées dans le coffre du système (jamais leur valeur)."""
    try:
        import keyring
        return {k: bool(keyring.get_password("motivy", k)) for k in CLES_SECRETES}
    except Exception:
        return dict.fromkeys(CLES_SECRETES, False)


def ranger_secret(nom: str, valeur: str) -> bool:
    if nom not in CLES_SECRETES:
        raise ValueError(f"clé inconnue : {nom}")
    import keyring
    valeur = valeur.strip()
    if nom == "discord_webhook" and valeur and not re.match(r"^https://(discord|discordapp)\.com/api/webhooks/", valeur):
        raise ValueError("Le webhook Discord doit commencer par https://discord.com/api/webhooks/")
    if valeur:
        keyring.set_password("motivy", nom, valeur)
    else:
        try:
            keyring.delete_password("motivy", nom)
        except keyring.errors.PasswordDeleteError:
            pass  # rien à effacer
    return True
