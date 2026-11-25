/** Indian number formatting (en-IN), the rupee sign, and compact dates. */

const LOCALE = "en-IN";
const MINUS = "−";
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const SMALL_AMOUNT = 0.01;

function typographicMinus(text: string): string {
  return text.replace(/^-/, MINUS);
}

/** 1234567.891 -> "12,34,567.89" */
export function formatNumber(value: number, digits = 2): string {
  const text = new Intl.NumberFormat(LOCALE, {
    minimumFractionDigits: digits, maximumFractionDigits: digits,
  }).format(value);
  return typographicMinus(text);
}

/** Rupees with two decimals; amounts under one paisa keep three significant digits instead of rounding to zero. */
export function formatRupees(value: number): string {
  const magnitude = Math.abs(value);
  const tiny = magnitude > 0 && magnitude < SMALL_AMOUNT;
  const body = tiny
    ? new Intl.NumberFormat(LOCALE, { maximumSignificantDigits: 3, maximumFractionDigits: 12 }).format(magnitude)
    : new Intl.NumberFormat(LOCALE, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(magnitude);
  return `${value < 0 ? MINUS : ""}₹${body}`;
}

/** Explicit sign, for shifts and differences: "+0.49", "−1.62". */
export function formatSigned(value: number, digits = 2): string {
  const body = formatNumber(Math.abs(value), digits);
  if (Number(Math.abs(value).toFixed(digits)) === 0) return body;
  return `${value < 0 ? MINUS : "+"}${body}`;
}

/** A share between 0 and 1 as a percentage: 0.5918 -> "59%". */
export function formatPercent(fraction: number, digits = 0): string {
  return `${formatNumber(fraction * 100, digits)}%`;
}

/** A statutory rate as a percentage, without losing small rates: 0.0003553 -> "0.03553%". */
export function formatRate(rate: number): string {
  if (rate === 0) return "0%";
  const text = new Intl.NumberFormat(LOCALE, { maximumSignificantDigits: 4, maximumFractionDigits: 10 }).format(rate * 100);
  return `${text}%`;
}

/** "2019-09-01" -> "1 Sep 2019" */
export function formatDate(iso: string): string {
  const [year, month, day] = iso.split("-").map(Number);
  if (!year || !month || !day) return iso;
  return `${day} ${MONTHS[month - 1] ?? "?"} ${year}`;
}

/** "2019-09" or "2019-09-01" -> "Sep 2019" */
export function formatMonth(iso: string): string {
  const [year, month] = iso.split("-").map(Number);
  if (!year || !month) return iso;
  return `${MONTHS[month - 1] ?? "?"} ${year}`;
}

export function symbolName(symbol: "BANKNIFTY" | "NIFTY"): string {
  return symbol === "BANKNIFTY" ? "Bank Nifty" : "Nifty";
}
