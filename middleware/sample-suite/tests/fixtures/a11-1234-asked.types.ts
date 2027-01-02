import type { Server } from "node:http";

/** What the made page told: the step and the page's age in ms. */
export type Told = { step: string; age: number; };

export type Serving = { server: Server; origin: string; told: Told[]; };
