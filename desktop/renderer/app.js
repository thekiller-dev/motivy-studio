const desktop = window.motivyDesktop;
const API = desktop?.apiBase || 'http://127.0.0.1:8765';

const state = {
  styleMode: 'motion',
  files: [],
  fileInfos: [],
  photoPaths: [],
  voiceoverPath: null,
  musicPath: null,
  projects: [],
  history: [],
  radar: [],
  selectedSlug: null,
  selectedDetail: null,
  activeJobId: null,
  assets: null,
  diag: null,
  lastVisualPath: null,
  lastCarousel: null,
  carouselSlides: [],
  searchQuery: '',
};

const $ = (id) => document.getElementById(id);

const SUN_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>';
const MOON_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

function applyTheme(theme) {
  const isDark = theme === 'dark';
  document.documentElement.classList.toggle('dark', isDark);
  localStorage.setItem('motivy-theme', isDark ? 'dark' : 'light');
  const iconEl = $('theme-icon');
  const labelEl = $('theme-label');
  if (iconEl) iconEl.innerHTML = isDark ? SUN_SVG : MOON_SVG;
  if (labelEl) labelEl.textContent = isDark ? 'Mode clair' : 'Mode sombre';
  desktop?.setTheme?.(isDark ? 'dark' : 'light');
}

applyTheme(localStorage.getItem('motivy-theme') === 'dark' ? 'dark' : 'light');
$('theme-toggle')?.addEventListener('click', () => {
  const next = document.documentElement.classList.contains('dark') ? 'light' : 'dark';
  applyTheme(next);
});

let TOKEN = '';
async function ensureToken() {
  if (!TOKEN && desktop?.apiToken) TOKEN = (await desktop.apiToken()) || '';
  return TOKEN;
}

function fileUrl(path) {
  return `${API}/api/desktop/file?path=${encodeURIComponent(path)}&token=${encodeURIComponent(TOKEN)}`;
}

async function api(path, options = {}) {
  await ensureToken();
  const envoi = () => fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', 'X-Motivy-Token': TOKEN, ...(options.headers || {}) },
    ...options,
  });
  let res = await envoi();
  if (res.status === 403) {  // jeton périmé (serveur redémarré) : on relit le fichier et on réessaie
    TOKEN = '';
    await ensureToken();
    res = await envoi();
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Erreur HTTP ${res.status}`);
  return data;
}

function switchTab(tabId) {
  document.querySelectorAll('.nav-item').forEach((b) => b.classList.toggle('active', b.dataset.tab === tabId));
  document.querySelectorAll('.panel').forEach((p) => p.classList.toggle('active', p.id === `panel-${tabId}`));
}

document.querySelectorAll('.nav-item').forEach((btn) => {
  btn.addEventListener('click', () => switchTab(btn.dataset.tab));
});

document.querySelectorAll('[data-goto]').forEach((btn) => {
  btn.addEventListener('click', () => switchTab(btn.dataset.goto));
});

$('top-radar-btn').addEventListener('click', () => {
  switchTab('radar');
  if (!state.radar.length) loadRadar();
});

document.querySelectorAll('#vd-subtabs .subtab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#vd-subtabs .subtab').forEach((b) => b.classList.toggle('active', b === btn));
    document.querySelectorAll('#v-detail .subpanel').forEach((p) => p.classList.toggle('active', p.id === `sub-${btn.dataset.sub}`));
  });
});

$('global-search').addEventListener('input', (e) => {
  state.searchQuery = e.target.value.trim().toLowerCase();
  renderProjectsList();
  renderHome();
  renderRadarList();
});

// ─── ACCUEIL / DASHBOARD ────────────────────────────────────────────────────
function renderHome() {
  const q = state.searchQuery;
  const projects = state.projects.filter((p) => !q || p.name.toLowerCase().includes(q) || p.slug.includes(q));
  const visuals = state.history.filter((h) => h.type === 'visual' && (!q || (h.title || '').toLowerCase().includes(q)));
  const carousels = state.history.filter((h) => h.type === 'carousel' && (!q || (h.id || '').toLowerCase().includes(q)));

  $('kpi-videos').textContent = state.projects.filter((p) => p.final_mp4).length;
  $('kpi-projects').textContent = state.projects.length;
  $('kpi-visuals').textContent = state.history.filter((h) => h.type === 'visual').length;
  $('kpi-carousels').textContent = state.history.filter((h) => h.type === 'carousel').length;

  const bento = $('home-bento');
  bento.innerHTML = '';

  projects.slice(0, 4).forEach((p) => {
    const doneCount = Object.values(p.steps).filter(Boolean).length;
    const tile = document.createElement('div');
    tile.className = 'bento-tile';
    const media = p.contact_sheet
      ? `<img src="${escHtml(fileUrl(p.contact_sheet))}" alt="${escHtml(p.name)}" />`
      : `<div class="bento-wave">${[18, 34, 24, 46, 28, 40, 22, 36, 16].map((h) => `<i style="height:${h}px"></i>`).join('')}</div>`;
    tile.innerHTML = `
      <div class="bento-media">
        ${media}
        <span class="bento-play">▶</span>
      </div>
      <div class="bento-title">${escHtml(p.name)}</div>
      <div class="bento-meta">${escHtml(p.format)} · ${doneCount}/8 étapes</div>
    `;
    tile.onclick = () => {
      state.selectedSlug = p.slug;
      switchTab('video');
      loadProjects();
    };
    bento.appendChild(tile);
  });

  visuals.slice(0, 4).forEach((v) => {
    const tile = document.createElement('div');
    tile.className = 'bento-tile';
    tile.innerHTML = `
      <div class="bento-media"><img src="${escHtml(fileUrl(v.file_path))}" alt="Visuel" /></div>
      <div class="bento-title">${escHtml(v.title)}</div>
      <div class="bento-meta">Visuel · ${escHtml(v.style)}</div>
    `;
    tile.onclick = () => {
      showVisualPreview(v.file_path);
      switchTab('visual');
    };
    bento.appendChild(tile);
  });

  carousels.slice(0, 2).forEach((c) => {
    const tile = document.createElement('div');
    tile.className = 'bento-tile';
    tile.innerHTML = `
      <div class="bento-media"><img src="${escHtml(fileUrl(c.slides[0]))}" alt="Carrousel" /></div>
      <div class="bento-title">${escHtml(c.id)}</div>
      <div class="bento-meta">Carrousel · ${escHtml(c.slides?.length || 0)} slides</div>
    `;
    tile.onclick = () => {
      renderCarouselPreview(c);
      switchTab('carousel');
    };
    bento.appendChild(tile);
  });

  if (!bento.children.length) {
    bento.innerHTML = '<div class="muted">Aucune création pour l\'instant. Lance un montage ou un visuel ci-dessus.</div>';
  }
}

const STYLE_META = {
  motion: {
    label: 'Motion',
    videosLabel: '2. Ta vidéo (depuis le PC ou le téléphone)',
    placeholder: 'Ex : Freelance ou full remote ?',
    lock169: false,
    lock916: true,
    showVlog: false,
    showRoger: false,
    defaultLook: 'cinema',
  },
};

function applyStyleMode(mode) {
  state.styleMode = mode;
  const meta = STYLE_META[mode] || STYLE_META.motion;
  document.querySelectorAll('#v-style-cards .style-card').forEach((c) => {
    c.classList.toggle('active', c.dataset.style === mode);
  });
  $('v-mode-badge').textContent = meta.label;
  $('v-videos-label').textContent = meta.videosLabel;
  $('v-name').placeholder = meta.placeholder;
  $('v-vlog-extras').classList.toggle('hidden', !meta.showVlog);
  $('v-roger-extras').classList.toggle('hidden', !meta.showRoger);
  $('v-look').value = meta.defaultLook;

  const fmtSelect = $('v-format');
  if (meta.lock169) {
    fmtSelect.value = '16:9';
    fmtSelect.disabled = true;
  } else if (meta.lock916) {
    fmtSelect.value = '9:16';
    fmtSelect.disabled = true;
  } else {
    fmtSelect.disabled = false;
  }
}

document.querySelectorAll('#v-style-cards .style-card').forEach((card) => {
  card.addEventListener('click', () => applyStyleMode(card.dataset.style));
});

$('v-pick-photos').addEventListener('click', async () => {
  const picked = await desktop.pickImages();
  if (picked?.length) {
    state.photoPaths.push(...picked.filter((p) => !state.photoPaths.includes(p)));
    $('v-photos-count').textContent = `${state.photoPaths.length} photo(s)`;
    const box = $('v-photos-list');
    box.innerHTML = '';
    state.photoPaths.forEach((p, idx) => {
      const chip = document.createElement('div');
      chip.className = 'file-chip';
      chip.innerHTML = `<span class="mono">${escHtml(p.split(/[\\/]/).pop())}</span>`;
      const rm = document.createElement('button');
      rm.type = 'button';
      rm.textContent = '✕';
      rm.onclick = () => {
        state.photoPaths.splice(idx, 1);
        $('v-photos-count').textContent = `${state.photoPaths.length} photo(s)`;
        chip.remove();
      };
      chip.appendChild(rm);
      box.appendChild(chip);
    });
  }
});

$('v-pick-vo').addEventListener('click', async () => {
  const picked = await desktop.pickAudio();
  if (picked) {
    state.voiceoverPath = picked;
    $('v-vo-name').textContent = picked.split(/[\\/]/).pop();
  }
});

$('v-pick-music').addEventListener('click', async () => {
  const picked = await desktop.pickAudio();
  if (picked) {
    state.musicPath = picked;
    $('v-music-name').textContent = picked.split(/[\\/]/).pop();
  }
});

// ─── MONTAGE VIDEO ──────────────────────────────────────────────────────────
async function addVideoPaths(paths) {
  for (const p of paths) {
    if (state.files.includes(p)) continue;
    state.files.push(p);
    let info = { path: p, name: p.split(/[\\/]/).pop() };
    try {
      info = await api('/api/desktop/probe', { method: 'POST', body: JSON.stringify({ path: p }) });
    } catch {}
    state.fileInfos.push(info);
  }
  renderPickedFiles();
}

function renderPickedFiles() {
  const box = $('v-files-list');
  box.innerHTML = '';
  state.fileInfos.forEach((info, idx) => {
    const chip = document.createElement('div');
    chip.className = 'file-chip';
    const meta = info.width ? `${info.width}×${info.height} · ${info.duration}s · ${info.size_mb} Mo` : info.path;
    chip.innerHTML = `<div><strong>${escHtml(info.name)}</strong> <span class="muted mono">${escHtml(meta)}</span></div>`;
    const rm = document.createElement('button');
    rm.type = 'button';
    rm.textContent = '✕';
    rm.onclick = () => {
      state.files.splice(idx, 1);
      state.fileInfos.splice(idx, 1);
      renderPickedFiles();
    };
    chip.appendChild(rm);
    box.appendChild(chip);
  });
}

$('v-pick').addEventListener('click', async () => {
  const picked = await desktop.pickVideos();
  if (picked?.length) await addVideoPaths(picked);
});

$('v-iphone').addEventListener('click', async () => {
  try {
    const r = await api('/api/desktop/recepteur', { method: 'POST' });
    $('v-iphone-qr').src = `${fileUrl(r.qr)}&t=${Date.now()}`;
    $('v-iphone-url').textContent = r.url;
    $('v-iphone-box').classList.remove('hidden');
  } catch (err) {
    $('v-create-msg').textContent = err.message;
  }
});

$('v-iphone-stop').addEventListener('click', async () => {
  await api('/api/desktop/recepteur', { method: 'DELETE' }).catch(() => {});
  $('v-iphone-box').classList.add('hidden');
});

const dz = $('v-dropzone');
dz.addEventListener('dragover', (e) => {
  e.preventDefault();
  dz.classList.add('drag');
});
dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
dz.addEventListener('drop', async (e) => {
  e.preventDefault();
  dz.classList.remove('drag');
  const paths = [];
  for (const file of e.dataTransfer.files) {
    const p = desktop.getFilePath(file);
    if (p) paths.push(p);
  }
  if (paths.length) await addVideoPaths(paths);
});

async function createProject(runPrep) {
  const name = $('v-name').value.trim();
  if (!name) return ($('v-create-msg').textContent = 'Indique un titre de projet.');
  const hasMedia = state.files.length > 0 || (state.styleMode === 'vlog' && (state.photoPaths.length > 0 || state.voiceoverPath));
  if (!hasMedia) return ($('v-create-msg').textContent = 'Sélectionne au moins une vidéo sur ton PC.');

  $('v-create-msg').textContent = 'Création du projet…';
  try {
    const proj = await api('/api/desktop/projects', {
      method: 'POST',
      body: JSON.stringify({
        name,
        video_paths: state.files,
        style_mode: state.styleMode,
        sfx_level: $('v-sfx-level').value,
        format: $('v-format').value,
        look: $('v-look').value,
        palette: $('v-palette').value,
        script: $('v-script').value,
        photo_paths: state.styleMode === 'vlog' ? state.photoPaths : null,
        voiceover_path: state.styleMode === 'vlog' ? state.voiceoverPath : null,
        music_path: state.styleMode === 'vlog' ? state.musicPath : null,
      }),
    });
    state.selectedSlug = proj.slug;
    state.files = [];
    state.fileInfos = [];
    state.photoPaths = [];
    state.voiceoverPath = null;
    state.musicPath = null;
    $('v-photos-list').innerHTML = '';
    $('v-photos-count').textContent = '0 photo';
    $('v-vo-name').textContent = 'Aucune';
    $('v-music-name').textContent = 'Générée auto';
    renderPickedFiles();
    $('v-name').value = '';
    $('v-create-msg').textContent = `Projet « ${proj.slug} » (${STYLE_META[state.styleMode]?.label}) créé.`;

    if (runPrep) {
      const job = await api(`/api/desktop/projects/${proj.slug}/run`, {
        method: 'POST',
        body: JSON.stringify({ steps: prepSteps(state.styleMode) }),
      });
      state.activeJobId = job.job_id;
    }
    await loadProjects();
  } catch (err) {
    $('v-create-msg').textContent = err.message;
  }
}

$('v-create-prep').addEventListener('click', () => createProject(true));
$('v-create-only').addEventListener('click', () => createProject(false));
$('v-refresh').addEventListener('click', () => loadProjects());

function renderProjectsList() {
  const q = state.searchQuery;
  const list = state.projects.filter((p) => !q || p.name.toLowerCase().includes(q) || p.slug.includes(q));
  const box = $('v-projects');
  box.innerHTML = '';
  if (!list.length) {
    box.innerHTML = q ? '<span class="muted">Aucun projet ne correspond.</span>' : '<div class="vide"><strong>Aucun montage pour l’instant.</strong><br>Envoie ta vidéo depuis ton téléphone (onglet Montage vidéo), puis dis à ton IA : « monte ma vidéo avec Motivy ». Ton projet apparaîtra ici.</div>';
    return;
  }

  list.forEach((p) => {
    const doneCount = Object.values(p.steps).filter(Boolean).length;
    const item = document.createElement('div');
    item.className = `project-item ${p.slug === state.selectedSlug ? 'selected' : ''}`;
    item.innerHTML = `
      <div>
        <div><strong>${escHtml(p.name)}</strong></div>
        <div class="muted mono">${escHtml(p.style_mode || 'motion')} · ${escHtml(p.format)} · ${escHtml(p.palette)}</div>
      </div>
      <span class="pill-tag">${doneCount}/8</span>
    `;
    item.onclick = () => {
      state.selectedSlug = p.slug;
      loadProjects();
    };
    box.appendChild(item);
  });
}

async function loadProjects() {
  state.projects = await api('/api/desktop/projects');
  if (!state.selectedSlug || !state.projects.some((p) => p.slug === state.selectedSlug)) {
    state.selectedSlug = state.projects[0]?.slug || null;
  }
  renderProjectsList();
  renderHome();
  if (state.selectedSlug) {
    await loadProjectDetail(state.selectedSlug);
  } else {
    $('v-detail').classList.add('hidden');
  }
}

async function loadProjectDetail(slug) {
  const detail = await api(`/api/desktop/projects/${slug}`);
  state.selectedDetail = detail;
  $('v-detail').classList.remove('hidden');
  $('vd-title').textContent = detail.name;
  $('vd-slug').textContent = `vidéos/${detail.slug} · ${detail.format} · look ${detail.look}${detail.plan ? ` · ${detail.plan.duration}s (${detail.plan.shots} plans)` : ''}`;

  const stepsBox = $('vd-steps');
  stepsBox.innerHTML = '';
  Object.entries(detail.steps).forEach(([k, done]) => {
    const pill = document.createElement('span');
    const isRunning = detail.active_job && detail.active_job.current_step === k;
    pill.className = `step-pill ${done ? 'done' : isRunning ? 'active' : ''}`;
    pill.textContent = `${done ? '✓' : isRunning ? '▶' : '·'} ${k}`;
    stepsBox.appendChild(pill);
  });

  if (detail.active_job) {
    state.activeJobId = detail.active_job.job_id;
  }

  $('vd-scenes-code').value = detail.scenes_code || '';
  $('vdc-look').value = detail.config?.look || 'cinema';
  $('vdc-palette').value = detail.config?.palette || 'orange';
  $('vdc-gap').value = detail.config?.gap ?? 0.3;
  $('vdc-exclude').value = JSON.stringify(detail.config?.exclude || []);
  $('vdc-fix').value = JSON.stringify(detail.config?.fix || {}, null, 2);

  const sheetWrap = $('vd-sheet-wrap');
  if (detail.contact_sheet) {
    sheetWrap.classList.remove('hidden');
    const sheetImg = $('vd-sheet-img');
    sheetImg.src = `${fileUrl(detail.contact_sheet)}&t=${Date.now()}`;
    sheetImg.onclick = () => desktop.openPath(detail.contact_sheet);
  } else {
    sheetWrap.classList.add('hidden');
  }

  const wrap = $('vd-player-wrap');
  if (detail.final_mp4) {
    wrap.classList.remove('hidden');
    const player = $('vd-player');
    const src = fileUrl(detail.final_mp4);
    if (player.src !== src) player.src = src;
    $('vd-open-mp4').onclick = () => desktop.openPath(detail.final_mp4);
    $('vd-show-folder').onclick = () => desktop.showInFolder(detail.final_mp4);
  } else {
    wrap.classList.add('hidden');
  }

  if (detail.steps.transcription || detail.steps.plan) {
    const tr = await api(`/api/desktop/projects/${slug}/transcript`);
    const words = tr.plan?.words || Object.values(tr.takes_transcripts || {})[0]?.words || [];
    $('vd-transcript-box').textContent = words.length
      ? words.map((w) => `[${(w.s ?? w.start ?? 0).toFixed(1)}s] ${w.w ?? w.word}`).join(' ')
      : 'Transcription vide.';
  } else {
    $('vd-transcript-box').textContent = 'Lance « Voix + Transcr. » pour voir les mots horodatés.';
  }
}

$('vdc-save').addEventListener('click', async () => {
  if (!state.selectedSlug) return;
  try {
    const exclude = JSON.parse($('vdc-exclude').value || '[]');
    const fix = JSON.parse($('vdc-fix').value || '{}');
    await api(`/api/desktop/projects/${state.selectedSlug}`, {
      method: 'PATCH',
      body: JSON.stringify({
        patch: {
          look: $('vdc-look').value,
          palette: $('vdc-palette').value,
          gap: Number($('vdc-gap').value) || 0.3,
          exclude,
          fix,
        },
      }),
    });
    $('vdc-msg').textContent = 'Réglages enregistrés.';
    await loadProjects();
  } catch (err) {
    $('vdc-msg').textContent = err.message;
  }
});

$('vd-copy-brief').addEventListener('click', async () => {
  if (!state.selectedSlug) return;
  const styleMode = state.selectedDetail?.style_mode || 'motion';
  const brief = styleMode === 'motion'
    ? `Monte le projet Motivy "${state.selectedSlug}" (mode motion) en suivant publisher/videos/GUIDE_MONTAGE_AGENT.md : motivy_get_transcript (phrases, mots, reprises détectées), vérifie chaque reprise à la loupe (publisher/videos/reprises.py <projet> <de>-<a>), écris face.supprimer, les corrections et les évènements (parties) avec motivy_update_video_config, lance motivy_run_video_steps avec ["rendu", "verification"], puis regarde la planche et la planche des évènements. Montre toujours le sujet à l'écran (capture_web.py).`
    : `Monte le projet Motivy "${state.selectedSlug}" (style: ${styleMode}) via le serveur MCP motivy : appelle motivy_get_rules, lis la transcription avec motivy_get_transcript, configure les coupes avec motivy_update_video_config, choisis les bruitages avec motivy_search_sfx, écris et teste scenes.py avec motivy_write_scenes, lance motivy_run_video_steps puis vérifie avec motivy_render_contact_sheet.`;
  await desktop.copyText(brief);
  $('v-create-msg').textContent = `Brief copié dans le presse-papiers pour "${state.selectedSlug}".`;
});

async function runProjectSteps(steps) {
  if (!state.selectedSlug) return;
  const job = await api(`/api/desktop/projects/${state.selectedSlug}/run`, {
    method: 'POST',
    body: JSON.stringify({ steps }),
  });
  state.activeJobId = job.job_id;
  pollJob();
}

function prepSteps(mode) {
  // Motion : analyse = voix + phrases + transcription mot à mot + détection des reprises
  return mode === 'motion' ? ['analyse'] : ['voix', 'transcription', 'plan'];
}

$('vd-run-prep').addEventListener('click', () => runProjectSteps(prepSteps(state.selectedDetail?.style_mode)));
$('vd-run-all').addEventListener('click', () => runProjectSteps([]));


async function makeContactSheet() {
  if (!state.selectedSlug) return;
  $('v-create-msg').textContent = 'Génération de la planche de contrôle…';
  try {
    await api(`/api/desktop/projects/${state.selectedSlug}/contact-sheet`, { method: 'POST' });
    await loadProjectDetail(state.selectedSlug);
    $('v-create-msg').textContent = 'Planche de contrôle prête.';
  } catch (err) {
    $('v-create-msg').textContent = err.message;
  }
}

$('vd-gen-sheet').addEventListener('click', makeContactSheet);
$('vd-make-sheet').addEventListener('click', makeContactSheet);

$('vd-save-scenes').addEventListener('click', async () => {
  if (!state.selectedSlug) return;
  $('vd-scenes-msg').textContent = 'Test à sec…';
  try {
    const res = await api(`/api/desktop/projects/${state.selectedSlug}/scenes`, {
      method: 'POST',
      body: JSON.stringify({ scenes_code: $('vd-scenes-code').value, dry_run: true }),
    });
    $('vd-scenes-msg').textContent = res.dry_run_executed
      ? `OK (${res.graphics_count} habillages, ${res.sfx_count} sfx, ${res.duration}s)`
      : 'Enregistré.';
  } catch (err) {
    $('vd-scenes-msg').textContent = err.message;
  }
});

$('vd-delete').addEventListener('click', async () => {
  if (!state.selectedSlug) return;
  if (!confirm(`Supprimer le dossier vidéos/${state.selectedSlug} ?`)) return;
  await api(`/api/desktop/projects/${state.selectedSlug}`, { method: 'DELETE' });
  state.selectedSlug = null;
  await loadProjects();
});

async function pollJob() {
  if (!state.activeJobId) return;
  try {
    const job = await api(`/api/desktop/jobs/${state.activeJobId}`);
    const logBox = $('vd-logs');
    logBox.classList.remove('hidden');
    logBox.textContent = (job.logs || []).slice(-35).join('\n') || `En cours : ${job.current_step || 'démarrage…'}`;
    logBox.scrollTop = logBox.scrollHeight;
    $('home-activity').innerHTML = `<div class="aside-item"><strong>${escHtml(job.slug)}</strong><div class="muted">${escHtml(job.status)} · ${escHtml(job.current_step || 'en cours')}</div></div>`;
    if (job.status === 'done' || job.status === 'error') {
      state.activeJobId = null;
      await loadProjects();
      if (job.status === 'done') proposerEtoile();
    }
  } catch {
    state.activeJobId = null;
  }
}
setInterval(pollJob, 2000);

// ─── VISUELS ────────────────────────────────────────────────────────────────
$('g-render').addEventListener('click', async () => {
  const title = $('g-title').value.trim();
  if (!title) return ($('g-msg').textContent = 'Entre un titre.');
  $('g-msg').textContent = 'Génération en cours…';
  const lines = $('g-cards').value.split('\n').map((s) => s.trim()).filter(Boolean);
  const layout = $('g-layout').value;
  const seriesNum = parseInt($('g-series-num').value, 10);
  try {
    const res = await api('/api/desktop/visuals', {
      method: 'POST',
      body: JSON.stringify({
        title,
        subtitle: $('g-subtitle').value.trim(),
        platform: $('g-platform').value,
        style_slug: $('g-style').value,
        layout,
        avatar_path: $('g-avatar').value || null,
        cards: layout === 'editorial' ? [] : lines.slice(0, 3),
        bubbles: layout === 'editorial' ? lines.slice(0, 2) : [],
        series: $('g-series').value.trim() || null,
        series_number: Number.isFinite(seriesNum) ? seriesNum : null,
        accent_color: $('g-accent').value.trim() || null,
        qr: $('g-qr').checked,
      }),
    });
    $('g-msg').textContent = `Visuel créé : ${res.file_path}`;
    showVisualPreview(res.file_path);
    await loadHistory();
  } catch (err) {
    $('g-msg').textContent = err.message;
  }
});

$('g-copy-brief').addEventListener('click', async () => {
  const brief = `Génère un visuel de publication via motivy_render_visual (MCP motivy) sur le sujet : "${$('g-title').value.trim() || 'À définir'}", style "${$('g-style').value}", format "${$('g-platform').value}".`;
  await desktop.copyText(brief);
  $('g-msg').textContent = 'Brief visuel copié pour ton IA.';
});

function showVisualPreview(path) {
  state.lastVisualPath = path;
  const wrap = $('g-preview-wrap');
  wrap.innerHTML = '';
  const img = document.createElement('img');
  img.src = fileUrl(path);
  img.onclick = () => desktop.openPath(path);
  wrap.appendChild(img);
  const folderBtn = $('g-open-folder');
  folderBtn.classList.remove('hidden');
  folderBtn.onclick = () => desktop.showInFolder(path);
}

// ─── CARROUSEL ──────────────────────────────────────────────────────────────
function defaultSlides() {
  return [
    { tab: 'ACCUEIL', kicker: 'Retour de prod', title: 'Titre du carrousel', text: "Phrase d'accroche courte.", photo: 'main_menton.png', cta: 'Glisse' },
    { tab: 'CONSTAT', kicker: '01', title: 'Le vrai problème', text: 'Explication directe et concrète.', photo: 'suprise.png', cta: 'Glisse' },
    { tab: 'ACTION', kicker: 'Conclusion', title: "Passe à l'action", text: 'Écris-moi pour en discuter.', photo: 'validation.png', cta: 'Discutons' },
  ];
}

// Toute donnée insérée en HTML passe par ici (titres du radar, noms de projets, messages d'erreur...).
function escHtml(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function builderToSpec() {
  const slides = state.carouselSlides;
  const theme = $('c-theme').value;
  if (theme === 'clair' || theme === 'sombre') {
    // Design éditorial : polices et couleurs du profil
    return { mode: theme, slides: slides.map((s, idx) => ({ kicker: s.kicker, title: s.title, text: s.text, cta: s.cta || undefined, type: idx === slides.length - 1 && idx > 0 ? 'cta' : undefined })) };
  }
  return {
    nav: slides.map((s) => (s.tab || 'SLIDE').toUpperCase()),
    handle: '',
    theme: $('c-theme').value || 'clair',
    slides: slides.map((s, idx) => ({
      tab: (s.tab || 'SLIDE').toUpperCase(),
      head: `<span class="kicker">${escHtml(s.kicker)}</span><div class="title ${idx > 0 ? 'md' : ''}">${escHtml(s.title)}</div>`,
      body: `<div class="card" style="top:${idx === 0 ? 740 : 480}px;width:540px"><p>${escHtml(s.text)}</p></div>`,
      photo: s.photo || 'main_menton.png',
      photo_x: 470,
      photo_h: 900,
      cta: s.cta || 'Glisse',
    })),
  };
}

function renderSlidesEditor() {
  const box = $('c-slides-editor');
  box.innerHTML = '';
  const photos = state.assets?.detoures || [];
  state.carouselSlides.forEach((s, idx) => {
    const card = document.createElement('div');
    card.className = 'slide-edit-card';
    card.innerHTML = `
      <div class="row" style="justify-content:space-between">
        <strong>Slide ${idx + 1}</strong>
        <button type="button" class="btn ghost" data-rm="${idx}">Supprimer</button>
      </div>
      <div class="row-3">
        <input data-k="tab" data-i="${idx}" placeholder="Onglet nav" value="${escHtml(s.tab)}" />
        <input data-k="kicker" data-i="${idx}" placeholder="Kicker" value="${escHtml(s.kicker)}" />
        <select data-k="photo" data-i="${idx}">
          ${photos.map((p) => `<option value="${escHtml(p)}" ${p === s.photo ? 'selected' : ''}>${escHtml(p)}</option>`).join('')}
        </select>
      </div>
      <input data-k="title" data-i="${idx}" placeholder="Titre de la slide" value="${escHtml(s.title)}" />
      <textarea data-k="text" data-i="${idx}" rows="2" placeholder="Texte de la carte">${escHtml(s.text)}</textarea>
    `;
    box.appendChild(card);
  });

  box.querySelectorAll('input, textarea, select').forEach((el) => {
    el.addEventListener('input', () => {
      state.carouselSlides[Number(el.dataset.i)][el.dataset.k] = el.value;
      $('c-spec').value = JSON.stringify(builderToSpec(), null, 2);
    });
  });
  box.querySelectorAll('[data-rm]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (state.carouselSlides.length <= 1) return;
      state.carouselSlides.splice(Number(btn.dataset.rm), 1);
      renderSlidesEditor();
      $('c-spec').value = JSON.stringify(builderToSpec(), null, 2);
    });
  });
}

$('c-add-slide').addEventListener('click', () => {
  state.carouselSlides.push({ tab: `ÉTAPE ${state.carouselSlides.length}`, kicker: '02', title: 'Nouvelle slide', text: 'Contenu.', photo: 'serieux.png', cta: 'Glisse' });
  renderSlidesEditor();
  $('c-spec').value = JSON.stringify(builderToSpec(), null, 2);
});

document.querySelectorAll('#c-mode-tabs .subtab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#c-mode-tabs .subtab').forEach((b) => b.classList.toggle('active', b === btn));
    const isBuilder = btn.dataset.cmode === 'builder';
    $('c-builder-pane').classList.toggle('hidden', !isBuilder);
    $('c-json-pane').classList.toggle('hidden', isBuilder);
  });
});

$('c-render').addEventListener('click', async () => {
  $('c-msg').textContent = 'Rendu panoramique en cours (Playwright)…';
  try {
    const spec = JSON.parse($('c-spec').value);
    spec.theme = $('c-theme').value;
    const res = await api('/api/desktop/carousels', {
      method: 'POST',
      body: JSON.stringify({ spec, prefix: $('c-prefix').value.trim() || null }),
    });
    state.lastCarousel = res;
    $('c-msg').textContent = `Carrousel généré (${res.slides.length} slides).`;
    renderCarouselPreview(res);
    await loadHistory();
  } catch (err) {
    $('c-msg').textContent = err.message;
  }
});

$('c-copy-brief').addEventListener('click', async () => {
  const brief = `Crée et génère un carrousel panoramique continu via motivy_render_carousel (MCP motivy) avec le thème "${$('c-theme').value}" (consulte motivy_get_rules et motivy_list_assets d'abord).`;
  await desktop.copyText(brief);
  $('c-msg').textContent = 'Brief carrousel copié pour ton IA.';
});

function renderCarouselPreview(res) {
  state.lastCarousel = res;
  const box = $('c-slides');
  box.innerHTML = '';
  (res.slides || []).forEach((s) => {
    const img = document.createElement('img');
    img.src = fileUrl(s);
    img.onclick = () => desktop.openPath(s);
    box.appendChild(img);
  });
  const pdfBtn = $('c-open-pdf');
  const folderBtn = $('c-show-folder');
  if (res.pdf_path) {
    pdfBtn.classList.remove('hidden');
    pdfBtn.onclick = () => desktop.openPath(res.pdf_path);
    folderBtn.classList.remove('hidden');
    folderBtn.onclick = () => desktop.showInFolder(res.pdf_path);
  }
}

// ─── RADAR ──────────────────────────────────────────────────────────────────
async function loadRadar() {
  const box = $('r-list');
  const feed = $('home-radar-feed');
  box.innerHTML = '<span class="muted">Chargement du radar…</span>';
  try {
    state.radar = await api('/api/desktop/radar?limit=12');
    renderRadarList();
    feed.innerHTML = '';
    if (!state.radar.length) {
      feed.innerHTML = '<div class="muted">Aucune alerte traitée trouvée.</div>';
      return;
    }
    state.radar.slice(0, 4).forEach((it) => {
      const row = document.createElement('div');
      row.className = 'aside-item';
      row.innerHTML = `<strong>${escHtml(it.script_title || it.source_title)}</strong><div class="muted">${escHtml(it.creator)} · ${escHtml(it.platform)}</div>`;
      row.onclick = () => switchTab('radar');
      feed.appendChild(row);
    });
  } catch (err) {
    box.innerHTML = `<span class="muted">Erreur : ${escHtml(err.message)}</span>`;
  }
}

function renderRadarList() {
  const q = state.searchQuery;
  const items = state.radar.filter((it) => !q || `${it.creator} ${it.script_title} ${it.source_title}`.toLowerCase().includes(q));
  const box = $('r-list');
  box.innerHTML = '';
  if (!items.length) {
    box.innerHTML = '<span class="muted">Aucune alerte chargée ou correspondante.</span>';
    return;
  }
  items.forEach((it) => {
    const card = document.createElement('div');
    card.className = 'radar-card';
    card.innerHTML = `
      <div class="row" style="justify-content:space-between">
        <strong>${escHtml(it.creator || 'Créateur')} (${escHtml(it.platform)})</strong>
        <span class="pill-tag">#${escHtml(it.content_id || it.id)}</span>
      </div>
      <div><strong>${escHtml(it.script_title || it.source_title || 'Sans titre')}</strong></div>
      <div class="muted">${escHtml((it.concept_format || '').slice(0, 180))}</div>
    `;
    const actions = document.createElement('div');
    actions.className = 'actions';

    const toVideo = document.createElement('button');
    toVideo.className = 'btn primary';
    toVideo.textContent = 'Monter en vidéo';
    toVideo.onclick = () => {
      $('v-name').value = it.script_title || it.source_title || '';
      $('v-script').value = it.script_body || '';
      switchTab('video');
    };

    const toVisual = document.createElement('button');
    toVisual.className = 'btn secondary';
    toVisual.textContent = 'Créer visuel';
    toVisual.onclick = () => {
      $('g-title').value = it.script_title || '';
      $('g-subtitle').value = it.concept_format || '';
      switchTab('visual');
    };

    const copyScript = document.createElement('button');
    copyScript.className = 'btn ghost';
    copyScript.textContent = 'Copier script';
    copyScript.onclick = () => desktop.copyText(it.script_body || '');

    actions.append(toVideo, toVisual, copyScript);
    card.appendChild(actions);
    box.appendChild(card);
  });
}

$('r-refresh').addEventListener('click', loadRadar);
$('home-load-radar').addEventListener('click', loadRadar);

// ─── REGLAGES & MCP ─────────────────────────────────────────────────────────
function renderSettings() {
  if (!state.diag) return;
  $('s-groq-badge').textContent = state.diag.groq_configured ? 'Groq API OK' : 'Groq non configuré';
  $('s-mcp-json').value = JSON.stringify({ mcpServers: state.diag.mcp_config_snippet }, null, 2);
  $('s-rules').textContent = [state.diag.rules?.guide_profil, state.diag.rules?.video_rules].filter(Boolean).join('\n\n────────────────────────\n\n') || 'Aucune règle trouvée.';
  $('s-open-videos').onclick = () => desktop.openPath(state.diag.videos_dir);
  $('s-open-outputs').onclick = () => desktop.openPath(state.diag.outputs_dir);
  afficherIA('.ia-etat').catch(() => {});
}

$('s-copy-mcp').addEventListener('click', async () => {
  await desktop.copyText($('s-mcp-json').value);
  $('s-msg').textContent = 'Configuration MCP copiée.';
});

// ─── INIT & SSE TEMPS REEL ──────────────────────────────────────────────────
async function loadHistory() {
  const items = await api('/api/desktop/history');
  state.history = items;
  renderHome();

  const strip = $('g-history');
  strip.innerHTML = '';
  const visuals = items.filter((i) => i.type === 'visual' && i.file_path);
  if (visuals.length && !state.lastVisualPath) {
    showVisualPreview(visuals[0].file_path);
  }
  visuals.slice(0, 12).forEach((v) => {
    const img = document.createElement('img');
    img.className = 'history-thumb';
    img.src = fileUrl(v.file_path);
    img.title = v.title;
    img.onclick = () => showVisualPreview(v.file_path);
    strip.appendChild(img);
  });

  const cStrip = $('c-history');
  cStrip.innerHTML = '';
  const carousels = items.filter((i) => i.type === 'carousel' && i.slides?.length);
  if (carousels.length && !state.lastCarousel) {
    renderCarouselPreview(carousels[0]);
  }
  carousels.slice(0, 10).forEach((c) => {
    const img = document.createElement('img');
    img.className = 'history-thumb';
    img.src = fileUrl(c.slides[0]);
    img.title = c.id;
    img.onclick = () => renderCarouselPreview(c);
    cStrip.appendChild(img);
  });
}

async function connectEvents() {
  await ensureToken();
  const es = new EventSource(`${API}/api/desktop/events?token=${encodeURIComponent(TOKEN)}`);
  es.onmessage = async (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      $('home-activity').innerHTML = `<div class="aside-item"><strong>${escHtml(msg.type)}</strong><div class="muted">${new Date().toLocaleTimeString('fr-FR')}</div></div>`;
      if (msg.type === 'visual_rendered' && msg.payload?.file_path) {
        showVisualPreview(msg.payload.file_path);
        await loadHistory();
      } else if (msg.type === 'fichier_recu' && msg.payload?.path) {
        await addVideoPaths([msg.payload.path]);
        $('v-create-msg').textContent = `Reçu de l'iPhone : ${msg.payload.path.split(/[\\/]/).pop()}`;
      } else if (msg.type === 'carousel_rendered') {
        state.lastCarousel = null;
        await loadHistory();
      } else if (msg.type.startsWith('project_') || msg.type.startsWith('job_')) {
        await loadProjects();
      }
    } catch {}
  };
}

async function boot() {
  try {
    const [assets, diag] = await Promise.all([
      api('/api/desktop/assets'),
      api('/api/desktop/diagnostics'),
    ]);
    state.assets = assets;
    state.diag = diag;

    $('hero-date').textContent = new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });

    $('g-style').innerHTML = assets.graphic_styles.map((s) => `<option value="${escHtml(s)}">${escHtml(s)}</option>`).join('');
    $('g-avatar').innerHTML = ['<option value="">(avatar par défaut)</option>', ...assets.detoures.map((p) => `<option value="${escHtml(p)}">${escHtml(p)}</option>`)].join('');
    $('c-theme').innerHTML = assets.carousel_themes.map((t) => `<option value="${escHtml(t)}" ${t === 'clair' ? 'selected' : ''}>${escHtml(t)}</option>`).join('');

    const avStrip = $('g-avatar-strip');
    avStrip.innerHTML = '';
    assets.detoures.forEach((p) => {
      const img = document.createElement('img');
      img.className = 'avatar-thumb';
      img.src = fileUrl(`${assets.detoures_dir}/${p}`);
      img.title = p;
      img.onclick = () => {
        $('g-avatar').value = p;
        avStrip.querySelectorAll('.avatar-thumb').forEach((x) => x.classList.toggle('selected', x === img));
      };
      avStrip.appendChild(img);
    });

    state.carouselSlides = defaultSlides();
    renderSlidesEditor();
    $('c-spec').value = JSON.stringify(builderToSpec(), null, 2);
    applyStyleMode('motion');
    renderSettings();

    const pill = $('engine-status');
    pill.classList.add('ok');
    pill.querySelector('span:last-child').textContent = 'Moteur & MCP prêts';

    await Promise.all([loadProjects(), loadHistory()]);
    connectEvents();
    ouvrirAccueil(false).catch(() => {});
    afficherPremiersPas();
    verifierMiseAJour();
  } catch {
    const pill = $('engine-status');
    pill.querySelector('span:last-child').textContent = 'Démarrage moteur…';
    setTimeout(boot, 800);
  }
}

/* ---------- Accueil : configuration du premier lancement (et « Mon profil ») ---------- */
const NOUVEAU_PROFIL = '__nouveau__';

async function ouvrirAccueil(force = false) {
  const r = await api('/api/desktop/config');
  state.config = r;
  majIdentite(r.config);
  if (r.accueil_fait && !force) return;
  const c = r.config;
  $('a-nom').value = c.nom || '';
  $('a-signature').value = c.signature || '';
  $('a-dossier').value = c.dossier_reception || '';
  $('a-leger').checked = !!c.leger;
  const opts = r.profils.map((p) => `<option value="${escHtml(p)}" ${p === c.profil ? 'selected' : ''}>Profil existant : ${escHtml(p)}</option>`);
  $('a-profil-choix').innerHTML = `<option value="${NOUVEAU_PROFIL}" ${c.profil ? '' : 'selected'}>Créer mon profil</option>` + opts.join('');
  basculerNouveauProfil();
  document.querySelectorAll('#accueil .etat').forEach((e) => {
    e.textContent = r.secrets[e.dataset.cle] ? 'Déjà enregistrée' : '';
  });
  $('accueil-etape').textContent = r.accueil_fait ? 'Mon profil' : 'Bienvenue';
  $('accueil-plus-tard').textContent = r.accueil_fait ? 'Fermer' : 'Plus tard';
  $('accueil').classList.remove('hidden');
  afficherIA('.ia-etat').catch(() => {});
  $('a-nom').focus();
}

function basculerNouveauProfil() {
  const nom = $('a-profil-choix').value;
  $('a-profil-nouveau').classList.toggle('hidden', nom !== NOUVEAU_PROFIL);
  afficherPolices(nom === NOUVEAU_PROFIL ? null : nom);
}

const ROLES_POLICES = [
  ['titre', 'Titres'], ['texte', 'Texte courant'], ['accent', 'Accents'], ['serif', 'Touches éditoriales'], ['mono', 'Chiffres et étiquettes'],
];
// Fichiers choisis pour un profil qui n'existe pas encore : envoyés après sa création.
const enAttente = { polices: {}, logo: null };

function lireBase64(f) {
  return new Promise((ok, ko) => {
    const rd = new FileReader();
    rd.onload = () => ok(String(rd.result).split(',')[1] || '');
    rd.onerror = () => ko(new Error('Lecture impossible'));
    rd.readAsDataURL(f);
  });
}

async function envoyerFichier(nomProfil, type, role, f) {
  const donnees_base64 = await lireBase64(f);
  const url = type === 'logo' ? `/api/desktop/profils/${encodeURIComponent(nomProfil)}/logo` : `/api/desktop/profils/${encodeURIComponent(nomProfil)}/polices`;
  await api(url, { method: 'POST', body: JSON.stringify({ role: role || 'logo', fichier: f.name, donnees_base64 }) });
}

// nom = profil existant (envoi immédiat) ou null (profil à créer : on garde les fichiers en attente)
let seqPolices = 0;
async function afficherPolices(nom) {
  const seq = ++seqPolices;  // si l'utilisateur change de profil pendant le chargement, seule la dernière demande compte
  enAttente.polices = {};
  enAttente.logo = null;
  const liste = $('a-polices-liste');
  let actuelles = {};
  let logoActuel = '';
  if (nom) {
    const r = await api('/api/desktop/config');
    if (seq !== seqPolices) return;
    const prof = (r.profils_detail || {})[nom] || {};
    actuelles = prof.polices || {};
    logoActuel = prof.logo || '';
  }
  liste.innerHTML = ROLES_POLICES.map(([role, label]) => `
    <div class="field"><label>${escHtml(label)}</label>
      <input type="file" data-role="${role}" accept=".ttf,.otf,.woff,.woff2" />
      <span class="etat">${actuelles[role] ? escHtml(actuelles[role]) : 'Par défaut'}</span></div>`).join('');
  $('a-logo').value = '';
  $('a-logo-etat').textContent = logoActuel || 'Aucun';
  const msg = $('a-polices-msg');
  liste.querySelectorAll('input[type=file]').forEach((inp) => {
    inp.addEventListener('change', async () => {
      const f = inp.files[0];
      if (!f) return;
      try {
        if (nom) await envoyerFichier(nom, 'police', inp.dataset.role, f);
        else enAttente.polices[inp.dataset.role] = f;
        inp.parentElement.querySelector('.etat').textContent = nom ? f.name : `${f.name} (envoyée à l'enregistrement)`;
        msg.textContent = nom ? 'Police chargée.' : '';
      } catch (err) {
        msg.textContent = err.message;
      }
    });
  });
  $('a-logo').onchange = async () => {
    const f = $('a-logo').files[0];
    if (!f) return;
    try {
      if (nom) await envoyerFichier(nom, 'logo', null, f);
      else enAttente.logo = f;
      $('a-logo-etat').textContent = nom ? f.name : `${f.name} (envoyé à l'enregistrement)`;
    } catch (err) {
      msg.textContent = err.message;
    }
  };
}

function majIdentite(c) {
  const nom = (c && c.nom) || '';
  $('hero-titre').textContent = nom ? `Prêt à créer, ${nom} ?` : 'Prêt à créer ?';
  document.querySelector('.user-name').textContent = nom || 'Mon profil';
  document.querySelector('.user-role').textContent = (c && c.signature) || (c && c.profil ? `profil ${c.profil}` : '');
}

async function enregistrerAccueil(ev) {
  ev.preventDefault();
  const msg = $('accueil-msg');
  msg.textContent = 'Enregistrement…';
  try {
    const nom = $('a-nom').value.trim();
    let profil = $('a-profil-choix').value;
    if (profil === NOUVEAU_PROFIL) {
      const r = await api('/api/desktop/profils', {
        method: 'POST',
        body: JSON.stringify({
          nom,
          profil: {
            nom,
            signature: $('a-signature').value.trim(),
            couleurs: { principale: $('a-couleur').value, accent: $('a-accent').value, fond: $('a-fond').value, texte: $('a-texte').value, sombre: $('a-fond-sombre').value, halo: 'rgba(255,255,255,.06)' },
            couleurs_sombre: { principale: $('a-accent').value, fond: $('a-fond-sombre').value, texte: '#f6f4f1', surface: '#14161a' },
            instructions: $('a-instructions').value.trim(),
            sous_titres: { style: $('a-soustitres').value, y: null },
          },
          guide: $('a-instructions').value.trim() ? `# Guide de plans : ${nom}\n\n## Mes consignes\n${$('a-instructions').value.trim()}\n` : '',
        }),
      });
      profil = r.nom;
      for (const [role, f] of Object.entries(enAttente.polices)) await envoyerFichier(profil, 'police', role, f);
      if (enAttente.logo) await envoyerFichier(profil, 'logo', null, enAttente.logo);
      enAttente.polices = {};
      enAttente.logo = null;
    }
    await api('/api/desktop/config', {
      method: 'POST',
      body: JSON.stringify({ nom, signature: $('a-signature').value.trim(), profil, dossier_reception: $('a-dossier').value.trim(), leger: $('a-leger').checked }),
    });
    for (const [champ, cle] of [['a-discord', 'discord_webhook'], ['a-pixabay', 'pixabay'], ['a-groq', 'groq']]) {
      const v = $(champ).value.trim();
      if (v) await api('/api/desktop/secret', { method: 'POST', body: JSON.stringify({ nom: cle, valeur: v }) });
      $(champ).value = '';
    }
    $('accueil').classList.add('hidden');
    await ouvrirAccueil(false);
    afficherPremiersPas();
    toast('Profil enregistré. Ouvre ton IA et dis : « monte ma vidéo avec Motivy ».');
  } catch (e) {
    msg.textContent = `Impossible d'enregistrer : ${e.message || e}`;
  }
}

$('accueil-form').addEventListener('submit', enregistrerAccueil);
$('a-profil-choix').addEventListener('change', basculerNouveauProfil);
$('accueil-plus-tard').addEventListener('click', () => $('accueil').classList.add('hidden'));
document.querySelector('.user-pill').addEventListener('click', () => ouvrirAccueil(true));
document.querySelector('.user-pill').title = 'Mon profil et mes réglages';

function toast(message) {
  let t = document.getElementById('toast');
  if (!t) { t = document.createElement('div'); t.id = 'toast'; document.body.appendChild(t); }
  t.textContent = message;
  t.classList.add('visible');
  clearTimeout(t._minuterie);
  t._minuterie = setTimeout(() => t.classList.remove('visible'), 6000);
}

/* ---------- Ton IA : branchement, premiers pas, réglages lisibles ---------- */
const IAS = { claude: 'Claude Code', antigravity: 'Antigravity', cursor: 'Grok Build', opencode: 'OpenCode' };

function ligneIA(nom, e) {
  const ok = e.installe && e.branche;
  const etat = !e.installe ? 'pas installé' : e.branche ? (e.skill ? 'branché' : 'branché (skill manquant)') : 'installé, pas encore branché';
  return `<div class="ia-ligne"><span class="voyant ${ok ? 'vert' : e.installe ? 'orange' : 'gris'}"></span><strong>${nom}</strong><span class="muted">${etat}</span></div>`;
}

async function afficherIA(cible) {
  const r = await api('/api/desktop/ia');
  state.ia = r;
  const cles = IAS[r.choix] ? [r.choix] : Object.keys(IAS);
  document.querySelectorAll(cible).forEach((el) => { el.innerHTML = cles.map((cle) => ligneIA(IAS[cle], r[cle])).join(''); });
  const aucun = cles.every((cle) => !r[cle].installe);
  document.querySelectorAll('.ia-aide').forEach((el) => {
    el.textContent = aucun
      ? (cles.length === 1 ? `Installe ${IAS[cles[0]]}, puis clique sur « Brancher Motivy ».` : 'Installe OpenCode, Claude Code (abonnement Claude), Antigravity (compte Google) ou Grok Build, puis clique sur « Brancher Motivy ».')
      : r.choix === 'opencode' ? 'Une fois branché, ouvre OpenCode, dans le dossier de ton choix, et dis-lui la phrase ci-dessous.'
      : 'Une fois branché, redémarre ton IA puis dis-lui la phrase ci-dessous.';
  });
  const options = '<option value="auto">Toutes les IA installées</option>' + Object.entries(IAS).map(([cle, nom]) => `<option value="${cle}">${nom}</option>`).join('');
  document.querySelectorAll('.ia-choix').forEach((el) => { el.innerHTML = options; el.value = r.choix || 'auto'; });
  const noms = cles.map((cle) => IAS[cle]);
  $('hero-ia').textContent = `Envoie ta vidéo depuis ton téléphone, puis demande à ton IA (${noms.length > 1 ? `${noms.slice(0, -1).join(', ')} ou ${noms[noms.length - 1]}` : noms[0]}) : « monte ma vidéo avec Motivy ». Tu suis tout ici.`;
  return r;
}

async function brancherIA(bouton) {
  bouton.disabled = true;
  try {
    await api('/api/desktop/ia/brancher', { method: 'POST' });
    await afficherIA('.ia-etat');
    toast(state.ia?.choix === 'opencode'
      ? 'Motivy est branché. Ouvre OpenCode (ou /reload s\'il est déjà ouvert) pour qu\'il voie les outils Motivy.'
      : 'Motivy est branché. Redémarre ton IA pour qu\'elle voie les outils Motivy.');
  } catch (e) {
    toast(`Branchement impossible : ${e.message || e}`);
  } finally {
    bouton.disabled = false;
  }
}

async function choisirIA(liste) {
  try {
    await api('/api/desktop/config', { method: 'POST', body: JSON.stringify({ ia: liste.value }) });
  } catch (e) {
    toast(`Choix de l'IA impossible : ${e.message || e}`);
  }
  await afficherIA('.ia-etat').catch(() => {});
}

async function copierPhrase() {
  const phrase = state.ia?.phrase || 'Monte la vidéo que je viens d\'envoyer avec Motivy. Voici mon script : ';
  try { await (desktop?.copyText ? desktop.copyText(phrase) : navigator.clipboard.writeText(phrase)); toast('Phrase copiée : colle-la dans ton IA avec ton script.'); }
  catch { toast(phrase); }
}

async function afficherPremiersPas() {
  try {
    const p = await api('/api/desktop/progression');
    const etapes = [
      ['profil', 'Ton profil', 'Ton nom et ton style', () => ouvrirAccueil(true)],
      ['video', 'Ta vidéo', 'Envoie-la depuis ton téléphone', () => { document.querySelector('.nav-item[data-tab="video"]').click(); }],
      ['montage', 'Ton montage', 'Demande-le à ton IA', copierPhrase],
    ];
    const box = $('premiers-pas');
    box.classList.toggle('hidden', p.profil && p.video && p.montage);
    box.querySelector('.pp-liste').innerHTML = etapes.map(([k, t, d], i) => `
      <button type="button" class="pp-etape ${p[k] ? 'fait' : ''}" data-i="${i}">
        <span class="pp-num">${p[k] ? '✓' : i + 1}</span><span><strong>${t}</strong><br><span class="muted">${d}</span></span>
      </button>`).join('');
    box.querySelectorAll('.pp-etape').forEach((b) => { b.onclick = etapes[+b.dataset.i][3]; });
  } catch { /* serveur pas encore prêt */ }
}

document.querySelectorAll('.ia-brancher').forEach((b) => b.addEventListener('click', () => brancherIA(b)));
document.querySelectorAll('.ia-copier').forEach((b) => b.addEventListener('click', copierPhrase));
document.querySelectorAll('.ia-choix').forEach((b) => b.addEventListener('change', () => choisirIA(b)));

$('s-profil')?.addEventListener('click', () => ouvrirAccueil(true));

/* ---------- Mises à jour ---------- */
async function verifierMiseAJour() {
  try {
    const v = await api('/api/desktop/version');
    state.version = v;
    document.querySelectorAll('.version-app').forEach((e) => { e.textContent = `Motivy ${v.version}`; });
    let ignoree = '';
    try { ignoree = localStorage.getItem('motivy-maj-ignoree') || ''; } catch { /* rien */ }
    if (!v.nouvelle || ignoree === v.derniere) return;
    $('maj-titre').textContent = `Motivy ${v.derniere} est disponible (tu as la ${v.version})`;
    const resume = (v.notes || '').split(/\r?\n/).map((l) => l.replace(/^[#*\-\s]+/, '').trim()).filter(Boolean).slice(0, 3).join(' · ');
    $('maj-lancer').hidden = v.mise_a_jour_integree === false;
    let instructions = '';
    if (v.deb) instructions = 'Installe le nouveau paquet .deb pour mettre Motivy à jour.';
    else if (v.mise_a_jour_integree === false) {
      instructions = 'Depuis le dépôt, lance git pull --ff-only puis bash installateur/installer.sh.';
    }
    $('maj-notes').textContent = [resume, instructions].filter(Boolean).join(' · ');
    $('maj-voir').onclick = (e) => { e.preventDefault(); if (v.url) desktop?.openExternal ? desktop.openExternal(v.url) : window.open(v.url); };
    $('maj').classList.remove('hidden');
  } catch { /* hors ligne : on réessaiera au prochain lancement */ }
}
$('maj-lancer').addEventListener('click', async () => {
  try { await api('/api/desktop/mettre-a-jour', { method: 'POST' }); toast('Mise à jour lancée dans une fenêtre à part. Relance Motivy quand elle est finie.'); }
  catch (e) { toast(`Mise à jour impossible : ${e.message || e}`); }
});
$('maj-plus-tard').addEventListener('click', () => {
  try { localStorage.setItem('motivy-maj-ignoree', state.version?.derniere || ''); } catch { /* rien */ }
  $('maj').classList.add('hidden');
});

/* ---------- Étoile GitHub : proposée une seule fois, après le premier montage réussi ---------- */
const DEPOT = 'https://github.com/rogerfarolix/motivy-studio';
function ouvrirDepot(e) {
  e?.preventDefault();
  if (desktop?.openExternal) desktop.openExternal(DEPOT); else window.open(DEPOT);
}
function etoileDejaProposee() {
  try { return localStorage.getItem('motivy-etoile') === 'vue'; } catch { return true; }
}
function fermerEtoile() {
  try { localStorage.setItem('motivy-etoile', 'vue'); } catch { /* rien */ }
  $('etoile').classList.add('hidden');
}
function proposerEtoile() {
  if (!etoileDejaProposee()) $('etoile').classList.remove('hidden');
}
$('etoile-donner').addEventListener('click', () => { ouvrirDepot(); fermerEtoile(); });
$('etoile-plus-tard').addEventListener('click', fermerEtoile);
$('lien-etoile').addEventListener('click', ouvrirDepot);

boot();


// ─── MODÈLES ────────────────────────────────────────────────────────────────
const modeles = { liste: [], courant: null, dernier: null };

async function chargerModeles() {
  try {
    modeles.liste = await api('/api/desktop/modeles');
  } catch (e) {
    $('m-msg').textContent = e.message;
    return;
  }
  const box = $('m-liste');
  box.innerHTML = '';
  modeles.liste.forEach((m) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'btn ' + (modeles.courant && modeles.courant.id === m.id ? 'primary' : 'secondary');
    b.textContent = `${m.type === 'carrousel' ? '▭▭' : '▢'} ${m.nom}`;
    b.title = m.description;
    b.onclick = () => choisirModele(m.id);
    box.appendChild(b);
  });
}

function choisirModele(id) {
  const m = modeles.liste.find((x) => x.id === id);
  if (!m) return;
  modeles.courant = m;
  $('m-form').classList.remove('hidden');
  $('m-nom').textContent = m.nom;
  $('m-desc').textContent = `${m.description}${m.auteur ? ` — ${m.auteur}` : ''}`;
  $('m-champs').innerHTML = m.champs.map((c) => `
    <div class="field"><label>${escHtml(c.label)}</label>
      ${c.type === 'image'
        ? `<input type="text" data-cle="${escHtml(c.cle)}" placeholder="Chemin d'une photo (jpg, png)" />`
        : `<input type="text" data-cle="${escHtml(c.cle)}" value="${escHtml(c.defaut)}" />`}</div>`).join('');
  $('m-suppr').classList.toggle('hidden', m.origine !== 'perso');
  chargerModeles();
}

$('m-render').addEventListener('click', async () => {
  const m = modeles.courant;
  if (!m) return;
  const valeurs = {};
  $('m-champs').querySelectorAll('input[data-cle]').forEach((i) => { valeurs[i.dataset.cle] = i.value; });
  $('m-msg').textContent = 'Génération en cours…';
  try {
    const res = await api(`/api/desktop/modeles/${encodeURIComponent(m.id)}/rendu`, { method: 'POST', body: JSON.stringify({ valeurs }) });
    const fichiers = res.slides || [res.file_path];
    $('m-resultat').innerHTML = '';
    fichiers.forEach((f) => {
      const img = document.createElement('img');
      img.src = fileUrl(f);
      img.onclick = () => desktop.openPath(f);
      $('m-resultat').appendChild(img);
    });
    $('m-msg').textContent = res.pdf_path ? `Généré (${fichiers.length} slides). PDF : ${res.pdf_path}` : `Généré : ${res.file_path}`;
    await loadHistory();
  } catch (e) {
    $('m-msg').textContent = e.message;
  }
});

$('m-export').addEventListener('click', () => {
  const m = modeles.courant;
  if (!m) return;
  const { origine, ...propre } = m;
  const url = URL.createObjectURL(new Blob([JSON.stringify(propre, null, 2)], { type: 'application/json' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = `${m.id}.json`;
  a.click();
  URL.revokeObjectURL(url);
  $('m-msg').textContent = `Modèle exporté : ${m.id}.json (à envoyer, l'autre personne l'importe ici).`;
});

$('m-import').addEventListener('change', async () => {
  const f = $('m-import').files[0];
  if (!f) return;
  try {
    const r = await api('/api/desktop/modeles/importer', { method: 'POST', body: JSON.stringify({ contenu: await f.text() }) });
    $('m-msg').textContent = `Modèle « ${r.nom} » importé.`;
    await chargerModeles();
    choisirModele(r.id);
  } catch (e) {
    $('m-msg').textContent = e.message;
  }
  $('m-import').value = '';
});

$('m-suppr').addEventListener('click', async () => {
  const m = modeles.courant;
  if (!m || m.origine !== 'perso' || !confirm(`Supprimer le modèle « ${m.nom} » ?`)) return;
  try {
    await api(`/api/desktop/modeles/${encodeURIComponent(m.id)}`, { method: 'DELETE' });
    modeles.courant = null;
    $('m-form').classList.add('hidden');
    await chargerModeles();
  } catch (e) {
    $('m-msg').textContent = e.message;
  }
});

document.querySelector('[data-tab="modeles"]').addEventListener('click', chargerModeles);
