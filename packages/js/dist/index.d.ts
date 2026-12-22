import { Faker as Core } from "./core.js";
export * from "./core.js";
export declare class Faker extends Core {
    constructor(data?: string | readonly string[], seed?: number);
}
export declare const firstName: (locale?: import("./core.js").Country, gender?: import("./core.js").Sex, ascii?: boolean) => string, lastName: (locale?: import("./core.js").Country, ascii?: boolean) => string, fullName: (locale?: import("./core.js").Country, gender?: import("./core.js").Sex, ascii?: boolean) => string, locales: () => import("./core.js").Country[], stats: (locale?: import("./core.js").Country) => import("./core.js").Stats;
