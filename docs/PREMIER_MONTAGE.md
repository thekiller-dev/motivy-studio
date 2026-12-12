# Ton premier montage avec Motivy

Compte un quart d’heure, sans le temps de rendu. Il te faut Windows 10 ou 11, Zorin OS 18 ou Ubuntu 24.04,
un accès à OpenCode, Claude Code, Antigravity ou Grok Build et, pour transférer des rushs depuis ton téléphone, une connexion
au même Wi-Fi que ton PC.

## 1. Installer

Sous Linux, suis les instructions d’installation par paquet Debian ou depuis Git.
[Installation sous Linux](../README.md#installation-sous-linux)

Sous Windows, lance ces commandes dans PowerShell.

```powershell
git clone https://github.com/rogerfarolix/motivy-studio.git
cd motivy-studio
powershell -ExecutionPolicy Bypass -File installateur\installer.ps1
```

L'installateur ajoute ce qui manque (Python, ffmpeg, Node.js), installe Motivy dans un dossier isolé, le branche sur
OpenCode, Claude Code, Antigravity et Grok Build et crée le raccourci Motivy sur ton bureau. Sur une petite machine, ajoute `-Leger`.

Si tu installes OpenCode, Claude Code, Antigravity ou Grok Build après Motivy, branche ton outil depuis l’étape « Ton IA »
de l’écran d’accueil.

## 2. Ouvrir Motivy et te présenter

Double-clique sur Motivy. Au premier lancement, un écran te demande ton nom, ton style (couleurs, place des
sous-titres), le dossier où arrivent tes vidéos et, si tu le souhaites, tes clés facultatives (Discord, Pixabay,
Groq). La dernière étape vérifie que ton IA voit bien Motivy et te donne la phrase à lui dire.

![Écran d'accueil](images/app_accueil.jpg)

Les clés sont rangées dans le coffre du système. Sous Linux, la sauvegarde des clés utilise un service
Secret Service, comme GNOME Keyring. Pour revenir sur cet écran, clique sur ton nom en haut à droite.

![Tableau de bord](images/app_tableau.jpg)

## 3. Tourner

Filme-toi face caméra, en vertical, avec ton téléprompteur. Fais une seule prise, même s'il y a des ratés : Motivy
coupe les blancs et les phrases que tu as recommencées. Garde ton script, ton IA en aura besoin.

## 4. Envoyer la vidéo sur ton PC

Dans Motivy, onglet Montage vidéo, clique sur « Depuis le téléphone ». Un QR code s'affiche. Scanne-le avec ton
téléphone et choisis la vidéo : elle arrive dans ton dossier de réception. Le téléphone et le PC doivent être sur le
même Wi-Fi.

## 5. Demander le montage à ton IA

Ouvre OpenCode, Claude Code, Antigravity ou Grok Build et écris par exemple :

> Monte la vidéo que je viens d'envoyer avec Motivy. Voici mon script : …

Ton IA lit ton profil et le guide de réflexion, analyse la vidéo (transcription, reprises), puis te montre son plan :
quelle image sur quelle phrase, quels plans vidéo, quelles animations. Corrige ce que tu veux et dis « vas-y ». Tu
suis l'avancement du rendu dans Motivy.

Si le plan ne respecte pas ton profil (trop d'emojis, scène trop longue, pas assez de vrais plans), le moteur refuse
le rendu. Ton IA corrige le plan et relance.

## 6. Vérifier et publier

Ton IA te donne le chemin de la vidéo, la liste de ce qu'elle a vérifié, les passages à écouter toi-même et une
description courte. Si la vidéo contient des emojis animés, ajoute à la description : « Emojis animés : Noto Emoji
(Google), CC BY 4.0 ». La publication reste entre tes mains.

## 7. Rester à jour

Quand une nouvelle version sort, Motivy affiche un bandeau au démarrage avec les nouveautés. Sous Windows,
clique sur « Mettre à jour », attends la fin du script, puis relance Motivy et ton IA. Sous Linux, installe
le nouveau paquet avec APT ou mets à jour ton dépôt Git selon ton mode d’installation.
[Mises à jour de Motivy](../README.md#mises-à-jour)

## Si quelque chose coince

| Problème | Solution |
|---|---|
| L'application reste sur « Démarrage moteur… » | Ferme-la et relance-la. Si ça continue, relance l'installateur : il peut tourner plusieurs fois sans risque. |
| Ton IA ne voit pas les outils `motivy_*` | Utilise l’étape « Ton IA » de l’écran d’accueil, puis redémarre OpenCode, Claude Code, Antigravity ou Grok Build. |
| Le téléphone n’ouvre pas le lien | Vérifie que les deux appareils sont sur le même Wi-Fi et que le pare-feu autorise le transfert sur le réseau privé. |
| Le rendu est très long | Active le mode léger dans l'écran « Mon profil » : le décor n'est plus flouté. |
| Un mot est coupé ou un raté est resté | Indique le moment à ton IA (« vers 2:10 ») : elle réécoute le passage et corrige. |
| Autre chose | Ouvre une issue sur GitHub avec ce que tu as fait et le message affiché. |
