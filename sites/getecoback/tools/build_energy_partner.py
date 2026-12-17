#!/usr/bin/env python3
"""Inject GDPR-compliant German electricity tariff savings estimator below calculator results.

Rules enforced:
- Pure local browser calculation: 0 third-party scripts, 0 external network requests before click, 0 PII.
- Benchmarks read from data/energy-partner.json (BDEW 37.0 ct/kWh, new-customer reference 29.4 ct/kWh, EnWG § 20a).
- When partnerUrl is empty, routes to internal tariff checklist (/stromtarif-werkstatt.html) without false ad claims.
- When partnerUrl (e.g. Tarifcheck / CHECK24 / Verivox) is configured, renders Werbekennzeichnung ("Anzeige · ")
  with rel="sponsored nofollow noopener" and fires zero-PII `strom_partner_click` on outbound click.
- No <input>/<select>/<form> inside .calc so tool-experience.mjs scenario serialization stays untouched.
- Idempotent bounded block: <!--EB_ENERGY_PARTNER-->...<!--/EB_ENERGY_PARTNER-->.
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CONFIG_PATH = ROOT / "data" / "energy-partner.json"
START = "<!--EB_ENERGY_PARTNER-->"
END = "<!--/EB_ENERGY_PARTNER-->"
BLOCK_RE = re.compile(r"\n*" + re.escape(START) + r".*?" + re.escape(END), re.S)

TARGETS: dict[str, tuple[str, str]] = {
    "guide/stromkosten-rechner.html": ('<div id="result"></div>', "stromkosten-rechner"),
    "guide/heizkosten-vergleich-rechner.html": (
        '<div class="res" id="hk-res" aria-live="polite"></div>',
        "heizkosten-vergleich-rechner",
    ),
    "guide/stromvergleich-check.html": (
        '<div class="res" id="sv-res" aria-live="polite"></div>',
        "stromvergleich-check",
    ),
}


def load_config(path: Path = CONFIG_PATH) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    bdew = float(cfg["bdewBenchmarkCtPerKwh"])
    new_ref = float(cfg["newCustomerRefCtPerKwh"])
    default_kwh = int(cfg.get("defaultHouseholdKwh", 2500))
    if not (10.0 <= new_ref < bdew <= 80.0):
        raise ValueError(f"Invalid tariff benchmarks: new={new_ref}, bdew={bdew}")
    if not (500 <= default_kwh <= 20000):
        raise ValueError(f"Invalid defaultHouseholdKwh: {default_kwh}")
    partner_url = str(cfg.get("partnerUrl") or "").strip()
    if partner_url:
        parsed = urlsplit(partner_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"partnerUrl must be https:// URL when set, got: {partner_url!r}")
    fallback = str(cfg.get("fallbackInternalUrl") or "/stromtarif-werkstatt.html").strip()
    if not fallback.startswith("/"):
        raise ValueError(f"fallbackInternalUrl must be a site-relative path, got: {fallback!r}")
    return {
        "bdew": bdew,
        "new_ref": new_ref,
        "default_kwh": default_kwh,
        "law_ref": str(cfg.get("switchLawReference") or "EnWG § 20a").strip(),
        "law_summary": str(
            cfg.get("switchLawSummary")
            or "Technischer Lieferantenwechsel an Werktagen innerhalb von 24 Stunden (§ 20a EnWG); bestehende Vertragslaufzeiten und Kündigungsfristen bleiben maßgeblich."
        ).strip(),
        "partner_name": str(cfg.get("partnerName") or "").strip(),
        "partner_url": partner_url,
        "fallback_url": fallback,
    }


def render_block(calc_key: str, cfg: dict) -> str:
    has_partner = bool(cfg["partner_url"])
    cta_href = cfg["partner_url"] if has_partner else cfg["fallback_url"]
    partner_suffix = f" ({cfg['partner_name']})" if (has_partner and cfg["partner_name"]) else ""
    ad_badge = (
        f'<span class="eb-ep-badge">Anzeige · Tarifvergleich{escape(partner_suffix)} *</span>'
        if has_partner
        else '<span class="eb-ep-badge">Tarif-Gegenprobe · ohne Drittanbieter-Skripte</span>'
    )
    cta_attrs = (
        'target="_blank" rel="sponsored nofollow noopener" data-ep-partner="1"'
        if has_partner
        else 'data-ep-internal="1"'
    )
    cta_label = (
        "Aktuelle Stromtarife für deinen Jahresverbrauch vergleichen * →"
        if has_partner
        else "Mit eigenem Vertrag & Bonus in der Stromtarif-Werkstatt gegenrechnen →"
    )
    partner_disc = (
        " * Partnerlink: Bei Abschluss über den Vergleichsanbieter kann EcoBack eine Vergütung erhalten; für dich ändert sich der Tarifpreis nicht."
        if has_partner
        else " Reine Lokalberechnung im Browser — es werden keine Daten an Vergleichsportale übertragen."
    )

    js_cfg = json.dumps(
        {
            "calc": calc_key,
            "bdew": cfg["bdew"],
            "newRef": cfg["new_ref"],
            "defaultKwh": cfg["default_kwh"],
            "hasPartner": has_partner,
        },
        ensure_ascii=False,
    )

    bdew_str = f"{cfg['bdew']:.1f}".replace(".", ",")
    new_ref_str = f"{cfg['new_ref']:.1f}".replace(".", ",")

    return (
        f"\n{START}"
        f'<div class="eb-energy-partner" id="eb-energy-partner" hidden aria-live="polite">'
        f"<style>"
        f".eb-energy-partner{{margin-top:14px;padding:14px 16px;border-radius:11px;background:#f3faf6;border:1px solid #bddac9;color:#163024;font-size:14px;line-height:1.45}}"
        f".eb-ep-top{{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:6px}}"
        f".eb-ep-top strong{{font-size:15px;color:#0d4a2d}}"
        f".eb-ep-badge{{font-size:11.5px;color:#466353;font-weight:600}}"
        f".eb-ep-main{{margin:0 0 8px;font-size:14.5px}}"
        f".eb-ep-cta{{display:inline-flex;align-items:center;min-height:42px;padding:7px 13px;border-radius:8px;background:#0d5c38;color:#fff!important;font-weight:700;font-size:13.5px;text-decoration:none}}"
        f".eb-ep-cta:hover,.eb-ep-cta:focus-visible{{background:#094429;outline:2px solid #ca7500;outline-offset:2px}}"
        f".eb-ep-meta{{margin:8px 0 0;font-size:12px;color:#466353}}"
        f"</style>"
        f'<div class="eb-ep-top"><strong>⚡ Tarif-Hebel zum Vergleich</strong>{ad_badge}</div>'
        f'<p class="eb-ep-main" data-ep-line></p>'
        f'<a class="eb-ep-cta" href="{escape(cta_href, quote=True)}" {cta_attrs}>{escape(cta_label)}</a>'
        f'<p class="eb-ep-meta">{escape(cfg["law_ref"])}: {escape(cfg["law_summary"])} '
        f"Unverbindliche Orientierung anhand Arbeitspreis-Differenz (BDEW-Haushaltsmittel {bdew_str} ct/kWh vs. Neukunden-Referenz {new_ref_str} ct/kWh; Grundpreis, Boni und Preisgarantie separat prüfen) — "
        f"während gesetzliche Stromsteuer-/Umlageanpassungen im Haushalt netto oft nur ~38–53 €/Jahr ausmachen, liegt der Tarifhebel bei Haushalts- plus Heizstrom häufig beim Vielfachen.{escape(partner_disc)}</p>"
        f"</div>"
        f"<script>(function(){{"
        f"var C={js_cfg},box=document.getElementById('eb-energy-partner');"
        f"if(!box)return;"
        f"var line=box.querySelector('[data-ep-line]'),cta=box.querySelector('.eb-ep-cta');"
        f"function fmtInt(n){{return Math.round(n).toLocaleString('de-DE');}}"
        f"function fmtCt(n){{return n.toLocaleString('de-DE',{{minimumFractionDigits:1,maximumFractionDigits:1}});}}"
        f"function fmtEur(n){{return Math.round(n).toLocaleString('de-DE')+' €';}}"
        f"function update(){{"
        f"var kwh=C.defaultKwh,ct=C.bdew,scope='Haushalts-Richtwert ('+fmtInt(C.defaultKwh)+' kWh/Jahr)';"
        f"if(C.calc==='stromvergleich-check'){{"
        f"var elK=document.getElementById('sv-kwh'),elP=document.getElementById('sv-price');"
        f"if(elK&&Number(elK.value)>0){{kwh=Number(elK.value);scope='deinem Jahresverbrauch ('+fmtInt(kwh)+' kWh)';}}"
        f"if(elP&&Number(elP.value)>0)ct=Number(elP.value);"
        f"}}else if(C.calc==='heizkosten-vergleich-rechner'){{"
        f"var elW=document.getElementById('hk-qm'),elH=document.getElementById('hk-h'),elHp=document.getElementById('hk-price');"
        f"if(elHp&&!elHp.checkValidity())return;"
        f"var heatKwh=(Number(elW&&elW.value||2000)/1000)*Number(elH&&elH.value||4)*150;"
        f"if(heatKwh>0){{kwh=Math.max(Math.round(heatKwh),C.defaultKwh);scope=heatKwh>=C.defaultKwh?('deinem Heizstrom-Szenario ('+fmtInt(heatKwh)+' kWh)'):('Haushalt inkl. Zusatzheizung ('+fmtInt(kwh)+' kWh/Jahr, davon '+fmtInt(heatKwh)+' kWh Heizstrom)');}}"
        f"if(elHp&&Number(elHp.value)>0)ct=Number(elHp.value);"
        f"}}else if(C.calc==='stromkosten-rechner'){{"
        f"var dev=document.getElementById('dev'),wEl=document.getElementById('watt'),hrs=document.getElementById('hours'),pr=document.getElementById('price'),dy=document.getElementById('days'),du=document.getElementById('duty');"
        f"var w=(dev&&dev.value==='custom')?Number(wEl&&wEl.value||1000):parseFloat(dev&&dev.value||'1000');"
        f"var pKwh=(w/1000)*parseFloat(du&&du.value||'1')*Number(hrs&&hrs.value||8)*Number(dy&&dy.value||30);"
        f"if(pr&&Number(pr.value)>0)ct=Number(pr.value)*100;"
        f"kwh=pKwh>=C.defaultKwh?Math.round(pKwh):C.defaultKwh;"
        f"scope=pKwh>=C.defaultKwh?('diesem Geräteverbrauch ('+fmtInt(kwh)+' kWh)'):('einem '+fmtInt(C.defaultKwh)+'-kWh-Haushalt (Geräteanteil hier: '+fmtInt(pKwh)+' kWh)');"
        f"}}"
        f"if(ct>C.newRef+0.4){{"
        f"var save=((ct-C.newRef)/100)*kwh;"
        f"line.textContent='Bei '+scope+' und '+fmtCt(ct)+' ct/kWh liegt der rechnerische Abstand zu aktuellen Neukunden-Referenztarifen (~'+fmtCt(C.newRef)+' ct/kWh) bei rund '+fmtEur(save)+' pro Jahr.';"
        f"}}else{{"
        f"var vsAvg=((C.bdew-ct)/100)*kwh;"
        f"line.textContent='Dein gewählter Arbeitspreis ('+fmtCt(ct)+' ct/kWh) ist bereits günstig — gegenüber dem BDEW-Haushaltsdurchschnitt ('+fmtCt(C.bdew)+' ct/kWh) liegt der Vorteil bei '+scope+' schon bei rund '+fmtEur(Math.max(0,vsAvg))+' pro Jahr.';"
        f"}}"
        f"box.hidden=false;"
        f"}}"
        f"var btnId=C.calc==='stromkosten-rechner'?'calcBtn':(C.calc==='heizkosten-vergleich-rechner'?'hk-go':'sv-go');"
        f"var btn=document.getElementById(btnId);"
        f"if(btn)btn.addEventListener('click',function(){{setTimeout(update,0);}});"
        f"if(C.calc==='heizkosten-vergleich-rechner'){{"
        f"['hk-qm','hk-h','hk-price','hk-cop'].forEach(function(id){{var el=document.getElementById(id);if(el){{el.addEventListener('input',function(){{box.hidden=true;}});el.addEventListener('change',function(){{box.hidden=true;}});}}}});"
        f"}}"
        f"if(cta)cta.addEventListener('click',function(){{"
        f"if(C.hasPartner&&typeof window.gtag==='function'&&!window.__ecoToolExample){{"
        f"window.gtag('event','strom_partner_click',{{calculator:C.calc}});"
        f"}}"
        f"}});"
        f"}})();</script>{END}"
    )


def inject_html(html: str, anchor: str, calc_key: str, cfg: dict) -> str:
    cleaned = BLOCK_RE.sub("", html)
    if anchor not in cleaned:
        raise ValueError(f"Result anchor missing for {calc_key}: {anchor}")
    return cleaned.replace(anchor, anchor + render_block(calc_key, cfg), 1)


def build(site_dir: Path = SITE, config_path: Path = CONFIG_PATH) -> int:
    cfg = load_config(config_path)
    touched = 0
    for rel, (anchor, calc_key) in TARGETS.items():
        page = site_dir / rel
        original = page.read_text(encoding="utf-8")
        updated = inject_html(original, anchor, calc_key, cfg)
        if updated != original:
            page.write_text(updated, encoding="utf-8")
            touched += 1
    print(
        f"build_energy_partner: checked {len(TARGETS)} calculator pages "
        f"(updated {touched}, partner_active={bool(cfg['partner_url'])})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
