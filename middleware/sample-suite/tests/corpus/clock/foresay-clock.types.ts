export type Foresay = {
  /** Tells Foresay the page's time, or with `null` that the real time is back, and waits for its answer. */
  tell: (now: number | null) => Promise<void>;
  end: () => void;
};

export type Answered = { done: () => void; failed: (error: Error) => void; };
