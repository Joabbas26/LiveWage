// Renders the screenshot pages listed in out/html/jobs.json to PNGs.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const outRoot = process.argv[2] || __dirname;
  const jobs = JSON.parse(fs.readFileSync(path.join(__dirname, 'build/html/jobs.json'), 'utf8'));
  const browser = await chromium.launch();
  for (const job of jobs) {
    const page = await browser.newPage({ viewport: { width: job.w, height: job.h }, deviceScaleFactor: job.scale });
    await page.goto('file://' + job.html);
    await page.evaluate(async () => {
      await document.fonts.ready;
      for (const el of document.querySelectorAll('[data-scroll="bottom"]')) el.scrollTop = el.scrollHeight;
    });
    const file = path.join(outRoot, job.png);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    await page.screenshot({ path: file, fullPage: false });
    await page.close();
    console.log('rendered', job.png);
  }
  await browser.close();
})();
