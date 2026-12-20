# Specs

One file per module. Each file is the contract for that module: it is approved (**APROBADO**) before any code is written.

## Index (build order)

| Module | Status |
|---|---|
| [domain](domain.md) | Implemented |
| [range_parser](range_parser.md) | Implemented |
| [pdf_reader](pdf_reader.md) | Implemented |
| [pdf_writer](pdf_writer.md) | Implemented |
| [merge_service](merge_service.md) | Implemented |
| [split_service](split_service.md) | Implemented |
| [zip_packager](zip_packager.md) | Implemented |
| [api](api.md) | Implemented |
| [cli](cli.md) | Implemented |
| [frontend_shell](frontend_shell.md) | Implemented |
| [merge_screen](merge_screen.md) | Implemented |
| [split_screen](split_screen.md) | Implemented |
| [user_guides_web](user_guides_web.md) | Implemented |
| [page_meta](page_meta.md) | Implemented |
| [readme_local](readme_local.md) | Implemented |
| [desktop_launcher](desktop_launcher.md) | Implemented |
| [desktop_build](desktop_build.md) | Implemented |
| [homebrew_tap](homebrew_tap.md) | Implemented |
| [windows_install](windows_install.md) | Implemented |
| [readme_download](readme_download.md) | Implemented |
| [page_copy_desktop](page_copy_desktop.md) | Implemented |

Status values: **Not written → Draft → APROBADO → Implemented** (Implemented means the tests pass and the user reviewed the results).

## Template for a new spec

```markdown
# Spec: <module>

**Status:** Draft (waiting for APROBADO)

## 1. Why and scope
Why it is needed, its one responsibility, in scope, out of scope.

## 2. Technical Spec
Inputs, Outputs, Logic flow, Error handling, Edge cases, Data flow.

## 3. Scenarios (each becomes at least one test)
Numbered Given/When → Then lines, grouped by topic: happy path, errors, edge cases.

## 4. Decisions
Key choices, with the alternative rejected and why.

## 5. Tasks (test-first)
- [ ] Write tests for scenarios … ; confirm they fail.
- [ ] Implement … ; confirm they pass.
- [ ] Run pytest, ruff, mypy; report results.
```
