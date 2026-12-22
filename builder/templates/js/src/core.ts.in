import { Locale } from "./locales.js";
export { Locale };
export enum Gender { Any = "any", Male = "male", Female = "female", Unisex = "unisex" }
export type Country = `${Locale}`;
export type Sex = `${Gender}`;
export type Stats = { male: number; female: number; unisex: number; first: number; last: number };
type Random = () => number;
type Row = { fields: string[]; groups: Map<number, string[]>; sizes: number[] };
const codes = new Set<string>(Object.values(Locale));
const genders = Object.values(Gender);

function count(field: string): number {
  if (!field) return 0;
  let size = 1;
  for (let i = field.indexOf("|"); i >= 0; i = field.indexOf("|", i + 1)) size++;
  return size;
}

function seeded(seed: number): Random {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function pick(row: Row, group: number, ascii: boolean, rng: Random): string {
  const total = group < 0 ? row.sizes[0] + row.sizes[1] + row.sizes[2] : row.sizes[group];
  let offset = Math.floor(rng() * total);
  if (group < 0) {
    group = 0;
    while (group < 2 && offset >= row.sizes[group]) offset -= row.sizes[group++];
  }
  let names = row.groups.get(group);
  if (!names) {
    names = row.fields[group].split("|");
    row.groups.set(group, names);
  }
  const [native, folded] = names[offset].split("~");
  return ascii && folded ? folded : native;
}

export class Faker {
  private readonly rows = new Map<Country, Row>();
  private readonly rng: Random;

  constructor(data: string | readonly string[], seed?: number) {
    this.rng = seed === undefined ? Math.random : seeded(seed);
    for (const text of typeof data === "string" ? data.split(/\r?\n/) : data) {
      if (!text) continue;
      const [code, ...fields] = text.split("\t");
      if (!codes.has(code) || code === Locale.MIXED || fields.length !== 4 ||
          !fields[3] || !fields.slice(0, 3).some(Boolean) || this.rows.has(code as Country)) {
        throw new Error(`Malformed locale: ${code}`);
      }
      const sizes = fields.map(count);
      this.rows.set(code as Country, { fields, sizes, groups: new Map() });
    }
    if (!this.rows.size) throw new Error("Empty dataset");
  }

  locales = (): Country[] => [...this.rows.keys()];

  private row(code: Country): Row {
    const row = this.rows.get(code);
    if (!row) throw new RangeError(`Unavailable locale: ${code}`);
    return row;
  }

  stats = (locale: Country = Locale.MIXED): Stats => {
    const counts = [0, 0, 0, 0];
    const rows = locale === Locale.MIXED ? this.rows.values() : [this.row(locale)];
    for (const row of rows) row.sizes.forEach((size, i) => counts[i] += size);
    const [male, female, unisex, last] = counts;
    return { male, female, unisex, first: male + female + unisex, last };
  };

  private select(code: Country, gender: Sex, rng: Random): [Row, number] {
    const group = genders.indexOf(gender as Gender) - 1;
    if (group < -1) throw new RangeError(`Invalid gender: ${gender}`);
    const choices = code === Locale.MIXED ? [...this.rows.values()] : [this.row(code)];
    const eligible = choices.filter(row => group < 0 || row.sizes[group] > 0);
    if (!eligible.length) throw new RangeError(`No ${gender} names for ${code}`);
    return [eligible[Math.floor(rng() * eligible.length)], group];
  }

  firstName = (locale: Country = Locale.MIXED, gender: Sex = Gender.Any, ascii = false): string =>
    pick(...this.select(locale, gender, this.rng), ascii, this.rng);

  lastName = (locale: Country = Locale.MIXED, ascii = false): string =>
    pick(this.select(locale, Gender.Any, this.rng)[0], 3, ascii, this.rng);

  fullName = (locale: Country = Locale.MIXED, gender: Sex = Gender.Any, ascii = false): string => {
    const [row, group] = this.select(locale, gender, this.rng);
    return `${pick(row, group, ascii, this.rng)} ${pick(row, 3, ascii, this.rng)}`;
  };
}
