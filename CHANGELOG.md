# Journal des versions

Toutes les modifications visibles de Motivy. Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/)
et les numéros suivent [la gestion sémantique de version](https://semver.org/lang/fr/) : le troisième chiffre pour
une correction, le deuxième pour une nouveauté, le premier pour un changement qui demande une action de ta part.

L'application te prévient au démarrage quand une nouvelle version est publiée, et la met à jour en un clic.

## Non publié

### Ajouté (assistants)
- OpenCode peut piloter Motivy. Le branchement déclare le serveur MCP dans `~/.config/opencode/opencode.json` (`mcp.servers`), avec la commande `opencode mcp add` quand elle existe, et copie le skill de montage dans `~/.config/opencode/skills`. L'écran « Ton IA » l'affiche à côté des autres.
- Choix de l'assistant : le menu « IA qui pilote Motivy » (accueil et réglages) enregistre `ia` dans `~/.motivy/config.toml`. `auto` (par défaut) branche tous les assistants installés ; `opencode`, `claude`, `antigravity` ou `cursor` ne branche que celui-ci, sans toucher à la configuration des autres. En ligne de commande : `python -m motivy_local.brancher_ia --ia opencode`.

### Ajouté (modèles, logo, objets 3D)
- Modèles : des formats de carrousels et de visuels réutilisables et partageables (onglet « Modèles » de l'application, outils MCP `motivy_list_templates`, `motivy_render_template`, `motivy_save_template`). Un modèle est un fichier JSON qu'on exporte et qu'on importe ; les fichiers reçus sont vérifiés (aucun HTML, aucun chemin de fichier, clés autorisées seulement). Six modèles fournis : positionnement 3D, raisons numérotées, les 5 clés, trio d'acronymes, affiche d'annonce, clés avec bulles.
- Objets 3D : icônes Fluent Emoji 3D (Microsoft, licence MIT) dans les carrousels (`objet3d`, types `objet` et `numero`) et les visuels (gabarits `trio`, `affiche`, `etiquettes`).
- Logo dans le profil (`motivy_add_logo`, application) : il remplace la pastille d'initiale. Les carrousels produisent aussi une planche de présentation `_grille.jpg`.
- La création du profil demande maintenant les couleurs claires et sombres, les polices, le logo et les consignes de montage (application, assistant en ligne de commande, entretien avec l'IA).

### Ajouté (profils, polices, carrousels)
- Polices dans le profil : cinq rôles (titre, texte, accent, serif, mono), chargées depuis « Mon profil » dans l'application, par l'outil MCP `motivy_add_font` ou par l'API. Fichiers .ttf, .otf, .woff, .woff2 vérifiés (signature, 15 Mo maximum). Elles servent aux carrousels et aux calques du montage vidéo.
- Profil : mode sombre (`couleurs_sombre`), couleurs `texte` et `surface`, champ `instructions`. Enregistrer le profil depuis l'application ne fait plus perdre les polices.
- Carrousel éditorial, design par défaut des slides en texte simple : sphères, anneaux et courbe qui traversent les slides, mot de titre en serif italique (`*mot*`), cartes en verre avec icônes, gabarits cover, step, stat, quote et cta, mode clair ou sombre.

- Visuels éditoriaux (styles `editorial` clair et `editorial_sombre`, désormais par défaut) : les cinq gabarits (classic, hook, features, split, editorial) et les trois formats, avec les polices et les couleurs du profil. Les anciens styles restent disponibles.

### Corrigé (bêta Visuels et Carrousels)
- Plus de texte imposé dans les visuels : le titre professionnel « Développeur Fullstack & DevOps », les étiquettes et les boutons « Voir le portfolio » / « Discutons de votre projet » ont disparu. Le bouton vient de `cta`, les étiquettes de `tags`.
- Sans photo détourée, le visuel n'affiche plus de silhouette grise.
- L'outil MCP des visuels accepte `brand_name`, `brand_title`, `signature`, `cta` et `tags` ; le nom et la signature viennent de la configuration s'ils manquent.
- Carrousels : la spec simple `{kicker, title, text, cta}` est acceptée et le texte est échappé. Le HTML (`head`, `body`) reste possible. Le titre de l'historique ne contient plus de balises, et le nom et la signature du pied viennent de la configuration.

### Ajouté
- Installation de Motivy Studio sous Linux depuis Git ou par paquet Debian pour PC et ARM 64 bits.
- Paquets Linux supplémentaires : AppImage, RPM (Fedora, openSUSE) et archive portable `.tar.gz`, avec icônes à toutes les tailles, entrée de menu et fiche AppStream.
- Installation Linux en une commande (`installateur/installer-linux.sh`). Les paquets deb et rpm préparent Python et Chromium pendant l'installation : l'icône ouvre l'application sans rien télécharger.
- Sous Linux, la fenêtre utilise une icône PNG.

### Corrigé
- Le bureau charge sa police locale dès l’ouverture, même lorsque Google Fonts est inaccessible.

## [0.3.0] - 2026-12-10

### Ajouté
- Grok Build (ancien nom : Cursor) peut piloter Motivy. Le branchement écrit le serveur MCP dans `~/.cursor/mcp.json`
  et copie le skill de montage. L'écran « Ton IA » l'affiche à côté de Claude Code et Antigravity.

## [0.2.1] - 2026-12-02

### Ajouté
- Après ton premier montage réussi, un encart propose une fois de mettre une étoile au dépôt GitHub (« Plus tard »
  le ferme pour de bon). Un lien discret reste dans la barre latérale.
- L'installateur et le README rappellent que Motivy est gratuit et qu'une étoile aide d'autres créateurs à le trouver.

### Sécurité
- Application : toutes les données affichées (titres du radar, noms de projets, messages d'erreur) sont échappées
  avant d'entrer dans la page, et une politique de sécurité du contenu (CSP) bloque tout script extérieur.
- Application : « Ouvrir » n'accepte plus que des dossiers et des fichiers médias ou documents, la fenêtre tourne en
  bac à sable et refuse de naviguer ailleurs ou d'ouvrir de nouvelles fenêtres.
- Le webhook Discord du radar doit être une adresse `https://discord.com/api/webhooks/...`.
- Le récepteur Wi-Fi n'écoute plus que sur l'adresse du réseau local et compare le code d'envoi en temps constant.

### Corrigé
- Un ancien projet (hors moteur motion) donne un message clair au lieu d'une erreur.
- Code mort retiré, erreurs mieux chaînées dans le serveur local, nouveaux tests pour ces protections.

## [0.2.0] - 2026-12-02

### Ajouté
- Écran d'accueil au premier lancement : ton nom, ton style, le dossier de réception, le mode léger et les clés
  facultatives (rangées dans le coffre de Windows). Il se rouvre en cliquant sur ton nom.
- Étape « Ton IA » : l'application détecte Claude Code et Antigravity, branche Motivy en un clic et copie la phrase
  à dire à ton IA.
- Premiers pas guidés sur l'accueil (profil, vidéo reçue, montage demandé).
- Vérification des mises à jour au démarrage, avec les nouveautés et un bouton « Mettre à jour ».
- Script de mise à jour (`installateur/mettre_a_jour.ps1`) et de désinstallation (`installateur/desinstaller.ps1`).
- Guide « Ton premier montage », pas à pas.
- Feuille de route, règles de contribution, politique de sécurité et code de conduite.
- Détection des faux départs dans la recherche de reprises (silence dans un mot que Whisper a étiré).

### Modifié
- Onglet Montage simplifié : trois champs, les réglages techniques sont dans « Réglages avancés ».
- Réglages lisibles : état du branchement de chaque IA au lieu de la configuration brute.
- Les valeurs par défaut du profil ne demandent plus de vrais plans ; les règles strictes restent dans le profil
  d'exemple.
- Visuels et Carrousels sont marqués « bêta ».

### Corrigé
- Le premier lancement plantait en créant la configuration.
- L'analyse cherchait la clé Groq dans un fichier qui n'existe pas chez les utilisateurs ; sans clé, la
  transcription se fait maintenant en local.
- Le rendu plantait quand un profil était utilisé (conflit de nom dans le moteur).
- Le filtre de voix ne trouvait plus son modèle de réduction de bruit.
- Les images de la documentation n'étaient pas envoyées dans le dépôt (règle trop large du `.gitignore`).
- L'écran de réception parlait d'iPhone au lieu de téléphone.
- L'installateur n'installait pas Electron sur les machines réglées en `NODE_ENV=production`, ignorait l'option
  `-Leger` et affichait des accents illisibles.

### Retiré
- Le code de l'ancien moteur vidéo (scènes en Python, aperçu HyperFrames).

## [0.1.0] - 2026-12-01

Première version : moteur de montage face caméra, profil créateur, scènes animées, vrais plans et vrais sons,
radar, récepteur téléphone, branchement MCP sur Claude Code et Antigravity, installateur Windows.

[0.3.0]: https://github.com/rogerfarolix/motivy-studio/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/rogerfarolix/motivy-studio/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/rogerfarolix/motivy-studio/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/rogerfarolix/motivy-studio/releases/tag/v0.1.0
