"""`winBindings.icu`, NVDA's binding of the ICU library Windows ships (new in NVDA 2026.2): here there is none, and NVDA is told so (A11-832). The stub finder would answer `ICU_AVAILABLE` with a class, which is true, and NVDA
would then cut words and sentences with natives that answer nothing, and raise no error. Told it is missing, NVDA takes its own way without it: Uniscribe for words (`standin.LocalLib.calculateWordOffsets`), and
`NotImplementedError` for sentences. A plain module, so any other name NVDA asks of it fails instead of being made up."""
import types

m = types.ModuleType('winBindings.icu')
m.ICU_AVAILABLE = False
