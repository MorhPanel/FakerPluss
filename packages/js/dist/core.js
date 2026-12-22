import { Locale } from "./locales.js";
export { Locale };
export var Gender;
(function (Gender) {
    Gender["Any"] = "any";
    Gender["Male"] = "male";
    Gender["Female"] = "female";
    Gender["Unisex"] = "unisex";
})(Gender || (Gender = {}));
const codes = new Set(Object.values(Locale));
const genders = Object.values(Gender);
function count(field) {
    if (!field)
        return 0;
    let size = 1;
    for (let i = field.indexOf("|"); i >= 0; i = field.indexOf("|", i + 1))
        size++;
    return size;
}
function seeded(seed) {
    let state = seed >>> 0;
    return () => {
        state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
        return state / 4294967296;
    };
}
function pick(row, group, ascii, rng) {
    const total = group < 0 ? row.sizes[0] + row.sizes[1] + row.sizes[2] : row.sizes[group];
    let offset = Math.floor(rng() * total);
    if (group < 0) {
        group = 0;
        while (group < 2 && offset >= row.sizes[group])
            offset -= row.sizes[group++];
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
    rows = new Map();
    rng;
    constructor(data, seed) {
        this.rng = seed === undefined ? Math.random : seeded(seed);
        for (const text of typeof data === "string" ? data.split(/\r?\n/) : data) {
            if (!text)
                continue;
            const [code, ...fields] = text.split("\t");
            if (!codes.has(code) || code === Locale.MIXED || fields.length !== 4 ||
                !fields[3] || !fields.slice(0, 3).some(Boolean) || this.rows.has(code)) {
                throw new Error(`Malformed locale: ${code}`);
            }
            const sizes = fields.map(count);
            this.rows.set(code, { fields, sizes, groups: new Map() });
        }
        if (!this.rows.size)
            throw new Error("Empty dataset");
    }
    locales = () => [...this.rows.keys()];
    row(code) {
        const row = this.rows.get(code);
        if (!row)
            throw new RangeError(`Unavailable locale: ${code}`);
        return row;
    }
    stats = (locale = Locale.MIXED) => {
        const counts = [0, 0, 0, 0];
        const rows = locale === Locale.MIXED ? this.rows.values() : [this.row(locale)];
        for (const row of rows)
            row.sizes.forEach((size, i) => counts[i] += size);
        const [male, female, unisex, last] = counts;
        return { male, female, unisex, first: male + female + unisex, last };
    };
    select(code, gender, rng) {
        const group = genders.indexOf(gender) - 1;
        if (group < -1)
            throw new RangeError(`Invalid gender: ${gender}`);
        const choices = code === Locale.MIXED ? [...this.rows.values()] : [this.row(code)];
        const eligible = choices.filter(row => group < 0 || row.sizes[group] > 0);
        if (!eligible.length)
            throw new RangeError(`No ${gender} names for ${code}`);
        return [eligible[Math.floor(rng() * eligible.length)], group];
    }
    firstName = (locale = Locale.MIXED, gender = Gender.Any, ascii = false) => pick(...this.select(locale, gender, this.rng), ascii, this.rng);
    lastName = (locale = Locale.MIXED, ascii = false) => pick(this.select(locale, Gender.Any, this.rng)[0], 3, ascii, this.rng);
    fullName = (locale = Locale.MIXED, gender = Gender.Any, ascii = false) => {
        const [row, group] = this.select(locale, gender, this.rng);
        return `${pick(row, group, ascii, this.rng)} ${pick(row, 3, ascii, this.rng)}`;
    };
}
