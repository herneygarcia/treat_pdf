# Spec: cli

**Status:** Implemented

## 1. Why and scope

Merge and split should also work from a terminal, for scripts and for users who don't want the browser. The CLI only *translates*: file paths → `InputFile`s, options → split mode, results → files on disk, errors → messages and exit codes. All decisions about PDFs stay in the services.

**Responsibility (one):** expose merge and split as terminal commands that read and write local files, translating between the command line and the services.

**In scope**
- `treat-pdf merge` and `treat-pdf split` (the `treat-pdf` command is already declared in `pyproject.toml`).
- Writing outputs to disk without silently overwriting existing files.
- Error messages and exit codes.

**Out of scope**
- ZIP files: the CLI writes each split output as its own PDF, per the split output rule in AGENTS.md.
- A command to start the web server (`treat-pdf serve`). It could come with the frontend phase.
- Size limits: these are the user's own local files.
- Progress bars, colors, interactive prompts.

## 2. Technical Spec

### Commands

**`treat-pdf merge FILE... [-o OUTPUT] [--force]`**
- `FILE...`: one or more PDFs, in merge order. Each must exist and be a file.
- `-o / --output`: the output path. The default is `merged.pdf` in the current folder (the service's name).
- `--force`: allow overwriting an existing output file.
- On success, prints `Wrote <path>` to stdout and exits with 0.

**`treat-pdf split FILE (--ranges TEXT | --single-pages | --every N) [-d DIR] [--force]`**
- `FILE`: one PDF, which must exist and be a file.
- Exactly one mode: `--ranges "1-3,5"`, `--single-pages`, or `--every N`.
- `-d / --output-dir`: the folder for the outputs. The default is the current folder. It is created if missing, including parent folders.
- `--force`: allow overwriting existing output files.
- Writes each output as `<DIR>/<name from split_service>` and prints one `Wrote <path>` line per file.

### Logic flow (both commands)
1. Typer checks arguments. A missing file, or a path that is a folder → usage error, exit 2.
2. For split: zero or two-plus modes chosen → usage error, exit 2.
3. Read each file with `Path.read_bytes()` → `InputFile(data, path.name)`.
4. Call the service.
5. Work out every output path. Unless `--force`, if **any** already exists → error, and nothing is written.
6. Write every output, then print the `Wrote` lines.

### Exit codes and messages
| Situation | Exit | Output |
|---|---|---|
| Success | 0 | `Wrote <path>` lines on stdout |
| Any domain error (bad range, invalid/encrypted PDF, page out of range, …) | 1 | `Error: <message>` on stderr |
| Output exists, no `--force` | 1 | `Error: <path> already exists (use --force to overwrite).` on stderr |
| Can't write the output (permissions, disk full) | 1 | `Error: cannot write <path>: <reason>` on stderr |
| Usage error (missing file, bad option, wrong mode combination) | 2 | Typer's usage message on stderr |

Unexpected errors (bugs) are not caught: Python shows the traceback, which is useful for a local developer tool.

### Files
- `cli/main.py`: the Typer `app` with both commands, and wiring of the real adapters into the services.
- `cli/output.py`: output path planning (the existence check) and writing files.

**Data flow**
```
terminal ──paths, options──▶ cli/main ──InputFile[] / InputFile + mode──▶ MergeService / SplitService
   services ──NamedPdf / NamedPdf[]──▶ cli/output (check all paths, then write) ──▶ files on disk
   errors ──▶ "Error: …" on stderr, exit 1 │ usage ──▶ exit 2
```

## 3. Scenarios (each becomes at least one test)

All are integration tests with Typer's `CliRunner`, real PDFs and pytest's `tmp_path`.

**Merge**
1. `merge a.pdf b.pdf -o out.pdf` (2 + 3 pages) → exit 0; `out.pdf` has 5 pages in order; stdout says `Wrote …out.pdf`.
2. `merge a.pdf` with no `-o`, run in an empty folder → writes `merged.pdf` there.
3. `merge a.pdf -o out.pdf` when `out.pdf` exists → exit 1, error mentions `--force`, and the file is unchanged.
4. Same with `--force` → exit 0; the file is replaced.
5. `merge missing.pdf` → exit 2.
6. `merge a.pdf notes.pdf` where `notes.pdf` is text → exit 1, stderr `Error:` mentioning `notes.pdf`, and no output file.
7. `merge a.pdf b.pdf -o a.pdf --force` → works: inputs are read before writing, so overwriting an input is safe.

**Split**
8. `split report.pdf --ranges 1-3,5 -d out` (10 pages) → exit 0; `out/report_p01-03.pdf` and `out/report_p05.pdf` exist; 2 `Wrote` lines.
9. `split report.pdf --single-pages -d out` (3 pages) → 3 files.
10. `split report.pdf --every 4 -d out` (10 pages) → 3 files.
11. `-d out/deeper/still` that doesn't exist → created.
12. No mode, or both `--ranges` and `--single-pages` → exit 2.
13. `--ranges 8-12` on 10 pages → exit 1, `Error: Page 12 is out of range…`, and nothing is written.
14. `--every 0` → exit 1, `Error:` about the chunk size.
15. One of the 2 outputs already exists, no `--force` → exit 1, and **neither** file is written.
16. The output folder isn't writable → exit 1, `Error: cannot write …`.

**Entry point**
17. `treat-pdf --help` lists `merge` and `split`.

## 4. Decisions

- **Never overwrite silently; check every path before writing any**: losing a file to a typo in `-o` is worse than typing `--force`. Checking all paths first means a split never stops halfway because the 3rd file existed.
- **Exit 1 for problems the user can fix, 2 for usage errors**: 2 is the standard (click/Typer) code for bad command lines, so scripts can tell them apart.
- **Folder created automatically**: the user asked for that folder explicitly, so requiring a separate `mkdir` adds nothing.
- **Default output in the current folder**, matching what most CLI tools do. Alternative: next to the input file, which is surprising when running from elsewhere.
- **No size limits in the CLI**: unlike the API, there is no untrusted uploader. The user picks their own files.
- **Bugs show a traceback**: it's a local tool, and a traceback helps diagnose. The API hides them only because a browser user can't act on them.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/integration/test_cli_merge.py` (scenarios 1–7), `tests/integration/test_cli_split.py` (8–16) and `tests/integration/test_cli_entry.py` (17); confirm they fail.
- [x] 5.2 Implement `src/treat_pdf/cli/__init__.py`, `cli/output.py`, `cli/main.py`; confirm the tests pass.
- [x] 5.3 Run `uv run treat-pdf --help` and one real `uv run treat-pdf merge …` in a temporary folder; confirm the output PDF opens.
- [x] 5.4 Add a short "Use from the terminal" section with both commands to `README.md`.
- [x] 5.5 Run `uv run pytest --cov=treat_pdf` (100% of `cli`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
