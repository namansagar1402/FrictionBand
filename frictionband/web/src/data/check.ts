/** Small readers used by guards.ts. Each one throws a DataShapeError naming the exact path. */

export class DataShapeError extends Error {
  readonly file: string;
  readonly path: string;

  constructor(file: string, path: string, problem: string) {
    super(`${file}: ${path || "(root)"}: ${problem}`);
    this.name = "DataShapeError";
    this.file = file;
    this.path = path;
  }
}

export type Json = Record<string, unknown>;

export interface Ctx {
  readonly file: string;
  readonly path: string;
}

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

function describe(value: unknown): string {
  if (value === null) return "null";
  if (Array.isArray(value)) return "an array";
  if (typeof value === "number" && !Number.isFinite(value)) return "a non-finite number";
  return `${typeof value} ${JSON.stringify(value)?.slice(0, 40) ?? ""}`.trim();
}

export function fail(ctx: Ctx, problem: string): never {
  throw new DataShapeError(ctx.file, ctx.path, problem);
}

export function at(ctx: Ctx, key: string | number): Ctx {
  const step = typeof key === "number" ? `[${key}]` : ctx.path ? `.${key}` : key;
  return { file: ctx.file, path: `${ctx.path}${step}` };
}

export function asObject(value: unknown, ctx: Ctx): Json {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return fail(ctx, `expected an object, got ${describe(value)}`);
  }
  return value as Json;
}

export function obj(parent: Json, key: string, ctx: Ctx): Json {
  return asObject(parent[key], at(ctx, key));
}

export function num(parent: Json, key: string, ctx: Ctx): number {
  const value = parent[key];
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail(at(ctx, key), `expected a finite number, got ${describe(value)}`);
  }
  return value;
}

export function numOrNull(parent: Json, key: string, ctx: Ctx): number | null {
  return parent[key] === null ? null : num(parent, key, ctx);
}

export function str(parent: Json, key: string, ctx: Ctx): string {
  const value = parent[key];
  if (typeof value !== "string" || value.length === 0) {
    return fail(at(ctx, key), `expected a non-empty string, got ${describe(value)}`);
  }
  return value;
}

export function isoDate(parent: Json, key: string, ctx: Ctx): string {
  const value = str(parent, key, ctx);
  if (!ISO_DATE.test(value) || Number.isNaN(Date.parse(`${value}T00:00:00Z`))) {
    return fail(at(ctx, key), `expected a date as YYYY-MM-DD, got "${value}"`);
  }
  return value;
}

export function oneOf<T extends string | number>(
  parent: Json,
  key: string,
  allowed: readonly T[],
  ctx: Ctx,
): T {
  const value = parent[key];
  const match = allowed.find((option) => option === value);
  if (match === undefined) {
    return fail(at(ctx, key), `expected one of ${allowed.join(", ")}, got ${describe(value)}`);
  }
  return match;
}

export function list<T>(
  parent: Json,
  key: string,
  ctx: Ctx,
  read: (item: Json, itemCtx: Ctx) => T,
  minLength = 1,
): T[] {
  const value = parent[key];
  const here = at(ctx, key);
  if (!Array.isArray(value)) return fail(here, `expected an array, got ${describe(value)}`);
  if (value.length < minLength) {
    return fail(here, `expected at least ${minLength} item(s), got ${value.length}`);
  }
  return value.map((item: unknown, index) => {
    const itemCtx = at(here, index);
    return read(asObject(item, itemCtx), itemCtx);
  });
}

export function pair(parent: Json, key: string, ctx: Ctx): readonly [number, number] {
  const value = parent[key];
  const here = at(ctx, key);
  if (!Array.isArray(value) || value.length !== 2) {
    return fail(here, `expected [lower, upper], got ${describe(value)}`);
  }
  const [lower, upper]: unknown[] = value;
  if (typeof lower !== "number" || typeof upper !== "number" || !Number.isFinite(lower + upper)) {
    return fail(here, "expected two finite numbers");
  }
  if (lower > upper) return fail(here, `lower bound ${lower} is above upper bound ${upper}`);
  return [lower, upper];
}
