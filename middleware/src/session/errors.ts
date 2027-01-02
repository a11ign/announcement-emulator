import type { PageChoice } from "../attach/endpoint.types.ts";
import type { ForesayErrorCode, ForesayErrorOptions } from "./errors.types.ts";

/** An error of a session, told apart by its `code`. */
export class ForesayError extends Error {
  readonly code: ForesayErrorCode;
  /** With `page-ambiguous`, the pages to choose from. */
  readonly pages?: readonly PageChoice[];

  constructor(code: ForesayErrorCode, message: string, options?: ForesayErrorOptions) {
    super(`foresay: ${message}`, options);
    this.name = "ForesayError";
    this.code = code;
    this.pages = options?.pages;
  }
}
