export type Asked = {
  id: string;
  /** what a script asks for, without its query: its second answer in one step is given in the next */
  again: string | undefined;
  isWaitedFor: boolean;
  url: string;
  frame: string;
  isDocument: boolean;
  give?: LetGo;
  given: boolean;
  guard: NodeJS.Timeout;
};

/** Lets the page have what is held. */
export type LetGo = () => void;

/** What is read of the DevTools protocol's `Fetch.requestPaused`. */
export type Paused = {
  requestId: string;
  networkId?: string;
  resourceType: string;
  responseStatusCode?: number;
  responseErrorReason?: string;
  request: { url: string; initialPriority: string; headers: Record<string, string>; };
  frameId: string;
};

/** What is read of the DevTools protocol's `Page.frameNavigated`. */
export type Navigated = { frame: { id: string; loaderId: string; }; };

/** What is read of the DevTools protocol's `Page.frameDetached`. */
export type Detached = { frameId: string; reason: string; };

export type InStep = <Passed extends unknown[]>(work: (...passed: Passed) => unknown, ...passed: Passed) => unknown;
