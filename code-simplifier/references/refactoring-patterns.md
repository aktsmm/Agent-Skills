# Refactoring Patterns

Behavior-preserving simplifications: only the equivalence traps are kept.

## Equivalence Traps

A simplification that looks equivalent can change behavior. Check these before applying:

- `if x == True: return True / else: return False` becomes `return x == True` (or `bool(x)` only when `x` is known to be `bool`); `return x` leaks non-boolean values.
- `name === ''` and `!name` differ for `null`, `undefined`, `0`, and `NaN`.
- `a || b` and `a ?? b` differ for `0`, `''`, and `false`.
- Replacing an empty `catch` with logging plus `return null` changes the return value (`undefined` -> `null`) and adds output; confirm callers and log policy.
- Converting a loop to `map`/`filter` drops early `break`/`return` and may change evaluation order or side effects.
- Extracting a function can change `this`, closure capture, or exception timing.
