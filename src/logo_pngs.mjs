// Rendert jede logos/*.svg mit headless Chrome als transparentes PNG daneben (logos/<name>.png).
// Breite: viewBox-Breite in Pixeln, das Signet allein 417 px. Aufruf: node src/logo_pngs.mjs
import { spawn } from 'node:child_process';
import { readdirSync, readFileSync, writeFileSync, renameSync } from 'node:fs';
import { dirname, join, basename } from 'node:path';
import { fileURLToPath } from 'node:url';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PORT = 9341;
const PROFIL = '/private/tmp/claude-503/cdp-logos';
const LOGOS = join(dirname(fileURLToPath(import.meta.url)), '..', 'logos');
const CUBE_BREITE = 417;

const dateien = readdirSync(LOGOS).filter(f => f.endsWith('.svg')).sort();
if (!dateien.length) { console.error('Keine SVGs in logos/.'); process.exit(1); }

const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${PROFIL}`,
  '--no-first-run', '--hide-scrollbars', '--allow-file-access-from-files', 'about:blank'], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill(); } catch {} });

async function verbinden() {
  for (let i = 0; i < 50; i++) {
    try {
      const t = await (await fetch(`http://127.0.0.1:${PORT}/json`, { signal: AbortSignal.timeout(1000) })).json();
      const seite = t.find(x => x.type === 'page');
      if (seite) return seite.webSocketDebuggerUrl;
    } catch {}
    await new Promise(r => setTimeout(r, 200));
  }
  throw new Error(`Chrome antwortet nicht auf Port ${PORT}`);
}

const ws = new WebSocket(await verbinden());
await new Promise((r, f) => { ws.onopen = r; ws.onerror = f; });
let id = 0; const offen = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (offen.has(m.id)) { offen.get(m.id)(m); offen.delete(m.id); } };
const senden = (method, params = {}) => new Promise((r, f) => {
  const i = ++id;
  const uhr = setTimeout(() => { offen.delete(i); f(new Error(`${method}: keine Antwort nach 15 s`)); }, 15000);
  offen.set(i, m => { clearTimeout(uhr); m.error ? f(new Error(`${method}: ${m.error.message}`)) : r(m.result); });
  ws.send(JSON.stringify({ id: i, method, params }));
});

await senden('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
for (const datei of dateien) {
  const name = basename(datei, '.svg');
  const svg = readFileSync(join(LOGOS, datei), 'utf8');
  const vb = svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
  const breite = name.startsWith('makerspace-bonn-cube-') ? CUBE_BREITE : Math.round(vb[2]);
  const hoehe = Math.round(breite * vb[3] / vb[2]);
  const url = 'data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64');  // data:-Seiten dürfen kein file:// laden
  const html = `<!doctype html><style>html,body{margin:0;background:transparent}img{display:block;width:${breite}px;height:${hoehe}px}</style><img id="${name}" src="${url}">`;
  await senden('Emulation.setDeviceMetricsOverride', { width: breite, height: hoehe, deviceScaleFactor: 1, mobile: false });
  await senden('Page.navigate', { url: 'data:text/html;charset=utf-8,' + encodeURIComponent(html) });
  const geladen = await senden('Runtime.evaluate', { expression: `new Promise(fertig => { const warte = () => { const b = document.getElementById(${JSON.stringify(name)}); b ? b.decode().then(() => fertig(true)) : setTimeout(warte, 30); }; warte(); })`, awaitPromise: true });
  if (geladen.exceptionDetails) throw new Error(`${datei}: SVG lädt nicht`);
  const { data } = await senden('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: breite, height: hoehe, scale: 1 } });
  const ziel = join(LOGOS, `${name}.png`);
  writeFileSync(ziel + '.tmp', Buffer.from(data, 'base64'));
  renameSync(ziel + '.tmp', ziel);
  console.log(`✓ ${name}.png ${breite}×${hoehe}`);
}
ws.close();
chrome.kill();
process.exit(0);
