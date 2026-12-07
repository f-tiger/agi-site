#!/usr/bin/env python3
"""Use an approved product page for a reviewed, exact model query.

Other queries stay searches, including different model suffixes, accessories,
bundles and comparisons. A model token alone inside a longer search does not
identify the offered product. Keep the site's existing affiliate tag on links
that do go directly to a German product page.
"""
import glob, json, os, re, sys, urllib.parse
from winter_products import PRODUCTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
TAG = "getecoback-21"

# Complete normalized search terms for the already verified German models.
# These include the branded forms emitted by the current page builders.
VERIFIED_QUERIES = {
    "B07KJYD1ZP": ("mpph 09crn7", "comfee mpph 09crn7"),
    "B07KJX6RDK": (
        "mddf 20den7",
        "comfee mddf 20den7",
        "comfee mddf 20den7 luftentfeuchter",
        "comfee mddf 20den7 ohne wf",
    ),
    "B07NC5CP6F": ("pac n90 eco silent", "de longhi pac n90 eco silent", "delonghi pac n90 eco silent"),
    "B08VWSP8FW": ("kraftwerk smart 12k", "klarstein kraftwerk smart 12k"),
    "B0F3XL6LK6": ("pac ap98", "pinguino gentlejet pac ap98", "de longhi pinguino gentlejet pac ap98"),
    "B0D2Q8DF1M": ("meacodry arete two 12l", "meaco arete two 12l", "meacodry arete two 12l luftentfeuchter"),
    "B09477NMMJ": ("meacodry arete one 25l", "meaco arete one 25l", "meacodry arete one 25l luftentfeuchter"),
    "B08T9HDMCZ": ("trotec ttk 53 e", "trotec ttk 53 e luftentfeuchter"),
    "B0BWFPKH28": ("könighaus infrarotheizung eco 600 w weiß", "könighaus p600 eco 600 w"),
    "B0G2T5J493": ("fritz smart thermo 302 20003120", "fritz smart thermo 302"),
}
ASIN_BY_QUERY = {query: asin for asin, queries in VERIFIED_QUERIES.items() for query in queries}

for product in PRODUCTS.values():
    if product['asin']:
        for raw in (product['query'], product['name']):
            key = re.sub(r'[\W_]+', ' ', raw.lower()).strip()
            if key:
                ASIN_BY_QUERY.setdefault(key, product['asin'])

CATALOG_PATH = os.path.join(ROOT, "data", "product-catalog.json")
if os.path.exists(CATALOG_PATH):
    with open(CATALOG_PATH, encoding="utf-8") as _fh:
        for product in json.load(_fh).get("products", []):
            if product.get("status") == "verified" and product.get("asin"):
                for raw in (product["query"], product["name"]):
                    key = re.sub(r"[\W_]+", " ", raw.lower()).strip()
                    if key:
                        ASIN_BY_QUERY.setdefault(key, product["asin"])

try:
    from build_structure import MODEL_ASIN as _STRUCT_MODEL_ASIN
    for _mname, _masin in _STRUCT_MODEL_ASIN.items():
        if _masin:
            _mkey = re.sub(r"[\W_]+", " ", _mname.lower()).strip()
            if _mkey:
                ASIN_BY_QUERY.setdefault(_mkey, _masin)
except Exception:
    pass

SEARCH = re.compile(
    r'''(?P<quote>["'])https://www[.]amazon[.]de/s[?]k=(?P<term>[^"'&<>\s#]+)&(?:amp;)?tag='''
    + re.escape(TAG)
    + r'''(?P=quote)'''
)


def asin_for(term_raw):
    """Return the approved ASIN only for a complete reviewed query."""
    decoded = urllib.parse.unquote_plus(term_raw).lower()
    query = re.sub(r"[\W_]+", " ", decoded).strip()
    return ASIN_BY_QUERY.get(query)


def rewrite(html):
    def sub(m):
        asin = asin_for(m["term"])
        return f"{m['quote']}https://www.amazon.de/dp/{asin}?tag={TAG}{m['quote']}" if asin else m.group(0)
    return SEARCH.subn(sub, html)


def main():
    touched, links = 0, 0
    for path in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
        html = open(path, encoding="utf-8").read()
        new, _ = rewrite(html)
        n = sum(1 for _ in SEARCH.finditer(html)) - sum(1 for _ in SEARCH.finditer(new))
        if new != html:
            open(path, "w", encoding="utf-8").write(new)
            touched += 1
            links += n

    # Reviewed exact queries use their product page. Every direct link
    # must retain the approved German affiliate tag.
    leaks, untagged = [], []
    for path in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
        html = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, ROOT)
        for m in SEARCH.finditer(html):
            if asin_for(m["term"]):
                leaks.append(f"{rel}: {urllib.parse.unquote_plus(m['term'])}")
        for m in re.finditer(r'https://www\.amazon\.de/dp/([A-Z0-9]{10})(\?tag=([\w-]+))?', html):
            if m.group(3) != TAG:
                untagged.append(f"{rel}: /dp/{m.group(1)}")
    if leaks:
        print(f"build_asin_links: {len(leaks)} verified model(s) still sent to a search page:")
        for l in leaks[:10]:
            print("  " + l)
        return 1
    if untagged:
        print(f"build_asin_links: {len(untagged)} direct link(s) missing tag={TAG}:")
        for u in untagged[:10]:
            print("  " + u)
        return 1
    dp = sum(len(re.findall(r'amazon\.de/dp/[A-Z0-9]{10}', open(p, encoding="utf-8").read()))
             for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True))
    print(f"build_asin_links: {links} search link(s) on {touched} page(s) repointed to a product page; "
          f"{dp} direct links sitewide, all tagged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
