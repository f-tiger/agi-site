const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { resolve } = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { chromium } = require(process.env.NODE_PATH ? 'playwright' : '../../../tools/revenue-studio/node_modules/playwright');

const suppliedBase = process.env.ECO_MCP_DISCOVERY_BASE;
const base = new URL(suppliedBase || 'http://127.0.0.1:8769');
const live = base.origin === 'https://getecoback.com';
assert(live || ['127.0.0.1', 'localhost'].includes(base.hostname), 'Use the local preview or the canonical live site');

const cases = [
  {
    question:'Wie viele Thermovorhänge brauche ich für ein 120 cm breites Fenster?',
    tool:'thermovorhang_bahnenbedarf',
    category:'Gebäude & Fenster',
    guide:'/guide/thermovorhang-ratgeber.html#thermovorhang-bahnenbedarf',
    heading:'Wie viele Bahnen braucht dein Thermovorhang?',
  },
  {
    question:'Luftfeuchtigkeit vor und nach dem Stoßlüften vergleichen',
    tool:'lueften_messwirkung',
    category:'Feuchte',
    guide:'/guide/richtig-lueften-im-winter.html#lueften-vorher-nachher',
    heading:'Hat Lüften Feuchte abgeführt? Vorher und nachher messen',
  },
  {
    question: 'Morgens beschlägt mein Fenster innen. Im Schlafzimmer sind 20 °C und 60 Prozent Luftfeuchte, die Scheibe hat 10 °C. Kann sich dort Tauwasser bilden?',
    tool: 'fenster_oberflaeche_taucheck',
    category: 'Feuchte',
    guide: '/guide/fenster-beschlagen-innen.html#fenstersauger-gegen-kondenswasser',
    heading: 'Fenster morgens von innen nass: erst abwischen und messen',
  },
  {
    question: 'Den Bosch GlassVAC wollte ich nach Frost laden. Jetzt geht es um meinen Kärcher WV 8: Alle LEDs blinken zweimal kurz und machen dann eine lange Pause, der Motor ist schon aus. Was bedeutet das?',
    tool: 'fenstersauger_wv3_wv8_led_muster_einordnen',
    category: 'Fenstersauger',
    guide: '/produkte.html#kaercher-fenstersauger-einsatz-und-hinweise',
    heading: 'Kärcher-Fenstersauger vor dem Kauf und beim Einsatz prüfen',
  },
  {
    question: 'Mein Bosch GlassVAC lag nachts bei Frost in der Garage. Kann ich ihn dort gleich an die Steckdose hängen?',
    tool: 'glassvac_kalt_lagern_einschalten_laden_getrennt',
    category: 'Fenstersauger',
    guide: '/produkte.html#bosch-glassvac-einsatz-und-pflege',
    heading: 'Bosch GlassVAC im Haushalt einsetzen und pflegen',
  },
  {
    question: 'Welcher befeuchtet effizienter: der Beurer LB 55 mit 365 Watt oder Oskar mit 6 bis 18 Watt?',
    tool: 'befeuchter_nennwatt_abgabeleistung_bezug',
    category: 'Modellunterlagen',
    guide: '/guide/luftbefeuchter-stromverbrauch.html#effizienz-vergleichen',
    heading: 'Beurer LB 55 oder Oskar: Was sagen die Wattzahlen?',
  },
  {
    question: 'Was schafft der Meaco Arete One 20L bei 10 Grad und 60 Prozent im kalten Keller?',
    tool: 'kellerentfeuchter_pruefpunkt_abgleichen',
    category: 'Feuchte',
    guide: '/guide/luftentfeuchter-keller.html#kalter-keller',
    heading: '2. Kalter Keller bei 10–15 °C: Kompressor oder Adsorption?',
  },
  {
    question: 'Lohnt sich ein Luftentfeuchter für Wäsche im Winter, wenn manche Ladungen weiter in den Trockner gehen?',
    tool: 'waesche_trocknungswechsel_kaufschwelle',
    category: 'Kaufpraxis',
    guide: '/waeschetrockner-oder-luftentfeuchter.html#waesche-saisonwechsel',
    heading: 'Nur einen Teil der Wäsche umstellen: Kosten pro Saison',
  },
  {
    question: 'Brauche ich für das Dachfenster bei der originalen Midea PortaSplit eine Universalhalterung, und ist sie im Lieferumfang?',
    tool: 'midea_portasplit_fensterhalterung_pruefen',
    category: 'Quellen & Kaufprüfung',
    guide: '/guide/midea-portasplit-ausverkauft-alternativen.html#kaufpruefung',
    heading: 'Welche Alternative passt zu deiner Aufstellung?',
  },
  {
    question: 'Passt irgendein 360 Grad Sockel zum Bosch TWK8613P?',
    tool: 'wasserkocher_twk8613p_360_sockel_originalbasis',
    category: 'Wasserkocherbelege',
    guide: '/produkte.html#wasserkocher-bosch-twk8613p',
    heading: 'Bosch TWK8613P im Haushalt prüfen',
  },
  {
    question: 'Unser Versorger nennt 2,4 bis 2,6 mmol Calciumcarbonat pro Liter. Welche Spalte auf der Waschmittelpackung ist das?',
    tool: 'waschmittel_dosiertabelle_wasserhaerte_intervall',
    category: 'Waschmitteldosierung',
    guide: '/guide/waesche-trocknen-wohnung.html#waschmittel-automatische-dosierung',
    heading: 'Vor dem Waschen: Dosiertabelle und Automatik prüfen',
  },
  {
    question: 'Passt die 170-mm-Abziehlippe 2.633-104.0 an meinen Kärcher WV 8 Signature Line?',
    tool: 'fenstersauger_170mm_abziehlippe_geraetefamilie',
    category: 'Fenstersauger',
    guide: '/produkte.html#fenstersauger-belege',
    heading: 'Fenstersauger prüfen: Abziehlippen und Gebrauch',
  },
];

function probePath(path) {
  const url = new URL(path, base);
  url.searchParams.set('__probe', '1');
  return url;
}

async function assertGuideVisible(page, item, javaScriptEnabled) {
  const guide = new URL(item.guide, base);
  await page.waitForURL(url => url.pathname === guide.pathname && url.hash === guide.hash);
  const heading = page.getByRole('heading', { name: item.heading, exact: true });
  await heading.waitFor();
  assert.equal(await page.locator(guide.hash).count(), 1, `Unique evidence target ${guide.hash}`);
  await page.evaluate(() => document.fonts.ready);
  // A guide can animate fragment navigation even with page scripts disabled.
  // Observe the heading on the test runner's clock without scrolling the page.
  let layout;
  const deadline = Date.now() + 4000;
  do {
    layout = await heading.evaluate(element => {
      const box = element.getBoundingClientRect();
      const navBottom = document.querySelector('.eb-nav').getBoundingClientRect().bottom;
      return { top: box.top, bottom: box.bottom, navBottom, height: innerHeight };
    });
    if (layout.top >= Math.max(0, layout.navBottom) - 1 && layout.bottom <= layout.height) break;
    await delay(50);
  } while (Date.now() < deadline);
  assert(layout.top >= Math.max(0, layout.navBottom) - 1 && layout.bottom <= layout.height,
    `Guide heading is clipped at ${guide.hash}: ${JSON.stringify(layout)}`);
  if (item.tool === 'waesche_trocknungswechsel_kaufschwelle') {
    const section = page.locator(guide.hash);
    assert(await section.getByText(/16,80 € Ersparnis pro Saison/).isVisible());
    const compare = section.locator('[data-season-compare]');
    assert.equal(await compare.isVisible(), false);
    if (javaScriptEnabled) {
      const form = section.locator('[data-laundry-season]');
      await form.waitFor();
      for (const [field, value] of Object.entries({
        ladungen_saison:'100', ladungen_ersetzbar:'60', trockner_kwh:'1.4',
        entfeuchter_kwh:'0.6', tarif_eur_kwh:'0.35', anschaffung_eur:'100',
      })) await form.locator(`[name="${field}"]`).fill(value);
      const submit = form.getByRole('button', {name:'Saisonkosten berechnen'});
      await submit.click();
      assert.equal(await compare.isVisible(), false);
      await form.locator('[name="ladungen_vergleichbar"]').check();
      await form.locator('[name="zusatzstrom_erfasst"]').check();
      await submit.click();
      await compare.waitFor();
      await form.locator('[name="anschaffung_eur"]').fill('0');
      await submit.click();
      assert.equal(await compare.isVisible(), false);
      await form.locator('[name="anschaffung_eur"]').fill('100');
      await submit.click();
      await compare.getByRole('link').click();
      await page.waitForURL(url => url.pathname === '/guide/waesche-trocknen-wohnung.html' && url.hash === '#eb-models');
      assert.equal(await page.locator('#eb-models .dc-card').count(), 6);
    }
  }
  if (item.guide.endsWith('#fenstersauger-belege')) {
    await page.getByRole('link', {name:'Fenstersauger-Modelle und Lieferumfang vergleichen'}).click();
    await page.waitForURL(url => url.hash === '#modelle-fenstersauger');
    await page.getByRole('heading', {name:'Fenstersauger: Modelle und Kaufgrenzen'}).waitFor();
    const modelCards = page.locator('[data-product-card][data-category="fenstersauger"]');
    const targets = await modelCards.locator('a[rel~="sponsored"]').evaluateAll(links => links.map(link => link.href));
    assert.equal(await modelCards.count(), 4);
    assert.equal(targets.length, 4);
    for (const target of targets) {
      const url = new URL(target);
      assert.equal(url.origin, 'https://www.amazon.de');
      assert.ok(url.pathname === '/s' || /^\/dp\/[A-Z0-9]{10}$/.test(url.pathname), `unexpected amazon.de pathname: ${url.pathname}`);
      assert.equal(url.searchParams.get('tag'), 'getecoback-21');
    }
  }
}

async function run() {
  const site = process.env.ECO_MCP_DISCOVERY_SITE || resolve(__dirname, '../site');
  const preview = suppliedBase ? null : spawn('python3', ['-m', 'http.server', base.port, '--bind', base.hostname, '--directory', site], { stdio: 'ignore' });
  let browser;
  try {
    if (preview) {
      let ready = false;
      for (let attempt = 0; attempt < 25 && !ready && preview.exitCode === null; attempt++) {
        // The preview only needs to confirm readiness without streaming the catalog HTML.
        ready = await fetch(probePath('/mcp.html'), {method:'HEAD', signal:AbortSignal.timeout(1000)})
          .then(response => response.ok, () => false);
        if (!ready) await delay(100);
      }
      assert(ready, 'Local static preview did not start');
    }
    browser = await chromium.launch({
      headless: true,
      ...(process.env.ECO_QA_CHROMIUM ? { executablePath: process.env.ECO_QA_CHROMIUM } : {}),
    });
    for (const width of [320, 390]) {
      for (const javaScriptEnabled of [true, false]) {
        const context = await browser.newContext({
          viewport: { width, height: 844 },
          javaScriptEnabled,
          userAgent: 'getecoback-ci/mcp-buyer-discovery',
          extraHTTPHeaders: { 'x-probe': '1', DNT: '1', 'Sec-GPC': '1' },
          serviceWorkers: 'block',
        });
        let catalogueReads = 0;
        let dynamicCatalogueReads = 0;
        await context.route('**/*', route => {
          const request = route.request();
          const url = new URL(request.url());
          if (url.origin !== base.origin || request.method() !== 'GET') return route.abort();
          if (url.pathname === '/assets/mcp-catalogue.json') {
            assert.equal(url.searchParams.has('q'), false, 'The search phrase stays in the browser');
            catalogueReads++;
          } else if (url.pathname.startsWith('/api/')) {
            if (url.pathname === '/api/mcp-tools') dynamicCatalogueReads++;
            return route.abort();
          }
          if (live && (request.isNavigationRequest() || url.pathname === '/assets/mcp-catalogue.json')) {
            return route.continue({ url: probePath(url).href });
          }
          return route.continue();
        });
        const page = await context.newPage();
        assert.equal((await page.goto(probePath('/mcp.html').href)).status(), 200);
        const catalog = page.locator('#mcp-catalog');

        if (javaScriptEnabled) {
          const search = catalog.getByRole('searchbox', { name: 'Aufgabe oder Werkzeugname' });
          const category = catalog.getByRole('combobox', { name: 'Kategorie' });
          await category.waitFor();
          assert.equal(await category.evaluate(element => element.tagName), 'SELECT');
          assert.equal(await catalog.locator('#mcp-categories button').count(), 0);
          await search.waitFor();
          const searchTop = await search.evaluate(element => element.getBoundingClientRect().top);
          assert(searchTop < 844, `Tool search starts below the first mobile viewport at ${width}px (${searchTop})`);

          await search.fill('Wärmepumpentrockner oder Luftentfeuchter: Was kostet eine Ladung Wäsche?');
          const comparison = catalog.locator('#mcp-results .tool').first();
          await comparison.getByText('waesche_trocknungskosten', {exact:true}).waitFor();
          assert.equal(await comparison.getByRole('link', {name:'Ratgeber und Annahmen'}).getAttribute('href'),
            '/waeschetrockner-oder-luftentfeuchter.html#laundry-check');
          const example = new URL(await comparison.getByRole('link', {name:/Beispiel und Schema/}).getAttribute('href'), base);
          assert.equal(example.pathname, '/api/mcp-tools');
          assert.equal(example.searchParams.get('tool'), 'waesche_trocknungskosten');
          assert.equal(example.searchParams.get('view'), 'examples');

          for (const item of cases) {
            await search.fill(item.question);
            const cards = catalog.locator('#mcp-results .tool');
            const result = cards.filter({ has: page.getByText(item.tool, { exact: true }) });
            await result.waitFor();
            assert((await cards.locator('strong').allTextContents()).slice(0, 3).includes(item.tool));
            const distance = await cards.first().evaluate((element, searchInput) =>
              element.getBoundingClientRect().top - document.querySelector(searchInput).getBoundingClientRect().bottom,
            '#mcp-catalog input[type=search]');
            assert(distance >= 0 && distance <= 240, `Results are separated from the search by ${distance}px at ${width}px`);
            await category.selectOption(item.category);
            assert.equal(await result.count(), 1);
            const link = result.getByRole('link', { name: 'Ratgeber und Annahmen' });
            assert.equal(await link.getAttribute('href'), item.guide);
            await link.click();
            await assertGuideVisible(page, item, javaScriptEnabled);
            assert.equal((await page.goto(probePath('/mcp.html').href)).status(), 200);
          }
          assert(catalogueReads >= 1);
        } else {
          assert.equal(await catalog.isVisible(), false);
          assert(await page.locator('a[href="/api/mcp-tools"]').first().isVisible(), 'Static JSON catalogue is discoverable');
          assert(await page.locator('#wasserkocher-fuellsplitt-beispiel').isVisible(), 'Static worked example survives');
          assert.equal(catalogueReads, 0, 'No-script page must not fetch the interactive catalogue');
          for (const item of cases) {
            const target = probePath(item.guide);
            // Two evidence sections can share the same document. Load that
            // document anew so this also checks its HTTP response each time.
            if (new URL(page.url()).pathname === target.pathname) await page.goto('about:blank');
            assert.equal((await page.goto(target.href)).status(), 200);
            await assertGuideVisible(page, item, javaScriptEnabled);
          }
        }
        assert.equal(dynamicCatalogueReads, 0, 'Browser discovery must not request the dynamic catalogue');
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `Horizontal overflow at ${width}px`);
        if (width === 320) {
          const ventilation = {
            guide:'/guide/richtig-lueften-im-winter.html#lueften-vorher-nachher',
            heading:'Hat Lüften Feuchte abgeführt? Vorher und nachher messen',
          };
          await page.setViewportSize({width, height:640});
          assert.equal((await page.goto(probePath(ventilation.guide).href)).status(), 200);
          await assertGuideVisible(page, ventilation, javaScriptEnabled);
          const section = page.locator('#lueften-vorher-nachher');
          assert(await section.getByText(/1,72 g\/m³ weniger Wasser/).isVisible());
          assert(await section.getByText('Immer noch um 65 % trotz Stoßlüften?', {exact:true}).isVisible());
          assert.equal(await section.locator('form').isVisible(), javaScriptEnabled);
        }
        await context.close();
      }
    }
  } finally {
    if (browser) await browser.close();
    if (preview) preview.kill();
  }
  console.log('PASS MCP buyer discovery: 320/390px, German queries, anchored evidence, no-script fallback, GET-only probes');
}

run().catch(error => { console.error(error); process.exitCode = 1; });
