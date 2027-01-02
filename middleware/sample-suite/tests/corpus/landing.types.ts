/** What a page is between the scroll to a field and its focus (landing.ts). */
export type PageSeen = { markup: string; isLoading: boolean; };

/** A page as it has been since the time `since`. */
export type Standing = { seen: PageSeen; since: number; };

/** The wait before the focus: true where the page was still changing at its limit. */
export type Landed = () => Promise<boolean>;
