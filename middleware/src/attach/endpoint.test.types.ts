/** What the stand-in endpoint answers to one path; `isEndless` never finishes its body. */
export interface Reply { status?: number; headers?: Record<string, string>; body?: string; isEndless?: boolean; }

export type Answers = Partial<Record<string, (port: number) => Reply>>;

/** A WebSocket address for the endpoint on the port `port`. */
export type AddressAt = (port: number) => string;

export interface BadAnswer { path: string; reply: Reply; message: RegExp; }

export interface Endpoint extends Disposable { port: number; url: string; asked: string[]; }
