// SSRF-safe reciprocal backlink & self-hosted SVG badge verifier for BaiPiaoJi Dual Fast-Track Gate.
// POST /api/verify-badge { url } -> verifies live crawlable dofollow link/badge to https://baipiaoji.com
// without exposing any submitter PII.

export const MAX_VERIFY_HTML_BYTES = 512 * 1024; // 512 KiB strict cap
export const VERIFY_TIMEOUT_MS = 5_000; // 5s strict timeout
export const MAX_REDIRECT_HOPS = 3;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex, nofollow',
    },
  });

function parseIpv4Octets(host) {
  const parts = host.split('.');
  if (parts.length !== 4) return null;
  const octets = [];
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null;
    if (part.length > 1 && part.startsWith('0')) return null;
    const n = Number(part);
    if (!Number.isInteger(n) || n < 0 || n > 255) return null;
    octets.push(n);
  }
  return octets;
}

export function isBlockedIpOrInternalHost(rawHost) {
  const host = String(rawHost || '').trim().replace(/\.$/, '').toLowerCase();
  if (!host) return true;

  // Strip IPv6 brackets if present
  const unbracketed = host.startsWith('[') && host.endsWith(']') ? host.slice(1, -1) : host;

  // Block ANY IPv6 literal (loopback ::1, unspecified ::, link-local fe80::/10, ULA fc00::/7, IPv4-mapped ::ffff:*, or public IPv6 literals without DNS domain)
  if (unbracketed.includes(':')) {
    return true;
  }

  // Block localhost, local/internal/reserved TLDs, DNS-to-IP reflectors, metadata hosts, and self-referential baipiaoji.com
  if (
    unbracketed === 'localhost' ||
    unbracketed === 'localhost.localdomain' ||
    unbracketed.endsWith('.localhost.localdomain') ||
    unbracketed === 'metadata.goog' ||
    unbracketed.endsWith('.metadata.goog') ||
    /\.(?:localhost|local|internal|lan|home|arpa|invalid|test|example)$/.test(unbracketed) ||
    /^(?:.+\.)?(?:nip\.io|sslip\.io|xip\.io|localtest\.me|lvh\.me|traefik\.me|rbndr\.us|vcap\.me|localho\.st|1u\.ms|nip\.dev|baddns\.com)$/.test(unbracketed) ||
    unbracketed === 'baipiaoji.com' ||
    unbracketed.endsWith('.baipiaoji.com')
  ) {
    return true;
  }

  // Block integer/hex/octal encoded IPv4 tricks (e.g. 2130706433, 0x7f000001, 0177.0.0.1)
  if (/^(?:0x[0-9a-f]+|\d+)$/i.test(unbracketed) || /^[0-9x.a-f]+$/i.test(unbracketed) && !/[g-z]/.test(unbracketed) && /^\d/.test(unbracketed) && !parseIpv4Octets(unbracketed)) {
    const allNumericOrHexLabels = unbracketed.split('.').every((lbl) => /^(?:0x[0-9a-f]+|\d+)$/i.test(lbl));
    if (allNumericOrHexLabels) return true;
  }

  // Check standard dotted-quad IPv4 ranges explicitly (and reject raw IPv4 hosts for SaaS badge verification)
  const octets = parseIpv4Octets(unbracketed);
  if (octets) {
    const [a, b] = octets;
    if (
      a === 0 || // 0.0.0.0/8
      a === 10 || // 10.0.0.0/8
      a === 127 || // 127.0.0.0/8
      (a === 169 && b === 254) || // 169.254.0.0/16 cloud metadata / link-local
      (a === 172 && b >= 16 && b <= 31) || // 172.16.0.0/12
      (a === 192 && b === 168) || // 192.168.0.0/16
      (a === 100 && b >= 64 && b <= 127) || // 100.64.0.0/10 CGNAT
      a >= 224 // multicast & reserved 224.0.0.0/4, 240.0.0.0/4
    ) {
      return true;
    }
    // Reject bare public IPv4 addresses as well (commercial SaaS tools must use a domain name)
    return true;
  }

  // Require valid multi-label DNS hostname with alphabetic public TLD
  if (!unbracketed.includes('.')) return true;
  const labels = unbracketed.split('.');
  const tld = labels[labels.length - 1];
  if (!/^[a-z]{2,24}$/.test(tld)) return true;
  for (const label of labels) {
    if (!/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label)) return true;
  }

  return false;
}

export function validateBadgeTargetUrl(rawUrl) {
  let candidate = String(rawUrl || '').trim().slice(0, 300);
  if (!candidate) return { ok: false, reason: 'empty_url' };
  if (!/^[a-z][a-z0-9+.-]*:/i.test(candidate) && /^[a-z0-9.-]+\.[a-z]{2,}(?:\/.*)?$/i.test(candidate)) {
    candidate = `https://${candidate}`;
  }
  let parsed;
  try {
    parsed = new URL(candidate);
  } catch {
    return { ok: false, reason: 'invalid_url' };
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    return { ok: false, reason: 'unsupported_scheme' };
  }
  if (parsed.username || parsed.password) {
    return { ok: false, reason: 'credentials_blocked' };
  }
  const host = parsed.hostname.replace(/\.$/, '').toLowerCase();
  if (isBlockedIpOrInternalHost(host)) {
    return { ok: false, reason: 'ssrf_blocked_host' };
  }
  if (parsed.port && parsed.port !== '80' && parsed.port !== '443') {
    return { ok: false, reason: 'non_standard_port_blocked' };
  }
  const bareHost = host.replace(/^www\./, '');
  if (!bareHost.includes('.')) {
    return { ok: false, reason: 'ssrf_blocked_host' };
  }
  parsed.hash = '';
  return {
    ok: true,
    href: parsed.toString(),
    origin: `${parsed.protocol}//${host}`,
    canonicalHttpsOrigin: `https://${host}`,
    host,
    bareHost,
    pathname: parsed.pathname || '/',
  };
}

const BADGE_SVG_SRC_RE = /^https?:\/\/(?:www\.)?baipiaoji\.com\/(?:(?:assets\/)?(?:featured-badge|badge)\.svg|badge\/[a-z0-9][a-z0-9-]{0,80}\.svg)(?:[?#].*)?$/i;

const SHARED_CODE_HOSTS = new Set([
  'github.com',
  'gist.github.com',
  'gitlab.com',
  'bitbucket.org',
  'codeberg.org',
  'npmjs.com',
  'pypi.org',
  'huggingface.co',
  'crates.io',
]);

function isSharedCodeHost(bareHost) {
  return SHARED_CODE_HOSTS.has(String(bareHost || '').toLowerCase());
}

const NAMED_HTML_ENTITIES = Object.assign(Object.create(null), {
  colon: ':',
  semi: ';',
  nbsp: '\u00A0',
  nonbreakingspace: '\u00A0',
  zerowidthspace: '\u200B',
  nobreak: '\u2060',
  negativethinspace: '\u200B',
  negativemediumspace: '\u200B',
  negativethickspace: '\u200B',
  negativeverythinspace: '\u200B',
  thinspace: '\u2009',
  mediumspace: '\u205F',
  thickspace: '\u2005',
  ensp: '\u2002',
  emsp: '\u2003',
  emsp13: '\u2004',
  emsp14: '\u2005',
  numsp: '\u2007',
  puncsp: '\u2008',
  thinsp: '\u2009',
  hairsp: '\u200A',
  verythinspace: '\u200A',
  applyfunction: '\u2061',
  af: '\u2061',
  invisibletimes: '\u2062',
  it: '\u2062',
  invisiblecomma: '\u2063',
  ic: '\u2063',
  zwj: '\u200D',
  zwnj: '\u200C',
  shy: '\u00AD',
  lrm: '\u200E',
  rlm: '\u200F',
  tab: '\t',
  newline: '\n',
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  apos: "'",
});

const INVISIBLE_UNICODE_RE = /[\u200B-\u200F\u202A-\u202E\u2060-\u206F\uFEFF\u00AD\u034F\u061C\u180E\u2800\u3164\uFFA0]/g;
const CSS_ZERO_VALUE_RE = /^(?:0+(?:\.0+)?|\.0+)%?$/;
const CSS_ZERO_LEN_RE = /^(?:0+(?:\.0+)?|\.0+)[a-z%]*$/;
const NON_CONTENT_CONTAINERS = new Set([
  'script', 'style', 'noscript', 'template', 'textarea', 'title',
  'iframe', 'xmp', 'noembed', 'noframes', 'plaintext',
]);
const VOID_HTML_TAGS = new Set([
  'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr',
]);
const TRACKED_HTML_ATTRS = new Set(['href', 'rel', 'style', 'hidden', 'name', 'content', 'src', 'width', 'height']);

export function decodeHtmlEntities(raw) {
  const s = String(raw || '');
  if (!s.includes('&')) return s;
  return s.replace(/&(?:#[xX]([0-9a-fA-F]+);?|#(\d+);?|([a-zA-Z][a-zA-Z0-9]{1,31});)/g, (full, hex, dec, named) => {
    if (hex !== undefined) {
      const trimmed = hex.replace(/^0+/, '');
      if (!trimmed || trimmed.length > 6) return '';
      const cp = parseInt(trimmed, 16);
      if (cp >= 1 && cp <= 0x10ffff && (cp < 0xd800 || cp > 0xdfff)) {
        return String.fromCodePoint(cp);
      }
      return '';
    }
    if (dec !== undefined) {
      const trimmed = dec.replace(/^0+/, '');
      if (!trimmed || trimmed.length > 7) return '';
      const cp = parseInt(trimmed, 10);
      if (cp >= 1 && cp <= 0x10ffff && (cp < 0xd800 || cp > 0xdfff)) {
        return String.fromCodePoint(cp);
      }
      return '';
    }
    if (named !== undefined) {
      const mapped = NAMED_HTML_ENTITIES[named.toLowerCase()];
      if (mapped !== undefined) return mapped;
    }
    return full;
  });
}

function stripCssComments(raw) {
  const s = String(raw || '');
  if (!s.includes('/*')) return s;
  let out = '';
  let i = 0;
  const n = s.length;
  while (i < n) {
    const start = s.indexOf('/*', i);
    if (start === -1) {
      out += s.slice(i);
      break;
    }
    out += s.slice(i, start);
    const end = s.indexOf('*/', start + 2);
    if (end === -1) break;
    i = end + 2;
  }
  return out;
}

function hasHiddenStyle(styleVal) {
  const raw = String(styleVal || '');
  if (!raw) return false;
  const cleaned = stripCssComments(raw);
  for (const rawDecl of cleaned.split(';')) {
    const colon = rawDecl.indexOf(':');
    if (colon === -1) continue;
    const prop = rawDecl.slice(0, colon).trim().toLowerCase();
    let val = rawDecl.slice(colon + 1).trim().toLowerCase();
    val = val.replace(/!\s*important\s*$/, '').trim();
    if (!val) continue;
    if (prop === 'display' && val === 'none') return true;
    if (prop === 'visibility' && (val === 'hidden' || val === 'collapse')) return true;
    if (prop === 'opacity' && CSS_ZERO_VALUE_RE.test(val)) return true;
    if ((prop === 'font-size' || prop === 'width' || prop === 'height') && CSS_ZERO_LEN_RE.test(val)) {
      return true;
    }
  }
  return false;
}

function isHiddenElement(attrMap) {
  return Boolean(attrMap && (attrMap.hidden || hasHiddenStyle(attrMap.style)));
}

function isZeroHtmlDimension(rawVal) {
  if (rawVal === undefined || rawVal === null) return false;
  const s = String(rawVal).trim().toLowerCase();
  if (!s) return false;
  if (CSS_ZERO_LEN_RE.test(s)) return true;
  const num = Number.parseFloat(s);
  return Number.isFinite(num) && num <= 0;
}

function isAsciiAlpha(code) {
  return (code >= 65 && code <= 90) || (code >= 97 && code <= 122);
}

function isAsciiWs(code) {
  return code === 32 || code === 9 || code === 10 || code === 13 || code === 12;
}

function isTagNameChar(code) {
  return (
    isAsciiAlpha(code) ||
    (code >= 48 && code <= 57) ||
    code === 45 || // '-'
    code === 58 // ':'
  );
}

// Single-pass monotonic O(N) HTML5 tag & attribute scanner (never backtracks on unclosed quotes/tags).
function scanHtmlTag(html, ltPos, inTargetAnchor = false, parseAttrs = true) {
  const n = html.length;
  let pos = ltPos + 1;
  if (pos >= n) return null;

  let isClose = false;
  if (html.charCodeAt(pos) === 47 /* '/' */) {
    isClose = true;
    pos++;
    if (pos >= n) return null;
  }

  if (!isAsciiAlpha(html.charCodeAt(pos))) return null;
  const nameStart = pos;
  pos++;
  while (pos < n && isTagNameChar(html.charCodeAt(pos))) {
    pos++;
  }
  const tagName = html.slice(nameStart, pos).toLowerCase();

  // Tag name must be followed by EOF, whitespace, '/', or '>'
  if (pos < n) {
    const boundary = html.charCodeAt(pos);
    if (!isAsciiWs(boundary) && boundary !== 47 /* '/' */ && boundary !== 62 /* '>' */) {
      return null;
    }
  }

  // attrMode: 0 = skip attrs, 1 = hidden/style only (for document ancestor/child stack), 2 = full tracked attrs
  let attrMode = 0;
  if (parseAttrs && !isClose && !NON_CONTENT_CONTAINERS.has(tagName)) {
    if (tagName === 'a' || tagName === 'meta' || (inTargetAnchor && tagName === 'img')) {
      attrMode = 2;
    } else if (!VOID_HTML_TAGS.has(tagName)) {
      attrMode = 1;
    }
  }
  let attrs =
    attrMode === 2
      ? {
          href: undefined,
          rel: undefined,
          style: undefined,
          hidden: false,
          name: undefined,
          content: undefined,
          src: undefined,
          width: undefined,
          height: undefined,
        }
      : null;
  let selfClosing = false;
  let closed = false;

  while (pos < n) {
    while (pos < n) {
      const c = html.charCodeAt(pos);
      if (isAsciiWs(c)) {
        pos++;
      } else if (c === 47 /* '/' */) {
        if (pos + 1 < n && html.charCodeAt(pos + 1) === 62 /* '>' */) {
          selfClosing = true;
          pos++;
          break;
        }
        pos++;
      } else {
        break;
      }
    }
    if (pos >= n) break;
    if (html.charCodeAt(pos) === 62 /* '>' */) {
      pos++;
      closed = true;
      break;
    }

    const attrStart = pos;
    while (pos < n) {
      const c = html.charCodeAt(pos);
      if (isAsciiWs(c) || c === 61 /* '=' */ || c === 62 /* '>' */ || c === 47 /* '/' */) {
        break;
      }
      pos++;
    }
    if (pos === attrStart) {
      // Stray '=' without attribute name; advance monotonically to prevent stall.
      pos++;
      continue;
    }
    const attrEnd = pos;

    while (pos < n && isAsciiWs(html.charCodeAt(pos))) pos++;
    let valStart = -1;
    let valEnd = -1;
    if (pos < n && html.charCodeAt(pos) === 61 /* '=' */) {
      pos++;
      while (pos < n && isAsciiWs(html.charCodeAt(pos))) pos++;
      if (pos < n) {
        const q = html.charCodeAt(pos);
        if (q === 34 /* '"' */ || q === 39 /* "'" */) {
          const qChar = q === 34 ? '"' : "'";
          pos++;
          valStart = pos;
          const closeQ = html.indexOf(qChar, pos);
          if (closeQ === -1) {
            // Unclosed quote extends cleanly to EOF without backtracking.
            pos = n;
            break;
          }
          valEnd = closeQ;
          pos = closeQ + 1;
        } else {
          valStart = pos;
          while (pos < n) {
            const c = html.charCodeAt(pos);
            if (isAsciiWs(c) || c === 62 /* '>' */) break;
            pos++;
          }
          valEnd = pos;
        }
      }
    }

    if (attrMode === 2) {
      const attrLen = attrEnd - attrStart;
      // Only slice/decode attribute names whose length matches one of the 9 tracked names (3..7 chars)
      if (attrLen >= 3 && attrLen <= 7) {
        const attrName = html.slice(attrStart, attrEnd).toLowerCase();
        if (TRACKED_HTML_ATTRS.has(attrName)) {
          const rawVal = valStart >= 0 ? html.slice(valStart, valEnd) : '';
          if (attrName === 'hidden') {
            attrs.hidden = true;
          } else {
            const val = rawVal.includes('&') ? decodeHtmlEntities(rawVal) : rawVal;
            if (attrName === 'rel') {
              attrs.rel = attrs.rel !== undefined ? `${attrs.rel} ${val}` : val;
            } else if (attrName === 'style') {
              attrs.style = attrs.style !== undefined ? `${attrs.style};${val}` : val;
            } else if (attrs[attrName] === undefined) {
              attrs[attrName] = val;
            }
          }
        }
      }
    } else if (attrMode === 1) {
      const attrLen = attrEnd - attrStart;
      if (attrLen === 5 || attrLen === 6) {
        const c0 = html.charCodeAt(attrStart) | 32;
        if (attrLen === 6 && c0 === 104 /* 'h' */) {
          if (html.slice(attrStart, attrEnd).toLowerCase() === 'hidden') {
            if (attrs === null) attrs = { hidden: true, style: undefined };
            else attrs.hidden = true;
          }
        } else if (attrLen === 5 && c0 === 115 /* 's' */) {
          if (html.slice(attrStart, attrEnd).toLowerCase() === 'style') {
            const rawVal = valStart >= 0 ? html.slice(valStart, valEnd) : '';
            const val = rawVal.includes('&') ? decodeHtmlEntities(rawVal) : rawVal;
            if (attrs === null) attrs = { hidden: false, style: val };
            else attrs.style = attrs.style !== undefined ? `${attrs.style};${val}` : val;
          }
        }
      }
    }
  }

  return { isClose, tagName, attrs, selfClosing, closed, nextPos: pos };
}

function findClosingContainerEnd(html, startPos, tagName) {
  const n = html.length;
  if (tagName === 'plaintext') return n;
  const tLen = tagName.length;
  let p = startPos;

  if (tagName === 'template') {
    let depth = 1;
    while (p < n && depth > 0) {
      const lt = html.indexOf('<', p);
      if (lt === -1) return n;
      if (html.startsWith('<!--', lt)) {
        const cEnd = html.indexOf('-->', lt + 4);
        p = cEnd === -1 ? n : cEnd + 3;
        continue;
      }
      if (lt + 1 < n && (html.charCodeAt(lt + 1) === 33 /* '!' */ || html.charCodeAt(lt + 1) === 63 /* '?' */)) {
        const gt = html.indexOf('>', lt + 2);
        p = gt === -1 ? n : gt + 1;
        continue;
      }
      const tag = scanHtmlTag(html, lt, false, false);
      if (!tag) {
        p = lt + 1;
        continue;
      }
      p = tag.nextPos;
      if (!tag.closed) return n;
      if (tag.tagName === 'template') {
        if (tag.isClose) depth--;
        else depth++;
      } else if (!tag.isClose && NON_CONTENT_CONTAINERS.has(tag.tagName)) {
        p = findClosingContainerEnd(html, p, tag.tagName);
      }
    }
    return p;
  }

  while (p < n) {
    const idx = html.indexOf('</', p);
    if (idx === -1) return n; // Unclosed raw-text / RCDATA container extends cleanly to EOF.
    const nameStart = idx + 2;
    if (nameStart + tLen <= n) {
      const candidate = html.slice(nameStart, nameStart + tLen).toLowerCase();
      if (candidate === tagName) {
        const afterIdx = nameStart + tLen;
        if (afterIdx < n) {
          const ch = html.charCodeAt(afterIdx);
          if (ch === 62 /* '>' */) return afterIdx + 1;
          if (isAsciiWs(ch) || ch === 47 /* '/' */) {
            const gt = html.indexOf('>', afterIdx);
            return gt === -1 ? n : gt + 1;
          }
        }
      }
    }
    p = idx + 2;
  }
  return n;
}

const BAIPIAOJI_HTTPS_HREF_RE = /^https:\/\/(?:www\.)?baipiaoji\.com\.?(?::443)?(?:[/?#]|$)/i;

function isBaipiaojiHref(rawHref) {
  if (!rawHref) return false;
  const trimmed = String(rawHref).trim();
  if (trimmed.length < 21 || !BAIPIAOJI_HTTPS_HREF_RE.test(trimmed)) return false;
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return false;
  }
  if (parsed.protocol !== 'https:') return false;
  const h = parsed.hostname.replace(/\.$/, '').toLowerCase();
  return h === 'baipiaoji.com' || h === 'www.baipiaoji.com';
}

function anchorHasVisibleText(rawText) {
  if (!rawText) return false;
  const decoded = rawText.includes('&') ? decodeHtmlEntities(rawText) : rawText;
  const visibleText = decoded
    .replace(INVISIBLE_UNICODE_RE, '')
    .replace(/\s+/g, ' ')
    .trim();
  return visibleText.length > 0;
}

export function inspectReciprocalBadgeHtml(rawHtml) {
  const html = String(rawHtml || '');
  if (!html) return { found: false, dofollow: false, badgeEmbedded: false, reason: 'empty_html' };

  const n = html.length;
  let i = 0;
  let verifiedResult = null;
  let sawNofollowLink = false;
  let sawSponsoredOrUgc = false;
  let sawEmptyAnchor = false;
  let currentAnchor = null;
  let nonTargetAnchorBase = -1;

  // Document-level amortized-O(1) element stack: blocks hidden ancestors and nested same-tag cloaking in strict O(N).
  const elStack = [];
  const tagCounts = Object.create(null);
  let hiddenDepth = 0;

  const pushEl = (tagName, isHidden) => {
    elStack.push({ tagName, isHidden });
    tagCounts[tagName] = (tagCounts[tagName] || 0) + 1;
    if (isHidden) hiddenDepth++;
  };

  const popEl = () => {
    const item = elStack.pop();
    if (!item) return null;
    tagCounts[item.tagName]--;
    if (item.isHidden) hiddenDepth--;
    return item;
  };

  const unwindTo = (baseLen) => {
    while (elStack.length > baseLen) {
      popEl();
    }
  };

  const finalizeAnchor = (anchor) => {
    if (!anchor) return;
    if (anchor.relTokens.includes('nofollow')) {
      sawNofollowLink = true;
      return;
    }
    if (anchor.relTokens.includes('sponsored') || anchor.relTokens.includes('ugc')) {
      sawSponsoredOrUgc = true;
      return;
    }
    const visible = !anchor.hidden && (anchor.hasVisibleImg || anchor.hasVisibleText);
    if (!visible) {
      sawEmptyAnchor = true;
      return;
    }
    if (!verifiedResult) {
      verifiedResult = {
        found: true,
        dofollow: true,
        badgeEmbedded: anchor.hasBadgeImg,
        reason: 'verified_dofollow_backlink',
      };
    } else if (anchor.hasBadgeImg && !verifiedResult.badgeEmbedded) {
      verifiedResult.badgeEmbedded = true;
    }
  };

  while (i < n) {
    const lt = html.indexOf('<', i);
    if (lt === -1) {
      if (currentAnchor && !currentAnchor.hidden && hiddenDepth === 0 && !currentAnchor.hasVisibleText) {
        if (anchorHasVisibleText(html.slice(i))) {
          currentAnchor.hasVisibleText = true;
        }
      }
      break;
    }

    if (lt > i && currentAnchor && !currentAnchor.hidden && hiddenDepth === 0 && !currentAnchor.hasVisibleText) {
      if (anchorHasVisibleText(html.slice(i, lt))) {
        currentAnchor.hasVisibleText = true;
      }
    }

    // HTML comment <!-- ... --> (unclosed extends cleanly to EOF)
    if (html.startsWith('<!--', lt)) {
      const cEnd = html.indexOf('-->', lt + 4);
      i = cEnd === -1 ? n : cEnd + 3;
      continue;
    }

    // Declarations / processing instructions <!...> or <?...>
    if (lt + 1 < n && (html.charCodeAt(lt + 1) === 33 /* '!' */ || html.charCodeAt(lt + 1) === 63 /* '?' */)) {
      const gt = html.indexOf('>', lt + 2);
      i = gt === -1 ? n : gt + 1;
      continue;
    }

    const tag = scanHtmlTag(html, lt, currentAnchor !== null, true);
    if (!tag) {
      if (currentAnchor && !currentAnchor.hidden && hiddenDepth === 0 && !currentAnchor.hasVisibleText) {
        currentAnchor.hasVisibleText = true;
      }
      i = lt + 1;
      continue;
    }

    i = tag.nextPos;
    if (!tag.closed) {
      // Unclosed tag/quote consumed to EOF.
      break;
    }

    // Non-content raw-text, RCDATA & plaintext containers
    if (!tag.isClose && NON_CONTENT_CONTAINERS.has(tag.tagName)) {
      i = findClosingContainerEnd(html, i, tag.tagName);
      continue;
    }

    // Page-level robots/googlebot meta directives
    if (!tag.isClose && tag.tagName === 'meta') {
      const nameVal = String(tag.attrs?.name || '').trim().toLowerCase();
      if (nameVal === 'robots' || nameVal === 'googlebot') {
        const contentVal = String(tag.attrs?.content || '').toLowerCase();
        if (/\b(?:nofollow|none)\b/.test(contentVal)) {
          return { found: false, dofollow: false, badgeEmbedded: false, reason: 'page_robots_nofollow' };
        }
      }
      continue;
    }

    // Anchor start / close (HTML5 forbids nested <a>; a new <a> unwinds unclosed children of prior <a>)
    if (tag.tagName === 'a') {
      if (tag.isClose) {
        if (currentAnchor) {
          unwindTo(currentAnchor.stackBaseLen);
          finalizeAnchor(currentAnchor);
          currentAnchor = null;
        } else if (nonTargetAnchorBase >= 0) {
          unwindTo(nonTargetAnchorBase);
          nonTargetAnchorBase = -1;
        }
      } else {
        if (currentAnchor) {
          unwindTo(currentAnchor.stackBaseLen);
          currentAnchor = null;
        } else if (nonTargetAnchorBase >= 0) {
          unwindTo(nonTargetAnchorBase);
          nonTargetAnchorBase = -1;
        }
        if (isBaipiaojiHref(tag.attrs?.href)) {
          const relTokens = tag.attrs?.rel
            ? String(tag.attrs.rel)
                .toLowerCase()
                .split(/\s+/)
                .filter(Boolean)
            : [];
          currentAnchor = {
            relTokens,
            hidden: hiddenDepth > 0 || isHiddenElement(tag.attrs),
            hasVisibleText: false,
            hasVisibleImg: false,
            hasBadgeImg: false,
            stackBaseLen: elStack.length,
          };
        } else {
          nonTargetAnchorBase = elStack.length;
        }
      }
      continue;
    }

    // Inspect <img> elements inside an active visible target <a> (void element: never pushed onto elStack)
    if (!tag.isClose && tag.tagName === 'img') {
      if (currentAnchor && !currentAnchor.hidden && hiddenDepth === 0 && !isHiddenElement(tag.attrs)) {
        const rawSrc = String(tag.attrs?.src || '').trim();
        const zeroDim = isZeroHtmlDimension(tag.attrs?.width) || isZeroHtmlDimension(tag.attrs?.height);
        if (rawSrc && !zeroDim) {
          currentAnchor.hasVisibleImg = true;
          if (BADGE_SVG_SRC_RE.test(rawSrc)) {
            currentAnchor.hasBadgeImg = true;
          }
        }
      }
      continue;
    }

    // Document-level element stack maintenance (each pushed element popped at most once -> strict O(N))
    if (tag.isClose) {
      if (tagCounts[tag.tagName] > 0) {
        while (elStack.length > 0) {
          if (currentAnchor && elStack.length === currentAnchor.stackBaseLen) {
            finalizeAnchor(currentAnchor);
            currentAnchor = null;
          }
          if (nonTargetAnchorBase >= 0 && elStack.length === nonTargetAnchorBase) {
            nonTargetAnchorBase = -1;
          }
          const popped = popEl();
          if (popped.tagName === tag.tagName) break;
        }
      }
    } else if (!tag.selfClosing && !VOID_HTML_TAGS.has(tag.tagName)) {
      pushEl(tag.tagName, isHiddenElement(tag.attrs));
    }
  }

  if (verifiedResult) {
    return verifiedResult;
  }
  if (sawNofollowLink) {
    return { found: true, dofollow: false, badgeEmbedded: false, reason: 'nofollow_present' };
  }
  if (sawSponsoredOrUgc) {
    return { found: true, dofollow: false, badgeEmbedded: false, reason: 'sponsored_or_ugc_present' };
  }
  if (sawEmptyAnchor) {
    return { found: true, dofollow: false, badgeEmbedded: false, reason: 'empty_anchor_rejected' };
  }
  return { found: false, dofollow: false, badgeEmbedded: false, reason: 'backlink_not_found' };
}

async function readBoundedHtml(res, maxBytes = MAX_VERIFY_HTML_BYTES) {
  if (!res.body?.getReader) {
    const txt = await res.text();
    return txt.slice(0, maxBytes);
  }
  const reader = res.body.getReader();
  const chunks = [];
  let total = 0;
  try {
    while (total < maxBytes) {
      const { done, value } = await reader.read();
      if (done || !value) break;
      const slice = total + value.byteLength > maxBytes ? value.slice(0, maxBytes - total) : value;
      chunks.push(slice);
      total += slice.byteLength;
      if (total >= maxBytes) break;
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
  }
  return new TextDecoder('utf-8', { fatal: false }).decode(merged);
}

function parseIpv6Words(raw) {
  let ip = String(raw || '').trim().toLowerCase();
  if (ip.startsWith('[') && ip.endsWith(']')) ip = ip.slice(1, -1);
  const zoneIdx = ip.indexOf('%');
  if (zoneIdx !== -1) ip = ip.slice(0, zoneIdx);
  if (!ip || !ip.includes(':')) return null;

  let ipv4Words = null;
  if (ip.includes('.')) {
    const lastColon = ip.lastIndexOf(':');
    if (lastColon === -1) return null;
    const v4Part = ip.slice(lastColon + 1);
    const octets = parseIpv4Octets(v4Part);
    if (!octets) return null;
    ipv4Words = [(octets[0] << 8) | octets[1], (octets[2] << 8) | octets[3]];
    const prefix = ip.slice(0, lastColon);
    ip = prefix.endsWith(':') ? ip.slice(0, lastColon + 1) : prefix;
  }

  const targetWords = ipv4Words ? 6 : 8;
  const halves = ip.split('::');
  if (halves.length > 2) return null;

  const parseSide = (side) => {
    if (!side) return [];
    const parts = side.split(':');
    const out = [];
    for (const p of parts) {
      if (!/^[0-9a-f]{1,4}$/.test(p)) return null;
      out.push(parseInt(p, 16));
    }
    return out;
  };

  let words;
  if (halves.length === 2) {
    const left = parseSide(halves[0]);
    const right = parseSide(halves[1]);
    if (!left || !right) return null;
    const missing = targetWords - (left.length + right.length);
    if (missing < 1) return null;
    words = [...left, ...new Array(missing).fill(0), ...right];
  } else {
    const only = parseSide(halves[0]);
    if (!only || only.length !== targetWords) return null;
    words = only;
  }

  if (ipv4Words) {
    words.push(ipv4Words[0], ipv4Words[1]);
  }
  return words.length === 8 ? words : null;
}

function isBlockedResolvedIp(rawIp) {
  const ip = String(rawIp || '').trim().toLowerCase();
  if (!ip) return true;
  if (ip.includes(':')) {
    const w = parseIpv6Words(ip);
    if (!w) return true; // Fail closed on malformed IPv6
    const zero0to5 = w[0] === 0 && w[1] === 0 && w[2] === 0 && w[3] === 0 && w[4] === 0 && w[5] === 0;
    const zero0to4 = w[0] === 0 && w[1] === 0 && w[2] === 0 && w[3] === 0 && w[4] === 0;
    const zero0to3 = w[0] === 0 && w[1] === 0 && w[2] === 0 && w[3] === 0;
    if (zero0to5) return true; // ::/128, ::1/128, IPv4-compatible ::/96 (incl. ::127.0.0.1, ::7f00:1)
    if (zero0to4 && w[5] === 0xffff) return true; // IPv4-mapped ::ffff:0:0/96
    if (zero0to3 && w[4] === 0xffff && w[5] === 0) return true; // RFC 2765 SIIT ::ffff:0:0:0/96
    if (w[0] === 0x0064 && w[1] === 0xff9b && w[2] === 0 && w[3] === 0 && w[4] === 0 && w[5] === 0) return true; // NAT64 64:ff9b::/96
    if (w[0] === 0x0064 && w[1] === 0xff9b && w[2] === 0x0001) return true; // NAT64 local-use 64:ff9b:1::/48
    if (w[0] === 0x2002) return true; // 6to4 2002::/16
    if (w[0] === 0x2001 && w[1] === 0x0000) return true; // Teredo 2001::/32
    if (w[0] === 0x2001 && w[1] === 0x0db8) return true; // Documentation 2001:db8::/32
    if (w[0] === 0x0100 && w[1] === 0 && w[2] === 0 && w[3] === 0) return true; // Discard-Only 100::/64
    if ((w[0] & 0xfe00) === 0xfc00) return true; // ULA fc00::/7
    if ((w[0] & 0xffc0) === 0xfe80) return true; // Link-local fe80::/10
    if ((w[0] & 0xffc0) === 0xfec0) return true; // Deprecated site-local fec0::/10
    if ((w[0] & 0xff00) === 0xff00) return true; // Multicast ff00::/8
    return false;
  }
  const octets = parseIpv4Octets(ip);
  if (!octets) return true;
  const [a, b, c] = octets;
  return (
    a === 0 ||
    a === 10 ||
    a === 127 ||
    (a === 169 && b === 254) ||
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    (a === 100 && b >= 64 && b <= 127) ||
    (a === 192 && b === 0 && (c === 0 || c === 2)) ||
    (a === 198 && (b === 18 || b === 19 || (b === 51 && c === 100))) ||
    (a === 203 && b === 0 && c === 113) ||
    a >= 224
  );
}

async function checkHostViaDoh(host, dohFetchImpl) {
  for (const rtype of ['A', 'AAAA']) {
    const res = await dohFetchImpl(
      `https://cloudflare-dns.com/dns-query?name=${encodeURIComponent(host)}&type=${rtype}`,
      {
        method: 'GET',
        headers: { Accept: 'application/dns-json' },
        signal: AbortSignal.timeout(3000),
      }
    );
    if (!res.ok) return { ok: false, reason: 'doh_lookup_failed' };
    const data = await res.json().catch(() => ({}));
    for (const ans of data?.Answer || []) {
      if ((ans.type === 1 || ans.type === 28) && isBlockedResolvedIp(ans.data)) {
        return { ok: false, reason: 'ssrf_blocked_resolved_ip' };
      }
    }
  }
  return { ok: true };
}

async function fetchGuardedHtml(initialTarget, fetchImpl = fetch, env = {}) {
  let currentUrl = initialTarget.href;
  const dohFetch =
    env?.__DOH_FETCH ||
    (String(env?.ENABLE_DOH_CHECK || '') === '1'
      ? fetchImpl
      : fetchImpl === fetch && String(env?.ENABLE_DOH_CHECK ?? '1') !== '0'
        ? fetch
        : null);
  for (let hop = 0; hop <= MAX_REDIRECT_HOPS; hop++) {
    const check = validateBadgeTargetUrl(currentUrl);
    if (!check.ok) {
      return {
        ok: false,
        reason: hop > 0 || check.reason === 'ssrf_blocked_host' ? 'unsafe_redirect_target' : check.reason,
      };
    }
    if (check.bareHost !== initialTarget.bareHost && !check.bareHost.endsWith(`.${initialTarget.bareHost}`)) {
      return { ok: false, reason: 'cross_domain_redirect_blocked' };
    }
    if (dohFetch) {
      const dnsOk = await checkHostViaDoh(check.host, dohFetch);
      if (!dnsOk.ok) {
        return { ok: false, reason: dnsOk.reason };
      }
    }

    const res = await fetchImpl(check.href, {
      method: 'GET',
      redirect: 'manual',
      headers: {
        Accept: 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.1',
        'User-Agent': 'BaiPiaoJi-BadgeVerifier/2.0 (+https://baipiaoji.com)',
      },
      signal: AbortSignal.timeout(VERIFY_TIMEOUT_MS),
    });

    if (res.status >= 300 && res.status < 400) {
      const loc = res.headers.get('location') || '';
      await res.body?.cancel?.().catch(() => {});
      if (!loc || hop === MAX_REDIRECT_HOPS) {
        return { ok: false, reason: 'redirect_limit_exceeded' };
      }
      try {
        currentUrl = new URL(loc, check.href).toString();
      } catch {
        return { ok: false, reason: 'invalid_redirect_location' };
      }
      continue;
    }

    if (res.status !== 200) {
      await res.body?.cancel?.().catch(() => {});
      return { ok: false, reason: `upstream_http_${res.status}` };
    }

    const contentType = String(res.headers?.get?.('content-type') || '').trim().toLowerCase();
    if (!contentType || (!contentType.includes('text/html') && !contentType.includes('application/xhtml+xml'))) {
      await res.body?.cancel?.().catch(() => {});
      return { ok: false, reason: 'non_html_content_type' };
    }

    const xRobotsTag = String(res.headers?.get?.('x-robots-tag') || '');
    if (/\b(?:nofollow|none)\b/i.test(xRobotsTag)) {
      await res.body?.cancel?.().catch(() => {});
      return { ok: false, reason: 'header_robots_nofollow' };
    }

    const html = await readBoundedHtml(res, MAX_VERIFY_HTML_BYTES);
    return { ok: true, html };
  }
  return { ok: false, reason: 'redirect_limit_exceeded' };
}

function isQaOrDnt(request) {
  const dnt = (request.headers.get('dnt') || '').trim();
  const gpc = (request.headers.get('sec-gpc') || '').trim();
  if (dnt === '1' || gpc === '1') return true;
  if (
    request.headers.get('x-probe') ||
    request.headers.get('x-agi-probe') ||
    request.headers.get('x-qa-skip-telemetry')
  ) {
    return true;
  }
  const ua = request.headers.get('user-agent') || '';
  if (/FleetAnalyticsProbe|fleet-analytics-probe|fleet-heartbeat/i.test(ua)) return true;
  try {
    const u = new URL(request.url);
    return ['qa', '__qa', 'ci', '__ci', '__probe', 'ci_audit'].some((k) => u.searchParams.has(k));
  } catch {
    return false;
  }
}

function hostOf(rawUrl) {
  try {
    return new URL(String(rawUrl || '')).hostname.replace(/\.$/, '').toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

async function recordD1BadgeAttempt(env, request, target, nowMs, attemptIso, outcome = 'attempt', reason = '') {
  if (isQaOrDnt(request)) return;
  const dbs = [env?.DB, env?.HITS].filter(Boolean);
  const uniqueDbs = [...new Set(dbs)];
  const dayUtc = attemptIso.slice(0, 10);
  const safeReason = String(reason || '').replace(/[^a-z0-9_:-]/gi, '').slice(0, 60) || 'unknown';

  for (const db of uniqueDbs) {
    if (outcome === 'attempt') {
      try {
        const p1 = `https://${target.bareHost}%`;
        const p2 = `https://www.${target.bareHost}%`;
        const p3 = `http://${target.bareHost}%`;
        const p4 = `http://www.${target.bareHost}%`;
        const rowsRes = await db
          .prepare(
            `SELECT id, url FROM submissions
             WHERE lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ?
             ORDER BY id ASC LIMIT 25`
          )
          .bind(p1, p2, p3, p4)
          .all();
        const matched = ((rowsRes && rowsRes.results) || []).filter((r) => hostOf(r.url) === target.bareHost);
        for (const row of matched) {
          try {
            await db
              .prepare('UPDATE submissions SET badge_checked_at = ? WHERE id = ?')
              .bind(nowMs, row.id)
              .run();
          } catch {
            // badge_checked_at column optional in minimal test schemas
          }
        }
      } catch {
        // submissions table optional in isolated unit tests
      }
    }

    try {
      await db
        .prepare(
          'CREATE TABLE IF NOT EXISTS badge_events (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, origin TEXT NOT NULL, event TEXT NOT NULL, tier TEXT NOT NULL, created_at TEXT NOT NULL)'
        )
        .run();
      await db
        .prepare('INSERT INTO badge_events (d, origin, event, tier, created_at) VALUES (?, ?, ?, ?, ?)')
        .bind(
          dayUtc,
          target.canonicalHttpsOrigin,
          outcome === 'fail' ? 'badge_verify_fail' : 'badge_verify_attempt',
          outcome === 'fail' ? safeReason : 'verify_badge_v2',
          attemptIso
        )
        .run();
    } catch {
      // Non-fatal if read-only or mock D1 does not support DDL
    }
  }
}

async function recordD1BadgeVerified(env, request, target, verifiedIso, nowMs = Date.now()) {
  const dbs = [env?.DB, env?.HITS].filter(Boolean);
  const uniqueDbs = [...new Set(dbs)];
  const dayUtc = verifiedIso.slice(0, 10);

  for (const db of uniqueDbs) {
    // 1. Update matching rows in submissions table if present
    try {
      const p1 = `https://${target.bareHost}%`;
      const p2 = `https://www.${target.bareHost}%`;
      const p3 = `http://${target.bareHost}%`;
      const p4 = `http://www.${target.bareHost}%`;
      const rowsRes = await db
        .prepare(
          `SELECT id, url FROM submissions
           WHERE lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ?
           ORDER BY id ASC LIMIT 25`
        )
        .bind(p1, p2, p3, p4)
        .all();
      const matched = ((rowsRes && rowsRes.results) || []).filter((r) => hostOf(r.url) === target.bareHost);
      for (const row of matched) {
        try {
          await db
            .prepare(
              "UPDATE submissions SET badge_verified_at = CASE WHEN COALESCE(badge_verified_at, '') = '' THEN ? ELSE badge_verified_at END WHERE id = ?"
            )
            .bind(verifiedIso, row.id)
            .run();
        } catch {
          // badge_verified_at column optional in minimal test schemas
        }
        try {
          await db
            .prepare('UPDATE submissions SET badge_checked_at = ? WHERE id = ?')
            .bind(nowMs, row.id)
            .run();
        } catch {
          // badge_checked_at column optional in minimal test schemas
        }
      }
    } catch {
      // submissions table optional in isolated unit tests
    }

    // 2. Record zero-PII funnel event for badgeVerifiedCount & badge_verified audit
    if (!isQaOrDnt(request)) {
      try {
        await db
          .prepare(
            "INSERT INTO hits (d, path, lang, country, ref, ev) VALUES (?, '/biz/badge/verified', 'api', '', '', 'biz')"
          )
          .bind(dayUtc)
          .run();
      } catch {
        // hits table optional in isolated DB bindings
      }
      try {
        await db
          .prepare(
            'CREATE TABLE IF NOT EXISTS badge_events (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, origin TEXT NOT NULL, event TEXT NOT NULL, tier TEXT NOT NULL, created_at TEXT NOT NULL)'
          )
          .run();
        await db
          .prepare('INSERT INTO badge_events (d, origin, event, tier, created_at) VALUES (?, ?, ?, ?, ?)')
          .bind(dayUtc, target.canonicalHttpsOrigin, 'badge_verified', 'badge_verified_fasttrack', verifiedIso)
          .run();
      } catch {
        // Non-fatal if read-only or mock D1 does not support DDL
      }
    }
  }
}

export async function handleVerifyBadge({ request, env = {}, fetchImpl = fetch, nowMs = Date.now() }) {
  if (request.method && request.method !== 'POST') {
    return json({ ok: false, code: 'method_not_allowed' }, 405);
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, code: 'bad_json' }, 400);
  }

  const target = validateBadgeTargetUrl(body?.url || '');
  if (!target.ok) {
    return json({ ok: false, code: 'badurl', reason: target.reason }, 400);
  }

  const attemptIso = new Date(nowMs).toISOString();
  await recordD1BadgeAttempt(env, request, target, nowMs, attemptIso, 'attempt');

  let fetched;
  try {
    fetched = await fetchGuardedHtml(target, fetchImpl, env);
  } catch {
    fetched = { ok: false, reason: 'fetch_timeout_or_unreachable' };
  }

  if (!fetched.ok) {
    await recordD1BadgeAttempt(env, request, target, nowMs, attemptIso, 'fail', fetched.reason);
    return json({
      ok: true,
      verified: false,
      reason: fetched.reason,
      origin: target.canonicalHttpsOrigin,
    });
  }

  let inspection = inspectReciprocalBadgeHtml(fetched.html);

  // If user submitted a deep product URL (e.g. https://tool.ai/app) and placed the badge on homepage '/', check origin '/' once
  // (never fall back to shared platform roots such as github.com/ when verifying a repo subpath).
  if (!inspection.dofollow && target.pathname && target.pathname !== '/' && !isSharedCodeHost(target.bareHost)) {
    const rootTarget = validateBadgeTargetUrl(`${target.origin}/`);
    if (rootTarget.ok) {
      try {
        const rootFetched = await fetchGuardedHtml(rootTarget, fetchImpl, env);
        if (rootFetched.ok) {
          const rootInspection = inspectReciprocalBadgeHtml(rootFetched.html);
          if (rootInspection.dofollow || (!inspection.found && rootInspection.found)) {
            inspection = rootInspection;
          }
        }
      } catch {
        // Keep primary page inspection result
      }
    }
  }

  if (!inspection.found || !inspection.dofollow) {
    await recordD1BadgeAttempt(env, request, target, nowMs, attemptIso, 'fail', inspection.reason);
    return json({
      ok: true,
      verified: false,
      reason: inspection.reason,
      origin: target.canonicalHttpsOrigin,
    });
  }

  const verifiedIso = new Date(nowMs).toISOString();
  await recordD1BadgeVerified(env, request, target, verifiedIso, nowMs);

  return json({
    ok: true,
    verified: true,
    tier: 'badge_verified_fasttrack',
    queue_track: 'badge_priority_7d_dofollow',
    badge_embedded: inspection.badgeEmbedded,
    badge_verified_at_day: verifiedIso.slice(0, 10),
    origin: target.canonicalHttpsOrigin,
  });
}

export async function onRequestPost(ctx) {
  return handleVerifyBadge({
    request: ctx.request,
    env: ctx.env,
    fetchImpl: ctx.env?.__VERIFY_BADGE_FETCH || fetch,
  });
}

export async function onRequestGet() {
  return json({ ok: false, code: 'method_not_allowed' }, 405);
}
