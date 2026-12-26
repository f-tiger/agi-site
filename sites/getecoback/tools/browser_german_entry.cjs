// Read deployed-format files locally. Block all network, analytics and merchant navigation.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '../site');
const origin = 'https://getecoback.com';
const slugs = ['luftentfeuchter-ratgeber', 'waesche-trocknen-wohnung',
  'homeoffice-warm-bleiben', 'smarte-heizkoerperthermostate-lohnen-sich'];

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--no-sandbox'] });
  try {
    for (const javaScriptEnabled of [true, false]) {
      const context = await browser.newContext({ viewport: { width: 390, height: 844 }, javaScriptEnabled });
      await context.route('**/*', route => {
        const u = new URL(route.request().url());
        if (u.origin !== origin || u.pathname.startsWith('/api/')) return route.fulfill({ status: 204, body: '' });
        const file = path.join(root, u.pathname);
        return fs.existsSync(file) && fs.statSync(file).isFile() ? route.fulfill({ path: file }) : route.abort();
      });
      const page = await context.newPage();
      for (const slug of slugs) {
        await page.goto(origin + '/guide/' + slug + '.html?__probe=1');
        const first = page.locator('.winter-picks a[target="_blank"], .cro-scenarios a[target="_blank"], .eb-kurz-auswahl a[target="_blank"]').first();
        const rect = await first.boundingBox();
        assert(rect && rect.y >= 0 && rect.y + rect.height <= 844, slug + ' first CTA outside viewport: ' + JSON.stringify(rect));
        assert.equal(new URL(await first.getAttribute('href')).searchParams.get('tag'), 'getecoback-21');
        assert.equal(await page.locator('.cro-transparency').count(), 1);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      }
      await page.goto(origin + '/stromtarif-werkstatt.html?__probe=1');
      const workbench = page.locator('#tariff-form');
      const reference = workbench.locator('#de-tariff-reference');
      assert.equal(await reference.count(), 1);
      assert(await reference.isVisible());
      assert.match(await reference.innerText(), /37,97 ct\/kWh.*Grundpreis bereits.*kein Arbeitspreis/s);
      assert.equal(await workbench.locator('.cro-tariffs button').count(), 0);
      if (javaScriptEnabled) {
        const field = (name) => workbench.locator('[name="' + name + '"]');
        assert.equal(await field('kwh0').inputValue(), '3000');
        assert.equal(await field('Arate0').inputValue(), '0.32');
        assert.equal(await field('Afixed').inputValue(), '144');
        const calculate = async () => {
          await field('confirm').check();
          await workbench.locator('button[type="submit"]').click();
          return page.locator('#ledger tr').last().locator('td').allTextContents();
        };
        assert.deepEqual((await calculate()).map(s => s.replace(/\s/g, '')), ['1.104,00€', '1.080,00€']);
        await workbench.locator('[name="purpose"][value="own"]').check();
        await field('Arate0').fill('0.29');
        await field('Afixed').fill('120');
        await field('Brate0').fill('0.26');
        await field('Bfixed').fill('156');
        assert.deepEqual((await calculate()).map(s => s.replace(/\s/g, '')), ['990,00€', '936,00€']);
        assert.equal(await field('Arate0').inputValue(), '0.29');
        assert.equal(await field('Afixed').inputValue(), '120');

        await page.goto(origin + '/guide/infrarotheizung-watt-rechner.html?__probe=1');
        await page.locator('#ir-qm').fill('20');
        await page.locator('.cro-tariffs button').filter({ hasText: '38 ct/kWh' }).click();
        assert.match(await page.locator('#ir-ergebnis').innerText(), /0,61 € pro Stunde/);
        await page.locator('#ir-tariff').fill('0.25');
        assert.match(await page.locator('#ir-ergebnis').innerText(), /0,40 € pro Stunde/);
      }
      await context.close();
    }
    console.log('German winter entries: first CTA, disclosures, marketplace tag, custom and preset tariff passed.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
