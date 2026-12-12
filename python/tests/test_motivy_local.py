"""Tests pour motivy_mcp et motivy_local (FastAPI + workspace)."""
from __future__ import annotations

import os
import tempfile as _tf
os.environ.setdefault("MOTIVY_TOKEN_FILE", os.path.join(_tf.gettempdir(), "motivy_test_token"))  # ne pas écraser le jeton réel

import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

PYTHON_DIR = Path(__file__).resolve().parent.parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

import motivy_mcp
from motivy_local import server, workspace


class MotivyLocalTests(unittest.TestCase):
    def test_analyse_conserve_toutes_les_phrases_en_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            dossier = Path(tmp)
            with wave.open(str(dossier / "voix.wav"), "wb") as audio:
                audio.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                parole = b"\x20\x20" * 4000
                silence = b"\x00\x00" * 4800
                audio.writeframes(parole + silence + parole + silence)
            phrases = [
                {"de": 0.0, "a": 0.5, "texte": "Bonjour."},
                {"de": 1.1, "a": 1.6, "texte": "À bientôt."},
            ]
            cache = dossier / "phrases.json"
            cache.write_text(json.dumps(phrases), encoding="utf-8")
            projet = dossier / "projet.json"
            projet.write_text(json.dumps({"travail": tmp, "face": {}, "transcription": "local"}), encoding="utf-8")
            subprocess.run(
                [sys.executable, "-X", "utf8", str(workspace.motion.MOTEUR / "phrases.py"), str(projet), "-50"],
                check=True, capture_output=True,
            )
            self.assertEqual(json.loads(cache.read_text(encoding="utf-8")), phrases)

    def test_mcp_initialize_and_list_tools(self):
        init_resp = motivy_mcp.handle_message({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05"},
        })
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "motivy-mcp")

        list_resp = motivy_mcp.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertIn("motivy_create_video_project", names)
        self.assertIn("motivy_render_visual", names)
        self.assertIn("motivy_render_carousel", names)
        self.assertIn("motivy_get_radar_alerts", names)
        self.assertIn("motivy_render_contact_sheet", names)
        self.assertIn("motivy_get_rules", names)
        self.assertIn("motivy_search_sfx", names)
        self.assertIn("motivy_download_sfx", names)
        self.assertIn("motivy_generate_sfx", names)
        self.assertIn("motivy_inspect_audio", names)

    def test_rules_and_local_sfx_list(self):
        rules = workspace.get_rules("roger")
        self.assertEqual(rules["profil"]["sous_titres"]["style"], "cou")
        self.assertIn("Guide de montage", rules["guide_profil"])
        self.assertTrue(rules["video_rules"])
        with tempfile.TemporaryDirectory() as tmp:
            user_dir = Path(tmp) / "user"
            legacy_dir = Path(tmp) / "legacy"
            legacy_dir.mkdir()
            (legacy_dir / "ancien.wav").touch()
            with patch.multiple(workspace, SFX_USER_DIR=user_dir, SFX_LEGACY_DIR=legacy_dir):
                sfx = {item["name"]: item for item in workspace.list_local_sfx()}
                self.assertIn("click_01.wav", sfx)
                self.assertEqual(Path(sfx["ancien.wav"]["path"]), legacy_dir / "ancien.wav")
                self.assertGreater(sfx["click_01.wav"]["size"], 0)

    def test_earshot_generate_and_measure_sfx(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "test-tap.wav"
            description = "soft wooden desk tap"

            def fake_earshot(cmd, **kwargs):
                if cmd[3] == "make":
                    self.assertEqual(cmd[4:], [description, "-o", str(dest), "--json"])
                    dest.write_bytes((workspace.SFX_BUNDLED_DIR / "click_01.wav").read_bytes())
                    return subprocess.CompletedProcess(cmd, 0, stdout='{"sound":"tap"}')
                self.assertEqual(cmd[3:], ["measure", str(dest), "--json"])
                return subprocess.CompletedProcess(cmd, 0, stdout='{"duration":0.3}')

            with (
                patch.object(workspace, "SFX_USER_DIR", Path(tmp)),
                patch.object(workspace.importlib.util, "find_spec", return_value=object()),
                patch.object(workspace.subprocess, "run", side_effect=fake_earshot) as run,
            ):
                gen = workspace.generate_earshot_sfx(description, filename=dest.name)
                self.assertEqual(gen["name"], "test-tap.wav")
                self.assertEqual(gen["sound"], "tap")
                self.assertIn(gen["path"], {item["path"] for item in workspace.list_local_sfx()})
                measured = workspace.inspect_audio_earshot(gen["path"])
                self.assertEqual(measured["measurements"], {"duration": 0.3})
                self.assertEqual(run.call_count, 2)

    def test_earshot_facultatif(self):
        with patch.object(workspace.importlib.util, "find_spec", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Earshot est requis"):
                workspace.generate_earshot_sfx("wooden tap")
            with self.assertRaisesRegex(RuntimeError, "Earshot est requis"):
                workspace.inspect_audio_earshot(str(workspace.SFX_BUNDLED_DIR / "click_01.wav"))

    def test_motion_branche_le_moteur_valide(self):
        import subprocess
        from motivy_local import motion
        with tempfile.TemporaryDirectory() as tmp:
            orig_videos, orig_projets = workspace.VIDEOS_DIR, motion.PROJETS
            try:
                tmp_path = Path(tmp)
                workspace.VIDEOS_DIR = tmp_path / "videos"
                motion.PROJETS = tmp_path / "projets"
                motion.PROJETS.mkdir()
                rush = tmp_path / "rush.mp4"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=108x192:d=2",
                                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", str(rush)], check=True)
                proj = workspace.create_video_project(name="Test motion", video_paths=[str(rush)],
                                                      style_mode="motion", script="Bonjour.")
                self.assertEqual(proj["style_mode"], "motion")
                self.assertFalse(any(proj["steps"].values()))
                cfg = proj["config"]
                self.assertIn("profil", cfg)  # couleurs et sous-titres viennent du profil au rendu
                self.assertNotIn("palette", cfg)
                self.assertEqual(cfg["parties"][0]["face"][1], 2.0)
                # les coupes et les évènements passent par update_video_config
                workspace.update_video_config(proj["slug"], {"face": {"supprimer": [[0.1, 0.4]], "source": "x"},
                                                             "parties": cfg["parties"]})
                cfg2 = workspace.get_project(proj["slug"])["config"]
                self.assertEqual(cfg2["face"]["supprimer"], [[0.1, 0.4]])
                self.assertEqual(cfg2["face"]["source"], str(rush).replace("\\", "/"))  # clé non autorisée ignorée
                # les étapes lancent bien le moteur validé
                cmds = motion.commandes(workspace._project_dir(proj["slug"]), ["analyse", "rendu", "verification"])
                textes = " ".join(" ".join(c) for _, c in cmds)
                for outil in ("phrases.py", "reprises.py", "controle_regles.py", "tuto_vertical.py", "verif_livrable.py"):
                    self.assertIn(outil, textes)
            finally:
                workspace.VIDEOS_DIR, motion.PROJETS = orig_videos, orig_projets

    def test_un_seul_moteur(self):
        with self.assertRaises(ValueError):
            workspace.create_video_project(name="x", video_paths=[], style_mode="vlog")
    def test_mcp_returns_image_preview_on_visual_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig_outputs = workspace.OUTPUTS_DIR
            orig_history = workspace.HISTORY_FILE
            import graphic_engine as ge
            orig_ge_outputs = ge.OUTPUTS_DIR
            try:
                tmp_path = Path(tmp)
                workspace.OUTPUTS_DIR = tmp_path
                workspace.HISTORY_FILE = tmp_path / "history.json"
                ge.OUTPUTS_DIR = tmp_path

                resp = motivy_mcp.handle_message({
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "motivy_render_visual",
                        "arguments": {"title": "Vision MCP", "platform": "square_post", "style_slug": "amber_studio"},
                    },
                })
                content = resp["result"]["content"]
                self.assertEqual(content[0]["type"], "text")
                self.assertEqual(content[1]["type"], "image")
                self.assertEqual(content[1]["mimeType"], "image/jpeg")
            finally:
                workspace.OUTPUTS_DIR = orig_outputs
                workspace.HISTORY_FILE = orig_history
                ge.OUTPUTS_DIR = orig_ge_outputs

    def test_mcp_stdio_roundtrip_list_assets(self):
        reqs = "\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "motivy_list_assets", "arguments": {}}}),
        ]) + "\n"
        proc = subprocess.run(
            [sys.executable, "-u", str(PYTHON_DIR / "motivy_mcp.py")],
            input=reqs, capture_output=True, text=True, encoding="utf-8", check=True,
        )
        lines = [json.loads(l) for l in proc.stdout.strip().splitlines() if l.strip()]
        self.assertEqual(len(lines), 2)
        payload = json.loads(lines[1]["result"]["content"][0]["text"])
        self.assertIn("portrait_post", payload["graphic_platforms"])
        self.assertIn("orange", payload["video_palettes"])

    def test_fastapi_endpoints_and_visual_render(self):
        anonyme = TestClient(server.app)
        self.assertEqual(anonyme.get("/health").json()["ok"], True)
        # sans jeton : refusé (un site web ne doit pas pouvoir piloter le moteur local)
        self.assertEqual(anonyme.get("/api/desktop/overview").status_code, 403)
        self.assertEqual(anonyme.post("/api/desktop/notify", json={"type": "ping"}).status_code, 403)
        client = TestClient(server.app, headers={"X-Motivy-Token": server.API_TOKEN})
        self.assertEqual(client.post("/api/desktop/notify", json={"type": "ping"}).json()["ok"], True)
        self.assertIn("counts", client.get("/api/desktop/overview").json())
        self.assertIn("mcp_config_snippet", client.get("/api/desktop/diagnostics").json())

        assets = client.get("/api/desktop/assets").json()
        self.assertIn("amber_studio", assets["graphic_styles"])

        with tempfile.TemporaryDirectory() as tmp:
            orig_outputs = workspace.OUTPUTS_DIR
            orig_history = workspace.HISTORY_FILE
            import graphic_engine as ge
            orig_ge_outputs = ge.OUTPUTS_DIR
            try:
                tmp_path = Path(tmp)
                workspace.OUTPUTS_DIR = tmp_path
                workspace.HISTORY_FILE = tmp_path / "history.json"
                ge.OUTPUTS_DIR = tmp_path

                res = client.post("/api/desktop/visuals", json={
                    "title": "Test **Desktop**",
                    "subtitle": "Aperçu généré",
                    "style_slug": "amber_studio",
                    "platform": "square_post",
                    "layout": "classic",
                })
                self.assertEqual(res.status_code, 200)
                data = res.json()
                self.assertTrue(Path(data["file_path"]).exists())
            finally:
                workspace.OUTPUTS_DIR = orig_outputs
                workspace.HISTORY_FILE = orig_history
                ge.OUTPUTS_DIR = orig_ge_outputs


class VisuelsCarrouselsTests(unittest.TestCase):
    """Beta Visuels / Carrousels : aucun texte imposé, spec simple échappée, identité tirée de la configuration."""

    def test_aucun_texte_d_un_autre_profil_dans_le_moteur(self):
        import graphic_engine as ge
        src = Path(ge.__file__).read_text(encoding="utf-8")
        for mot in ("Fullstack", "DevOps", "Cybersécurité", "Flutter", "Laravel", "Voir le portfolio"):
            self.assertNotIn(mot, src)

    def test_sans_portrait_pas_d_avatar_de_remplacement(self):
        import graphic_engine as ge
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(ge.load_avatar(str(Path(tmp) / "absent.png")) if not (Path.home() / ".motivy" / "avatar" / "photo.png").exists() else None)

    def test_visuel_sans_avatar_ni_tags_ne_plante_pas(self):
        import graphic_engine as ge
        for style in ("amber_studio", "editorial_orange", "cyber_dark", "creator_green"):
            img = ge.build_graphic({"title": "Test", "style_slug": style, "platform": "square_post"})
            self.assertEqual(img.size, (1080, 1080))

    def test_spec_carrousel_simple_est_echappee(self):
        spec = workspace._normaliser_spec_carrousel(
            {"design": "classique", "slides": [{"kicker": "A", "title": "<script>x</script>", "text": "a & b"}, {"title": "Fin", "cta": "Suivre"}]})
        slide = spec["slides"][0]
        self.assertNotIn("<script>", slide["head"])
        self.assertIn("&lt;script&gt;", slide["head"])
        self.assertIn("a &amp; b", slide["body"])
        self.assertEqual(len(spec["nav"]), 2)
        self.assertEqual(workspace._titre_carrousel(spec, "x"), "<script>x</script>")

    def test_spec_carrousel_html_avance_inchangee(self):
        spec = workspace._normaliser_spec_carrousel({"slides": [{"tab": "A", "head": "<b>h</b>", "body": "<i>b</i>"}]})
        self.assertEqual(spec["slides"][0]["head"], "<b>h</b>")
        self.assertEqual(spec["slides"][0]["body"], "<i>b</i>")

    def test_outil_mcp_expose_l_identite_et_le_cta(self):
        schema = next(t for t in motivy_mcp.TOOLS if t["name"] == "motivy_render_visual")["inputSchema"]["properties"]
        for cle in ("brand_name", "brand_title", "signature", "cta", "tags"):
            self.assertIn(cle, schema)


class PolicesProfilTests(unittest.TestCase):
    def setUp(self):
        from motivy_local import profils
        self.profils = profils
        self.tmp = tempfile.TemporaryDirectory()
        self.orig = profils.DOSSIER
        profils.DOSSIER = Path(self.tmp.name)
        profils.enregistrer("moi", {"nom": "Moi", "couleurs": {"principale": "#006e36"}})
        self.police = Path(self.tmp.name) / "Test.ttf"
        self.police.write_bytes(b"\x00\x01\x00\x00" + b"0" * 64)

    def tearDown(self):
        self.profils.DOSSIER = self.orig
        self.tmp.cleanup()

    def test_ajouter_police_la_range_et_la_declare(self):
        r = self.profils.ajouter_police("moi", "titre", source=str(self.police))
        self.assertEqual(r["polices"], {"titre": "Test.ttf"})
        self.assertTrue((Path(self.tmp.name) / "moi" / "polices" / "Test.ttf").exists())

    def test_police_refusee_si_role_extension_ou_contenu_invalides(self):
        with self.assertRaises(ValueError):
            self.profils.ajouter_police("moi", "gras", source=str(self.police))
        faux = Path(self.tmp.name) / "x.ttf"
        faux.write_bytes(b"pas une police")
        with self.assertRaises(ValueError):
            self.profils.ajouter_police("moi", "texte", source=str(faux))
        exe = Path(self.tmp.name) / "x.exe"
        exe.write_bytes(b"\x00\x01\x00\x00")
        with self.assertRaises(ValueError):
            self.profils.ajouter_police("moi", "texte", source=str(exe))

    def test_enregistrer_garde_les_polices(self):
        self.profils.ajouter_police("moi", "mono", source=str(self.police))
        self.profils.enregistrer("moi", {"nom": "Moi", "couleurs": {"principale": "#111111"}})
        p = json.loads((Path(self.tmp.name) / "moi" / "profil.json").read_text(encoding="utf-8"))
        self.assertEqual(p["polices"], {"mono": "Test.ttf"})

    def test_calque_recoit_les_polices_du_profil(self):
        self.profils.ajouter_police("moi", "texte", source=str(self.police))
        self.profils._moteur.RACINES.insert(0, Path(self.tmp.name))
        try:
            p = self.profils._moteur.charger("moi")
            page = self.profils._moteur.injecter_polices("<style>a{}</style>", p)
        finally:
            self.profils._moteur.RACINES.pop(0)
        self.assertIn("font-family:MX", page)
        self.assertIn("Test.ttf", page)

    def test_carrousel_editorial_est_le_design_par_defaut(self):
        spec = workspace._normaliser_spec_carrousel({"slides": [{"title": "A *b*"}, {"title": "C"}]})
        self.assertEqual(spec["design"], "editorial")
        spec = workspace._normaliser_spec_carrousel({"slides": [{"head": "<b>x</b>"}]})
        self.assertEqual(spec["design"], "classique")


class VisuelsEditoriauxTests(unittest.TestCase):
    def test_tous_les_gabarits_et_formats(self):
        import visual_editorial
        from PIL import Image
        tailles = {"square_post": (1080, 1080), "portrait_post": (1080, 1350), "story_vertical": (1080, 1920)}
        with tempfile.TemporaryDirectory() as tmp:
            cas = [(lay, "square_post", "editorial") for lay in visual_editorial.LAYOUTS]
            cas += [("classic", plat, "editorial_sombre") for plat in ("portrait_post", "story_vertical")]
            for lay, plat, style in cas:
                cfg = {"title": "Un *titre* de test", "subtitle": "Sous-titre", "layout": lay, "platform": plat, "style_slug": style,
                       "cards": ["A", "B", "C"], "bubbles": ["Question ?", "Réponse."], "tags": ["x"], "cta": "Go", "brand_name": "Moi"}
                out = visual_editorial.render(cfg, Path(tmp) / f"{lay}-{plat}-{style}.png")
                self.assertEqual(Image.open(out).size, tailles[plat])

    def test_editorial_est_le_style_par_defaut_et_listé(self):
        import inspect
        self.assertEqual(inspect.signature(workspace.render_visual).parameters["style_slug"].default, "editorial")
        self.assertEqual(workspace.list_assets()["graphic_styles"][:2], ["editorial", "editorial_sombre"])


class ModelesTests(unittest.TestCase):
    def setUp(self):
        from motivy_local import modeles
        self.modeles = modeles
        self.tmp = tempfile.TemporaryDirectory()
        self.orig = modeles.DOSSIER
        modeles.DOSSIER = Path(self.tmp.name)

    def tearDown(self):
        self.modeles.DOSSIER = self.orig
        self.tmp.cleanup()

    def test_les_modeles_fournis_sont_valides(self):
        ids = {m["id"] for m in self.modeles.lister()}
        for attendu in ("positionnement-3d", "raisons-numerotees", "cinq-cles", "trio-acronymes", "affiche-annonce", "cles-etiquettes"):
            self.assertIn(attendu, ids)

    def test_appliquer_remplace_les_champs_et_garde_les_defauts(self):
        typ, spec = self.modeles.appliquer("cles-etiquettes", {"titre": "Mon *titre*"})
        self.assertEqual(typ, "visuel")
        self.assertEqual(spec["title"], "Mon *titre*")
        self.assertEqual(spec["etiquettes"][0], "Contenu régulier")
        typ, spec = self.modeles.appliquer("affiche-annonce")
        self.assertNotIn("image", spec)

    def test_import_refuse_html_chemin_et_cles_inconnues(self):
        base = {"nom": "X", "type": "carrousel", "champs": [], "spec": {"slides": [{"title": "ok"}]}}
        self.assertEqual(self.modeles.importer(json.dumps(base))["id"], "x")
        for spec in ({"slides": [{"title": "<img src=x onerror=alert(1)>"}]},
                     {"slides": [{"head": "ok"}]},
                     {"slides": [{"title": "file:///etc/passwd"}]},
                     {"slides": [{"title": "../../secret"}]},
                     {"slides": [{"title": "a"}], "theme": "nuit"}):
            with self.assertRaises(ValueError):
                self.modeles.importer(json.dumps({**base, "spec": spec}))
        with self.assertRaises(ValueError):
            self.modeles.importer("pas du json")

    def test_exporter_puis_reimporter(self):
        m = self.modeles.charger("cles-etiquettes")
        propre = {k: v for k, v in m.items() if k != "origine"}
        r = self.modeles.importer(json.dumps({**propre, "id": "mon-format", "nom": "Mon format"}))
        self.assertEqual(r["id"], "mon-format")
        self.assertTrue((Path(self.tmp.name) / "mon-format.json").exists())
        self.modeles.supprimer("mon-format")
        with self.assertRaises(ValueError):
            self.modeles.supprimer("cles-etiquettes")  # un modèle fourni ne se supprime pas


class SansChevauchementTests(unittest.TestCase):
    """Aucun bloc de texte, carte, bulle ou objet ne doit en recouvrir un autre (mesuré dans le navigateur)."""

    def test_modeles_fournis_sans_chevauchement(self):
        import graphic_engine as ge
        import visual_editorial
        from motivy_local import modeles
        with tempfile.TemporaryDirectory() as tmp:
            orig = (workspace.OUTPUTS_DIR, workspace.CAROUSEL_OUT_DIR, ge.OUTPUTS_DIR, workspace.HISTORY_FILE)
            workspace.OUTPUTS_DIR = ge.OUTPUTS_DIR = Path(tmp)
            workspace.CAROUSEL_OUT_DIR = Path(tmp) / "c"
            workspace.HISTORY_FILE = Path(tmp) / "h.json"
            try:
                for m in modeles.lister():
                    if m["type"] == "visuel" and any(c["type"] == "image" for c in m["champs"]):
                        continue
                    r = workspace.render_template(m["id"])
                    if m["type"] == "carrousel":
                        controle = json.loads((Path(r["file_path"]).parent / f"{m['id']}_controle.json").read_text(encoding="utf-8"))
                    else:
                        controle = visual_editorial.DERNIER_CONTROLE
                    self.assertEqual(controle, [], f"{m['id']} : {controle}")
            finally:
                workspace.OUTPUTS_DIR, workspace.CAROUSEL_OUT_DIR, ge.OUTPUTS_DIR, workspace.HISTORY_FILE = orig


class LogoTests(unittest.TestCase):
    def test_logo_valide_refuse_les_faux_fichiers(self):
        from motivy_local import profils
        with tempfile.TemporaryDirectory() as tmp:
            orig, profils.DOSSIER = profils.DOSSIER, Path(tmp)
            try:
                profils.enregistrer("moi", {"nom": "Moi"})
                png = Path(tmp) / "l.png"
                png.write_bytes(b"\x89PNG" + b"0" * 32)
                self.assertEqual(profils.ajouter_logo("moi", source=str(png))["logo"], "l.png")
                faux = Path(tmp) / "f.png"
                faux.write_bytes(b"texte")
                with self.assertRaises(ValueError):
                    profils.ajouter_logo("moi", source=str(faux))
                svg = Path(tmp) / "l.svg"
                svg.write_text("<svg xmlns='http://www.w3.org/2000/svg'></svg>")
                self.assertEqual(profils.ajouter_logo("moi", source=str(svg))["logo"], "l.svg")
                self.assertEqual([p.name for p in (Path(tmp) / "moi" / "logo").iterdir()], ["l.svg"])
            finally:
                profils.DOSSIER = orig


class ProtectionsTests(unittest.TestCase):
    def test_webhook_discord_refuse_une_autre_adresse(self):
        from motivy_local import config
        with self.assertRaises(ValueError):
            config.ranger_secret("discord_webhook", "file:///C:/Windows/win.ini")
        with self.assertRaises(ValueError):
            config.ranger_secret("discord_webhook", "https://exemple.com/api/webhooks/1/abc")

    def test_cle_inconnue_refusee(self):
        from motivy_local import config
        with self.assertRaises(ValueError):
            config.ranger_secret("mot_de_passe", "x")

    def test_slug_de_projet_hors_dossier_refuse(self):
        for slug in ("../secret", "..", "a/b", ""):
            with self.assertRaises(ValueError):
                workspace._project_dir(slug)

    def test_ancien_projet_refuse_sans_planter(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig = workspace.VIDEOS_DIR
            try:
                workspace.VIDEOS_DIR = Path(tmp)
                (Path(tmp) / "ancien").mkdir()
                (Path(tmp) / "ancien" / "projet.json").write_text('{"style_mode": "ancien"}', encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "ancien moteur"):
                    workspace.start_video_job("ancien", ["rendu"])
            finally:
                workspace.VIDEOS_DIR = orig


class BranchementIATests(unittest.TestCase):
    def test_api_ia_inclut_grok_build(self):
        from motivy_local import brancher_ia
        client = TestClient(server.app, headers={"X-Motivy-Token": server.API_TOKEN})
        data = client.get("/api/desktop/ia").json()
        for cle in ("claude", "antigravity", "cursor", "opencode"):
            self.assertIn(cle, data)
            for champ in ("installe", "branche", "skill"):
                self.assertIsInstance(data[cle][champ], bool)
        self.assertIn(data["choix"], ("auto", *brancher_ia.ASSISTANTS))

    def test_dossier_cursor_compte_comme_grok_build(self):
        from motivy_local import brancher_ia
        with tempfile.TemporaryDirectory() as tmp:
            maison = Path(tmp)
            self.assertFalse(brancher_ia.grok_build_present(maison))
            (maison / ".cursor").mkdir()
            self.assertTrue(brancher_ia.grok_build_present(maison))

    def test_grok_build_ecrit_mcp_et_skill_puis_retire(self):
        from motivy_local import brancher_ia
        with tempfile.TemporaryDirectory() as tmp:
            maison = Path(tmp)
            (maison / ".cursor").mkdir()
            (maison / ".cursor" / "mcp.json").write_text(
                json.dumps({"mcpServers": {"autre": {"command": "echo"}}}), encoding="utf-8"
            )
            brancher_ia.brancher(maison=maison)
            mcp = maison / ".cursor" / "mcp.json"
            skill = maison / ".cursor" / "skills" / "motivy-montage" / "SKILL.md"
            self.assertTrue(skill.is_file())
            donnees = json.loads(mcp.read_text(encoding="utf-8"))
            self.assertEqual(donnees["mcpServers"]["autre"]["command"], "echo")
            entree = donnees["mcpServers"]["motivy"]
            self.assertEqual(entree["command"], sys.executable)
            self.assertEqual(entree["args"][0], "-u")
            self.assertTrue(str(entree["args"][1]).endswith("motivy_mcp.py"))
            self.assertEqual(entree["env"]["PYTHONIOENCODING"], "utf-8")
            brancher_ia.retirer(maison=maison)
            donnees = json.loads(mcp.read_text(encoding="utf-8"))
            self.assertNotIn("motivy", donnees["mcpServers"])
            self.assertIn("autre", donnees["mcpServers"])
            self.assertFalse(skill.exists())

    def test_essai_grok_build_necrit_rien(self):
        from motivy_local import brancher_ia
        with tempfile.TemporaryDirectory() as tmp:
            maison = Path(tmp)
            (maison / ".cursor").mkdir()
            faits = brancher_ia.brancher(essai=True, maison=maison)
            self.assertFalse((maison / ".cursor" / "mcp.json").exists())
            self.assertFalse((maison / ".cursor" / "skills").exists())
            self.assertTrue(any("mcp.json" in ligne for ligne in faits))

    def test_opencode_ecrit_mcp_et_skill_puis_retire(self):
        from motivy_local import brancher_ia
        with tempfile.TemporaryDirectory() as tmp:
            maison = Path(tmp)
            fichier = maison / ".config" / "opencode" / "opencode.json"
            fichier.parent.mkdir(parents=True)
            fichier.write_text(json.dumps({"model": "x/y", "mcp": {"servers": {"autre": {"type": "local", "command": ["echo"]}}}}),
                               encoding="utf-8")
            faits = brancher_ia.brancher(maison=maison, choix="opencode")
            self.assertEqual(len(faits), 2)
            donnees = json.loads(fichier.read_text(encoding="utf-8"))
            self.assertEqual(donnees["model"], "x/y")
            self.assertEqual(donnees["mcp"]["servers"]["autre"]["command"], ["echo"])
            self.assertEqual(donnees["mcp"]["servers"]["motivy"], {
                "type": "local", "command": [sys.executable, "-u", str(brancher_ia.SERVEUR)],
                "environment": {"PYTHONIOENCODING": "utf-8"},
            })
            skill = maison / ".config" / "opencode" / "skills" / "motivy-montage" / "SKILL.md"
            self.assertTrue(skill.is_file())
            self.assertTrue(brancher_ia.opencode_branche(maison))
            brancher_ia.retirer(maison)
            donnees = json.loads(fichier.read_text(encoding="utf-8"))
            self.assertNotIn("motivy", donnees["mcp"]["servers"])
            self.assertIn("autre", donnees["mcp"]["servers"])
            self.assertEqual(donnees["model"], "x/y")
            self.assertFalse(skill.exists())
            self.assertFalse(brancher_ia.opencode_branche(maison))

    def test_choix_opencode_ne_touche_pas_les_autres_assistants(self):
        from motivy_local import brancher_ia
        with tempfile.TemporaryDirectory() as tmp:
            maison = Path(tmp)
            (maison / ".cursor").mkdir()
            (maison / ".config" / "opencode").mkdir(parents=True)
            faits = brancher_ia.brancher(maison=maison, choix="opencode")
            self.assertTrue(any("opencode.json" in ligne for ligne in faits))
            self.assertFalse((maison / ".cursor" / "mcp.json").exists())
            self.assertFalse((maison / ".cursor" / "skills").exists())
            with self.assertRaises(ValueError):
                brancher_ia.brancher(maison=maison, choix="inconnu")

    def test_essai_opencode_necrit_rien(self):
        from motivy_local import brancher_ia
        with tempfile.TemporaryDirectory() as tmp:
            maison = Path(tmp)
            (maison / ".config" / "opencode").mkdir(parents=True)
            faits = brancher_ia.brancher(essai=True, maison=maison, choix="opencode")
            self.assertTrue(any("opencode.json" in ligne for ligne in faits))
            self.assertFalse((maison / ".config" / "opencode" / "opencode.json").exists())
            self.assertFalse((maison / ".config" / "opencode" / "skills").exists())


    def test_choix_ia_lit_la_configuration(self):
        from motivy_local import brancher_ia, config
        for valeur, attendu in (("opencode", "opencode"), ("Cursor", "cursor"), ("inconnu", "auto"), ("", "auto")):
            with tempfile.TemporaryDirectory() as tmp:
                fichier = Path(tmp) / "config.toml"
                with patch.object(config, "FICHIER", fichier), patch.object(config, "DOSSIER", Path(tmp)):
                    fichier.write_text(f'ia = "{valeur}"' + "\n", encoding="utf-8")
                    self.assertEqual(brancher_ia.choix_ia(), attendu)

    def test_api_config_choisit_ia(self):
        from motivy_local import brancher_ia, config
        client = TestClient(server.app, headers={"X-Motivy-Token": server.API_TOKEN})
        avant = config.FICHIER.read_bytes() if config.FICHIER.exists() else None
        try:
            r = client.post("/api/desktop/config", json={"ia": "opencode"})
            self.assertEqual(r.json()["config"]["ia"], "opencode")
            self.assertEqual(brancher_ia.choix_ia(), "opencode")
            self.assertEqual(client.post("/api/desktop/config", json={"ia": "inconnu"}).status_code, 400)
            self.assertEqual(client.post("/api/desktop/config", json={"ia": "auto"}).json()["config"]["ia"], "auto")
        finally:
            if avant is None:
                config.FICHIER.unlink(missing_ok=True)
            else:
                config.FICHIER.write_bytes(avant)


if __name__ == "__main__":
    unittest.main()
