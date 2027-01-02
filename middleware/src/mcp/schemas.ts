/** What each tool takes and gives, as the protocol tells a client. */
import { z } from "zod";

import { LIMITS } from "./limits.ts";

const fromPage = { untrustedPageContent: z.literal(true), cut: z.literal(true).optional() };
const page = z.object({ ...fromPage, id: z.number(), url: z.string().nullable() }).nullable();
const label = { label: z.string() };
const failed = z.object({ ...label, code: z.string(), why: z.string().optional(), message: z.string(), whatToDo: z.string() });

/** An answer is what the tool gives, in `shape`, or why it gave nothing. */
const orFailed = <Shape extends z.ZodRawShape>(shape: Shape) => z.union([z.object({ ...label, ...shape }), failed]);

const session = z.string().describe("The identifier open_session gave.");
const words = z.array(z.string());
const name = z.object({ ...fromPage, name: z.string() });
const speech = z.object({ ...fromPage, predictedText: z.string() });
const flag = z.object({ ...fromPage, flag: z.string(), t: z.number(), page, name: z.string() });
const waitMs = z.number().int().min(0).max(LIMITS.waitMs).default(0);
const address = z.url({ protocol: /^https?$/ });
const ofSession = z.object({ session });

const event = z.object({
  kind: z.enum(["speech", "gap", "error", "status"]), seq: z.number(), t: z.number().optional(), cause: z.string().optional(), page: page.optional(),
  untrustedPageContent: z.literal(true).optional(), cut: z.literal(true).optional(), predictedText: z.string().optional(), reason: z.string().optional(),
  count: z.number().optional(), from: z.number().optional(), to: z.number().optional(), where: z.string().optional(), status: z.string().optional(), incomplete: words.optional(),
});

const list = orFailed({ items: z.array(name), total: z.number(), more: z.boolean(), stale: z.boolean(), t: z.number(), trigger: z.string().optional(), page });

const STALE = "stale is true when the page's address has changed since the list was read, or a later list could not be read. Other changes of the page cannot be told.";

export const TOOLS = {
  open_session: {
    description: "Open an http or https address in a new browser and start predicting what NVDA would say of it. A window opens unless headless is true. " +
      "Nothing is pressed or clicked for you: a person acts in the window. Read speech with read_speech from the cursor this gives.",
    inputSchema: z.object({ url: address, headless: z.boolean().default(false) }),
    outputSchema: orFailed({ session, page, cursor: z.number(), loading: z.boolean() }),
  },
  read_speech: {
    description: "The speech predicted after a cursor, with the gaps, errors and the end of the session. Give the cursor it answers to read on. waitMs waits for new speech.",
    inputSchema: z.object({ session, cursor: z.number().int().min(0), waitMs }),
    outputSchema: orFailed({ events: z.array(event), cursor: z.number(), more: z.boolean() }),
  },
  current_focus: {
    description: "The speech last predicted for a focus change, and its age. It asks the page nothing, so the focus may have moved with nothing said.",
    inputSchema: ofSession,
    outputSchema: orFailed({ speech, page, t: z.number(), ageMs: z.number() }),
  },
  list_headings: { description: `The headings of the page as it was last read. ${STALE}`, inputSchema: ofSession, outputSchema: list },
  list_links: { description: `The links of the page as it was last read. ${STALE}`, inputSchema: ofSession, outputSchema: list },
  list_flags: {
    description: "What Foresay flags on the pages of a session, and whether all of it was told.",
    inputSchema: ofSession,
    outputSchema: orFailed({
      flags: z.array(flag), more: z.boolean(), complete: z.boolean(), incomplete: words, ended: z.string().optional(),
    }),
  },
  close_session: { description: "Close a session and its browser.", inputSchema: ofSession, outputSchema: orFailed({ session, closed: z.literal(true) }) },
};
