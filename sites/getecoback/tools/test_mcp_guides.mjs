import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import worker from '../src/worker.js';

const site = new URL('../site/', import.meta.url);
const cwd = fileURLToPath(new URL('..', import.meta.url));
const corpus = JSON.parse(readFileSync(new URL('mcp-guides.json', site), 'utf8'));
const laundry = '/waeschetrockner-oder-luftentfeuchter.html';
const labelSource = 'https://www.verbraucherzentrale.de/wissen/energie/strom-sparen/beim-kauf-eines-waeschetrockners-an-den-stromverbrauch-denken-37984';
const textOf = result => result.content.map(item => item.text || '').join('\n');

function assetEnv(overrides = new Map()) {
  const requests = [];
  const env = {ASSETS: {fetch: async request => {
    requests.push(request);
    const url = new URL(request.url);
    assert.equal(url.origin, 'https://getecoback.com');
    assert.equal(url.search, '');
    assert.equal(request.redirect, 'manual');
    const custom = overrides.get(url.pathname);
    if (custom) return custom();
    try {
      const body = readFileSync(new URL(url.pathname.slice(1), site), 'utf8');
      return new Response(body, {headers: {'content-type': url.pathname.endsWith('.json') ? 'application/json' : 'text/markdown; charset=utf-8'}});
    } catch { return new Response('missing', {status: 404}); }
  }}};
  return {env, requests};
}

async function call(name, args, env, compact = false) {
  const response = await worker.fetch(new Request('https://getecoback.com/mcp/v1' + (compact ? '?profile=compact&__probe=1' : ''), {
    method: 'POST', headers: {'content-type': 'application/json', 'user-agent': 'getecoback-ci'},
    body: JSON.stringify({jsonrpc: '2.0', id: 1, method: 'tools/call', params: {name, arguments: args}}),
  }), env, {});
  assert.equal(response.status, 200);
  const payload = await response.json();
  assert.equal(payload.error, undefined);
  return payload.result;
}

test('Tineco S7 advice finds the same canonical guide and separate primary evidence', async ()=>{
  const route = '/guide/saugwischer-kaufberatung.html';
  const {env}=assetEnv();
  for (const [frage,title] of [
    ['Tineco S7','Tineco S7 FlashDry oder S7 Pro?'],
    ['Tineco FLOOR ONE S7 FlashDry','Tineco FLOOR ONE S7 FlashDry: Boden, Pflege und Kaufprüfung'],
  ]) {
    const hits=textOf(await call('ratgeber_suche',{frage,sprache:'de',max:1},env));
    assert(hits.includes('- '+title+'\n  https://getecoback.com'+route),hits);
  }
  const result=await call('ratgeber_lesen',{pfad:route},env);
  const text=textOf(result);
  assert(text.includes('Zentrifugaltrocknung'));
  assert(text.includes('https://de.tineco.com/support/detail/floor-one-s7-pro/'));
  assert(!text.includes('getecoback-21'));
});

test('The infrared annual-cost guide distinguishes household meter data from certificate values', async ()=>{
  const pfad='/guide/infrarotheizung-ratgeber.html';
  const {env}=assetEnv();
  const frage='Infrarotheizung als einzige Heizung: Stromkosten pro Jahr aus dem Energieausweis?';
  const hits=textOf(await call('ratgeber_suche',{frage,sprache:'de',max:1},env));
  assert(hits.includes('Jahreskosten prüfen\n  https://getecoback.com'+pfad));
  const content=textOf(await call('ratgeber_lesen',{pfad},env));
  for(const evidence of ['Gebäudenutzfläche','4.000 kWh','1.400 €','1.520 €','www.gesetze-im-internet.de/geg/__85.html',
    'Verbraucherzentrale zum Energieausweis','den Grundpreis eines bestehenden Haushaltsstromvertrags']) {
    assert(content.toLowerCase().includes(evidence.toLowerCase()),evidence);
  }
  assert(!content.includes('getecoback-21'));
});

test('the infrared room watt question has a readable full and compact calculation section', async () => {
  const page = '/guide/infrarotheizung-watt-rechner.html';
  const section = 'https://getecoback.com'+page+'#watt-rechner-raumgroesse-und-daemmung-eingeben';
  const {env}=assetEnv();
  const frage='Wie viel Watt Infrarotheizung brauche ich für 18 m² im Altbau?';
  const hits=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(hits).includes('Abschnitt: '+section));
  const full=await call('ratgeber_lesen',{pfad:section},env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:section}},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  const text=textOf(full);
  assert(text.startsWith('Quelle: '+section+'\n'));
  for(const fact of ['18 m²','1.800 W','0,54 €','Verbraucherzentrale']) assert(text.includes(fact),fact);
  assert(text.includes('https://getecoback.com/guide/heizkosten-vergleich-rechner.html#heizluefter-oder-infrarot'));
  assert(text.includes('https://getecoback.com/guide/infrarotheizung-thermostat.html#belastbarkeit-die-zahl-auf-dem-thermostat'));
  assert(!text.includes('getecoback-21'));
});

test('infrared thermostat fit reads manufacturer evidence and leaves the choice conditional', async () => {
  const page = '/guide/infrarotheizung-thermostat.html';
  const section = 'https://getecoback.com'+page+'#belastbarkeit-die-zahl-auf-dem-thermostat';
  const {env}=assetEnv();
  const frage='Passt das Steckdosenthermostat W2022 zur Heidenfeld HP100-1?';
  const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(search).includes('Abschnitt: '+section));
  const full=await call('ratgeber_lesen',{pfad:section},env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:section}},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  const text=textOf(full);
  assert(text.startsWith('Quelle: '+section+'\n'));
  for(const fact of ['IH100','Standby','HP100-1','W2022','1.500 W','10 A','110–220 V',
    'PR0032163-Heidenfeld-Infrarot-Heizstrahler-IH100-Bedienungsanleitung.pdf#page=14',
    'Heidenfeld-HF-HP100-1-Bedienungsanleitung.pdf#page=17']) assert(text.includes(fact),fact);
  assert(!text.includes('getecoback-21'));
});

test('Trotec TTK 75 ECO offer and exact technical facts remain separate in both MCP profiles',async()=>{
  const {env}=assetEnv();
  const guide='https://getecoback.com/guide/trotec-luftentfeuchter-test.html';
  const exact=guide+'#ttk75-angebot';
  for(const frage of ['Trotec TTK 75 ECO kaufen','1120001110 Preis','TTK75ECO Artikelnummer']){
    const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert.ok(textOf(search).includes('Abschnitt: '+exact),frage);
    const finder=await call('ecoback_werkzeug_finden',{frage},env,true);
    assert.equal(finder.structuredContent.guides?.[0]?.guide_url,exact,frage);
  }
  const full=await call('ratgeber_lesen',{pfad:exact},env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:exact}},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  for(const fact of ['1120001110','1120001003','Warte mit dem Kauf','#ttk75-pruefpunkt','ttk-75-eco.html'])
    assert.ok(textOf(full).includes(fact),fact);
  assert.doesNotMatch(textOf(full),/getecoback-21|https:\/\/www\.amazon\.de/);
  for(const frage of ['TTK 75 E kaufen','TTK 75 ECO Plus Preis','TTK 75 ECO Plus 1120001110 kaufen','TTK 75 ECO Ersatzfilter kaufen',
    'TTK 75 ECO Ersatzkondensatschlauch kaufen', 'Wo kann ich eine Kondensatpumpe für meinen Trotec TTK 75 ECO kaufen?',
    'Wo kann ich einen Wassertank für TTK 75 ECO bestellen?', 'TTK 75 ECO oder 75 E kaufen?' ,'TTK 75 ECO kaufen für kalten Keller']){
    const finder=await call('ecoback_werkzeug_finden',{frage},env,true);
    assert.notEqual(finder.structuredContent.guides?.[0]?.guide_url,exact,frage);
  }
});

test('Comfee drain hose dimensions are findable and cited in both MCP profiles', async () => {
  const {env}=assetEnv();
  const exact='https://getecoback.com/guide/luftentfeuchter-zieht-kein-wasser.html#comfee-20den7-ablaufschlauch';
  for (const frage of ['Ist der Ablaufschlauch beim MDDF-20DEN7-WF im Lieferumfang?',
    'Welcher Kondensatschlauch passt zu Artikel 10000651?', '4048164103485 Schlauchdurchmesser']) {
    const hit=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert.ok(textOf(hit).includes('Abschnitt: '+exact),frage);
    const finder=await call('ecoback_werkzeug_finden',{frage},env,true);
    assert.equal(finder.structuredContent.guides?.[0]?.guide_url,exact,frage);
  }
  const args={pfad:exact};
  const full=await call('ratgeber_lesen',args,env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:args},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  for (const fact of ['13,5 mm Innendurchmesser','nicht im Lieferumfang','4048164103010','4048164103485',
    'unterhalb des Geräteauslasses','nutze den Tank','comfee-MDDF-20DEN7-user-manual.pdf#page=19',
    'Benutzerhandbuch-MDDF-20DEN7-WF.pdf#page=19']) assert.ok(textOf(full).includes(fact),fact);
  assert.doesNotMatch(textOf(full),/amazon\.de|getecoback-21/);
  for (const frage of ['MDDF-16DEN7-WF Ablaufschlauch','MDDF-20DEN7-WFI Schlauch','MDDF-20DEN7-WF Pro Schlauch',
    'MDDF-20DEN7-WF mit MDDF-16DEN7-WF vergleichen, Ablaufschlauch?', 'MDDF-20DEN7-WF Ablaufschlauch bergauf mit Pumpe?']) {
    const finder=await call('ecoback_werkzeug_finden',{frage},env,true);
    assert.notEqual(finder.structuredContent.guides?.[0]?.guide_url,exact,frage);
  }
});

test('Bosch WTH83V03 drain evidence distinguishes the box from optional WTZ1110', async () => {
  const origin='https://getecoback.com';
  const exact=origin+'/produkte.html#bosch-wth83v03-kondensatablauf';
  const {env}=assetEnv();
  const frage='Kann ich beim Bosch WTH83V03 das Kondenswasser mit WTZ1110 direkt ableiten?';
  const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(search).includes('Abschnitt: '+exact));
  const full=await call('ratgeber_lesen',{pfad:exact},env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:exact}},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  const answer=textOf(full);
  for(const fact of ['Kondenswasserbehälter','WTZ1110','E-Nr.',
    '9001752575_A.pdf#page=13','9001752575_A.pdf#page=24','WTH83V03-01','#produkt-bosch-wth83v03'])
    assert(answer.includes(fact),fact);
  assert(!answer.includes('getecoback-21'));

  const tool='bosch_wth83v03_ablaufschlauch_nein_bezug';
  const reviewed={wth83v03_bestaetigt:true,haendler_nennt_zusatzschlauch:'offen',anschluss_modellanleitung:'belegt',ziel_ohne_tank:true};
  const known=await call(tool,reviewed,env);
  assert.equal(known.structuredContent.originalpaket_schlauch,'nicht_aufgefuehrt');
  assert.equal(known.structuredContent.kaufbedingung_abgedeckt,false);
  assert(known.structuredContent.grenze.includes('WTZ1110'));
  assert(known.structuredContent.grenze.includes(exact));
  const unknown=await call(tool,{...reviewed,wth83v03_bestaetigt:false},env);
  assert.equal(unknown.structuredContent.originalpaket_schlauch,'offen');
  assert(!unknown.structuredContent.grenze.includes('WTZ1110'));
});

test('Bosch WQG235D00 filter care links official instructions and keeps the two-model comparison distinct', async () => {
  const origin='https://getecoback.com';
  const exact=origin+'/produkte.html#bosch-wqg235d00-filterpflege';
  const compare=origin+'/produkte.html#entscheidung-waeschetrockner';
  const {env}=assetEnv();
  for(const [frage,target] of [
    ['Muss ich beim Bosch WQG235D00 das Flusensieb reinigen, obwohl der Kondensator selbstreinigend ist?',exact],
    ['Bosch WQG235D00 oder WQG241001: Welchen Kondensator muss ich reinigen?',compare],
  ]){
    const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert(textOf(search).includes('Abschnitt: '+target),frage);
    const full=await call('ratgeber_lesen',{pfad:target},env);
    const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:target}},env,true);
    assert.equal(full.isError,false);
    assert.deepEqual(full,compact);
    const evidence=textOf(full);
    for(const fact of (target===exact?['Wärmetauscher','Flusensieb','Programmende','9001984679_B.pdf#page=15','9001984679_B.pdf#page=23']
      :['WQG235D00','WQG241001'])) assert(evidence.includes(fact),fact);
    assert(!evidence.includes('getecoback-21'));
  }
  const tool='bosch_wqg235d00_kondensatorpflege_zahl_inventur';
  const args={wqg235d00:true,pflegevorgaenge:6,kondensatorvorgaenge:1,restmodell_abgeglichen:2};
  const checked=await call(tool,args,env);
  assert.equal(checked.structuredContent.andere_pflegevorgaenge_offen,3);
  assert(checked.structuredContent.grenze.includes(exact));
  const unknown=await call(tool,{...args,wqg235d00:false},env);
  assert.equal(unknown.structuredContent.andere_pflegevorgaenge_offen,null);
  assert(!unknown.structuredContent.grenze.includes(exact));
});

test('German balcony threshold moisture finds the exact readable evidence in both profiles', async () => {
  const url='https://getecoback.com/guide/fenster-beschlagen-innen.html#balkontuer-schwelle-kondenswasser';
  const {env}=assetEnv();
  const search=await call('ratgeber_suche',{frage:'Wasser auf der Aluschwelle innen an der Balkontür, ist das Kondenswasser oder kommt Regen rein?',sprache:'de',max:1},env);
  assert(textOf(search).includes('Abschnitt: '+url));
  const args={pfad:url};
  const full=await call('ratgeber_lesen',args,env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:args},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  const text=textOf(full);
  assert(text.startsWith('Quelle: '+url+'\n'));
  for(const value of ['10,2 °C','Kontaktfühler','nach Regen','Scheibentemperatur','Hausverwaltung',
    'heizen-und-lueften-so-gehts-richtig-10426','2210275595.html'])
    assert(text.includes(value),value);
  assert(!text.includes('getecoback-21'));
});

test('labelled sections can be read at the exact guide anchors in both profiles', async () => {
  const {env} = assetEnv();
  const routes = [
    ['/guide/heizdecke-stromverbrauch.html#waerme-rechner', '110 W'],
    ['/guide/thermovorhang-ratgeber.html#thermovorhang-bahnenbedarf', '210 cm'],
    ['/guide/luftentfeuchter-keller.html#ablauf-vor-kauf', 'Schlauchanschluss allein'],
    ['/ersatzfilter.html#beurer-lr401', '69309'],
  ];
  for (const [path, evidence] of routes) {
    const pfad = 'https://getecoback.com' + path;
    const full = await call('ratgeber_lesen', {pfad}, env);
    const compact = await call('ecoback_werkzeug_ausfuehren', {
      name: 'ratgeber_lesen', eingaben: {pfad},
    }, env, true);
    assert.equal(full.isError, false, pfad);
    assert.deepEqual(compact, full, pfad);
    assert.ok(textOf(full).startsWith('Quelle: ' + pfad + '\n'), pfad);
    assert.ok(textOf(full).includes(evidence), pfad);
  }
});

test('Bosch II [+M] E03 finds and reads the exact calibration answer in both profiles', async () => {
  const {env} = assetEnv();
  const pfad = 'https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html#bosch-ii-m-e03';
  const frage = 'Mein Bosch Heizkörper-Thermostat II [+M] zeigt E03. Brauche ich einen Danfoss RAV Adapter?';
  const hits = await call('ratgeber_suche', {frage, sprache:'de', max:1}, env);
  assert.ok(textOf(hits).includes('Abschnitt: ' + pfad), textOf(hits));
  const full = await call('ratgeber_lesen', {pfad}, env);
  const compact = await call('ecoback_werkzeug_ausfuehren', {
    name:'ratgeber_lesen', eingaben:{pfad},
  }, env, true);
  assert.equal(full.isError, false);
  assert.deepEqual(compact, full);
  const answer = textOf(full);
  assert.ok(answer.startsWith('Quelle: ' + pfad + '\n'));
  for (const fact of ['8750002861','Ventilstift klemmt','runde Taste','RA und RAVL liegen bei',
    'bei eindeutig bestätigtem Danfoss RAV','8750002600','warte mit der Bestellung',
    '8-750-002-924_BTH-RAD_OM_11L.pdf','Druckseiten 47–48']) assert.ok(answer.includes(fact), fact);
  assert.doesNotMatch(answer, /amazon[.]de\/|getecoback-21/);
});

test('German Core 300S box contents and replacement filters are distinct readable answers', async () => {
  const {env}=assetEnv();
  for (const [frage,path,answer] of [
    ['Ist beim Kauf des Levoit Core 300S ein Standardfilter enthalten?',
     '/guide/luftreiniger-ratgeber.html#levoit-core-300s-lieferumfang','vorinstallierter Standardfilter'],
    ['Ist beim Core 300S ohne Pro im Set mit Ersatzfilter schon ein Filter im Gerät vorinstalliert?',
     '/guide/luftreiniger-ratgeber.html#levoit-core-300s-lieferumfang','vorinstallierter Standardfilter'],
    ['Welcher Standardfilter passt zu meinem Levoit Core 300S ohne Pro?',
     '/ersatzfilter.html#levoit-core-300s','Standardfilter'],
    ['Ich bestelle für meinen Levoit Core 300S den Ersatzfilter. Ist in der Packung nur ein Filter enthalten?',
     '/ersatzfilter.html#levoit-core-300s','Prüfe die Stückzahl der gewählten Ersatzfilter-Packung beim Verkäufer.'],
    ['Wie viele Filter sind in der Packung des Standardfilters für meinen Core 300S?',
     '/ersatzfilter.html#levoit-core-300s','Prüfe die Stückzahl der gewählten Ersatzfilter-Packung beim Verkäufer.'],
  ]) {
    const target='https://getecoback.com'+path;
    const hit=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert.ok(textOf(hit).includes('Abschnitt: '+target),frage);
    const full=await call('ratgeber_lesen',{pfad:target},env);
    const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:target}},env,true);
    assert.equal(full.isError,false);
    assert.deepEqual(full,compact);
    assert.ok(textOf(full).includes(answer),frage);
    assert.doesNotMatch(textOf(full),/getecoback-21/);
  }
  for (const frage of ['Ist bei beiden Levoit Core 300S und 400S derselbe Standardfilter enthalten?',
                       'Welcher Standardfilter passt zum Core 300S oder 400S?',
                       'Ist beim Levoit Core 300S Pro ein Standardfilter enthalten?']) {
    const hit=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert.doesNotMatch(textOf(hit),/#(?:levoit-core-300s-lieferumfang|levoit-core-300s)\b/,frage);
  }
});

test('German air device choice finds the source and reads the same exact section in both profiles', async () => {
  const path = '/guide/luftentfeuchter-oder-luftreiniger.html';
  const section = 'https://getecoback.com'+path+'#der-unterschied-in-einem-satz';
  const {env}=assetEnv();
  for (const frage of ['Luftreiniger oder Luftentfeuchter bei Schimmel an der Schlafzimmerwand?',
                       'Brauche ich bei Hausstaub und nassen Fenstern einen Luftreiniger oder Luftentfeuchter?']) {
    const result=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert.equal(result.isError,false);
    assert.ok(textOf(result).includes('Abschnitt: '+section),frage);
  }
  const full=await call('ratgeber_lesen',{pfad:section},env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:section}},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  for (const phrase of ['Warte mit dem Gerätekauf', 'Feuchtequelle', 'Schwebpartikel', 'was-tun-bei-schimmel-in-meiner-wohnung']) {
    assert.ok(textOf(full).includes(phrase),phrase);
  }
  assert.doesNotMatch(textOf(full),/getecoback-21|amazon\.de\//);
});

test('the committed MCP corpus is derived from current public canonical pages and built mirrors', () => {
  const py = spawnSync('python3', ['-c', "import json,sys;sys.path.insert(0,'tools');from build_mcp_guides import collect_guides;print(json.dumps(collect_guides()))"], {cwd, encoding: 'utf8', timeout: 15000});
  assert.equal(py.status, 0, py.stderr);
  assert.deepEqual(corpus, JSON.parse(py.stdout));
  assert.ok(corpus.length > 100);
  assert.ok(corpus.some(entry => entry.u === laundry));
  assert.ok(!corpus.some(entry => /(?:account|members|auth|balkonspeicher|balkonkraftwerk-(?:speicher-nachruesten|lohnt-sich-rechner|mieter-recht|oesterreich|ohne-bohren|standort-check))/.test(entry.u)));
  const entry = corpus.find(entry => entry.u === '/guide/waesche-trocknen-wohnung.html');
  assert.ok(entry.d.startsWith('Wäsche in der Wohnung trocknen:'));
  assert.ok(!/Saugroboter|PortaSplit|Nassreiniger/.test(entry.d));
});

test('the corpus builder excludes noindex pages, private routes and canonical aliases even with mirrors', () => {
  const code = `import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,'tools')
import build_search
from build_mcp_guides import collect_guides
with tempfile.TemporaryDirectory() as directory:
 build_search.SITE=Path(directory)
 for route,canonical,robots in [('/guide/public.html','/guide/public.html',''),('/guide/hidden.html','/guide/hidden.html','<meta name="robots" content="follow, NOINDEX">'),('/guide/alias.html','/guide/public.html',''),('/auth/private.html','/auth/private.html','')]:
  page=Path(directory)/route.lstrip('/');page.parent.mkdir(parents=True,exist_ok=True)
  page.write_text('<html lang="de"><head><title>Fixture</title><meta name="description" content="Fixture"><link rel="canonical" href="https://getecoback.com'+canonical+'">'+robots+'</head><main>Public fixture</main></html>')
  page.with_suffix('.md').write_text('# Fixture\\n\\nCanonical (HTML, zitierfähig): https://getecoback.com'+route+'\\n\\nPublic fixture\\n')
 print(json.dumps([entry['u'] for entry in collect_guides()]))`;
  const py = spawnSync('python3', ['-c', code], {cwd, encoding: 'utf8', timeout: 15000});
  assert.equal(py.status, 0, py.stderr);
  assert.deepEqual(JSON.parse(py.stdout), ['/guide/public.html']);
});

test('laundry search stays on task and every search result can be read through the same published corpus', async () => {
  const {env} = assetEnv();
  for (const frage of ['Wäsche trocknen Wohnung Stromkosten', 'waesche trocknen wohnung stromkosten', 'Trockner oder Luftentfeuchter Kosten']) {
    const result = await call('ratgeber_suche', {frage, sprache: 'de', max: 3}, env);
    assert.equal(result.isError, false);
    const text = textOf(result);
    const paths = [...text.matchAll(/https:\/\/getecoback\.com(\/[a-z0-9/-]+\.html)/g)].map(match => match[1]);
    assert.ok(paths.includes(laundry), frage);
    assert.ok(!paths.some(path => /klimaanlage-mietwohnung|fenster-zugluft/.test(path)), frage);
    for (const path of paths) assert.equal((await call('ratgeber_lesen', {pfad: path}, env)).isError, false, path);
  }
});

test('German laundry cost search reads the exact per-load comparison in both MCP profiles', async () => {
  const {env} = assetEnv();
  const pfad = 'https://getecoback.com' + laundry + '#laundry-check';
  const frage = 'Wäschetrockner oder Luftentfeuchter – was kostet das Trocknen pro Ladung?';
  const found = await call('ratgeber_suche', {frage, sprache:'de', max:1}, env);
  assert.ok(textOf(found).includes('Abschnitt: ' + pfad), textOf(found));
  const full = await call('ratgeber_lesen', {pfad}, env);
  const compact = await call('ecoback_werkzeug_ausfuehren', {
    name:'ratgeber_lesen', eingaben:{pfad},
  }, env, true);
  assert.equal(full.isError, false);
  assert.deepEqual(compact, full);
  const evidence = textOf(full);
  assert.ok(evidence.startsWith('Quelle: ' + pfad + '\n'));
  for (const value of ['kWh beider vollständigen Durchgänge', 'gewünschte Endtrockenheit',
    'Läuft dein Entfeuchter ohnehin?', 'zwei gleich lange Zeitfenster', 'Wäscheanteil offen',
    '0,70 €', 'Raumheizung und Lüftungswärme fehlen','strom-sparen-im-haushalt-einfache-tipps-10734'])
    assert.ok(evidence.includes(value), value);
  assert.doesNotMatch(evidence, /## Eine Ladung fair vergleichen|gemessenen Kosten fürs Wäschetrocknen|amazon[.]de\/|getecoback-21/);
});

test('Siemens filter guide search names the only verified E-Nr pair and an unknown fallback', async () => {
  const {env} = assetEnv();
  const path='/produkte.html';
  const matching=await call('ratgeber_suche',{frage:'Welcher Wasserfilter für TE653501DE?',sprache:'de',max:1},env);
  assert.equal(matching.isError,false);
  const lines=textOf(matching).split('\n');
  assert.match(lines[1],/BRITA Intenza.*Siemens/);
  assert.equal(lines[2].trim(),'https://getecoback.com'+path);
  assert.match(lines[3],/17008835 \(1 Stück\).*17008836 \(3 Stück\).*TE653501DE\/13 und TE654509DE\/12.*Fehlt die Endung/);
  const reading=await call('ratgeber_lesen',{pfad:path},env);
  assert.equal(reading.isError,false);
  assert.match(textOf(reading),/https:\/\/getecoback\.com\/produkte\.md/);
});

test('offline thermostat guide search keeps both manufacturer citations readable', async () => {
  const {env} = assetEnv();
  const path='/guide/smarte-heizkoerperthermostate-lohnen-sich.html';
  const search=await call('ratgeber_suche',{frage:'FRITZ! 302 bei Internetausfall',sprache:'de',max:1},env);
  assert.equal(search.isError,false);
  const lines=textOf(search).split('\n');
  assert.match(lines[1],/Thermostat funktioniert ohne Internet oder Zentrale/);
  assert.equal(lines[2].trim(),'https://getecoback.com'+path);
  const reading=await call('ratgeber_lesen',{pfad:path},env);
  assert.equal(reading.isError,false);
  assert.match(textOf(reading),/V001_BTH-RAD_OM_11L_20240819\.pdf/);
  assert.match(textOf(reading),/3523_Verhalten-des-FRITZ-Heizkorperreglers/);
});

test('cooling sale guide search names the same seller and the 30-day reference', async () => {
  const {env} = assetEnv();
  const path='/guide/klimaanlage-wann-kaufen.html';
  const matching=await call('ratgeber_suche',{frage:'Black Friday Klimaanlage',sprache:'de',max:1},env);
  assert.equal(matching.isError,false);
  const lines=textOf(matching).split('\n');
  assert.match(lines[1],/Black Friday.*30-Tage-Preis/);
  assert.equal(lines[2].trim(),'https://getecoback.com'+path);
  assert.match(lines[3],/desselben Händlers/);
  const reading=await call('ratgeber_lesen',{pfad:path},env);
  assert.equal(reading.isError,false);
  assert.match(textOf(reading),/gesetze-im-internet\.de\/pangv_2022\/__11\.html/);
});

test('passive absorber search and reader explain what the package weight means', async () => {
  const {env} = assetEnv();
  const path='/guide/luftentfeuchter-granulat-oder-elektrisch.html';
  const result=await call('ratgeber_suche',{frage:'Reicht eine Granulatbox zum Wäschetrocknen?',sprache:'de',max:1},env);
  assert.equal(result.isError,false);
  const lines=textOf(result).split('\n');
  assert.equal(lines[1],'- Reicht eine Granulatbox zum Wäschetrocknen?');
  assert.equal(lines[2].trim(),'https://getecoback.com'+path);
  const reading=await call('ratgeber_lesen',{pfad:path},env);
  assert.equal(reading.isError,false);
  assert.match(textOf(reading),/behalte deinen vorhandenen Ständer/);
  assert.match(textOf(reading),/pattex-aero-360-neutral-tabs-nachfllpack/);
});

test('blind-side condensation search and reader preserve the measurement limits and source', async () => {
  const {env} = assetEnv();
  const path='/guide/luftfeuchtigkeit-richtig-messen.html';
  const result=await call('ratgeber_suche', {
    frage:'Warum ist mein Fenster hinter dem Plissee nass, obwohl das Hygrometer 50 % zeigt?',
    sprache:'de', max:1,
  }, env);
  assert.equal(result.isError,false);
  const lines=textOf(result).split('\n');
  assert.equal(lines[1],'- Fenster hinter dem Plissee nass trotz 50 Prozent Luftfeuchte?');
  assert.equal(lines[2].trim(),'https://getecoback.com'+path);
  assert.match(lines[3],/9,3 °C.*Ohne verlässlichen Glaswert/);
  const reading=await call('ratgeber_lesen',{pfad:path},env);
  assert.equal(reading.isError,false);
  const answer=textOf(reading);
  assert.match(answer,/Ohne verlässliche Scheibentemperatur bleibt der Vergleich offen/);
  assert.match(answer,/heizen-und-lueften-so-gehts-richtig-10426/);
});

test('Bosch stacking kit search leads with the answer and the readable catalog excerpt contains its primary references', async () => {
  const {env} = assetEnv();
  const frage = 'WTZ27400 oder WTZ27410: Welcher Verbindungssatz für den Bosch WQG241001 hat einen Auszug?';
  const matching = await call('ratgeber_suche', {frage, sprache:'de', max:1}, env);
  const lines = textOf(matching).split('\n');
  assert.equal(matching.isError, false);
  assert.equal(lines[1], '- Bosch WQG241001: WTZ27400 oder WTZ27410?');
  assert.equal(lines[2].trim(), 'https://getecoback.com/produkte.html');
  const reading = await call('ratgeber_lesen', {pfad:lines[2].trim()}, env);
  assert.equal(reading.isError, false);
  const answer = textOf(reading);
  const excerpt = answer.split('[Auszug beendet.]')[0];
  for (const phrase of ['WTZ27400 hat eine ausziehbare Ablage', 'WTZ27410 ist der Rahmen ohne Auszug',
    'über 55 cm', 'warte mit der Bestellung', 'https://getecoback.com/produkte.html#waeschesaeule-zubehoer']) {
    assert.ok(excerpt.includes(phrase), phrase);
  }
  for (const source of ['https://www.bosch-home.com/de/de/product/WTZ27400',
    'https://www.bosch-home.com/de/de/product/WTZ27410', 'https://media3.bosch-home.com/Documents/9001984634_A.pdf']) {
    assert.ok(answer.includes(source), source);
  }
  assert.doesNotMatch(answer, /amazon\.de\/|[?&]tag=/i);
});

const focusedLookups = [
  {
    path:'/guide/akku-heizluefter.html', section:'auto-12v-steckdose',
    expectedTitle:'Passt ein 12-V-Heizlüfter an die Steckdose im Auto?',
    queries:['Heizlüfter 12V Auto','Auto Heizlüfter 12 V 150 Watt'],
    evidence:['12,5 A','120 W','höchstens 180 W','warte mit dem Kauf','OCORSFO2505de-1_online.pdf'],
  },
  {
    path:'/guide/klimaanlage-mit-heizfunktion.html', section:'heizkosten-klimaanlage-gas',
    expectedTitle:'Wann kostet Heizen mit Klimaanlage weniger als Gas?',
    queries:['Ist Heizen mit Klimaanlage günstiger als Gas?', 'Welchen COP brauche ich bei 30 Cent Strom und 12 Cent Gas?'],
    evidence:['13,33 ct/kWh Nutzwärme','Fehlen Werte, bleibt der Vergleich offen','90 % Nutzungsgrad',
      'https://www.umweltbundesamt.de/themen/klima-energie/erneuerbare-energien/umgebungswaerme-waermepumpen'],
  },
  {
    path:'/guide/fensterabdichtung-selber-bauen.html', section:'abluft-ausschnitt-pruefen',
    expectedTitle:'Abluftplatte: Ausschnitt und freien Rand prüfen',
    queries:['Fensterplatte für mobile Klimaanlage: Welcher Randabstand bleibt um den runden Ausschnitt?', 'Abluftplatte: kleinster Randabstand um das Loch'],
    evidence:['50 mm frei','warte mit dem Zuschnitt','https://de.trotec.com/shop/abluftschlauchadapter-fensteradapter-fensterduese-mobile-klimageraete.html',
      'https://www.alles-aus-plexiglas.de/Produktideen/Klimaanlage-Fensterabdichtung/'],
  },
  {
    path:'/guide/klarstein-kraftwerk-smart-12k-test.html', section:'kraftwerk-10034664-lieferumfang',
    expectedTitle:'Klarstein Kraftwerk Smart 12K: Was ist bei 10034664 dabei?',
    queries:["Was gehört beim Klarstein Kraftwerk Smart 12K zum Lieferumfang, brauche ich eine zusätzliche Fensterabdichtung?", "Klarstein Kraftwerk Smart 12K 10034664"],
    evidence:['Fensterabdichtungsset für Kippfenster','Abluftschlauch mit Anschlussstücken','10034665','10040189','warte mit der Bestellung','https://www.klarstein.de/kraftwerk-smart-12000-btu-mobile-klimaanlage-weiss-p-10034664.html'],
  },
  {
    path:'/guide/heizkosten-vergleich-rechner.html', section:'heizluefter-oder-infrarot',
    expectedTitle:'Heizlüfter oder Infrarotheizung für kurze Einsätze?',
    queries:["Heizlüfter oder Infrarotheizung", "Was ist billiger: Heizlüfter 2000 W für 15 Minuten oder Infrarotpanel 600 W für eine Stunde?", "Was kostet Heizlüfter oder Infrarotheizung am Schreibtisch?"],
    evidence:['0,50 kWh','17,5 Cent','0,60 kWh','21 Cent','50 Minuten', 'https://www.umweltbundesamt.de/umwelttipps-fuer-den-alltag/richtiges-heizen-schuetzt-das-klima-den-geldbeutel'],
  },
  {
    path:'/guide/duschen-kosten-rechner.html', section:'durchlauferhitzer-mindestdurchfluss',
    expectedTitle:'Passt eine Sparbrause zu meinem Durchlauferhitzer?',
    queries:['Funktioniert ein Sparduschkopf an meinem hydraulischen Durchlauferhitzer?'],
    evidence:['am selben Bezugspunkt','8 l/min','6 l/min','Behalte die vorhandene Brause',
      'https://www.stiebel-eltron.com/static/ste/docportal/manual/DM0000018436-fjw.pdf'],
  },
  {
    path:'/guide/lichterkette-stromkosten.html', section:'zeitschaltuhr-strombilanz',
    expectedTitle:'Weihnachtsbeleuchtung: Spart eine Zeitschaltuhr Strom?',
    queries:['Lohnt sich eine Zeitschaltuhr für Weihnachtsbeleuchtung?',
    'Was kostet eine LED-Lichterkette pro Stunde, Tag und Weihnachtszeit?',
    'Adventbeleuchtung Stromkosten', 'Adventsbeleuchtung Stromkosten',
    'Baumbeleuchtung Stromkosten', 'Weihnachtsbeleuchtung Stromkosten',],
    evidence:['Timer','Stromkosten','Verbraucherzentrale'],
  },
  {
    path:'/guide/luftentfeuchter-ratgeber.html', section:'modell-bosch-d4000-eu',
    expectedTitle:'Bosch Dry 4000: deutsche Modellnummer prüfen',
    queries:['Bosch Dry 4000','D4000-EU','7733703558','4069143047774',
      'Ist 7733703558 die deutsche Ausführung des Bosch Dry 4000?',
      'Wie groß ist der Wassertank beim Bosch Dry 4000 D4000-EU?',
      'Ist beim Bosch Dry 4000 ein Ablaufschlauch im Lieferumfang?'],
    evidence:['D4000-EU','7733703558','https://www.bosch-homecomfort.com/web-etk/de/bosch/de/de/product/7733703558'],
  },
  {
    path:'/geraete-austausch-rechner.html', section:'geschirrspueler-handabwasch',
    queries:['Ist Geschirrspüler oder Handabwasch billiger, wenn die Maschine 10 Liter braucht und ich von Hand 20 Liter brauche?',
      'Was kostet Abwaschen per Hand im Vergleich zum Geschirrspüler, mit warmem Wasser?'],
    evidence:['0,350 € für die Maschine','0,309 € von Hand','22,6 Litern Handspülwasser',
      'vergleichbares Spülergebnis','geschirrspueler-im-eco-programm-wasser-strom-sparen'],
  },
  {
    path: '/guide/delonghi-pac-n90-test.html', section: 'testlage',
    queries: ['DeLonghi PAC N90 ECO Silent', 'PACN90 ECO Silent', '8004399512351', 'EAN 8004399512351'],
  },
  {
    path: '/guide/midea-portasplit-ausverkauft-alternativen.html', section: 'fensterfalz',
    queries: ['Midea PortaSplit Original', 'Midea Porta Split Original', 'Midea Porta-Split Original',
      '4048164116478', 'EAN 4048164116478'],
  },
  {
    path: '/guide/klimaanlage-fenster-einbruchschutz.html', section: 'fenster-verschluss-pruefen',
    queries: ['Kann ich das Kippfenster mit der PortaSplit beim Verlassen der Wohnung verriegeln?',
      'PortaSplit Fenster abschließen und Wohnung verlassen',
      'Klimaanlage Kippfenster nachts geschlossen sicher verriegeln',
      'Lässt sich mein Fenster mit der Leitung der PortaSplit noch richtig schließen?',
      'Kann ich die Wohnung verlassen, wenn das Fenster für die Klimaanlage gekippt bleibt?'],
    evidence: ['Ein gekipptes Fenster gilt als offen.', 'den Kauf zurückstellen',
      'www.k-einbruch.de/sicherheitstipps/verhaltenstipps', 'transkript-portasplit-fensterabdichtung1'],
  },
  {
    path: '/guide/klimaanlage-40-qm.html', section: 'portasplit-40-qm',
    queries: ['Klimaanlage 40 m²','Klimaanlage offenes Wohnzimmer 40 qm','Midea PortaSplit für 40 qm'],
    evidence: ['42 m² / 105 m³','100 m³','112 m³','2,625 m Höhe','4048164116478',
      '2 m lang und kann nicht verlängert werden','den Kauf zurückstellen','PortaSplit-Gebrauchsanweisung-DE.pdf'],
  },
  {
    path: '/guide/fenster-beschlagen-innen.html', section: 'fenstersauger-gegen-kondenswasser',
    queries: ['Warum beschlägt das geschlossene Fenster morgens innen?',
      'Jeden Morgen sind die Fensterscheiben im Schlafzimmer von innen nass. Was soll ich zuerst messen?',
      'Nach dem Schlafen ist die Innenscheibe nass, obwohl das Fenster zu war. Woran liegt das?'],
    evidence: ['Prüfe zuerst, auf welcher Seite das Wasser sitzt.', 'Drei Messwerte vom selben Zeitpunkt',
      'unauffälligen Messwert in der Raummitte', '20 °C und 60 %', 'Beschlag zwischen den Scheiben',
      'www.adac.de/rund-ums-haus/wohnen/haushalt/kondenswasser-am-fenster',
      'www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/schimmel/'],
  },
  {
    path:'/guide/fenster-beschlagen-aussen.html', section:'aussen-innen-oder-dazwischen',
    queries:['Meine Doppelverglasung ist zwischen den Scheiben blind. Wen rufe ich an?',
      'Zwischen den beiden Fensterscheiben ist Beschlag. Hilft ein Luftentfeuchter?',
      'Zwischen den Scheiben ist es beschlagen. Innen ist das Fenster trocken.'],
    evidence:['sicher erreichbare Glasflächen','Vermieter oder Hausverwaltung','keinen Luftentfeuchter',
      'www.baunetzwissen.de/glas/fachwissen/schaeden/kondensatbildung-159378'],
  },
  {
    path:'/guide/thermovorhang-ratgeber.html', section:'thermovorhang-bahnenbedarf',
    queries:['Wie viele Thermovorhänge brauche ich für ein 120 cm breites Fenster?',
      'Wie viele Vorhangschals für meine Gardinenschiene?'],
    evidence:['210 cm flachen Stoff','2 Bahnen','1 Packung'],
  },
  {
    path:'/guide/richtig-lueften-im-winter.html', section:'lueften-vorher-nachher',
    queries:['Luftfeuchtigkeit vor und nach dem Stoßlüften vergleichen',
      'Wie kann ich messen, ob der Raum nach dem Lüften wirklich trockener ist?'],
    evidence:['1,72 g/m³ weniger Wasser','Feuchteursache prüfen'],
  },
  {
    path:'/guide/smarte-heizkoerperthermostate-lohnen-sich.html', section:'danfoss-altventil',
    queries:['Passt ein smartes Heizkörperventil auf das alte Danfoss Klickventil?',
      'Alter Danfoss-Klickanschluss am Heizkörper, welchen Adapter brauche ich?'],
    evidence:['RA-click als Anschlussbezeichnung','34 mm bei RAV und 26 mm bei RAVL',
      'behalte den vorhandenen Kopf','assets.danfoss.com/documents/latest/215970/AB433044178502de-DE0102.pdf'],
  },
];

test('Full guide search finds an exact Philips filter or asks for the type plate', async () => {
  const {env} = assetEnv();
  const path = '/guide/luftbefeuchter-ratgeber.html';
  for(const [frage,model] of [
    ['Welcher Filter passt in den Philips HU3916/10?', 'HU3916/10'],
    ['Ersatzfilter für Philips HU3918/10', 'HU3918/10'],
  ]){
    const result = await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    const lines = textOf(result).split('\n');
    assert.equal(result.isError,false);
    assert.equal(lines[1],'- Philips '+model+': Originalfilter prüfen');
    assert.equal(lines[2].trim(),'https://getecoback.com'+path);
    assert.match(lines[3],/FY3446\/30/);
  }
  const result = await call('ratgeber_suche',{frage:'Philips HU3918/10R1 Ersatzfilter',sprache:'de',max:1},env);
  const lines=textOf(result).split('\n');
  assert.equal(result.isError,false);
  assert.equal(lines[1],'- Philips Series 2000 und 3000: Verdunsterfilter prüfen');
  assert.equal(lines[2].trim(),'https://getecoback.com'+path);
  assert.match(lines[3],/vollständige HU-Gerätenummer/);
  assert.doesNotMatch(lines[3],/FY3446\/30/);
});

test('exact German guide searches prefer reviewed section copy and pass a readable canonical URL', async () => {
  for (const {path, section, queries, expectedTitle, evidence = []} of focusedLookups) {
    const guide = corpus.find(entry => entry.u === path);
    assert.equal(guide?.section?.id, section, path);
    const {title, description} = guide.section;
    if (expectedTitle) assert.equal(title,expectedTitle,path);
    assert.ok(title && description);
    assert.notEqual(title, guide.t);
    assert.notEqual(description, guide.d);

    for (const [position, frage] of queries.entries()) {
      const {env, requests} = assetEnv();
      const language = position === 1 ? {} : {sprache: 'de'};
      const result = await call('ratgeber_suche', {frage, ...language, max: 3}, env);
      assert.equal(result.isError, false, frage);
      const first = textOf(result).split('\n').slice(1, 4);
      assert.deepEqual(first, ['- ' + title, '  https://getecoback.com' + path, '  ' + description], frage);
      assert.deepEqual(requests.map(request => new URL(request.url).pathname), ['/mcp-guides.json']);

      const reading = await call('ratgeber_lesen', {pfad: first[1].trim()}, env);
      assert.equal(reading.isError, false, frage + ': ' + textOf(reading));
      for (const phrase of evidence) assert.ok(textOf(reading).includes(phrase), phrase);
      assert.ok(textOf(reading).startsWith('Quelle: https://getecoback.com' + path + '\n'), frage);
      assert.deepEqual(requests.map(request => new URL(request.url).pathname),
        ['/mcp-guides.json', '/mcp-guides.json', guide.m]);
    }
  }
});

test('ambiguous cooling models, conflicting identifiers and other languages are not promoted', async () => {
  const vetted = focusedLookups.map(({path}) => corpus.find(entry => entry.u === path).section);
  for (const [frage, sprache] of [
    ['Midea PortaSplit', 'de'], ['Midea PortaSplit E', 'de'], ['Midea PortaSplit Cool', 'de'],
    ['Midea PortaSplit Pro', 'de'], ['Midea PortaSplit E 4048164116478', 'de'],
    ['Midea PortaSplit Original 4048164122301', 'de'], ['DeLonghi PAC N90 ECO Silent 4048164116478', 'de'],
    ['Kann ich das Fenster mit der PortaSplit verriegeln?', 'en'],
    ['Ist das Fenster mit der PortaSplit E abschließbar?', 'de'],
    ['Wie viel Strom braucht die Klimaanlage nachts, wenn das Fenster ganz geschlossen ist?', 'de'],
    ['Mein Fenster beschlägt morgens von außen und innen ist es trocken.', 'de'],
    ['Meine Fensterscheibe beschlägt morgens. Innen oder außen kann ich nicht erkennen.', 'de'],
    ['Meine Autofenster haben Beschlag zwischen den Scheiben.', 'de'],
    ['Vergleiche die beiden Fotos, um Beschlag zwischen den Scheiben zu prüfen.', 'de'],
    ['Warum beschlägt die Windschutzscheibe meines Autos morgens von innen?', 'de'],
    ['Passt die schmale 170-mm-Düse für Kondenswasser zu meinem Kärcher WV 6?', 'de'],
    ['Warum beschlägt das geschlossene Fenster morgens innen?', 'en'],
    ['Muss ich den 60 mm breiten Fensterfalz für die PortaSplit-Halterung bei verriegeltem oder offenem Fenster messen?', 'de'],
    ['Wie viel Strom verbraucht meine Klimaanlage bei verriegeltem Fenster?', 'de'],
    ['Wie laut ist die Klimaanlage bei verriegeltem Fenster?', 'de'],
    ['Meine PortaSplit läuft am Fenster. Wie verriegele ich die Fernbedienung für Kinder?', 'de'],
    ['Kann ich ohne mobile Klimaanlage die Wohnung verlassen, wenn das Fenster gekippt bleibt?', 'de'],
    ['DeLonghi PAC N90 ECO Silent', 'en'], ['Midea Porta-Split Original', 'fr'],
    ['Midea Porta-Split Original', 'nl'], ['PortaSplit E für 40 qm', 'de'],
    ['Klimaanlage für 140 qm', 'de'], ['Klimaanlage 40 qm oder 50 qm', 'de'],
    ['Midea PortaSplit für 40 qm', 'en'],
  ]) {
    const {env, requests} = assetEnv();
    const result = await call('ratgeber_suche', {frage, sprache, max: 5}, env);
    assert.equal(result.isError, false, frage);
    const text = textOf(result);
    for (const {title, description} of vetted) {
      assert.ok(!text.includes('\n- ' + title + '\n'), frage);
      assert.ok(!text.includes('\n  ' + description + '\n'), frage);
    }
    assert.deepEqual(requests.map(request => new URL(request.url).pathname), ['/mcp-guides.json']);
  }
});

test('missing or malformed optional cooling section leaves normal guide search available', async () => {
  const {path, queries} = focusedLookups.find(entry => entry.path === '/guide/delonghi-pac-n90-test.html');
  const {section, ...guide} = corpus.find(entry => entry.u === path);
  const baseline = {...guide, t: 'DeLonghi PAC N90 ECO Silent', d: 'Allgemeine Hinweise zum bestehenden Ratgeber.'};
  for (const fallback of [
    baseline,
    {...baseline, section: {...section, title: null}},
    {...baseline, section: {...section, description: ''}},
    {...baseline, section: {...section, id: 'not-reviewed'}},
  ]) {
    const {env, requests} = assetEnv(new Map([['/mcp-guides.json', () => Response.json([fallback])]]));
    const result = await call('ratgeber_suche', {frage: queries[0], sprache: 'de', max: 1}, env);
    assert.equal(result.isError, false);
    assert.deepEqual(textOf(result).split('\n').slice(1, 4),
      ['- ' + baseline.t, '  https://getecoback.com' + path, '  ' + baseline.d]);
    assert.deepEqual(requests.map(request => new URL(request.url).pathname), ['/mcp-guides.json']);
  }
});

test('root-level laundry reading preserves measured-condition limits and trusted original sources', async () => {
  const {env} = assetEnv();
  const relative = await call('ratgeber_lesen', {pfad: laundry}, env);
  assert.equal(relative.isError, false);
  assert.deepEqual(await call('ratgeber_lesen', {pfad: 'https://getecoback.com' + laundry}, env), relative);
  const text = textOf(relative);
  for (const expected of [labelSource, 'gleichen gewünschten Trocknungsgrad', 'keine Produktmessungen', 'keine Prüfung eines bestimmten Geräts', 'Gekürzt: nein']) assert.ok(text.includes(expected), expected);
  assert.ok(!/<(?:form|script|input)|<!--EB_|https?:\/\/[^\s]*(?:amazon\.|amzn\.)|[?&]tag=/i.test(text));
});

test('a German laundry moisture question links the exact sourced follow-up', async () => {
  const {env} = assetEnv();
  const pfad='https://getecoback.com'+laundry+'#waesche-messung-naechster-schritt';
  const found=await call('ratgeber_suche',{
    frage:'Meine Wäsche trocknet trotz Entfeuchter langsam und die Raumfeuchte steigt. Was prüfen?',
    sprache:'de',max:1,
  },env);
  assert(textOf(found).includes('Abschnitt: '+pfad));
  const result=await call('ratgeber_lesen',{pfad},env);
  assert.equal(result.isError,false);
  assert.deepEqual(result,await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true));
  for(const token of ['gleichen Endtrockenheit','muffigem Keller','Umweltbundesamt','/produkte.html#entscheidung-waeschetrockner','#lc-measurement'])
    assert(textOf(result).includes(token),token);
  assert(!/https?:\/\/[^\s]*amazon\.|[?&]tag=/.test(textOf(result)));
});

test('German EX105 hose and sound answers read the exact published manufacturer evidence', async () => {
  const {env}=assetEnv();
  const page='https://getecoback.com/guide/pinguino-pac-ex105-test.html';
  for(const [frage,anchor,details] of [
    ['Brauche ich beim PAC EX105 einen Abluftschlauch mit 150 oder 170 mm?', 'ex105-ablufteinbau',
      ['1.200 mm','150 mm Innendurchmesser','170 mm Außendurchmesser','B4','B5','assetId=261224','DLSA012']],
    ['Sind 63 dB beim PAC EX105 Schalldruck oder Schallleistung?', 'lautstaerke',
      ['63 dB Schallleistung','45–48 dB Schalldruck','Fiche_1449405_DE.pdf','Messabstand']],
  ]){
    const pfad=page+'#'+anchor;
    const found=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
    assert(textOf(found).includes('Abschnitt: '+pfad),frage);
    const read=await call('ratgeber_lesen',{pfad},env);
    assert.equal(read.isError,false,frage);
    assert.deepEqual(read,await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true));
    for(const detail of details)assert(textOf(read).includes(detail),detail);
    assert(!/36 kg|55 dB in Raummitte|63 dB im Turbo|amazon\.de\/|tag=getecoback-21/.test(textOf(read)));
  }
});

test('the existing hygrometer swap tool leads to the sourced measurement protocol', async () => {
  const {env}=assetEnv();
  const page='https://getecoback.com/guide/luftfeuchtigkeit-richtig-messen.html';
  const pfad=page+'#hygrometer-standorte-tauschen';
  const frage='Wie kann ich zwei Hygrometer zwischen Fensterbank und Raummitte tauschen?';
  const found=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(found).includes('Abschnitt: '+pfad));
  const read=await call('ratgeber_lesen',{pfad},env);
  assert.equal(read.isError,false);
  assert.deepEqual(read,await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true));
  for(const token of ['10 Prozentpunkte','2 Prozentpunkte','tfa-dostmann.de/luftfeuchtigkeit/luftfeuchtigkeit-messen/','leihe dir','Glasoberfläche'])
    assert(textOf(read).includes(token),token);
  const inputs={a_ort_1_rh:57,b_ort_2_rh:45,a_ort_2_rh:47,b_ort_1_rh:55};
  const tool='hygrometer_standorttausch_auswerten';
  const stable=await call(tool,{...inputs,standorte_stabil:true},env);
  assert.equal(stable.structuredContent.ort_1_minus_ort_2_pp,10);
  assert.equal(stable.structuredContent.anzeige_a_minus_b_pp,2);
  assert(stable.structuredContent.annahme.includes(pfad));
  const changed=await call(tool,{...inputs,standorte_stabil:false},env);
  assert.equal(changed.structuredContent.ort_1_minus_ort_2_pp,null);
  assert.equal(changed.structuredContent.anzeige_a_minus_b_pp,null);
});

test('large cooling questions lead to the existing calculator with zoned guidance', async () => {
  const {env}=assetEnv();
  const frage='Reicht eine mobile Klimaanlage für 60 m² im Dachgeschoss?';
  const pfad='https://getecoback.com/guide/btu-rechner.html#hohe-kuehllast';
  const found=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(found).includes('Abschnitt: '+pfad));
  const result=await call('ratgeber_lesen',{pfad},env);
  assert.equal(result.isError,false);
  assert.deepEqual(result,await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true));
  for(const token of ['20.500 BTU/h','Kühlzonen einzeln','Verbraucherzentrale','raumweise Kühllastberechnung'])
    assert(textOf(result).includes(token),token);
  assert(!/klimaanlage-40-qm|amazon\.de\/|tag=getecoback-21/.test(textOf(result)));
});

test('hosts read the exact evidence returned by search beyond the product-directory excerpt', async () => {
  const {env, requests} = assetEnv();
  const page = '/produkte.html';
  const prefix = 'https://getecoback.com' + page;
  const plain = textOf(await call('ratgeber_lesen', {pfad: page}, env));
  assert.match(plain, /Gekürzt: ja/);
  assert(!plain.includes('35 × 593 × 556'));
  for (const [anchor, phrases, excluded] of [
    ['waeschesaeule-zubehoer',['35 × 593 × 556','WTZ27410','9001984634_A.pdf','über 55 cm'],'17008836 enthält drei'],
    ['siemens-eq6-intenza',['17008836 enthält drei Wasserfilter','TE653501DE/13','Fehlt die Endung'],'Compact C2 braucht FJM'],
    ['kaercher-170mm-saugduese',['2.633-512.0','WV 4-4 Plus','den Lieferumfang separat bestätigen'],'Fenstersauger: Modelle und Kaufgrenzen'],
    ['miele-staubsaugerbeutel',['Compact C2 braucht FJM, Complete C2 braucht GN','12421180','warte bis dahin'],'Welcher BRITA Intenza'],
  ]) {
    const pfad = prefix + '#' + anchor;
    const result = await call('ratgeber_lesen', {pfad}, env);
    assert.equal(result.isError,false,pfad);
    assert.deepEqual(result,await call('ratgeber_lesen',{pfad:page+'#'+anchor},env));
    assert.deepEqual(result,await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true));
    const text = textOf(result);
    assert(text.startsWith('Quelle: ' + pfad + '\nVollständige Textansicht: ' + prefix.replace('.html','.md')));
    assert.match(text,/Gekürzt: nein/);
    for(const value of phrases) assert(text.includes(value),anchor+': '+value);
    assert(!text.includes(excluded),anchor);
    assert(!/https?:\/\/[^\s]*amazon\.|[?&]tag=/.test(text),anchor);
  }
  const found = textOf(await call('ratgeber_suche',{
    frage:'Welcher Wasserfilter passt für Siemens TE653501DE/13?',sprache:'de',max:1,
  }, env));
  assert(found.includes('\n  '+prefix+'\n'));
  assert(found.includes('Abschnitt: '+prefix+'#siemens-eq6-intenza'));
  const boschWithoutId = textOf(await call('ratgeber_suche',{
    frage:'Bosch Trockner 599 mm auf neue Waschmaschine WUU28T49 mit 590 mm. Passt der Zwischenbaurahmen?',
    sprache:'de',max:3,
  }, env));
  assert(!boschWithoutId.includes('Abschnitt: '+prefix+'#waeschesaeule-zubehoer'));
  assert(requests.every(request=>new URL(request.url).hash===''));
});

test('dedicated French and Spanish mirrors retain their existing search/read coverage', async () => {
  const {env} = assetEnv();
  for (const [sprache, frage, path] of [['fr', 'climatisation chauffage', '/fr/calculateur.html'], ['es', 'climatización ahorro', '/es/calculadora.html']]) {
    const result = await call('ratgeber_suche', {frage, sprache}, env);
    assert.equal(result.isError, false);
    assert.ok(textOf(result).includes('https://getecoback.com' + path), sprache);
    const reading = await call('ratgeber_lesen', {pfad: path}, env);
    assert.equal(reading.isError, false);
    assert.ok(textOf(reading).includes('Canonical: https://getecoback.com' + path));
  }
});

test('every published MCP entry resolves to its own canonical text mirror', async () => {
  const {env, requests} = assetEnv();
  for (const entry of corpus) {
    const result = await call('ratgeber_lesen', {pfad: entry.u}, env);
    assert.equal(result.isError, false, entry.u + ': ' + textOf(result));
    assert.ok(textOf(result).includes('Quelle: https://getecoback.com' + entry.u));
    assert.ok(textOf(result).includes('Vollständige Textansicht: https://getecoback.com' + entry.m));
  }
  assert.ok(requests.every(request => /\/(?:mcp-guides\.json|[a-z0-9/-]+\.md)$/.test(new URL(request.url).pathname)));
});

test('malformed, external, credentialed, query, unsafe fragment and traversal inputs fetch nothing', async () => {
  const invalid = [null, {}, 1, '//evil.test/a.html', 'http://getecoback.com' + laundry,
    'https://www.getecoback.com' + laundry, 'https://getecoback.com.evil.test' + laundry,
    'https://getecoback.com@evil.test' + laundry, 'https://user@getecoback.com' + laundry,
    'https://getecoback.com:443' + laundry, 'https://getecoback.com:8443' + laundry,
    laundry + '?private=1', laundry + '#', laundry + '#abc?private=1', laundry + '#a#b',
    laundry + '#%2e%2e/private', laundry + '#a\n', laundry + '\n', '/guide/../' + laundry.slice(1),
    '/guide/%2e%2e/' + laundry.slice(1), '/guide/%2fsecret.html', '/guide/%5csecret.html',
    '/guide/\\secret.html', '/guide/a\u0000.html', '/api/test.html', '/en/members.html', '/auth/account.html'];
  for (const pfad of invalid) {
    const {env, requests} = assetEnv();
    assert.equal((await call('ratgeber_lesen', {pfad}, env)).isError, true, JSON.stringify(pfad));
    assert.equal(requests.length, 0, JSON.stringify(pfad));
  }
});

test('an unpublished fragment never causes an evidence fetch or a fallback to a whole page', async () => {
  const {env,requests} = assetEnv();
  const pfad='/produkte.html#not-in-the-corpus';
  for (const result of [
    await call('ratgeber_lesen',{pfad},env),
    await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),
  ]) assert.equal(result.isError,true);
  assert.deepEqual(requests.map(request=>new URL(request.url).pathname),['/mcp-guides.json','/mcp-guides.json']);
});

test('a stale or ambiguous published section title cannot silently return unrelated text', async () => {
  const anchor = 'siemens-eq6-intenza';
  const page = '/produkte.html';
  const entry = corpus.find(item=>item.u===page);
  const original = readFileSync(new URL(entry.m.slice(1),site),'utf8');
  const heading = entry.readable_sections[anchor];
  for (const stale of [original.replace(heading, '### Neuer Titel'), original + '\n\n' + heading + '\n']) {
    const overrides = new Map([[entry.m,()=>new Response(stale,{headers:{'content-type':'text/markdown'}})]]);
    const {env,requests} = assetEnv(overrides);
    assert.equal((await call('ratgeber_lesen',{pfad:page+'#'+anchor},env)).isError,true);
    assert.deepEqual(requests.map(request=>new URL(request.url).pathname),['/mcp-guides.json',entry.m]);
  }
});

test('unpublished, removed and noncanonical aliases cannot bypass the corpus even if an asset exists', async () => {
  for (const pfad of ['/guide/private-draft.html', '/guide/growatt-noah-2000-probleme.html', '/index.html', '/tools.html']) {
    const {env, requests} = assetEnv(new Map([[pfad.replace('.html', '.md'), () => new Response('# Unlisted content')]]));
    assert.equal((await call('ratgeber_lesen', {pfad}, env)).isError, true, pfad);
    assert.deepEqual(requests.map(request => new URL(request.url).pathname), ['/mcp-guides.json']);
  }
});

test('missing or invalid corpus fails closed for both search and read', async () => {
  const responses = [() => new Response('missing', {status: 404}), () => new Response('<html>soft 404</html>'),
    () => Response.json({items: []}), () => Response.json([]),
    () => Response.json([{...corpus[0], u: 'https://evil.test/a.html'}]),
    () => Response.json([{...corpus[0], m: '/api/private.md'}]),
    () => Response.json([corpus[0], corpus[0]])];
  for (const response of responses) {
    const {env, requests} = assetEnv(new Map([['/mcp-guides.json', response]]));
    assert.equal((await call('ratgeber_suche', {frage: 'Wäsche'}, env)).isError, true);
    assert.equal((await call('ratgeber_lesen', {pfad: laundry}, env)).isError, true);
    assert.ok(requests.every(request => new URL(request.url).pathname === '/mcp-guides.json'));
  }
});

test('missing, redirected, non-Markdown, wrong-canonical or contaminated mirrors never fall back to HTML', async () => {
  const valid = readFileSync(new URL(laundry.slice(1).replace('.html', '.md'), site), 'utf8');
  const markdown = body => new Response(body, {headers: {'content-type': 'text/markdown'}});
  const responses = [() => new Response('missing', {status: 404}),
    () => new Response('', {status: 302, headers: {location: 'https://evil.test/'}}),
    () => new Response(valid, {headers: {'content-type': 'text/html'}}),
    () => markdown(valid.replace('Canonical (HTML, zitierfähig):', 'Mentioned elsewhere:')),
    () => markdown(valid.replace(laundry, '/guide/another.html')),
    () => markdown(valid + '\nCanonical (HTML, zitierfähig): https://getecoback.com/guide/another.html'),
    () => markdown(valid + '<script>hidden UI</script>'),
    () => markdown(valid + '\n[buy](https://www.amazon.de/dp/EXAMPLE?tag=getecoback-21)')];
  for (const response of responses) {
    const {env, requests} = assetEnv(new Map([[laundry.replace('.html', '.md'), response]]));
    assert.equal((await call('ratgeber_lesen', {pfad: laundry}, env)).isError, true);
    assert.equal(requests.length, 2);
    assert.ok(requests.every(request => !new URL(request.url).pathname.endsWith('.html')));
  }
});

test('long excerpts declare truncation and retain references beyond the cut', async () => {
  const long = `# Long guide\n\nCanonical (HTML, zitierfähig): https://getecoback.com${laundry}\n\n` +
    'A complete paragraph with conditions.\n\n'.repeat(700) + `[Official label source](${labelSource})\n`;
  const {env} = assetEnv(new Map([[laundry.replace('.html', '.md'), () => new Response(long, {headers: {'content-type': 'text/markdown'}})]]));
  const result = await call('ratgeber_lesen', {pfad: laundry}, env);
  assert.equal(result.isError, false);
  const text = textOf(result);
  assert.ok(text.includes('Gekürzt: ja'));
  assert.ok(text.includes('vor einer Bewertung den vollständigen Text mit allen Bedingungen lesen'));
  assert.ok(text.includes('Originalquellen der vollständigen Textansicht:\n- ' + labelSource));
  assert.ok(!text.includes('[Official label source]'), 'the source was actually beyond the excerpt');
});

test('the German Bosch model-identity title is not returned for other variants or installation questions', async () => {
  const title = 'Bosch Dry 4000: deutsche Modellnummer prüfen';
  for (const [frage,sprache] of [
    ['Bosch Air 4000','de'], ['Bosch Dry 4000 D4000-UK','de'],
    ['Bosch Dry 4000 D4000-EU EAN 4069143047781','de'],
    ['Bosch Dry 4000 im kalten Keller: Wie viele Liter schafft er bei 10 °C und 60 % Luftfeuchte?','de'],
    ['Kann der Ablaufschlauch vom Bosch Dry 4000 bergauf ins Waschbecken laufen?','de'],
    ['Bosch Dry 4000','en'],
  ]) {
    const {env,requests} = assetEnv();
    const result = await call('ratgeber_suche',{frage,sprache,max:3},env);
    assert.equal(result.isError,false,frage);
    assert.ok(!textOf(result).split('\n').includes('- ' + title),frage);
    assert.deepEqual(requests.map(request => new URL(request.url).pathname),['/mcp-guides.json']);
  }
});

test('the seasonal lighting title stays outside unrelated German guide searches', async () => {
  const title = 'Weihnachtsbeleuchtung: Spart eine Zeitschaltuhr Strom?';
  for (const frage of [
    'Zeitschaltuhr', 'Was kostet die Hausbeleuchtung pro Tag?',
    'Was kostet ein Heizlüfter mit Zeitschaltuhr?',
    'Wie installiere ich die Weihnachtsbeleuchtung im Außenbereich sicher?',
    'Lichterkette Timer Einschaltfenster 6 Stunden, wie viele gewünschte Einschaltminuten?',
  ]) {
    const {env,requests} = assetEnv();
    const result = await call('ratgeber_suche',{frage,sprache:'de',max:3},env);
    assert.equal(result.isError,false,frage);
    assert.ok(!textOf(result).split('\n').includes('- ' + title),frage);
    assert.deepEqual(requests.map(request => new URL(request.url).pathname),['/mcp-guides.json']);
  }
});

test('Comfee DE variant guide searches cite the canonical cellar guide for each identifier', async () => {
  const title = 'Comfee MDDF-20DEN7 oder WF: Modell und EAN prüfen';
  const canonical = 'https://getecoback.com/guide/luftentfeuchter-keller.html';
  for (const frage of [
    'Comfee MDDF-20DEN7', 'Comfee MDDF-20DEN7-WF', '10000651', '10000726',
    '4048164103010', '4048164103485',
    'Wie unterscheiden sich Comfee MDDF-20DEN7 und MDDF-20DEN7-WF?',
  ]) {
    const {env,requests} = assetEnv();
    const result = await call('ratgeber_suche',{frage,sprache:'de',max:3},env);
    assert.equal(result.isError,false,frage);
    assert.deepEqual(textOf(result).split('\n').slice(1,3),['- ' + title,'  ' + canonical],frage);
    assert.deepEqual(requests.map(request => new URL(request.url).pathname),['/mcp-guides.json']);
  }
  for (const [frage,sprache] of [
    ['Comfee MDDF-16DEN7','de'], ['Comfee MDDF3-20DEN7-WF','de'],
    ['Wie viele Liter zieht ein Comfee MDDF-20DEN7 bei 10 °C und 60 % aus meinem Keller?','de'],
    ['Geht der Ablauf beim Comfee MDDF-20DEN7 auch bergauf bis zum Waschbecken?','de'],
    ['Comfee MDDF-20DEN7-WF','en'],
  ]) {
    const {env} = assetEnv();
    const result = await call('ratgeber_suche',{frage,sprache,max:3},env);
    assert.equal(result.isError,false,frage);
    assert.notEqual(textOf(result).split('\n')[1],'- ' + title,frage);
  }
});

test('German sweating window language finds the readable existing guide', async () => {
  const url='https://getecoback.com/guide/fenster-beschlagen-innen.html#fenstersauger-gegen-kondenswasser';
  const {env}=assetEnv();
  const frage='Warum schwitzt mein Schlafzimmerfenster morgens nur unten an der Innenseite?';
  const result=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(result).includes('Abschnitt: '+url));
  const guide=await call('ratgeber_lesen',{pfad:url},env);
  assert.equal(guide.isError,false);
  assert(textOf(guide).includes('Das Fenster schwitzt'));
  assert(textOf(guide).includes('45 %'));
});

test('persistent German indoor humidity can read the same sourced section in both MCP profiles', async () => {
  const url='https://getecoback.com/guide/richtig-lueften-im-winter.html#lueften-vorher-nachher';
  const {env}=assetEnv();
  const frage='Luftfeuchtigkeit trotz Lüften immer durchschnittlich um die 65% - was tun?';
  const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(search).includes('Abschnitt: '+url));
  const full=await call('ratgeber_lesen',{pfad:url},env);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:url}},env,true);
  assert.equal(full.isError,false);
  assert.deepEqual(full,compact);
  for(const fact of ['um 65 % trotz Stoßlüften','am nächsten Morgen vor dem Lüften','Wassergehalt','die Ursache','heizen-und-lueften-so-gehts-richtig-10426']) assert(textOf(full).includes(fact),fact);
  assert(!textOf(full).includes('getecoback-21'));
});

test('German reference-room heating advice is directly readable in both MCP profiles', async () => {
 const url='https://getecoback.com/guide/heizkoerper-wird-nicht-warm.html#referenzraum-warm-nebenraum-kalt';
 const {env}=assetEnv();
 const frage='Das Raumthermostat im Schlafzimmer schaltet ab, sobald es dort warm genug ist. Warum wird im Wohnzimmer der Heizkörper nicht mehr warm?';
 const result=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
 assert(textOf(result).includes('Abschnitt: '+url));
 const full=await call('ratgeber_lesen',{pfad:url},env);
 const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:url}},env,true);
 assert.equal(full.isError,false);
 assert.deepEqual(full,compact);
 const facts=['Referenzraum','21 °C','19 °C','Behalte den vorhandenen Kopf','Bridge X','6721836889.pdf','8911771-wie-steuert-tado-x-heizkreise','/guide/smarte-heizkoerperthermostate-lohnen-sich.html#thermostat-tado-x-starter'];
 for(const fact of facts) assert(textOf(full).includes(fact),fact);
 assert(!textOf(full).includes('getecoback-21'));
});

test('German Lukas L-031E checkout evidence is readable and keeps the test point open', async () => {
  const {env}=assetEnv();
  const url='https://getecoback.com/guide/luftentfeuchter-keller.html#modell-stadler-lukas';
  const frage='Stadler Form Lukas L-031E: Wie viele Liter entzieht er bei 10 °C und 60 Prozent im Keller?';
  const found=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
  assert(textOf(found).includes('Abschnitt: '+url));
  const full=await call('ratgeber_lesen',{pfad:url},env);
  assert.equal(full.isError,false);
  const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:url}},env,true);
  assert.deepEqual(full,compact);
  for(const phrase of ['L-031E','13–35 °C','10 °C und 60 %','Litern pro Tag offen','stadlerform.com/de-de/luftentfeuchter/lukas-weiss-l-031e']) assert(textOf(full).includes(phrase),phrase);
  assert(!textOf(full).includes('getecoback-21'));
});

test('German laundry cost questions with only rated watts get usable sourced guidance in both profiles', async () => {
 const {env}=assetEnv();
 const url='https://getecoback.com/waeschetrockner-oder-luftentfeuchter.html#luftentfeuchter-waesche-kosten';
 const frage="Luftentfeuchter 400 W zum Wäschetrocknen – Stromkosten? Ein Wäschetrockner passt bei uns nicht.";
 const hit=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
 assert(textOf(hit).includes('Abschnitt: '+url));
 const full=await call('ratgeber_lesen',{pfad:url},env);
 const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:url}},env,true);
 assert.equal(full.isError,false);
 assert.deepEqual(full,compact);
 for(const phrase of ['nur 400 W im Datenblatt','0,4 kWh pro Stunde','gewünschten Trockenheit','vorhandenen Wäscheständer','umweltbundesamt.de','/waeschetrockner-oder-luftentfeuchter.html']) assert(textOf(full).includes(phrase),phrase);
 assert(!textOf(full).includes('getecoback-21'));
});

test('German EX105 purchase identity reads the manufacturer-backed section in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/pinguino-pac-ex105-test.html#ex105-angebot';
 const found=await call('ratgeber_suche',{frage:"PAC EX105 kaufen: Im Angebot steht 0151454025 und PAC EX93. Passt es?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const phrase of ["8004399026445", "0151454026", "0151454025", "warte mit der Bestellung", "https://delonghigroup-newsroom.de/wp-content/uploads/2023/05/230509_DeLonghi_PM_Pinguino_PAC-EX105-.pdf", "https://www.delonghi.com/de-de/p/mobile-klimagerate-mobiles-klimagerat-pinguino-extreme-pacex93extreme/PACEX93EXTREME.html?pid=0151454025"]) assert(textOf(full).includes(phrase),phrase);
 assert(!textOf(full).includes('amazon.de/'));
});

test('German MPPH-09CRN7 offer evidence is readable in the full and compact profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/comfee-mpph-09crn7-test.html#comfee-angebot';
 const found=await call('ratgeber_suche',{frage:"Kann ich das Comfee MPPH-09CRN7 für mein Kippfenster kaufen?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const phrase of ["4048164103065", "10000656", "MPPHA-09CRN7", "30 cm", "67,5 bis 123 cm", "verschiebe den Kauf", "https://www.feelcomfee.com/content/dam/comfee-aem/de/produkte/klimatisieren-heizen/mpph-09crn7/comfee-MPPH-09CRN7-Datenblatt.pdf#page=2", "https://www.feelcomfee.com/content/dam/comfee-aem/de/produkte/klimatisieren-heizen/mpph-09crn7/comfee-MPPH-09CRN7-User-Manual-DE-FR-EN-ES-IT-NL.pdf#page=19"]) assert(textOf(full).includes(phrase),phrase);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German PortaSplit defrost answers preserve the model, typical timing and stop conditions in both profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/klimaanlage-mit-heizfunktion.html#portasplit-abtauen';
 const found=await call('ratgeber_suche',{frage:"Midea PortaSplit Heizmodus: Außengerät vereist bei null Grad, ist der Abtauzyklus normal?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const phrase of ["etwa 5 bis 15 Minuten", "Innengerät langsamer weiter", "setzt die Heizung automatisch wieder ein", "Dauer des Abtauens", "Eis abzukratzen", "keinen Ersatzkauf", "https://www.midea.com/content/dam/midea-aem/de/klimatisieren-heizen/portasplit/PortaSplit-Gebrauchsanweisung-DE.pdf#page=33", "https://www.midea.com/de/klimatisieren-heizen/portasplit"]) assert(textOf(full).includes(phrase),phrase);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German DD8L Pro model evidence retains the three matched rows and decision limits in both profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/luftentfeuchter-keller.html#meaco-dd8l-pro-kalte-garage';
 const found=await call('ratgeber_suche',{frage:"Ist der Meaco DD8L Pro für meine unbeheizte Garage bei 5 °C geeignet?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["10 °C und 60 %", "2,30 L/24 h", "232 W", "5,23 L/24 h", "443 W", "6,89 L/24 h", "630 W", "3 °C oder 5 °C", "1 bis 35 °C", "110 / 150 / 175 m³/h", "40 / 50 m³/h", "12,5 mm", "durchgehend nach unten", "separat erhältlich", "Kauf zurückstellen", "https://eu.meaco.com/products/dd8l-pro-adsorptionstrockner-luftentfeuchter", "https://cdn.shopify.com/s/files/1/0371/8378/3043/files/DD8L_Pro_8L_Manual_DE03.pdf#page=19", "https://cdn.shopify.com/s/files/1/0371/8378/3043/files/DD8L_Pro_8L_Manual_DE03.pdf#page=23", "https://eu.meaco.com/products/meaco-dd8l-wandhalterung"]) assert(textOf(full).includes(value),value);
 for(const row of ['| 1 | 2,30 L/24 h | 232 W |','| 2 | 5,23 L/24 h | 443 W |','| 3 | 6,89 L/24 h | 630 W |']) assert(textOf(full).includes(row),row);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German Saros 10R preparation retains the source distinction and purchase decision in both profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/saugroboter-kaufberatung.html#saros-10r-fahrweg';
 const found=await call('ratgeber_suche',{frage:"Erkennt der Roborock Saros 10R Kabel, Socken und Katzenspielzeug?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["S91COP", "EWFD28HRR", "B1-1", "2 cm breit und 2 cm hoch", "interne Tests", "Kabel und lose Gegenstände", "aktive Zeit", "Kurzflorteppich", "Kauf zurückstellen", "https://de.roborock.com/pages/roborock-saros-10r", "https://support.roborock.com/hc/de/article_attachments/46144394789529", "#roborock-saros-10r"]) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German Pro Breeze 12L model rows and the hold decision are readable in both profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/pro-breeze-luftentfeuchter-test.html#pro-breeze-12l-modellwahl';
 const found=await call('ratgeber_suche',{frage:"Hat der Pro Breeze PB-06 mit 12 Litern WLAN oder brauche ich PB-D-06W-W-EU?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["PB-06", "PB-D-06W-W-EU", "PB-D-18W-WF", "PB-D-27", "Typenschild", "Kauf zurückstellen", "8438639001266", "5060596028197", "https://eu.probreeze.com/de/blogs/news/pro-breeze-dehumidifier-instructions", "https://eu.probreeze.com/de/products/12-l-luftentfeuchter-mit-integriertem-feuchtigkeitsregler", "https://eu.probreeze.com/de/products/12-l-luftentfeuchter-mit-integriertem-feuchtigkeitsregler-und-intelligenter-app-steuerung"]) assert(textOf(full).includes(value),value);
 for(const row of ['| 12L mit Hygrostat | PB-06 |','| 12L mit Hygrostat und App | PB-D-06W-W-EU |','| OmniDry 12L mit App | PB-D-18W-WF |']) assert(textOf(full).includes(row),row);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German PortaSplit outdoor sound measurements and placement limits are readable in both profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/midea-portasplit-kaufen.html#portasplit-aussengeraet-lautstaerke';
 const found=await call('ratgeber_suche',{frage:"Wie hoch ist der Lärmspiegel von dem Teil, der bei der Midea PortaSplit draußen hängt?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["4048164116478","56 dB(A)","48 dB(A)","39 dB(A)","62 dB Schallleistung","1 m Abstand","Nachbarfenster","verschiebe die Bestellung","https://www.midea.com/content/dam/midea-aem/de/klimatisieren-heizen/portasplit/PortaSplit-Gebrauchsanweisung-DE.pdf#page=16","https://www.midea.com/content/dam/midea-aem/de/klimatisieren-heizen/portasplit/PortaSplit-Gebrauchsanweisung-DE.pdf#page=37","https://eprel.ec.europa.eu/fiches/airconditioners/Fiche_1917520_DE.pdf#page=1"]) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German dehumidifier price checks retain the exact evidence and stop path in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/luftentfeuchter-ratgeber.html#luftentfeuchter-30-tage-preischeck';
 const found=await call('ratgeber_suche',{frage:"Black Friday Luftentfeuchter Angebote prüfen",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["in den 30 Tagen vor Beginn","derselbe Verkäufer","Verkauf durch","4069143047774","218 €","verschiebe den Kauf","miss zuerst Temperatur und relative Luftfeuchte","https://www.gesetze-im-internet.de/pangv_2022/__11.html","https://www.verbraucherzentrale.de/wissen/digitale-welt/onlinehandel/prime-days-black-friday-cyber-monday-tipps-fuer-die-schnaeppchenjagd-37835","/guide/pro-breeze-luftentfeuchter-test.html#pro-breeze-12l-modellwahl","#eb-models","26. November 2026"]) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German winter device questions retain precise internal links in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const origin='https://getecoback.com';
 const target=origin+'/winter-energiesparen.html#winter-geraetefragen';
 const args={pfad:target};
 const full=await call('ratgeber_lesen',args,env);
 const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:args},env,true);
 assert.equal(full.isError,false);
 assert.deepEqual(full,compact);
 for(const route of [
   '/guide/smarte-heizkoerperthermostate-lohnen-sich.html#tado-x-raumtemperatur',
   '/guide/beheizter-waeschestaender.html#kosten-pro-fertig-getrockneter-ladung',
   '/guide/heizdecke-stromverbrauch.html#beurer-hd75-ub30',
 ]) assert.ok(textOf(full).includes(origin+route),route);
 assert.doesNotMatch(textOf(full),/https:\/\/www\.amazon\.de|tag=getecoback/);
});

test('German Beurer offer check preserves exact variants and seller price evidence in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/heizdecke-stromverbrauch.html#beurer-hd75-angebotscheck';
 const full=await call('ratgeber_lesen',{pfad},env);
 const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true);
 assert.equal(full.isError,false);
 assert.deepEqual(compact,full);
 for(const value of ['4211125424008','4211125421038','denselben Verkäufer',
   'unverbindlichen Preisempfehlung','30 Tage vor der Ermäßigung','Versand',
   'https://www.beurer.com/de/p/42103/','https://www.gesetze-im-internet.de/pangv_2022/__11.html']){
   assert.ok(textOf(full).includes(value),value);
 }
 assert.doesNotMatch(textOf(full),/https:\/\/www\.amazon\.de|tag=getecoback/);
});

test('German Beurer model and placement questions cite the same evidence in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const target='https://getecoback.com/guide/heizdecke-stromverbrauch.html#beurer-hd75-ub30';
 for(const frage of ['Beurer HD 75 oder UB 30 unter mir im Bett benutzen?', 'Hat das Beurer UB 30 30600 eine Abschaltautomatik?',"Beurer HD 75 oder UB 30: Was kosten sie bei 2 Stunden pro Abend?"]){
   const found=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
   assert.ok(textOf(found).includes('Abschnitt: '+target),frage);
   const compact=await call('ecoback_werkzeug_finden',{frage},env,true);
   assert.equal(compact.structuredContent.guides?.[0]?.guide_url,target,frage);
 }
 const args={pfad:target};
 const full=await call('ratgeber_lesen',args,env);
 const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:args},env,true);
 assert.equal(full.isError,false);
 assert.deepEqual(full,compact);
 for(const fact of ['4211125424008','4211125306007','Sicherheitssystem schaltet im Fehlerfall',
    'keine zeitgesteuerte Abschaltautomatik','0,025 kWh','HD75_2026-09-18_12_IM1_BEU.pdf#page=7'])
    assert.ok(textOf(full).includes(fact),fact);
 assert.doesNotMatch(textOf(full),/getecoback-21|https:\/\/www\.amazon\.de/);
 for(const frage of ['HD 75 Nordic Grey Abschaltung', 'UB 30 Fehler Anzeige blinkt', 'Beurer HD 75 Ersatzkabel kaufen',
      "Kann ich die Beurer HD 75, Art.-Nr. 421.03, nachts benutzen?",
      "Meine Beurer HD 75, Art. 400.19, schaltet automatisch ab?",
      "Mein Beurer UB 30 schaltet nicht mehr ein. Woran liegt das?",
      "Meine Beurer HD 75 schaltet gleich nach dem Einschalten wieder ab. Woran liegt das?",
      "Wo kann ich einen neuen Schalter für mein Beurer UB 30 Wärmeunterbett kaufen?"]){
   const hit=await call('ecoback_werkzeug_finden',{frage},env,true);
   assert.notEqual(hit.structuredContent.guides?.[0]?.guide_url,target,frage);
 }
});

test('heated rack cost and timer answers can be found and read in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const page='https://getecoback.com/guide/beheizter-waeschestaender.html';
 for(const [frage,id,proof] of [
   ['Beheizbarer Wäscheständer Stromkosten: 200 W für 6 Stunden bei 30 Cent',
    'kosten-pro-fertig-getrockneter-ladung',['1,2 kWh','0,36 €','0 kWh Strom','gleichen Trockengrad']],
   ['Kann ich den Adler AD 7821 an eine externe Zeitschaltuhr anschließen?',
    'heizstaender-modelle',['5903887809641','schließt externe Zeitschaltuhren','2 oder 4 Stunden','3459/#page=26']],
 ]) {
   const target=page+'#'+id;
   const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
   assert.ok(textOf(search).includes('Abschnitt: '+target),frage);
   const finder=await call('ecoback_werkzeug_finden',{frage},env,true);
   assert.equal(finder.structuredContent.guides?.[0]?.guide_url,target,frage);
   const full=await call('ratgeber_lesen',{pfad:target},env);
   const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:target}},env,true);
   assert.equal(full.isError,false);
   assert.deepEqual(full,compact);
   for(const fact of proof) assert.ok(textOf(full).includes(fact),fact);
   assert.doesNotMatch(textOf(full),/getecoback-21|https:\/\/www\.amazon\.de/);
 }
 for(const frage of ['Was verbraucht mein elektrischer Wäscheständer mit Ventilator ohne Heizung?',
   'Was kostet beheizter Wäscheständer oder Entfeuchter?', 'Mein Adler AD 7821 heizt nicht mehr', 'DO7117DR geht nicht mehr an']){
   const result=await call('ecoback_werkzeug_finden',{frage},env,true);
   assert.ok(!result.structuredContent.guides?.some(item=>item.guide_url.startsWith(page+'#')),frage);
 }
});

test('tado X room sensor guidance matches both MCP profiles and retains the setup boundary',async()=>{
 const {env}=assetEnv();
 const target='https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html#tado-x-raumtemperatur';
 const frage='Kann Homey Flow einen Funk-Temperatursensor X beim tado° X als Referenzsensor im selben Raum auswählen?';
 const search=await call('ratgeber_suche',{frage,sprache:'de',max:1},env);
 assert.ok(textOf(search).includes('Abschnitt: '+target));
 const finder=await call('ecoback_werkzeug_finden',{frage},env,true);
 assert.equal(finder.structuredContent.guides?.[0]?.guide_url,target);
 const full=await call('ratgeber_lesen',{pfad:target},env);
 const compact=await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad:target}},env,true);
 assert.equal(full.isError,false);
 assert.deepEqual(full,compact);
 for(const value of ['−2 °C','Temperatur-Korrektur','Mittelwert','nur eines dieser separaten Messgeräte',
     'keine native tado° Raumzuordnung per Homey Flow','NAT64','9090800-',
     '12934291420060-','9582087-','#thermostat-tado-x-starter'])
   assert.ok(textOf(full).includes(value),value);
 assert.doesNotMatch(textOf(full),/getecoback-21|https:\/\/www\.amazon\.de/);
 for(const frage of ['Wie kopple ich einen tado X Thermostat mit Homey Matter?',
    'Wie kopple ich meinen tado X Funk-Temperatursensor mit Homey über Matter?',
    'Mein Funk-Temperatursensor X ist offline. Wie verbinde ich ihn wieder mit der Bridge X?',
    'Wie setze ich den tado X Funk-Temperatursensor zurück?',
     'Wie kalibriere ich den Temperatursensor von tado V3+?',
     'Welche Batterie brauche ich für den Funk-Temperatursensor X?',
     'Welchen Vaillant Adapter brauche ich für tado X, 30,5 mm?']){
   const hit=await call('ecoback_werkzeug_finden',{frage},env,true);
   assert.notEqual(hit.structuredContent.guides?.[0]?.guide_url,target,frage);
 }
});

test('the German tado X Vaillant adapter identification and stop branch agree in both MCP profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html#tado-x-vaillant-305-adapter';
 const found=await call('ratgeber_suche',{frage:"Welchen Adapter brauche ich beim tado° X für ein Vaillant Heizkörperventil mit 30,5 mm Klemmanschluss?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["30,5 mm Klemmanschluss","700 100 001","4260012710533","separat erhältlich","verschiebe die Bestellung","wasserführenden Ventilkörper","https://cdn.bfldr.com/607DGEMS/at/hqb8tzxsq4cmchcjxsxtwhh/DE_SRTx_compatibility_Links.pdf#page=9","https://help.tado.com/de/articles/3405486-wie-montiere-ich-den-adapter-fur-vaillant-30-5-mm-heizkorperventile-damit-mein-smartes-heizkorper-thermostat-passt","#thermostat-tado-x-starter","26. November 2026"]) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German Bosch Dry 4000 filter questions retain OEM evidence in both guide profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/luftentfeuchter-ratgeber.html#bosch-dry-4000-aktivkohlefilter';
 const found=await call('ratgeber_suche',{frage:"Ist der Aktivkohlefilter beim Bosch Dry 4000 dabei?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["D4000-EU","7733703558","4069143047774","Staubfilter im Lufteintrittsgitter integriert","7733703602","2er-Pack","verschiebe den Kauf","https://www.bosch-homecomfort.com/de/de/ocs/wohngebaeude/dry-4000-20990506-p/","https://www.bosch-home.com/de/de/product/7733703602","https://bosch-de-de.boschhc-documents.com/download/pdf/file/6721890171#page=10","#luftentfeuchter-30-tage-preischeck","26. November 2026"]) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German Meaco Arete 20L comparison retains the matched table and package identifiers in both guide profiles',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/meacodry-arete-one-test.html#one-oder-two';
 const found=await call('ratgeber_suche',{frage:"Was ist im kalten Keller der Unterschied zwischen Meaco Arete One 20L und Two 20L?",sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ["3,40 L/24 h","180 W","3,35 L/24 h","176 W","8,50 L/24 h","216 W","207 W","38 / 40 / 50 dB","5060409601746","5060409605058","5060409604617","behalte ihn","https://eu.meaco.com/products/meacodry-arete-one-20l-luftentfeuchter-luftreiniger","https://eu.meaco.com/products/meacodry-arete-two-20l-luftentfeuchter-luftreiniger","https://cdn.shopify.com/s/files/1/0371/8378/3043/files/AreteOne_20L25L_Manual_DE01.pdf#page=23","https://cdn.shopify.com/s/files/1/0371/8378/3043/files/AreteTwo_20_x3a_25L_Manual_DE05.pdf#page=25","#raumgroesse"]) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German PortaSplit versus Monoblock evidence links only to the two matching decisions',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/portasplit-vs-monoblock.html#bauart-vor-angebot';
 const found=await call('ratgeber_suche',{frage:'PortaSplit vs. Monoblock',sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ['4048164116478','Außenplatz','Abluft','warte mit dem Kauf',
    '/guide/midea-portasplit-kaufen.html#portasplit-original-angebot',
    '/guide/midea-portasplit-ausverkauft-alternativen.html#option-3-monoblock']) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German original PortaSplit delivery evidence keeps the quantity, date and pickup distinction',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/midea-portasplit-kaufen.html#portasplit-liefertermin-pruefen';
 const found=await call('ratgeber_suche',{frage:'Wann wird die PortaSplit geliefert?',sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const value of ['4048164116478','Postleitzahl','Ankunftstag','Abholbestätigung','zwei vollständige Sets',
    'verschiebe die Bestellung','https://solarhandel24.de/products/midea-portasplit-klimaanlage',
    'https://www.obi.de/markt/services/abholung-express',
    '/guide/klimaanlage-wann-kaufen.html#kaufzeitpunkt-rechner']) assert(textOf(full).includes(value),value);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German FM Solar mobile AC evidence distinguishes the new installation limits and sources',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/midea-portasplit-ausverkauft-alternativen.html#fm-solar-yfg-montage';
 const found=await call('ratgeber_suche',{frage:'YFG-12H/FC6-W Dachfenster',sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const f of ['4251933818361','20 cm zwischen Fensterrahmen und Außenwandkante','für Dachfenster ungeeignet',
                 '2 m','kannst du warten','_06.2026_Anleitung.pdf#page=23','www.obi.de/p/2191166731490',
                 '#option-3-monoblock']) assert(textOf(full).includes(f),f);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});

test('German attic cooling without crossflow keeps measurements and sources in both readers',async()=>{
 const {env}=assetEnv();
 const pfad='https://getecoback.com/guide/dachgeschoss-kuehlen.html#dachgeschoss-ohne-durchzug';
 const found=await call('ratgeber_suche',{frage:'Dachgeschoss kühlen ohne Durchzug',sprache:'de',max:1},env);
 assert(textOf(found).includes('Abschnitt: '+pfad));
 const full=await call('ratgeber_lesen',{pfad},env);
 assert.equal(full.isError,false);
 assert.deepEqual(await call('ecoback_werkzeug_ausfuehren',{name:'ratgeber_lesen',eingaben:{pfad}},env,true),full);
 for(const f of ['draußen im Schatten','sicher möglich','29 °C','24 °C','den Kauf verschieben',
                 'www.umweltbundesamt.de','www.verbraucherzentrale.de','#bauart-vor-angebot'])
   assert(textOf(full).includes(f),f);
 assert(!textOf(full).includes('https://www.amazon.de/'));
});
