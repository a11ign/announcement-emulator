import { readFileSync } from "node:fs";

/** What the headline rate was measured on: how many pages, whether they were held out (chosen and frozen before the emulator or the fleet read them), and the units compared, which are the units of the rate. */
export interface Population { pages: number; heldOut: boolean; units: number }
/** The ceiling the oracle puts on the rate: the fleet against itself on the same pages and channels. Agreement above it cannot be told from the oracle's own noise. */
export interface Ceiling { agreement: number; units: number }
/** The rate of one announcement shape (`"NAME + ROLE"`, the fleet's `q3/shapes.py`), over the units of that shape. `lowConfidence` is set when the list is filled (agreement/round.py), where the attribution shows the shape is weak. */
export interface ShapeFigure { agreement: number; units: number; lowConfidence: boolean }

/**
 * One measured reading of a build: the headline figure of `results/<round>/<build>/<source>-<os>/agreement.txt`. A figure written before a round measured the rest (A11-230's) has only the first four fields and reads as it
 * did; one a round wrote also says what it was measured on, what the oracle's own noise puts as the ceiling, and the rate of each shape.
 */
export interface Figure { agreement: number; units: number; date: string; figure: string; population?: Population; ceiling?: Ceiling; shapes?: Record<string, ShapeFigure> }

/** The figures an earlier round measured for a build, kept as the record when a later round measures the same build again (A11-612): the round's number and its figures by reading. The number is the one its folder `agreement-round-<n>` names; a production exam's folder names none, and its number is a fraction between two rounds (agreement/round.py `PRODUCTION_EXAM_ROUNDS`). */
export interface EarlierRound { round: number; measured: Record<string, Figure> }

/**
 * A Chromium build with a measured agreement rate, and the Playwright versions that ship that build. The build is what was measured, so it is the key. `measured` is the latest round's figures and the only ones a run reads;
 * `earlier` is the record of the rounds before it, newest first, which nothing reads at run time and which a round never drops (agreement/round.py `fill_list`).
 */
export interface SupportedBuild { chromium: string; playwright: string[]; measured: Record<string, Figure>; earlier?: EarlierRound[] }
export interface SupportedVersions { builds: SupportedBuild[] }

/** The readings a build can have: the DevTools tree, the one tree source, on an operating system. Windows has none, and says so by being "not measured". */
export const SOURCE_KEYS = ["devtools-linux", "devtools-macos"] as const;

/** The list ships in the package (`supported-versions.json` beside `dist`). */
export function readSupported(url = new URL("../supported-versions.json", import.meta.url)): SupportedVersions {
  return JSON.parse(readFileSync(url, "utf8")) as SupportedVersions;
}

const OS: Record<string, string> = { linux: "linux", darwin: "macos", win32: "windows" };
/** The reading that speaks for a run. The Linux figures were measured on x64, so another Linux architecture has a name of its own, which no list holds: its report says "not measured". */
export function sourceKey(platform: string = process.platform, arch: string = process.arch): string {
  const os = OS[platform] ?? platform;
  return `devtools-${os === "linux" && arch !== "x64" ? `${os}-${arch}` : os}`;
}

export const buildFor = (list: SupportedVersions, chromium: string | null): SupportedBuild | undefined => list.builds.find((b) => b?.chromium === chromium);
export const buildOfPlaywright = (list: SupportedVersions, version: string): SupportedBuild | undefined => list.builds.find((b) => b.playwright.includes(version));

/** The list the package ships, and what is wrong with it if it cannot be used: a missing or corrupt list is a broken package, and is said so (in the console, in `run.json` and in each report's sentence), not reported as a build that is merely not measured. */
export interface SupportedRead { list: SupportedVersions; error: string | null }

/** Reads the list without ever throwing, so that a broken list cannot fail a test run, and without hiding it: a list that is unreadable or fails its schema reads as empty, with `error` saying why. */
export function loadSupported(url?: URL): SupportedRead {
  try {
    const list = readSupported(url);
    const problems = problemsIn(list);
    return problems.length ? { list: { builds: [] }, error: `invalid: ${problems.slice(0, 3).join("; ")}` } : { list, error: null };
  } catch (error) {
    return { list: { builds: [] }, error: `could not be read: ${(error as Error).message}` };
  }
}

/** A report's sentence when the list was unusable: it still says the agreement is not measured, and also that the package's list is the reason. */
export function withListError(agreement: Agreement, error: string | null): Agreement {
  return error ? { ...agreement, line: `${agreement.line} (the package's supported-versions.json ${error})` } : agreement;
}

/** What a report says about the agreement of the Chromium it ran in. */
export interface Agreement {
  /** The sentence the report carries. */
  line: string;
  measured: boolean;
  chromium: string | null;
  source: string;
  playwright?: string[];
  agreement?: number;
  units?: number;
  date?: string;
  figure?: string;
  population?: Population;
  ceiling?: Ceiling;
  shapes?: Record<string, ShapeFigure>;
}

export const percent = (agreement: number) => `${(agreement * 100).toFixed(1)}%`;
const isRate = (x: unknown) => typeof x === "number" && x >= 0 && x <= 1;
const isCount = (x: unknown) => Number.isInteger(x) && (x as number) > 0;
const plural = (n: number, noun: string) => `${n} ${noun}${n === 1 ? "" : "s"}`;

/** The sentence for a measured figure: the rate and its units, what they were measured on if the figure says, the date, what the oracle's own noise puts as the ceiling if the figure says, and where the figure is. */
function measuredLine(chromium: string, build: SupportedBuild, figure: Figure): string {
  const { population, ceiling: noise } = figure;      // a part of the figure that is not well formed is left out of the sentence: the wording of a prediction must never fail a run
  const on = population && isCount(population.pages) && typeof population.heldOut === "boolean" ? ` on ${plural(population.pages, `${population.heldOut ? "held-out" : "not held-out"} page`)}` : "";
  const ceiling = noise && isRate(noise.agreement) ? `; two NVDA readings of the same pages agree on ${percent(noise.agreement)}` : "";
  return `agreement measured for Chromium ${chromium} (Playwright ${(build.playwright ?? []).join(", ")}), devtools: ${percent(figure.agreement)} of ${figure.units} units${on}, ${figure.date}${ceiling} (${figure.figure})`;
}

/** What a measured rate says of one announcement, by its shape. */
export interface ShapeRate { shape: string; measured: boolean; agreement?: number; units?: number; lowConfidence?: boolean }

/**
 * The measured rate of the shape of one predicted utterance (`shape` is the runtime's: the tokens `q3/shapes.py` gives it, joined as the figure's keys are). Nothing for a run whose figure has no shapes (an unlisted build, or a
 * figure written before a round measured them): such a run does not claim a rate by shape. A shape the round never saw reads `measured: false`.
 */
export function shapeRateFor(agreement: Agreement | undefined, shape: unknown): ShapeRate | null {
  if (!agreement?.measured || !agreement.shapes || !Array.isArray(shape) || !shape.every((t) => typeof t === "string")) return null;
  const key = shape.join(" + "), found = agreement.shapes[key];
  if (!found || !isRate(found.agreement) || !isCount(found.units)) return { shape: key, measured: false };
  return { shape: key, measured: true, agreement: found.agreement, units: found.units, ...(found.lowConfidence ? { lowConfidence: true } : {}) };
}

/**
 * The agreement of the build a run used, for the operating system and architecture it ran on (the tree source is the DevTools port on every one). A listed build with a figure for this platform says its rate; every other case says "not measured" and the run
 * goes on: an unlisted version still gets predicted speech.
 */
export function agreementFor(list: SupportedVersions, chromium: string | null, platform: string = process.platform, arch: string = process.arch): Agreement {
  const source = sourceKey(platform, arch);
  if (!chromium) return { line: "agreement not measured for Chromium (build unknown)", measured: false, chromium, source };
  const build = buildFor(list, chromium), figure = build?.measured?.[source];
  if (!build || !figure) return { line: `agreement not measured for Chromium ${chromium}`, measured: false, chromium, source };
  return { line: measuredLine(chromium, build, figure), measured: true, chromium, source, playwright: build.playwright, ...figure };
}

const SHAPE_KEY = /^[A-Z]+( \+ [A-Z]+)*$/;

const populationProblems = (where: string, p: Population, units: number): string[] => !p || typeof p !== "object" ? [`${where} is not a population`] : [
  ...(isCount(p.pages) ? [] : [`${where}.pages is not a count`]),
  ...(typeof p.heldOut === "boolean" ? [] : [`${where}.heldOut is not true or false`]),
  ...(p.units === units ? [] : [`${where}.units is not the units of the rate (${units})`]),
];

const shapeProblems = (where: string, shapes: Record<string, ShapeFigure>): string[] => Object.entries(shapes).flatMap(([key, f]) => [
  ...(SHAPE_KEY.test(key) ? [] : [`${where}.${key} is not a shape (NAME + ROLE)`]),
  ...(isRate(f?.agreement) ? [] : [`${where}.${key}.agreement is not a rate between 0 and 1`]),
  ...(isCount(f?.units) ? [] : [`${where}.${key}.units is not a count`]),
  ...(typeof f?.lowConfidence === "boolean" ? [] : [`${where}.${key}.lowConfidence is not true or false`]),
]);

const ceilingProblems = (where: string, c: Ceiling): string[] => !c || typeof c !== "object" ? [`${where} is not a ceiling`] : [
  ...(isRate(c.agreement) ? [] : [`${where}.agreement is not a rate between 0 and 1`]),
  ...(isCount(c.units) ? [] : [`${where}.units is not a count`]),
];

const shapesProblems = (where: string, shapes: unknown): string[] => shapes && typeof shapes === "object" && !Array.isArray(shapes) ? shapeProblems(where, shapes as Record<string, ShapeFigure>) : [`${where} is not a table of shapes`];

const figureProblems = (where: string, f: Figure): string[] => [
  ...(isRate(f.agreement) ? [] : [`${where}.agreement is not a rate between 0 and 1`]),
  ...(isCount(f.units) ? [] : [`${where}.units is not a count`]),
  ...(/^\d{4}-\d{2}-\d{2}$/.test(f.date ?? "") ? [] : [`${where}.date is not YYYY-MM-DD`]),
  ...(f.figure && typeof f.figure === "string" ? [] : [`${where}.figure is not a path`]),
  ...(f.population === undefined ? [] : populationProblems(`${where}.population`, f.population, f.units)),
  ...(f.ceiling === undefined ? [] : ceilingProblems(`${where}.ceiling`, f.ceiling)),
  ...(f.shapes === undefined ? [] : shapesProblems(`${where}.shapes`, f.shapes)),
];

const measuredProblems = (where: string, measured: unknown): string[] => measured && typeof measured === "object" ? Object.entries(measured as Record<string, Figure>).flatMap(([key, f]) => [
  ...((SOURCE_KEYS as readonly string[]).includes(key) ? [] : [`${where}.${key} is not one of ${SOURCE_KEYS.join(", ")}`]),
  ...figureProblems(`${where}.${key}`, f),
]) : [`${where} is missing`];

const earlierProblems = (at: string, earlier: unknown): string[] => {
  if (earlier === undefined) return [];
  if (!Array.isArray(earlier)) return [`${at}.earlier is not a list of rounds`];
  const rounds = (earlier as EarlierRound[]).map((r) => r?.round);
  return [
    ...(earlier as EarlierRound[]).flatMap((r, i) => [
      ...(Number.isFinite(r?.round) && r.round > 0 ? [] : [`${at}.earlier[${i}].round is not a round number`]),
      ...measuredProblems(`${at}.earlier[${i}].measured`, r?.measured),
    ]),
    ...(rounds.every((n, i) => i === 0 || (typeof n === "number" && typeof rounds[i - 1] === "number" && n < rounds[i - 1]!)) ? [] : [`${at}.earlier is not newest round first, one entry for each round`]),
  ];
};

const buildProblems = (at: string, b: SupportedBuild): string[] => [
  ...(/^\d+\.\d+\.\d+\.\d+$/.test(b.chromium ?? "") ? [] : [`${at}.chromium is not a Chromium build (a.b.c.d)`]),
  ...(Array.isArray(b.playwright) && b.playwright.length && b.playwright.every((v) => /^\d+\.\d+\.\d+$/.test(v)) ? [] : [`${at}.playwright is not a list of Playwright versions`]),
  ...measuredProblems(`${at}.measured`, b.measured),
  ...earlierProblems(at, b.earlier),
];

/** What is wrong with a list, one line each: the schema the package's test holds `supported-versions.json` to. */
export function problemsIn(list: SupportedVersions): string[] {
  if (!Array.isArray(list?.builds)) return ["builds is not an array"];
  const builds = list.builds.map((b) => b.chromium);
  const twice = builds.filter((c, i) => builds.indexOf(c) !== i).map((c) => `Chromium ${c} is listed twice`);
  return [...list.builds.flatMap((b, i) => buildProblems(`builds[${i}]`, b)), ...twice];
}
