// Usage: node tools/viewer/render-parts.cjs  -> writes site/assets/parts/*.webp
const {chromium} = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), {execFileSync} = require('child_process');
const root = path.resolve(__dirname, '../..');
const outDir = path.join(root, 'site/assets/parts');
// Parts listed in CREDITS.md are real photos: never overwrite them with a render.
const photos = new Set([...fs.readFileSync(path.join(outDir, 'CREDITS.md'), 'utf8').matchAll(/^\| ([\w-]+)\.webp \|/gm)].map(m => m[1]));
execFileSync(path.join(__dirname, 'node_modules/.bin/esbuild'), ['render-parts.js', '--bundle', '--format=esm', '--outfile=/tmp/kiphone-render.js'], {cwd: __dirname});
const server = http.createServer((req, res) => {
  if (req.url === '/') return res.end('<!doctype html><body style="margin:0"><script type="module" src="/r.js"></script>');
  if (req.url === '/r.js') { res.setHeader('content-type', 'text/javascript'); return res.end(fs.readFileSync('/tmp/kiphone-render.js')); }
  if (req.url === '/handset.glb') return res.end(fs.readFileSync(path.join(root, 'site/assets/handset.glb')));
  res.statusCode = 404; res.end();
}).listen(0, async () => {
  const browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  const page = await browser.newPage();
  page.on('console', m => console.log(m.text()));
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction(() => window.renderParts);
  if (process.env.VIEW) await page.evaluate(v => { window.VIEW = v; }, JSON.parse(process.env.VIEW));
  const shots = await page.evaluate(() => window.renderParts('/handset.glb'));
  fs.mkdirSync(outDir, {recursive: true});
  for (const [slug, url] of Object.entries(shots)) {
    if (!url) { console.log('missing', slug); continue; }
    if (photos.has(slug)) { console.log('kept photo', slug); continue; }
    const png = `/tmp/part-${slug}.png`;
    fs.writeFileSync(png, Buffer.from(url.split(',')[1], 'base64'));
    execFileSync('python3', ['-c', 'import sys;from PIL import Image;Image.open(sys.argv[1]).resize((640,480),Image.LANCZOS).save(sys.argv[2],quality=88,method=6)', png, path.join(outDir, slug + '.webp')]);
    console.log('rendered', slug);
  }
  await browser.close(); server.close();
});
