/** The one place the site reads its data: four relative fetches, each shape-checked. */
import { parseMeta, parseRegimes, parseTestA, parseTestB } from "./guards";
import type { SiteData } from "./types";

export class DataLoadError extends Error {
  readonly file: string;

  constructor(file: string, problem: string) {
    super(`${file}: ${problem}`);
    this.name = "DataLoadError";
    this.file = file;
  }
}

async function fetchJson(file: string): Promise<unknown> {
  let response: Response;
  try {
    // Relative URL on purpose: the site must work from any folder or sub-path.
    response = await fetch(`data/${file}`, { cache: "no-cache" });
  } catch (cause) {
    const reason = cause instanceof Error ? cause.message : String(cause);
    throw new DataLoadError(file, `could not be fetched (${reason}). Is the site being served over http?`);
  }
  if (!response.ok) {
    throw new DataLoadError(file, `the server answered ${response.status} ${response.statusText}`.trim());
  }
  try {
    return (await response.json()) as unknown;
  } catch {
    throw new DataLoadError(file, "is not valid JSON");
  }
}

export async function loadSiteData(): Promise<SiteData> {
  const [a, b, regimes, meta] = await Promise.all([
    fetchJson("test_a.json"),
    fetchJson("test_b.json"),
    fetchJson("regimes.json"),
    fetchJson("meta.json"),
  ]);
  return {
    testA: parseTestA(a),
    testB: parseTestB(b),
    regimes: parseRegimes(regimes),
    meta: parseMeta(meta),
  };
}
