Counts and addresses only (ADR 0047). A DEVELOPMENT finding on SEEN pages and a fixture page, never the production figure.

# A11-671, step 2: an empty edit says `blank` where NVDA does (no rule found; no code changed)

**The plan's hypothesis was tested and is false.** It said Chromium exposes no placeholder where the name comes from `aria-label` or `aria-labelledby`, and keeps it for a `<label>`. One fleet job (`fj-20261217T124329Z-245385`, 1 box, 1 pass, the page `sample-suite/pages/misses/empty-edit-placeholder.html`: 19 empty fields) says NVDA's words for each shape of name against placeholder:

* **The placeholder is said in every shape that has a name that is not the placeholder**: a `<label for>` or a wrapping label that equals, differs from, or contains the placeholder; `aria-label` that equals it (`Delta four, edit, focused, Delta four, blank`), differs, contains it, is contained in it, differs in case; `aria-labelledby`; `title`; `aria-label` with `title`; a text area; an email field; `aria-placeholder`.
* **It is not said** only where the name is the placeholder (no other name), as A11-607 had it, and where the field has a value (`selected typed`, `selected`).

So no rule of the name's source or of the name against the placeholder separates NVDA's two groups, and `emu/standin.py` `ia2_attrs` already matches the fleet on all 19 shapes. The development set's one stop that looked like a counter-example (`Enter Your Email Address, edit, focused, blank`, name from `aria-label`, equal to the placeholder) is a field whose script clears its placeholder on focus (`onfocus="this.placeholder=''"`): Foresay already says `blank` for it (recorded, Chromium 160).

**The cause that is left: a placeholder the page clears a moment after the focus.** With `onfocus="setTimeout(() => this.placeholder = '', 80)"`, Foresay says the placeholder before `blank` (recorded on a small page of this shape, Chromium 160, not committed): it speaks from the tree read at the focus, and the fleet's NVDA reads the field after the script has run. That is the Towson shape. It is a matter of when the stop is spoken against when the page changes, which belongs to `predict.py`'s timing of a stop (held by A11-660 and A11-663) and is not a rule of the name or the placeholder. No code was changed; filed through `found-on-path.json`.

The fixture page and its test stay, for the follow-up. No dev-loop reading was made for this step (nothing changed).
