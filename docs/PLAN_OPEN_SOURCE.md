# Feuille de route de Motivy

Motivy est une boîte à outils de montage qui tourne sur le PC du créateur. L'IA du créateur (OpenCode, Claude Code,
Antigravity ou Grok Build) la pilote par MCP. Ce document liste les choix de départ, ce qui est en place et ce qui vient ensuite.
Les changements de chaque version sont dans le [journal des versions](../CHANGELOG.md).

## Choix de départ (décembre 2026)

| Sujet | Choix |
|---|---|
| Langage | Python pour le moteur, le serveur local et le radar ; Electron pour l'application de bureau |
| IA | L'IA de l'utilisateur pilote Motivy par MCP. Motivy ne se connecte jamais à un compte Claude, Gemini ou Grok |
| Tâches sans chat | Clé API facultative (Groq, Gemini ou Anthropic), rangée dans le coffre de Windows. Sans clé, l'alerte du matin donne les titres et les liens, sans idées |
| Publication | Pas de publication automatique : Motivy prépare la vidéo, la miniature et la description, l'utilisateur publie |
| Petites machines | Mode léger : pas de flou du décor, rendu plus rapide |
| Licence | Apache 2.0 |

## En place (version 0.2.0)

- Moteur de montage face caméra : coupes des blancs et des reprises, sous-titres, flou du décor, vrais plans, icônes
  3D, emojis animés, scènes motion, vrais sons, contrôle des règles du profil avant le rendu.
- Profil créateur (`profil.json` et guide de plans), créé en discutant avec l'IA.
- Serveur MCP et skill de montage, branchés automatiquement sur OpenCode, Claude Code, Antigravity et Grok Build.
- Application de bureau : écran d'accueil au premier lancement, réception des vidéos du téléphone par QR code,
  suivi des montages, thèmes clair et sombre.
- Radar des créateurs suivis (RSS YouTube, yt-dlp pour les autres réseaux) avec alerte Discord.
- Installateur Windows, mise à jour en un clic depuis l'application, désinstallation.

## Prochaines étapes

| Sujet | Détail |
|---|---|
| Visuels et carrousels | Les relier au profil créateur (couleurs, police, avatar) et retirer la mention « bêta » |
| Prompts photo | À partir d'une photo du créateur, produire des prompts à coller dans ChatGPT ou Gemini (poses, décors, expressions pour l'avatar) |
| Projet d'exemple | Un rush court avec son script et le rendu attendu, pour essayer Motivy sans filmer |
| Tests | Intégration continue du moteur vidéo (aujourd'hui vérifié par planches d'images) |
| macOS et Linux | Installateur et chemins adaptés |
| Signature du code | Certificat pour éviter l'avertissement SmartScreen de Windows |
| Documentation en anglais | README et guide du premier montage d'abord |

Les idées et les demandes passent par les [issues GitHub](https://github.com/rogerfarolix/motivy-studio/issues).
