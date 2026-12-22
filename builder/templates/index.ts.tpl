import { Faker as Core } from "./core.js";
export * from "./core.js";
const rows = [@ROWS@];
export class Faker extends Core {
  constructor(data: string | readonly string[] = rows, seed?: number) {
    super(data, seed);
  }
}
const lite = new Faker();
export const { firstName, lastName, fullName, locales, stats } = lite;
