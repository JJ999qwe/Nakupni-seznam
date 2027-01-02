// Otevře webovou hru v prohlížeči bez okna pro nahraj.js. Knihovnu three.js 0.160 čte z THREE=cesta/three.min.js (npm pack three@0.160.0).
const fs = require('fs'), path = require('path'), http = require('http');
const HRA = path.join(__dirname, '../../hra'), TYP = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.mp3': 'audio/mpeg' };
exports.open = async (moznosti = {}) => {
  const s = http.createServer((q, r) => { const f = path.join(HRA, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!f.startsWith(HRA) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TYP[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
  await new Promise(h => s.listen(0, '127.0.0.1', h)); s.unref();
  const b = await require('playwright').chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage(moznosti); p.errs = [];
  p.on('pageerror', e => p.errs.push(String(e))); p.setDefaultTimeout(0);
  await p.route(/^https:/, r => r.request().url().includes('three') ? r.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(process.env.THREE) }) : r.abort());
  await p.goto(`http://127.0.0.1:${s.address().port}/`); await p.waitForFunction(() => typeof Game !== 'undefined' && document.getElementById('load')?.hidden !== false || !document.getElementById('load'), null, { timeout: 120000 }).catch(() => {}); await p.waitForTimeout(3000);
  return { b, p };
};
