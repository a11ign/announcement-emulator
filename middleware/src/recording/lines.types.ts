import type { ReadStream } from "node:fs";
import type { Gunzip } from "node:zlib";

export interface Unpacking { packed: ReadStream; unpacked: Gunzip; }

/** What is held of a file as it is split: the parts of the line being read, and what has been counted. */
export interface Held {
  path: string;
  parts: Buffer[];
  lineBytes: number;
  bytes: number;
  rows: number;
}
