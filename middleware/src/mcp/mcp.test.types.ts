import type { LaunchOptions, Session, SessionEvent } from "../session/session.types.ts";
import type { EventStream } from "../session/stream.ts";
import type { Launch, Times } from "./mcp.types.ts";

/** What a stand-in session does when it is asked. */
export interface Behaviour {
  navigate?: (session: StandIn, url: string) => Promise<void>;
  drain?: (session: StandIn) => Promise<Partial<Awaited<ReturnType<Session["drain"]>>>>;
  history?: number;
}

export interface StandIn extends Session {
  stream: EventStream;
  /** The pages it says are open. */
  open: { id: number; url: string; }[];
  isClosed: boolean;
  say: (text: string, cause?: string) => SessionEvent;
  die: (reason: "browser-closed" | "page-closed" | "engine-exited") => void;
}

export interface ClientOptions extends Behaviour {
  argv?: string[];
  times?: Partial<Times>;
  /** In place of the launch that gives a stand-in. */
  launch?: Launch;
}

export interface ToldEvent { kind: string; seq: number; reason?: string; where?: string; predictedText: string; cut?: true; }

/** The fields of the tools' answers that the tests read. */
export interface Told {
  isError: boolean;
  label: string;
  code?: string;
  why?: string;
  message?: string;
  whatToDo?: string;
  session: string;
  page: { id: number; url: string; };
  cursor: number;
  loading: boolean;
  events: ToldEvent[];
  more: boolean;
  speech: unknown;
  ageMs: number;
  items: { name: string; }[];
  total: number;
  t: number;
  trigger: string;
  stale: boolean;
  flags: { name: string; }[];
  complete: boolean;
  incomplete: string[];
  ended: string;
  closed: boolean;
}

export interface Response {
  id?: number;
  result?: { isError?: boolean; structuredContent?: Told; tools?: { name: string; outputSchema?: unknown; }[]; instructions?: string; };
  error?: { message: string; };
}

export interface Listed { headings: string[]; t?: number; trigger?: string; }

export type Call = (name: string, values?: object) => Promise<Told>;

export type Ask = (method: string, parameters?: object) => Promise<Response>;

export type Launching = ClientOptions & Required<Pick<ClientOptions, "launch">>;

export type Answered = (response: Response) => void;

export type Hanging = (options: LaunchOptions) => Promise<never>;
