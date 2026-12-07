// Render the PNG brand files: favicons, the home-screen icon and the social card.
// Run from the repository root after make-logo.py:  node tools/brand/render-og.cjs
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const assets = path.join(__dirname, '../../site/assets');
(async () => {
  const browser = await chromium.launch(process.env.KIPHONE_CHROMIUM ? { executablePath: process.env.KIPHONE_CHROMIUM } : {});
  const icon = fs.readFileSync(path.join(assets, 'brand/icon.svg'), 'utf8');
  // iOS rounds home-screen icons itself, so the touch icon is a full square.
  for (const [svg, size, out] of [[icon, 64, 'mark.png'], [icon.replace('rx="15" ', ''), 180, 'apple-touch-icon.png'], [icon, 512, 'brand/icon-512.png']]) {
    const page = await browser.newPage({ viewport: { width: size, height: size } });
    await page.setContent(`<style>html,body{margin:0;background:transparent}svg{display:block;width:${size}px;height:${size}px}</style>${svg}`);
    await page.screenshot({ path: path.join(assets, out), omitBackground: true });
    await page.close();
  }
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.goto('file://' + path.join(__dirname, 'og.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(assets, 'og.png') });
  await browser.close();
})();
