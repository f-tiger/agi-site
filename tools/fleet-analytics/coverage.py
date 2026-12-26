#!/usr/bin/env python3
"""Complete consent-controlled GA4 coverage after ALL page generators.

One opt-in channel per public page. The explicit fleet registry maps AGI-owned
subdomains to its existing property; the other main sites keep their own IDs.
"""
import argparse
import hashlib
import json
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
REGISTRY = json.loads((HERE / 'registry.json').read_text())
STATIC_REGISTRY = {k: v for k, v in REGISTRY.items() if not v.get('external')}
FILES = ['consent.mjs', 'collector.mjs', 'consent.css', 'frame.html', 'frame-loader.mjs', 'business.mjs', 'legacy.mjs', 'campaign.mjs', 'engagement.mjs']
SITES = {
    'agi': ('agiscorecard.com', 'G-FZXLMBB5QB'),
    'eco': ('getecoback.com', 'G-E2V0Q9SJ9V'),
    'bpj': ('baipiaoji.com', 'G-H79D948F4Z'),
    'tds': ('thedollscout.com', 'G-2SEHFY33H8'),
}
ASSET = '/analytics-assets/consent.mjs'
SKIP_DIRS = {'node_modules', '.git', '.wrangler'}
SOURCE_DIRS = {'agi': {'tools', 'docs'}, 'eco': set(), 'bpj': set(), 'tds': {'scripts', 'content', 'dist'}}

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.scripts, self.current, self.canonical, self.redirect = [], None, '', False
        self.title, self.in_title = '', False
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'title': self.in_title = True
        if tag == 'script':
            self.current = {'attrs': attrs, 'body': ''}
            self.scripts.append(self.current)
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href', '')
        if tag == 'meta' and attrs.get('http-equiv', '').lower() == 'refresh':
            self.redirect = True
    def handle_data(self, text):
        if self.in_title: self.title += text
        if self.current is not None:
            self.current['body'] += text
    def handle_endtag(self, tag):
        if tag == 'title': self.in_title = False
        if tag == 'script':
            self.current = None

def exemption(relative, page):
    if 'analytics-assets/' in relative:
        return 'internal-analytics-frame'
    if page.redirect:
        return 'redirect'
    if relative.startswith(('__ci/', '__probe/')) or relative in {'404.html', '500.html'}:
        return 'probe-or-error'
    if relative == 'packs-thanks.html' or relative.startswith('delivery/'):
        return 'private-purchase-delivery'
    if relative == 'widget.html' or re.search(r'(^|/)(widgets?|embed)/', relative):
        return 'embedded-widget'
    if re.search(r'(^|/)(members|account)\.html$', relative):
        return 'private-account-portal'
    if relative in {'studio/trade-tools/mcp/keys/index.html', 'en/studio/trade-tools/mcp/keys/index.html'}:
        return 'private-trade-mcp-keys'
    if relative in {'studio/quote-builder.html', 'en/studio/quote-builder.html'}:
        return 'isolated-client-quote-first-party-events'
    return None

def status(html, root, site):
    """Inspect executable scripts, not CSP hints, comments, or a stray gtag symbol."""
    page = Page(html)
    cfg = REGISTRY[site]
    measurement = cfg['id']
    host = urlparse(page.canonical).hostname
    assert host in cfg['hosts'], 'Unexpected canonical hostname: ' + str(host)
    loaders, ids, visited = [], set(), set()
    def inspect(text, name):
        ids.update(re.findall(r'\bG-[A-Z0-9]{8,}\b', text))
        if 'googletagmanager.com/gtag/js' in text:
            loaders.append(name)
    for script in page.scripts:
        attrs = script['attrs']
        if attrs.get('type', '').lower() in {'application/ld+json', 'application/json'}:
            continue
        src = attrs.get('src', '')
        if src:
            url = urlparse(src)
            if url.hostname in {'www.googletagmanager.com', 'googletagmanager.com'} and url.path == '/gtag/js':
                inspect(src, src)
            elif not url.hostname or url.hostname == host:
                prefix = cfg.get('assetPrefixes', [''])[cfg['hosts'].index(host)] if cfg.get('assetPrefixes') else ''
                file = (root / prefix / url.path.lstrip('/')).resolve()
                if not file.is_relative_to(root.resolve()) or not file.is_file():
                    raise AssertionError('Missing script asset: ' + src)
                if url.path == ASSET:
                    loaders.append('consent')
                    ids.add(attrs.get('data-ga4-id', ''))
                    assert attrs.get('data-ga4-host') == host, 'Wrong analytics hostname'
                    assert urlparse(attrs.get('data-ga4-page', '')).hostname == host, 'Missing public analytics page URL'
                    assert 'data-ga4-title' in attrs, 'Missing build-time page title'
                elif file not in visited:
                    visited.add(file)
                    inspect(file.read_text(), src)
        else:
            inspect(script['body'], 'inline')
    # Existing TDS document loader reads its ID from /js/config.js.
    if site == 'tds' and any('/document-assets/analytics.mjs' in x for x in loaders):
        ids.update(re.findall(r'G-[A-Z0-9]+', (root / 'js/config.js').read_text()))
    assert not (ids - {measurement}), f'Unexpected measurement ID(s): {ids - {measurement}}'
    # Some legacy inline loaders also contain their external source string. A
    # direct external tag plus its config is one loader; only executable sources count.
    assert len(loaders) <= 1, f'Duplicate GA4 loaders: {loaders}'
    if loaders:
        assert measurement in ids, 'Loader without the site measurement ID'
    return page, loaders

def migrate(html, measurement):
    """Remove only known Google entrypoints; leave event callbacks and D1 intact."""
    def script(match):
        page = Page(match[0])
        tag = page.scripts[0]
        if tag['attrs'].get('type') in {'application/json', 'application/ld+json'}: return match[0]
        ids = set(re.findall(r'\bG-[A-Z0-9]{8,}\b', tag['attrs'].get('src', '') + tag['body']))
        assert not (ids - {measurement}), f'Unexpected measurement ID(s): {ids - {measurement}}'
        src = urlparse(tag['attrs'].get('src', ''))
        if src.hostname in {'www.googletagmanager.com', 'googletagmanager.com'} and src.path == '/gtag/js':
            return ''
        if not src.hostname and '/' + src.path.lstrip('/') in {'/js/analytics.js', '/document-assets/analytics.mjs'}:
            return ''
        # BPJ outputs produced before the source generator migration. Keep its
        # first-party beacon and event callbacks in the surrounding inline block.
        body = match[0]
        body = re.sub(r"var s = document\.createElement\('script'\);\s*s\.async = true;\s*s\.src = 'https://www\.googletagmanager\.com/gtag/js\?id=G-[A-Z0-9]+';\s*document\.head\.appendChild\(s\);", '', body)
        return body
    return re.sub(r'<script\b[^>]*>[\s\S]*?</script\s*>', script, html, flags=re.I)

def version():
    static_bytes = (json.dumps(STATIC_REGISTRY, indent=2) + '\n').encode()
    return hashlib.sha256(b''.join((HERE / n).read_bytes() for n in FILES) + static_bytes).hexdigest()[:12]

def install_assets(root, site):
    cfg = REGISTRY[site]
    allowed = {host: c['id'] for c in STATIC_REGISTRY.values() for host in c['hosts']}
    for prefix in cfg.get('assetPrefixes', ['']):
        target = root / prefix / 'analytics-assets'
        target.mkdir(parents=True, exist_ok=True)
        for name in FILES: (target / name).write_bytes((HERE / name).read_bytes())
        (target / 'registry.mjs').write_text('export const allowed = ' + json.dumps(allowed, sort_keys=True) + ';\n')
        # no-transform applies ONLY to the isolated analytics document, preserving
        # the normal site's Cloudflare beacon and keeping the frame truly empty.
        headers = root / prefix / '_headers'
        text = headers.read_text() if headers.exists() else ''
        text = re.sub(r'\n?# FLEET-GA4-HEADERS\n[\s\S]*?# /FLEET-GA4-HEADERS\n?', '', text)
        text += '\n# FLEET-GA4-HEADERS\n/analytics-assets/frame.html\n  Cache-Control: public, max-age=0, must-revalidate, no-transform\n  X-Robots-Tag: noindex, nofollow\n/analytics-assets/frame\n  Cache-Control: public, max-age=0, must-revalidate, no-transform\n  X-Robots-Tag: noindex, nofollow\n# /FLEET-GA4-HEADERS\n'
        headers.write_text(text)

def _strip_js_comments(source):
    return re.sub(r'/\*[\s\S]*?\*/|(?<!:)//[^\n]*', '', source)

def build_external_ssr(root, site, write=False):
    raw_root = Path(root)
    if not raw_root.is_absolute() and not raw_root.exists() and (REPO_ROOT / raw_root).exists():
        resolved = (REPO_ROOT / raw_root).resolve()
    else:
        resolved = raw_root.resolve()
    cfg = REGISTRY[site]
    measurement = cfg['id']
    release = version()
    host = cfg['hosts'][0]
    allowed_ids = {measurement, 'G-FZXLMBB5QB'}

    wrangler_file = resolved / 'wrangler.jsonc'
    marketing_layout = resolved / 'src/app/(marketing)/layout.tsx'
    analytics_engine = resolved / 'src/lib/telemetry/siteready-analytics.ts'
    analytics_comp = resolved / 'src/components/SiteReadyAnalytics.tsx'
    dpp_dir = resolved / 'src/app/(dpp)'
    dpp_layout = dpp_dir / 'layout.tsx'

    for req_file in (wrangler_file, marketing_layout, analytics_engine, analytics_comp, dpp_layout):
        assert req_file.is_file(), f'Missing required SSR analytics file: {req_file}'

    wrangler_text = wrangler_file.read_text()
    assert re.search(rf'"NEXT_PUBLIC_SITEREADY_GA_ID"\s*:\s*"{re.escape(measurement)}"', wrangler_text), (
        f'wrangler.jsonc missing NEXT_PUBLIC_SITEREADY_GA_ID={measurement}'
    )

    m_layout_code = _strip_js_comments(marketing_layout.read_text())
    assert '<SiteReadyAnalytics' in m_layout_code, '(marketing)/layout.tsx missing <SiteReadyAnalytics />'
    engine_text = analytics_engine.read_text()
    comp_text = analytics_comp.read_text()
    assert 'analytics_storage: "denied"' in engine_text and 'client_storage: "none"' in engine_text, (
        'siteready-analytics.ts missing cookieless Consent Mode v2 invariants'
    )
    assert 'googletagmanager.com/gtag/js' in comp_text, 'SiteReadyAnalytics.tsx missing gtag.js loader'

    # Scan non-test SSR source + wrangler.jsonc for any foreign G-* measurement ID leak
    found_ids = set(re.findall(r'\bG-[A-Z0-9]{8,}\b', wrangler_text))
    for src_file in sorted((resolved / 'src').rglob('*')):
        if not src_file.is_file() or src_file.suffix not in {'.ts', '.tsx', '.js', '.mjs'}:
            continue
        rel_parts = src_file.relative_to(resolved).parts
        if 'tests' in rel_parts or '__tests__' in rel_parts or src_file.name.endswith(('.test.ts', '.test.tsx')):
            continue
        found_ids.update(re.findall(r'\bG-[A-Z0-9]{8,}\b', src_file.read_text()))
    assert measurement in found_ids, f'Configured measurement ID {measurement} not found in SSR source'
    foreign_ids = found_ids - allowed_ids
    assert not foreign_ids, f'Unexpected foreign GA4 measurement ID(s) in {site}: {sorted(foreign_ids)}'

    records = []
    for route in cfg.get('publicRoutes', []):
        clean = route.strip('/')
        page_file = (
            resolved / 'src/app/(marketing)/page.tsx'
            if not clean
            else resolved / 'src/app/(marketing)' / clean / 'page.tsx'
        )
        assert page_file.is_file(), f'Missing (marketing) route page for {route}: {page_file}'
        records.append({
            'file': page_file.relative_to(resolved).as_posix(),
            'url': f'https://{host}{route}',
            'mode': 'consent',
        })

    # Verify statutory (dpp) customer-document isolation: zero GA4, zero cookies, zero external Google Fonts
    dpp_01_files = list((dpp_dir / '01').rglob('*')) if (dpp_dir / '01').is_dir() else []
    dpp_p_files = list((dpp_dir / 'p').rglob('*')) if (dpp_dir / 'p').is_dir() else []
    assert any(f.is_file() for f in dpp_01_files), 'Missing (dpp)/01/** statutory route handlers'
    assert any(f.is_file() for f in dpp_p_files), 'Missing (dpp)/p/** statutory route handlers'

    for dpp_file in sorted(dpp_dir.rglob('*')):
        if not dpp_file.is_file() or dpp_file.suffix not in {'.ts', '.tsx', '.js', '.mjs', '.css'}:
            continue
        rel_dpp = dpp_file.relative_to(resolved).as_posix()
        code = _strip_js_comments(dpp_file.read_text())
        assert 'SiteReadyAnalytics' not in code and 'FleetGa4Bridge' not in code, f'Analytics mounted in DPP file: {rel_dpp}'
        assert 'googletagmanager.com' not in code, f'Google Tag Manager leak in DPP file: {rel_dpp}'
        dpp_ids = re.findall(r'\bG-[A-Z0-9]{8,}\b', code)
        assert not dpp_ids, f'GA4 ID leak in DPP file {rel_dpp}: {dpp_ids}'
        assert not re.search(r'document\.cookie|cookies\(\)\.set|headers\.(?:set|append)\(\s*[\'"]set-cookie[\'"]|[\'"]Set-Cookie[\'"]\s*:', code, re.I), (
            f'Cookie mutation in DPP file: {rel_dpp}'
        )
        assert 'fonts.googleapis.com' not in code and 'fonts.gstatic.com' not in code and 'next/font/google' not in code, (
            f'External Google Fonts leak in DPP file: {rel_dpp}'
        )

    for ex in cfg.get('excludedRoutes', []):
        records.append({
            'file': ex['layout'],
            'prefix': ex['prefix'],
            'mode': 'excluded',
            'reason': ex['reason'],
        })

    report = {
        'site': site,
        'hosts': cfg['hosts'],
        'measurementId': measurement,
        'runtime': cfg.get('runtime', 'ssr'),
        'version': release,
        'records': records,
    }
    print(json.dumps({
        'site': site,
        'runtime': cfg.get('runtime', 'ssr'),
        'pages': len(records),
        'repaired': 0,
        'consent': sum(r['mode'] == 'consent' for r in records),
        'existing': 0,
        'excluded': [r for r in records if r['mode'] == 'excluded'],
    }))
    return report

def build(root, site, write=False):
    if REGISTRY[site].get('external'):
        return build_external_ssr(root, site, write=write)
    root = Path(root).resolve()
    cfg = REGISTRY[site]
    measurement = cfg['id']
    release = version()
    if write:
        install_assets(root, site)
    records, changed = [], []
    for file in sorted(root.rglob('*.html')):
        relative = file.relative_to(root).as_posix()
        if set(file.relative_to(root).parts[:-1]) & SKIP_DIRS or file.relative_to(root).parts[0] in SOURCE_DIRS.get(site, set()):
            continue
        html = file.read_text()
        page = Page(html)
        exception = exemption(relative, page)
        if exception:
            records.append({'file': relative, 'mode': 'excluded', 'reason': exception})
            continue
        if write: html = migrate(html, measurement)
        page, loaders = status(html, root, site)
        host = urlparse(page.canonical).hostname
        assert not loaders or loaders == ['consent'], 'Legacy GA4 loader bypasses consent: ' + relative
        if not loaders:
            assert page.canonical and urlparse(page.canonical).hostname == host, 'Missing same-site canonical: ' + relative
            assert '</body>' in html.lower(), 'Missing body close: ' + relative
            if not write:
                raise AssertionError('Missing GA4 loader: ' + relative)
            css_tag = f'<link rel="stylesheet" href="/analytics-assets/consent.css?v={release}">'
            script_tag = f'<script type="module" src="{ASSET}?v={release}" data-ga4-id="{measurement}" data-ga4-host="{host}" data-ga4-page="{escape(page.canonical, quote=True)}" data-ga4-title="{escape(page.title, quote=True)}"></script>'
            if '</head>' in html.lower():
                html = re.sub('</head>', lambda _: css_tag + '</head>', html, count=1, flags=re.I)
                html = re.sub('</body>', lambda _: script_tag + '</body>', html, count=1, flags=re.I)
            else:
                html = re.sub('</body>', lambda _: css_tag + script_tag + '</body>', html, count=1, flags=re.I)
            file.write_text(html)
            changed.append(relative)
            page, loaders = status(html, root, site)
        if write and loaders == ['consent']:
            html = re.sub(r'(/analytics-assets/consent\.(?:mjs|css))\?v=[a-zA-Z0-9.-]+', lambda m: m[1]+'?v='+release, html)
            head_end = html.lower().find('</head>')
            css_re = re.compile(r'<link\s+rel="stylesheet"\s+href="/analytics-assets/consent\.css\?v=[a-zA-Z0-9.-]+"\s*/?>', re.I)
            m_css = css_re.search(html)
            if head_end != -1 and m_css and m_css.start() > head_end:
                css_el = m_css.group(0)
                html = html[:m_css.start()] + html[m_css.end():]
                html = re.sub('</head>', lambda _: css_el + '</head>', html, count=1, flags=re.I)
            file.write_text(html)
        records.append({'file': relative, 'url': page.canonical, 'mode': 'consent' if loaders == ['consent'] else 'existing'})
    report = {'site': site, 'hosts': cfg['hosts'], 'measurementId': measurement, 'version': release, 'assets': FILES + ['registry.mjs'], 'records': records}
    if write:
        for prefix in cfg.get('assetPrefixes', ['']):
            (root / prefix / 'analytics-assets/coverage.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'site': site, 'pages': len(records), 'repaired': len(changed), 'consent': sum(r['mode'] == 'consent' for r in records), 'existing': sum(r['mode'] == 'existing' for r in records), 'excluded': [r for r in records if r['mode'] == 'excluded']}))
    return report

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--site', choices=REGISTRY, required=True)
    p.add_argument('--out')
    p.add_argument('--write', action='store_true')
    a = p.parse_args()
    build(a.out or REGISTRY[a.site]['root'], a.site, a.write)
