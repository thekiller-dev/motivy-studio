const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const env = { ...process.env };
delete env.ELECTRON_RUN_AS_NODE;

// Ubuntu 24.04 et plus récent (AppArmor) interdit les espaces de noms utilisateurs : sans assistant setuid root
// (celui du paquet Debian, propriété de root dans /usr/lib), Chromium refuse de démarrer. Comme pour l'AppImage et
// l'archive portable, le bac à sable est alors désactivé.
function bacASableIndisponible() {
  if (process.platform !== 'linux') return false;
  try {
    const aide = fs.statSync(path.join(path.dirname(require('electron')), 'chrome-sandbox'));
    if (aide.uid === 0 && (aide.mode & 0o4000)) return false;
  } catch { /* pas d'assistant : reste l'espace de noms utilisateur */ }
  try {
    return fs.readFileSync('/proc/sys/kernel/apparmor_restrict_unprivileged_userns', 'utf8').trim() === '1';
  } catch {
    return false;
  }
}

const linux = process.platform === 'linux';
const args = linux ? ['--class=motivy-studio', `--ozone-platform-hint=${env.ELECTRON_OZONE_PLATFORM_HINT || 'auto'}`, ...(bacASableIndisponible() ? ['--no-sandbox'] : []), '.'] : ['.'];
const electronExe = require('electron');
const child = spawn(electronExe, args, {
  cwd: __dirname,
  env,
  detached: !linux,
  stdio: linux ? 'inherit' : 'ignore',
});
child.on('error', (error) => {
  console.error(`Impossible de lancer Electron : ${error.message}`);
  process.exitCode = 1;
});
if (linux) {
  child.on('exit', (code) => { process.exitCode = code ?? 1; });
} else {
  child.unref();
}
