"""Read-only winter edition audit. Each hyperlink is counted once per rendered anchor."""
import argparse
import collections
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

from build_winter_publication import archived, CHANNEL, HOME_VIDEOS, VIDEOS, ROOT, PRICE_LABEL, AMOUNT
from build_llmstxt import BASE, URL_RE


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.robots=[]
        self.email=[]
        self.players=[]
        self.frames=[]
        self.resources=[]

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a':self.links.append(a.get('href',''))
        if tag=='meta' and a.get('name')=='robots':self.robots.append(a.get('content',''))
        if tag=='input' and a.get('type')=='email':self.email.append(a)
        if tag=='button' and 'data-short' in a:self.players.append(a['data-short'])
        if tag=='iframe':self.frames.append(a.get('src',''))
        if tag in ('script','iframe','img','source','link'):self.resources.append(a.get('src') or a.get('href',''))


def verify(site):
    errors=[]
    counts=collections.Counter()
    mapped={route+'.html':[v[0]] for route,v in VIDEOS.items()}
    for p in sorted(site.rglob('*.html')):
        route='/'+p.relative_to(site).as_posix()
        s=p.read_text()
        d=Page()
        d.feed(s)
        counts['html']+=1
        checks={}
        if archived(route):
            counts['archived']+=1
            checks['archive policy']=d.robots==['noindex, nofollow']
        checks['original Amazon tag']=True
        for link in d.links:
            url=urlsplit(link)
            if url.hostname not in ('amazon.de','www.amazon.de'):continue
            counts['amazon_de_links']+=1
            if url.path.startswith('/gp/help/'):
                counts['amazon_help_links']+=1
                continue
            counts['amazon_commercial_links']+=1
            checks['original Amazon tag'] &= parse_qs(url.query).get('tag')==['getecoback-21']
        checks['weak CTA']='Preis vor Ort prüfen' not in s
        checks['product price slots']=route=='/fuer-betriebe.html' or not re.search(r'<(?:span|div) class="(?:pr|price)">[^<]*'+AMOUNT,s)
        checks['static product price from']=not any(re.search(r'>\s*(?:€+ · )?ab\s',m[0]) for m in PRICE_LABEL.finditer(s))
        checks['legacy English copy']=not (route.startswith('/guide/') and re.search('The units recommended below|The models recommended below',s,re.I))
        checks['newsletter form']=not any('radar' in str(a) or 'subscribe' in str(a) for a in d.email) and not re.search(r'<form[^>]*(?:class="eb-radar"|id="radar-form")|fetch\(["\']/api/(?:subscribe|sub2)',s)
        if route=='/index.html':
            checks['homepage links']=not any(archived(x) for x in d.links if x.startswith('/'))
        if route=='/index.html' or route.startswith('/guide/') and p.name in mapped:
            counts['shorts_pages']+=1
            checks['video IDs']=d.players==([VIDEOS[k][0] for k in HOME_VIDEOS] if route=='/index.html' else mapped[p.name])
            checks['no embedded or preloaded Google video']=not any(re.search(r'youtube(?:-nocookie)?\.com|ytimg\.com',x) for x in d.resources)
        checks['channel in footer']=route.startswith(('/widgets/','/analytics-assets/')) or any(CHANNEL in tag for tag in re.findall(r'<footer\b.*?</footer>',s,re.S))
        errors.extend((route,reason) for reason,ok in checks.items() if not ok)
    # Registry guides are evidence-only. Validate the composed files with the
    # same facts, commercial-link boundary and index policy as production.
    from check_auto_content_release import check_document, read_state
    state, ledger = read_state(ROOT)
    for route, entry in state['pages'].items():
        check_document((site/route.lstrip('/')).read_text(), route, entry, ledger['pages'][route], winter_edition=True)
    urls=[e.text for e in ET.parse(site/'sitemap.xml').findall('{*}url/{*}loc')]
    errors.extend((url,'archived sitemap URL') for url in urls if archived(url))
    counts['sitemap']=len(urls)
    # Read final generated discovery artifacts, after the archive policy has
    # classified the HTML. There must still be a useful winter entry on both.
    for name in ('llms.txt', 'llms-full.txt'):
        links={url for url in URL_RE.findall((site/name).read_text()) if url.startswith(BASE+'/')}
        invalid=sorted(url for url in links if archived(url))
        counts[name+'_archived_links']=len(invalid)
        errors.extend((url,'archived AI discovery URL in '+name) for url in invalid)
        if not any(urlsplit(url).path=='/guide/luftentfeuchter-ratgeber.html' for url in links):
            errors.append((name,'missing German dehumidifier guide in AI discovery'))

    print(dict(counts))
    for item in errors[:30]: print(*item)
    if errors:raise SystemExit(f'{len(errors)} violations')
    print('PASS: price slots, legacy CTAs, known English paragraph, newsletter, index policy, PartnerNet and Shorts')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--site',type=Path,default=ROOT/'site')
    verify(parser.parse_args().site)
