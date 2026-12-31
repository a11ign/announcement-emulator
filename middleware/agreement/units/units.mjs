// A11-645: the table of units in DuckDB.
//
//   node units.mjs build <out>                                     <out>/units/units.jsonl -> <out>/units/units.parquet
//   node units.mjs query <out> <saved name | SQL> [--a c] [--b c]  the table is the view `units`
//
// The columns and their types are columns.json's, so that a column that is empty in one pass keeps its type. The saved queries are queries.sql's (README.md).
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseArgs } from "node:util";

import { DuckDBInstance } from "@duckdb/node-api";

const columns = JSON.parse(readFileSync(new URL("columns.json", import.meta.url), "utf8"));

const literal = (text) => `'${text.replaceAll("'", "''")}'`;

const savedQueries = () => {
  const [, ...blocks] = readFileSync(new URL("queries.sql", import.meta.url), "utf8").split(/^-- name: /m);
  return new Map(blocks.map((block) => {
    const [name, ...lines] = block.split("\n");
    return [name.trim(), lines.filter((line) => !line.startsWith("--")).join("\n").trim()];
  }));
};

// A saved query by its name, else the text as SQL; `@a` and `@b` replaced by the columns given, each a column of the table.
const sqlOf = (wanted, given) => (savedQueries().get(wanted) ?? wanted).replaceAll(/@([ab])\b/g, (_, letter) => {
  const column = given[letter];
  if (!Object.hasOwn(columns, column ?? "")) throw new Error(`--${letter} names a column of the table, one of: ${Object.keys(columns).join(", ")}`);
  return `"${column}"`;
});

const shown = (value) => (value === null ? "null" : String(value).replaceAll(/\p{Cc}/gu, " ")); // a third party's words write nothing to the terminal but text

const printed = (names, rows) => {
  const cells = [names, ...rows.map((row) => row.map(shown))];
  const widths = names.map((_, at) => cells.reduce((widest, row) => Math.max(widest, row[at].length), 0));
  const line = (row) => row.map((cell, at) => cell.padEnd(widths[at])).join(" | ").trimEnd();
  return [line(cells[0]), widths.map((width) => "-".repeat(width)).join("-|-"), ...cells.slice(1).map(line), `(${rows.length} rows)`].join("\n");
};

const read = (path) => {
  if (!existsSync(path)) throw new Error(`cannot read ${path}: run \`units.sh build <out> <readings>\` first`);
  return literal(path);
};

const build = async (connection, folder) => {
  const schema = Object.entries(columns).map(([name, type]) => `${literal(name)}: ${literal(type)}`).join(", ");
  const rows = `read_json(${read(join(folder, "units.jsonl"))}, format = 'newline_delimited', columns = {${schema}})`;
  await connection.run(`COPY (SELECT * FROM ${rows}) TO ${literal(join(folder, "units.parquet"))} (FORMAT parquet)`);
};

const query = async (connection, folder, sql) => {
  await connection.run(`CREATE VIEW units AS SELECT * FROM read_parquet(${read(join(folder, "units.parquet"))})`);
  const result = await connection.runAndReadAll(sql);
  console.log(printed(result.columnNames(), result.getRows()));
};

const main = async () => {
  const { values, positionals: [command, out, wanted] } = parseArgs({ allowPositionals: true, options: { a: { type: "string" }, b: { type: "string" } } });
  if (!out || !(command === "build" || (command === "query" && wanted))) throw new Error("usage: units.mjs build <out> | query <out> <saved name | SQL> [--a column] [--b column]");
  const connection = await (await DuckDBInstance.create(":memory:")).connect();
  if (command === "build") await build(connection, join(out, "units"));
  else await query(connection, join(out, "units"), sqlOf(wanted, values));
};

main().catch((error) => {
  console.error(`units.mjs: ${error.message}`);
  process.exitCode = 1;
});
