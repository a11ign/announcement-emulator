/** What a walk over the imports has come to: the modules it read, and the packages they name. */
export interface Reached { files: Set<string>; packages: Set<string>; }
