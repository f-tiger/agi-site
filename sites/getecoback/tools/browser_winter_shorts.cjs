// Exercise the built pages without contacting YouTube, analytics or a merchant.
const {chromium} = require(process.env.NODE_PATH ? 'playwright' : '../../../tools/revenue-studio/node_modules/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(process.env.ECO_SITE_DIR || path.join(__dirname, '../site'));
const origin = 'https://getecoback.com';
const pages = ['/', '/guide/luftentfeuchter-ratgeber.html', '/guide/luftentfeuchter-keller.html',
  '/guide/smarte-heizkoerperthermostate-lohnen-sich.html'];
(async () => {
  const browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_PATH});
  try {
    for (const route of pages) {
      const page = await browser.newPage({viewport:{width:390,height:844}});
      const video = [];
      await page.route('**/*', request => {
        const url = new URL(request.request().url());
        if (/youtube|ytimg/.test(url.hostname)) {
          video.push(url.href);
          return request.fulfill({contentType:'text/html',body:'<title>Fixture</title>'});
        }
        if (url.origin !== origin || request.request().method() !== 'GET') return request.abort();
        const file = path.join(root,url.pathname==='/'?'index.html':url.pathname);
        if (!fs.existsSync(file)||!fs.statSync(file).isFile()) return request.fulfill({status:404,body:''});
        const types={'.html':'text/html','.js':'application/javascript','.mjs':'application/javascript','.css':'text/css'};
        return request.fulfill({contentType:types[path.extname(file)]||'application/octet-stream',body:fs.readFileSync(file)});
      });
      await page.goto(origin+route);
      const buttons=page.locator('[data-short]');
      assert.equal(await buttons.count(),route==='/'?2:1);
      assert.deepEqual(video,[]);
      const count=await buttons.count();
      for(let i=0;i<count;i++){
        const button=buttons.first(),id=await button.getAttribute('data-short');
        const frameURL='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1&rel=0';
        await Promise.all([page.waitForRequest(req=>req.url()===frameURL),button.click()]);
        assert.equal(video.at(-1),frameURL);
      }
      assert.equal(video.length,count);
      await page.close();
    }
    console.log('PASS: four mobile pages, five explicit plays, zero pre-click YouTube requests.');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
