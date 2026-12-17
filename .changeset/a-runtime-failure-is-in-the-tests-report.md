---
"@a11ign/foresay": patch
---

A failure of the runtime while a test ran is now in that test's report. The predictor's exception was told to the middleware with no page and no time, so no test's text or JSON attachment said that speech might be missing. It is now dated, and given the page where the failing page event or tree has one, and the report has a "the runtime failed while …" line and a `runtimeErrors` list for the test it happened in.
