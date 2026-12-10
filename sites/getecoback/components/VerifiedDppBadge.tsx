import * as React from "react";

/**
 * VerifiedDppBadge — WCAG 2.2 AA Compliant EU Battery Passport Verification Badge
 * for getecoback.com German Energy Calculators & Static Guide Generators.
 *
 * OBJECTIVE CALCULATOR SORTING NEUTRALITY INVARIANT (NON-NEGOTIABLE):
 * This badge strictly indicates that a battery SKU publishes a machine-verifiable
 * Regulation (EU) 2023/1542 GS1 Digital Link passport (`/01/{gtin14}/...`).
 * Presence or absence of `dppPublicUrl` / `VerifiedDppBadge` MUST NEVER modify,
 * boost, weight, or tie-break `getecoback.com`'s objective `EUR/kWh` capital-cost
 * efficiency or German household electricity tariff (`ct/kWh`) payback sorting math.
 */

export const VERIFIED_DPP_BADGE_LABEL = "EU-DPP Datenblatt Verifiziert";

/**
 * WCAG 2.2 AA Contrast & Target Size Design Tokens:
 * - Text `#065F46` on background `#ECFDF5` yields a 7.34:1 contrast ratio
 *   (exceeds WCAG 2.2 AA 4.5:1 under SC 1.4.3 and AAA 7.0:1).
 * - Border `#047857` on `#ECFDF5` / `#FFFFFF` yields > 5.0:1 boundary contrast (SC 1.4.11).
 * - `minHeight: 28px`, `minWidth: 28px` exceeds WCAG 2.2 AA 24x24 CSS px target size (SC 2.5.8).
 * - Unobscured high-contrast `:focus-visible` outline satisfies WCAG 2.2 AA SC 2.4.7 & SC 2.4.11.
 */
export const VERIFIED_DPP_BADGE_FOCUS_CSS = `
.ecoback-verified-dpp-badge:focus-visible {
  outline: 2px solid #065F46;
  outline-offset: 2px;
  box-shadow: 0 0 0 4px rgba(6, 95, 70, 0.2);
}
`.trim();

export interface VerifiedDppBadgeProps {
  dppPublicUrl: string;
  gtin14: string;
  brand: string;
  model?: string;
  className?: string;
}

export interface CalculatorStorageCandidate {
  id: string;
  brand: string;
  model: string;
  priceEur: number;
  capacityKwh: number;
  cycleLife: number;
  usableDod?: number;
  roundtripEfficiency?: number;
  annualCycles?: number;
  /** Optional DPP metadata — strictly ignored by all objective calculator sorting math. */
  dppPublicUrl?: string | null;
  gtin14?: string | null;
}

export interface ObjectiveStorageMetrics {
  eurPerKwhCapacity: number;
  usableKwhPerCycle: number;
  annualDisplacedGridEur: number;
  paybackYears: number;
  amortizedEurPerStoredKwh: number;
}

/**
 * Validates GS1 Modulo-10 check digit on a canonical 14-digit GTIN.
 */
export function isValidBadgeGtin14(gtin14: string): boolean {
  if (typeof gtin14 !== "string" || !/^\d{14}$/.test(gtin14) || gtin14 === "00000000000000") {
    return false;
  }
  let sum = 0;
  for (let i = 0; i < 13; i += 1) {
    const digit = gtin14.charCodeAt(i) - 48;
    sum += digit * (i % 2 === 0 ? 3 : 1);
  }
  const expected = (10 - (sum % 10)) % 10;
  return expected === gtin14.charCodeAt(13) - 48;
}

/**
 * Ensures the DPP target URL is strictly HTTPS and points to a canonical `/01/` GS1 Digital Link route.
 */
export function normalizeSafeDppUrl(rawUrl: string): string | null {
  if (typeof rawUrl !== "string" || !rawUrl.trim()) {
    return null;
  }
  try {
    const parsed = new URL(rawUrl.trim());
    if (parsed.protocol !== "https:") {
      return null;
    }
    if (!parsed.pathname.includes("/01/")) {
      return null;
    }
    return parsed.toString();
  } catch {
    return null;
  }
}

function escapeHtml(raw: string): string {
  return String(raw)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function buildVerifiedDppAriaLabel(brand: string, gtin14: string, model?: string): string {
  const cleanBrand = brand.trim();
  const cleanModel = model ? ` ${model.trim()}` : "";
  return `${VERIFIED_DPP_BADGE_LABEL}: Offizieller EU-Batteriepass für ${cleanBrand}${cleanModel} (GTIN ${gtin14}) in neuem Tab öffnen`;
}

/**
 * Pure HTML string helper so `sites/getecoback`'s Python / static HTML build tools can embed
 * the exact same WCAG 2.2 AA badge markup without a React runtime.
 */
export function renderVerifiedDppBadgeHtml(props: VerifiedDppBadgeProps): string {
  const safeUrl = normalizeSafeDppUrl(props.dppPublicUrl);
  const cleanBrand = typeof props.brand === "string" ? props.brand.trim() : "";
  const cleanGtin = typeof props.gtin14 === "string" ? props.gtin14.trim() : "";

  if (!safeUrl || !cleanBrand || !isValidBadgeGtin14(cleanGtin)) {
    return "";
  }

  const ariaLabel = buildVerifiedDppAriaLabel(cleanBrand, cleanGtin, props.model);
  const cls = ["ecoback-verified-dpp-badge", props.className].filter(Boolean).join(" ");
  const inlineStyle = [
    "display:inline-flex",
    "align-items:center",
    "gap:6px",
    "min-height:28px",
    "min-width:28px",
    "padding:4px 10px",
    "border-radius:9999px",
    "border:1px solid #047857",
    "background-color:#ECFDF5",
    "color:#065F46",
    "font-size:13px",
    "font-weight:600",
    "line-height:1.3",
    "text-decoration:none",
    "box-sizing:border-box",
  ].join(";");

  return (
    `<a href="${escapeHtml(safeUrl)}" ` +
    `target="_blank" ` +
    `rel="noopener" ` +
    `class="${escapeHtml(cls)}" ` +
    `aria-label="${escapeHtml(ariaLabel)}" ` +
    `data-dpp-gtin14="${escapeHtml(cleanGtin)}" ` +
    `data-dpp-sort-neutral="true" ` +
    `style="${inlineStyle}">` +
    `<svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">` +
    `<path d="M8 1.25L2.75 3.5V7.6C2.75 10.95 5.01 13.98 8 14.75C10.99 13.98 13.25 10.95 13.25 7.6V3.5L8 1.25Z" stroke="#065F46" stroke-width="1.5" stroke-linejoin="round"/>` +
    `<path d="M5.6 8.1L7.25 9.75L10.6 6.25" stroke="#065F46" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>` +
    `</svg>` +
    `<span>${VERIFIED_DPP_BADGE_LABEL}</span>` +
    `</a>`
  );
}

/**
 * Reusable React component rendering the WCAG 2.2 AA `"EU-DPP Datenblatt Verifiziert"` badge.
 */
export function VerifiedDppBadge({
  dppPublicUrl,
  gtin14,
  brand,
  model,
  className,
}: VerifiedDppBadgeProps): React.ReactElement | null {
  const safeUrl = normalizeSafeDppUrl(dppPublicUrl);
  const cleanBrand = typeof brand === "string" ? brand.trim() : "";
  const cleanGtin = typeof gtin14 === "string" ? gtin14.trim() : "";

  if (!safeUrl || !cleanBrand || !isValidBadgeGtin14(cleanGtin)) {
    return null;
  }

  const ariaLabel = buildVerifiedDppAriaLabel(cleanBrand, cleanGtin, model);
  const cls = ["ecoback-verified-dpp-badge", className].filter(Boolean).join(" ");

  return (
    <a
      href={safeUrl}
      target="_blank"
      rel="noopener"
      className={cls}
      aria-label={ariaLabel}
      data-dpp-gtin14={cleanGtin}
      data-dpp-sort-neutral="true"
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "6px",
        minHeight: "28px",
        minWidth: "28px",
        padding: "4px 10px",
        borderRadius: "9999px",
        border: "1px solid #047857",
        backgroundColor: "#ECFDF5",
        color: "#065F46",
        fontSize: "13px",
        fontWeight: 600,
        lineHeight: 1.3,
        textDecoration: "none",
        boxSizing: "border-box",
      }}
    >
      <svg
        width="14"
        height="14"
        viewBox="0 0 16 16"
        fill="none"
        aria-hidden="true"
        focusable="false"
      >
        <path
          d="M8 1.25L2.75 3.5V7.6C2.75 10.95 5.01 13.98 8 14.75C10.99 13.98 13.25 10.95 13.25 7.6V3.5L8 1.25Z"
          stroke="#065F46"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
        <path
          d="M5.6 8.1L7.25 9.75L10.6 6.25"
          stroke="#065F46"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span>{VERIFIED_DPP_BADGE_LABEL}</span>
    </a>
  );
}

/**
 * Pure German energy payback & EUR/kWh metric calculator.
 * Explicitly excludes `dppPublicUrl` and `gtin14` from every calculation.
 */
export function computeObjectiveStorageMetrics(
  candidate: CalculatorStorageCandidate,
  germanTariffEurPerKwh = 0.34
): ObjectiveStorageMetrics {
  if (candidate.priceEur <= 0 || candidate.capacityKwh <= 0 || candidate.cycleLife <= 0 || germanTariffEurPerKwh <= 0) {
    throw new Error("Storage candidate priceEur, capacityKwh, cycleLife, and tariff must be positive.");
  }
  const usableDod = candidate.usableDod ?? 0.9;
  const roundtripEfficiency = candidate.roundtripEfficiency ?? 0.92;
  const annualCycles = candidate.annualCycles ?? 220;

  const eurPerKwhCapacity = candidate.priceEur / candidate.capacityKwh;
  const usableKwhPerCycle = candidate.capacityKwh * usableDod * roundtripEfficiency;
  const annualDisplacedGridEur = usableKwhPerCycle * annualCycles * germanTariffEurPerKwh;
  const paybackYears = candidate.priceEur / annualDisplacedGridEur;
  const amortizedEurPerStoredKwh =
    candidate.priceEur / (usableKwhPerCycle * candidate.cycleLife);

  return {
    eurPerKwhCapacity,
    usableKwhPerCycle,
    annualDisplacedGridEur,
    paybackYears,
    amortizedEurPerStoredKwh,
  };
}

/**
 * Sorts storage calculator candidates strictly by objective German household economics:
 * 1. Shortest German electricity tariff payback period (`paybackYears` ASC)
 * 2. Lowest capital cost per kWh (`eurPerKwhCapacity` ASC)
 * 3. Lowest cycle-amortized storage cost (`amortizedEurPerStoredKwh` ASC)
 * 4. Deterministic `id` tie-breaker (`id` ASC)
 *
 * `dppPublicUrl` / `gtin14` NEVER enters the comparator.
 */
export function sortCalculatorCandidatesObjectively<T extends CalculatorStorageCandidate>(
  candidates: readonly T[],
  germanTariffEurPerKwh = 0.34
): T[] {
  return [...candidates].sort((a, b) => {
    const ma = computeObjectiveStorageMetrics(a, germanTariffEurPerKwh);
    const mb = computeObjectiveStorageMetrics(b, germanTariffEurPerKwh);
    if (ma.paybackYears !== mb.paybackYears) {
      return ma.paybackYears - mb.paybackYears;
    }
    if (ma.eurPerKwhCapacity !== mb.eurPerKwhCapacity) {
      return ma.eurPerKwhCapacity - mb.eurPerKwhCapacity;
    }
    if (ma.amortizedEurPerStoredKwh !== mb.amortizedEurPerStoredKwh) {
      return ma.amortizedEurPerStoredKwh - mb.amortizedEurPerStoredKwh;
    }
    return a.id.localeCompare(b.id);
  });
}

/**
 * Pure invariant proof helper: verifies that attaching or stripping `dppPublicUrl` / `gtin14`
 * on any candidate produces 100% identical ranking order under `getecoback.com`'s payback math.
 */
export function verifyDppBadgePreservesObjectiveOrder(
  candidates: readonly CalculatorStorageCandidate[],
  germanTariffEurPerKwh = 0.34
): { orderPreserved: boolean; baselineIds: string[]; strippedDppIds: string[] } {
  const baselineIds = sortCalculatorCandidatesObjectively(
    candidates,
    germanTariffEurPerKwh
  ).map((c) => c.id);

  const strippedDppIds = sortCalculatorCandidatesObjectively(
    candidates.map((c) => ({ ...c, dppPublicUrl: null, gtin14: null })),
    germanTariffEurPerKwh
  ).map((c) => c.id);

  const orderPreserved =
    baselineIds.length === strippedDppIds.length &&
    baselineIds.every((id, index) => id === strippedDppIds[index]);

  return {
    orderPreserved,
    baselineIds,
    strippedDppIds,
  };
}

export default VerifiedDppBadge;
