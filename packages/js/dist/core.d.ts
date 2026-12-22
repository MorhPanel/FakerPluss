import { Locale } from "./locales.js";
export { Locale };
export declare enum Gender {
    Any = "any",
    Male = "male",
    Female = "female",
    Unisex = "unisex"
}
export type Country = `${Locale}`;
export type Sex = `${Gender}`;
export type Stats = {
    male: number;
    female: number;
    unisex: number;
    first: number;
    last: number;
};
export declare class Faker {
    private readonly rows;
    private readonly rng;
    constructor(data: string | readonly string[], seed?: number);
    locales: () => Country[];
    private row;
    stats: (locale?: Country) => Stats;
    private select;
    firstName: (locale?: Country, gender?: Sex, ascii?: boolean) => string;
    lastName: (locale?: Country, ascii?: boolean) => string;
    fullName: (locale?: Country, gender?: Sex, ascii?: boolean) => string;
}
