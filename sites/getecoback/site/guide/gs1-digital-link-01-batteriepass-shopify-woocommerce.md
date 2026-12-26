# GS1 Digital Link /01/ Batteriepass: Shopify & Woo | EcoBack

> Warum Shopify & WooCommerce standardmäßig HTTP 404 unter /01/{GTIN-14} liefern — und wie Sie TDDDG-§25-konforme Batteriepass-Seiten ohne Cookies ausliefern.

Canonical (HTML, zitierfähig): https://getecoback.com/guide/gs1-digital-link-01-batteriepass-shopify-woocommerce.html

Live-Daten auf dieser Seite (stündlich, JavaScript-gerendert, in dieser Markdown-Ansicht nicht enthalten): https://getecoback.com/api/strom

## Readiness-Check: SKU-Umfang für Shop-Integration

## Richtwerte & Beispielrechnung 2027

Ein konformer Batteriepass-Endpunkt unter https://id.ihrshop.de/01/{GTIN-14}/21/{Serial} muss sowohl für Verbraucher (HTML) als auch für Zoll- und Marktüberwachungsbehörden (maschinenlesbares JSON) erreichbar sein — strikt ohne Set-Cookie, ohne Werbepixel und ohne externes Tracking (TDDDG § 25).

| Plattform | Standard-Lücke | Empfohlene Lösung | Datenschutz |
| --- | --- | --- | --- |
| Shopify OS 2.0 | Kein natives /01/-Routing | Subdomain CNAME empfohlen | Zero-Cookie nötig |
| WooCommerce | Theme lädt oft GA4/Pixel | Isolierte Edge-Route nötig | Zero-Cookie nötig |
| Druckdaten (CMYK K100) | EPS/SVG/PDF-Vektor | Bis 06.02.2027 einfrieren | Sofort druckbar |

## Häufige Fragen

Warum darf auf der Batteriepass-Seite kein Google Analytics laufen?Pflichtinformationen nach EU-Batterieverordnung dürfen laut TDDDG § 25 und Datenschutzgrundsätzen nicht mit Tracking-Cookies oder Einwilligungsbannern verknüpft werden.
Wie prüfe ich, ob mein Shop schon /01/ ausliefert?Testen Sie https://ihrshop.de/01/ oder nutzen Sie den kostenlosen Live-Scanner auf siteready-eu.com.

---
Maschinenlesbare Übersicht: https://getecoback.com/for-agents.html · Sizing-Datensatz (CC BY 4.0): https://getecoback.com/sizing-data.json
MCP-Server für Assistenten: https://getecoback.com/mcp
Hinweis: Redaktionelle Einordnung anhand der verlinkten Quellen, keine eigenen Gerätetests. Die Website finanziert sich über Amazon-Affiliate-Links auf den HTML-Seiten — diese Markdown-Ansicht enthält bewusst keine.
