import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, test } from "vitest";
import { DataShapeError } from "./check";
import { parseMeta, parseRegimes, parseTestA, parseTestB } from "./guards";

function readData(file: string): unknown {
  return JSON.parse(readFileSync(resolve(process.cwd(), "public/data", file), "utf8")) as unknown;
}

/** Deep copy with one change applied, so every test starts from the real file. */
function mutated(file: string, change: (draft: Record<string, unknown>) => void): unknown {
  const draft = readData(file) as Record<string, unknown>;
  change(draft);
  return draft;
}

describe("the shipped data files pass their guards", () => {
  test("test_a.json", () => {
    const data = parseTestA(readData("test_a.json"));

    expect(data.event).toBe("2019-09-01");
    expect(data.expiries).toHaveLength(data.headline.n_pre + data.headline.n_post);
    expect(data.groups).toHaveLength(6);
    expect(data.placebo.box_share.shifts).toHaveLength(data.placebo.box_share.n_placebos);
  });

  test("test_b.json", () => {
    const data = parseTestB(readData("test_b.json"));

    expect(data.days).toHaveLength(data.quantiles.pre.n + data.quantiles.post.n);
    expect(data.bounds_long_side_taxed.post[0]).toBeLessThan(data.bounds_long_side_untaxed.post[0]);
  });

  test("regimes.json and meta.json", () => {
    const regimes = parseRegimes(readData("regimes.json"));
    const meta = parseMeta(readData("meta.json"));

    expect(regimes.stt[0]?.effective_from).toBe(regimes.coverage_from);
    expect(meta.test_a.index_expiries).toBe(437);
  });
});

describe("guards fail loudly, naming the file and the path", () => {
  test("a non-object root", () => {
    expect(() => parseTestA([])).toThrow(DataShapeError);
    expect(() => parseTestA(null)).toThrow(/test_a\.json: \(root\): expected an object/);
  });

  test("a wrong type deep inside an array", () => {
    const broken = mutated("test_a.json", (draft) => {
      (draft.expiries as Record<string, unknown>[])[12]!.share = "0.5";
    });

    expect(() => parseTestA(broken)).toThrow(/test_a\.json: expiries\[12\]\.share: expected a finite number/);
  });

  test("a missing key", () => {
    const broken = mutated("test_a.json", (draft) => {
      delete (draft.placebo as Record<string, unknown>).oi_log_gap;
    });

    expect(() => parseTestA(broken)).toThrow(/placebo\.oi_log_gap: expected an object, got undefined/);
  });

  test("an unknown index symbol or regime", () => {
    const badSymbol = mutated("test_a.json", (draft) => {
      (draft.expiries as Record<string, unknown>[])[0]!.s = "FINNIFTY";
    });
    const badRegime = mutated("test_a.json", (draft) => {
      (draft.groups as Record<string, unknown>[])[0]!.regime = 4;
    });

    expect(() => parseTestA(badSymbol)).toThrow(/expiries\[0\]\.s: expected one of BANKNIFTY, NIFTY/);
    expect(() => parseTestA(badRegime)).toThrow(/groups\[0\]\.regime/);
  });

  test("open-interest fields may be null, other numbers may not", () => {
    const nullable = mutated("test_a.json", (draft) => {
      (draft.expiries as Record<string, unknown>[])[0]!.oi_itm = null;
    });
    const notNullable = mutated("test_a.json", (draft) => {
      (draft.expiries as Record<string, unknown>[])[0]!.box = null;
    });

    expect(parseTestA(nullable).expiries[0]?.oi_itm).toBeNull();
    expect(() => parseTestA(notNullable)).toThrow(/expiries\[0\]\.box: expected a finite number, got null/);
  });

  test("malformed dates, bounds and empty lists in test_b.json", () => {
    const badDate = mutated("test_b.json", (draft) => { draft.event = "1 Apr 2026"; });
    const badBounds = mutated("test_b.json", (draft) => {
      (draft.bounds_long_side_taxed as Record<string, unknown>).post = [14.5, -14.4];
    });
    const noDays = mutated("test_b.json", (draft) => { draft.days = []; });

    expect(() => parseTestB(badDate)).toThrow(/test_b\.json: event: expected a date as YYYY-MM-DD/);
    expect(() => parseTestB(badBounds)).toThrow(/bounds_long_side_taxed\.post: lower bound/);
    expect(() => parseTestB(noDays)).toThrow(/days: expected at least 1 item/);
  });

  test("regime series must be ordered, start at coverage_from and use known flags", () => {
    const unordered = mutated("regimes.json", (draft) => {
      (draft.stt as Record<string, unknown>[])[2]!.effective_from = "2018-01-01";
    });
    const lateStart = mutated("regimes.json", (draft) => {
      (draft.gst as Record<string, unknown>[])[0]!.effective_from = "2016-07-01";
    });
    const badStatus = mutated("regimes.json", (draft) => {
      (draft.sebi_fee as Record<string, unknown>[])[0]!.status = "confirmed";
    });
    const badBase = mutated("regimes.json", (draft) => {
      (draft.stt as Record<string, unknown>[])[0]!.option_exercise_base = "notional";
    });

    expect(() => parseRegimes(unordered)).toThrow(/regimes\.json: stt\[2\]: effective_from 2018-01-01 is not after/);
    expect(() => parseRegimes(lateStart)).toThrow(/gst: first entry must start on coverage_from/);
    expect(() => parseRegimes(badStatus)).toThrow(/sebi_fee\[0\]\.status: expected one of verified, secondary, unverified/);
    expect(() => parseRegimes(badBase)).toThrow(/stt\[0\]\.option_exercise_base/);
  });

  test("meta.json needs its notice and counts", () => {
    const broken = mutated("meta.json", (draft) => { draft.notice = ""; });

    expect(() => parseMeta(broken)).toThrow(/meta\.json: notice: expected a non-empty string/);
  });
});
