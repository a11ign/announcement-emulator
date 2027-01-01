export interface ChromiumOptions {
  executable: string;
  mark: string;
  headless: boolean;
  sandbox: boolean;
}

export interface FlagOptions extends ChromiumOptions { profile: string; }

export type CdpResult = Record<string, unknown>;

export interface CdpMessage {
  id?: number;
  method?: string;
  params?: Record<string, unknown>;
  sessionId?: string;
  result?: CdpResult;
  error?: { message: string; };
}

export type Hearer = (message: CdpMessage) => void;

export interface Pending {
  method: string;
  resolve: (result: CdpResult) => void;
  reject: (error: Error) => void;
  timer: NodeJS.Timeout;
}
