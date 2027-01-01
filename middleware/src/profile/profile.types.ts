/** What the owner file of a profile holds. */
export interface ProfileOwner { pid: number; started: string | null; }

/** Something to do, that takes and gives nothing. */
export type Work = () => void;
