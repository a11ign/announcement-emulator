import type { ForesayErrorCode } from "./errors.types.ts";

/** An error of a session, told apart by its `code`. */
export class ForesayError extends Error {
  readonly code: ForesayErrorCode;

  constructor(code: ForesayErrorCode, message: string, options?: ErrorOptions) {
    super(`foresay: ${message}`, options);
    this.name = "ForesayError";
    this.code = code;
  }
}
