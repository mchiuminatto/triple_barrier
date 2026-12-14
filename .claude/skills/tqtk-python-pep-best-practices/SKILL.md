---
name: tqtk-python-pep-best-practices
description: Review, refactor or write Python code to PEP standards (PEP 8, 257, 484 and later typing PEPs), version-aware, citing the PEP for every change and preserving behavior.
---

# Python PEP best practices

Apply the conventions in the Python Enhancement Proposals to Python code, whether you are reviewing it, refactoring it or writing it from scratch. Three rules hold throughout:

- Every change cites the PEP it comes from.
- Behavior is preserved, and any change that does alter behavior is flagged explicitly.
- The project's own configuration and target Python version take priority over PEP defaults.

Use this skill for requests like "clean this up", "make it Pythonic", "PEP 8 this", "review this module" or "add type hints", and when writing new modules that should follow the standards.

This skill does not cover performance tuning or architecture redesign. If you notice those issues, flag them, but don't make the changes.

---

## Step 1: Establish context before touching code

1. **Find the target Python version.** Check these in order: `requires-python` in pyproject.toml, `python_requires` in setup.cfg, `.python-version`, the tox or CI matrix, or a PEP 723 `# /// script` header. If none of them says, ask the user. If you're working unattended, assume the oldest CPython version that is still supported and state that assumption at the top of your output. Every version-gated rule below depends on this answer.
2. **Read the project config first.** PEP 8 itself says consistency within a project beats the PEP ("A Foolish Consistency is the Hobgoblin of Little Minds"). Look at `[tool.ruff]`, `[tool.black]`, `.flake8`, `[tool.mypy]`, `[tool.pyright]` and the docstring convention the project uses (Google, NumPy or reST). For example, line-length = 88 under Black or Ruff format is correct for that project.
3. **Limit the scope** to the code or diff you were given. Don't reformat files nobody asked about.
4. **Check which tools are available:** `ruff --version`, `mypy --version`, `pyright --version`. If Ruff is missing and installing it is allowed, run `pip install ruff`.

---

## Step 2: Apply rules in priority order

Work through the tiers from top to bottom. Tier 1 issues are bugs waiting to happen. Tier 4 issues are cosmetic, so leave them to the formatter when the project has one.

Some rules are common idioms rather than PEP rules. These are marked **(idiom)**. Never attribute them to a PEP.

### Tier 1: Correctness and safety

| Rule | Source |
|---|---|
| Replace a bare `except:` with `except Exception:` or, better, a specific exception. A bare `except:` also swallows `KeyboardInterrupt` and `SystemExit`. Keep `try` bodies minimal. | PEP 8 |
| Chain exceptions with `raise NewError(...) from exc`. Use `from None` only when you mean to hide the cause. | PEP 3134 |
| Compare to singletons with `is` and `is not`. Write `x is not None`, not `not x is None`, and never `== None`. Don't compare booleans with `==`. | PEP 8 |
| Use `isinstance(x, T)` instead of `type(x) == T`. | PEP 8 |
| Make return statements consistent: either every `return` returns an expression, or none does. Add an explicit `return None` where needed. | PEP 8 |
| Use `str.startswith()` and `str.endswith()` instead of slice comparisons. | PEP 8 |
| Use `def` instead of assigning a lambda to a name. | PEP 8 |
| Custom exceptions derive from `Exception` and end in `Error` when they are errors. | PEP 8 |
| Manage resources with `with`. | PEP 343 |
| Pass `encoding=` explicitly to `open()` for text files. UTF-8 mode becomes the default in 3.15. | PEP 597, PEP 686 |
| Don't put `return`, `break` or `continue` inside `finally`. It emits a SyntaxWarning from 3.14. | PEP 8, PEP 765 |
| Replace mutable default arguments with a `None` sentinel. **This is a behavior change only if callers relied on the shared state.** | (idiom) |

### Tier 2: Public API, typing and docstrings

**Annotate public functions, methods and module-level variables** (PEP 484, PEP 526). Use the most modern syntax the target version allows:

| Feature | PEP | Minimum version |
|---|---|---|
| Built-in generics such as `list[int]` and `dict[str, X]`; import ABCs from `collections.abc`, not `typing` | 585 | 3.9 |
| `X \| None` instead of `Optional[X]`, and `A \| B` instead of `Union` | 604 | 3.10 |
| `ParamSpec` for decorators | 612 | 3.10 |
| `TypeGuard` | 647 | 3.10 |
| `typing.Self` | 673 | 3.11 |
| `Required` and `NotRequired` in `TypedDict` | 655 | 3.11 |
| `def f[T](x: T) -> T` and `type Alias = ...` | 695 | 3.12 |
| `@typing.override` on overriding methods | 698 | 3.12 |
| `Unpack[TD]` for typed `**kwargs` | 692 | 3.12 |
| Type parameter defaults | 696 | 3.13 |
| `TypeIs` | 742 | 3.13 |
| `@warnings.deprecated` | 702 | 3.13 |
| `Protocol` for structural typing | 544 | 3.8 |
| `Final` | 591 | 3.8 |
| `Literal` | 586 | 3.8 |

When a feature is above the target version, use its `typing_extensions` backport, or the older spelling if the project doesn't depend on `typing_extensions`.

**`from __future__ import annotations`** (PEP 563):

- On 3.14 and later, annotations are evaluated lazily by default (PEP 649, PEP 749). Don't add the future import to code that only targets 3.14+.
- On older targets, add it only to fix forward references.
- Check first whether the code uses runtime annotation introspection, such as Pydantic, FastAPI, SQLAlchemy `Mapped[...]` or dataclass field resolution. Never add the import blindly in that case.

**Don't use `Any` to silence the type checker.** Find the precise type, or leave a `# TODO(types):` comment and list it in the report.

**Mark the public interface** (PEP 8, "Public and internal interfaces"):

- Declare `__all__` in library modules.
- Prefix internal names with `_`.

**Docstrings** (PEP 257):

- Use triple double quotes.
- The summary line fits on one line, ends with a period, and is a command in the imperative: "Return the total.", not "Returns the total."
- In a multi-line docstring, put a blank line after the summary and the closing quotes on their own line.
- Every public module, class, function and method has a docstring.
- For the body sections (Args, Returns, Raises), follow the project's convention. Use Google style if the project has none.

### Tier 3: Idioms enabled by PEPs

Use each of these only where it makes the code clearer, and only when the target version supports it.

- **f-strings** (PEP 498) instead of `%` formatting and `.format()`. The 3.12 grammar from PEP 701 allows reusing the same quote type inside an f-string. Don't rely on that below 3.12.
- **`pathlib`** (PEP 428) instead of `os.path` in new or touched code.
- **Dataclasses** (PEP 557) for plain data holders. Consider `slots=True` and `kw_only=True` on 3.10+.
- **`match`** (PEP 634) for genuine structural dispatch only. Don't convert simple `if`/`elif` chains.
- **The walrus operator `:=`** (PEP 572) only where it removes duplicated work. Never use it for cleverness.
- **`zip(..., strict=True)`** (PEP 618, 3.10) when the iterables must be the same length.
- **`str.removeprefix()` and `str.removesuffix()`** (PEP 616, 3.9) and **dict merging with `|`** (PEP 584, 3.9).
- **`ExceptionGroup` and `except*`** (PEP 654, 3.11) only for aggregated concurrent errors, such as `asyncio.TaskGroup`. Use `exc.add_note()` (PEP 678) to add context.
- **`except A, B:` without parentheses** is valid from 3.14 (PEP 758). Don't rewrite existing code to use it, and keep the parentheses when supporting versions below 3.14.
- **Build strings with `"".join(parts)`** rather than `+=` in a loop (PEP 8, "Programming Recommendations").
- **Tiebreaker:** when two options are both PEP-compliant, prefer the one that is explicit, flat and readable (PEP 20).

### Tier 4: Layout and naming (PEP 8)

When the project has a formatter, run it instead of hand-editing layout.

**Indentation and line length**

- Indent with 4 spaces, never tabs.
- Keep lines to 79 characters, and comments and docstrings to 72, unless the project config says otherwise.
- Break long lines with implied continuation inside brackets instead of backslashes.
- Break lines before binary operators.

**Blank lines**

- Put 2 blank lines around top-level functions and classes.
- Put 1 blank line between methods.

**Imports**

- One import per line.
- Imports go at the top of the file, after the module docstring and any `__future__` imports.
- Group them as standard library, then third-party, then local, with a blank line between groups.
- Use absolute imports (PEP 328).
- Never use `from x import *`.

**Whitespace**

- No spaces just inside brackets.
- No space before a comma, colon or the opening bracket of a call.
- No spaces around `=` for keyword arguments, unless the parameter is annotated (`def f(x: int = 0)`).

**Naming**

| Kind of name | Style |
|---|---|
| Modules | short `lowercase` |
| Functions, variables and methods | `snake_case` |
| Classes | `CapWords` |
| Constants | `UPPER_SNAKE` |
| Type variables | short `CapWords` (`T`, `KeyT`) |
| Internal names | `_leading_underscore` |
| Name-mangled attributes | `__double_leading` (sparingly) |
| Names that clash with a keyword | `trailing_underscore_` (`class_`) |

- The first argument is always `self` in instance methods and `cls` in class methods.
- Never use `l`, `O` or `I` as single-character names.

**Encoding** (PEP 3120, PEP 263)

- Source files are UTF-8, with no encoding declaration.

**Comments**

- Write comments as complete sentences.
- Use inline comments sparingly, with at least two spaces before the `#`.

**Trailing commas**

- A one-element tuple needs a trailing comma: `(x,)`.
- In multi-line literals, put the trailing comma on the last line.

**Never rename public API to fix naming style.** A rename is a breaking change. Flag it in the report instead.

### Packaging (only when pyproject.toml is in scope)

- Put metadata in a `[project]` table (PEP 621).
- Declare `[build-system]` (PEP 517, PEP 518).
- Use dependency groups for dev and test dependencies (PEP 735).
- Write the license as an SPDX expression, `license = "MIT"`, with `license-files` (PEP 639).
- Use versions that comply with PEP 440.
- Give single-file scripts inline metadata (PEP 723).

---

## Step 3: Rewrite discipline

- **Preserve behavior.** If a fix does change behavior, such as narrowing an `except` or replacing a mutable default, label it **behavior change** and say who could be affected.
- **Don't change public signatures**, other than adding annotations, and don't rename public names.
- **Keep the diff minimal.** Keep substantive changes (Tiers 1 to 3) visibly separate from cosmetic ones (Tier 4). When the user is reviewing, offer the cosmetic pass as a separate step.
- **Don't use a feature the target version lacks.** If the user wants a newer feature anyway, suggest raising `requires-python` rather than silently breaking support.

---

## Step 4: Verify

Run whatever is available. If a tool is missing, say so instead of claiming the code was verified.

1. **Check it parses** for the target version: `python -m py_compile file.py`.
2. **Run Ruff** with the project's config, or this default: `ruff check --target-version pyXY --select E,W,F,I,N,D,UP,B,SIM,RUF`, then `ruff format --check`. Here is what each rule family covers:

| Ruff rules | What they check |
|---|---|
| `E`, `W` | PEP 8 (pycodestyle) |
| `N` | PEP 8 naming |
| `D` | PEP 257 docstrings |
| `I` | Import order (PEP 8) |
| `UP` | Version-gated modern syntax (PEP 585, 604 and others) |
| `F` | pyflakes errors |
| `B`, `SIM`, `RUF` | Useful checks that are not PEP rules. Label them **(idiom)**. |

3. **If typing changed,** run `mypy --strict` or `pyright` on the files you touched.
4. **Run the existing tests** if the project has any. Every test that passed before must still pass.

---

## Step 5: Report

Return the following, in this order:

1. **Assumptions:** the target Python version, the config files you honored, and the tools you ran.
2. **The updated code,** as a file, or as a diff for large files.
3. **A change table:**

| Location | Change | Rule | Tier | Behavior change? |
|---|---|---|---|---|
| `load()` L12 | Bare `except:` → `except OSError as exc:` and re-raise with `from exc` | PEP 8, PEP 3134 | 1 | Yes: `KeyboardInterrupt` no longer swallowed |
| `load()` signature | `Optional[Dict[str, Any]]` → `dict[str, Any] \| None` | PEP 585, PEP 604 | 2 | No |
| `Cfg.__init__` | `l = []` default → `None` sentinel | (idiom) | 1 | Only if callers relied on shared state |

4. **Flagged but not changed:** public renames, design smells, `Any` TODOs, and features that would need a newer Python.

Keep each explanation to one line. Offer a longer "why", with intuition, theory and example, for any row the user asks about.

---

## Worked example

Before (target 3.12):

```python
from typing import Optional, Dict, List
import os, json

def LoadConfig(path, defaults={}) :
    try:
        f = open(path)
        data = json.load(f)
    except:
        return None
    if data == None: return defaults
    return {**defaults, **data}
```

After:

```python
"""Configuration loading helpers."""

import json
from pathlib import Path
from typing import Any

__all__ = ["LoadConfig"]


def LoadConfig(  # noqa: N802 -- public name kept; rename flagged in report
    path: str | Path,
    defaults: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Load a JSON config file and merge it over the defaults.

    Return None if the file cannot be read or parsed.
    """
    base = defaults if defaults is not None else {}
    try:
        with Path(path).open(encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
    if data is None:
        return base
    return base | data
```

The report would note the following:

- Narrowing the bare `except` is a **behavior change**: unexpected errors now propagate instead of returning `None`.
- The mutable default was replaced by a `None` sentinel, labeled **(idiom)**.
- `with` (PEP 343) now closes the file, which the original leaked.
- The `LoadConfig` → `load_config` rename is flagged under "Flagged but not changed" because it would break callers.
