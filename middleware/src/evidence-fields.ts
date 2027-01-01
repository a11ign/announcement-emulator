/** Field names an a11ign evidence record uses (the fleet's capture, `screenreader-worker/src/capture-core.mjs`). A prediction never carries one (ADR 0047, Decision 2). */
export const EVIDENCE_FIELDS = ["transcript", "structure", "interaction", "observed", "media", "formInputs", "diagnostics", "focusOrder", "typedFeedback", "dialogEscape", "screenReader"] as const;

/** Every key anywhere in `value` that is an evidence field name, each by its path under `path`: there must be none. */
export function evidenceFieldsIn(value: unknown, path = ""): string[] {
  if (Array.isArray(value)) return value.flatMap((v, i) => evidenceFieldsIn(v, `${path}[${i}]`));
  if (value && typeof value === "object") {
    return Object.entries(value).flatMap(([k, v]) => [...((EVIDENCE_FIELDS as readonly string[]).includes(k) ? [`${path}.${k}`] : []), ...evidenceFieldsIn(v, `${path}.${k}`)]);
  }
  return [];
}
