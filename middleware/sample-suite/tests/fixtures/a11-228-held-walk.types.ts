import type { Server } from "node:http";

export type Walked = { statuses: string[]; steps: string[]; stops: unknown; asked: string[]; };

export type Serving = { server: Server; address: string; asked: string[]; };

export type Noted = { name: string; body?: string; };

export type WalkNote = { stops: unknown; };
