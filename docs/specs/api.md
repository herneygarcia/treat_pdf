# Spec: api

**Status:** Implemented

## 1. Why and scope

The web UI (a later phase) needs HTTP endpoints for merge and split. The api layer only *translates*: uploads → `InputFile`s, form fields → split mode, service results → downloads, domain errors → HTTP status codes. All decisions about PDFs stay in the services.

**Responsibility (one):** expose merge and split over HTTP on the local machine, translating between HTTP and the services.

**In scope**
- `POST /api/merge` and `POST /api/split`, returning file downloads.
- Error → status code + JSON body mapping, including unexpected errors.
- Upload limits (size per file, file count), deferred here by earlier specs.
- Wiring the real adapters into the services, and the command to run the server.

**Out of scope**
- The web page itself and serving static files (frontend phase, its own spec).
- Authentication, CORS, HTTPS: the server listens on `127.0.0.1` only and is used by the page it serves.
- Background jobs or progress reporting. Requests are handled synchronously.

## 2. Technical Spec

### Endpoints

**`POST /api/merge`**, multipart form:
- `files`: one or more PDF uploads, in merge order (repeat the field).
- 200 → `application/pdf`, downloaded as `merged.pdf`.

**`POST /api/split`**, multipart form:
- `file`: one PDF upload.
- `mode`: `ranges` | `single_pages` | `every_n`.
- `ranges`: text such as `1-3,5`; used when `mode=ranges`. A missing value is treated as empty text, so the range parser reports "No page ranges given."
- `n`: whole number; required when `mode=every_n`.
- 200 with **1 output** → `application/pdf`, downloaded under the output's name (e.g. `report_p01-03.pdf`).
- 200 with **2+ outputs** → `application/zip`, downloaded as `split.zip`, built by `zip_packager`.

Download names are sent in `Content-Disposition: attachment` with both `filename="<ASCII fallback>"` and `filename*=UTF-8''<percent-encoded>`, so `informe año_p1.pdf` keeps its accent in every modern browser.

### Translation (no business logic)
- Each upload → `InputFile(data, upload.filename)`. The name is passed as-is; `split_service` sanitizes it.
- `mode=ranges` → `RangeText(ranges or "")`; `single_pages` → `SplitSinglePages()`; `every_n` → `SplitEveryN(n)`. If `n` is missing → `invalid_split_mode` error.
- Routes are plain (non-async) functions, so FastAPI runs the CPU-bound PDF work in its thread pool and the server stays responsive.

### Limits (in `api/limits.py`, constants)
- `MAX_FILE_BYTES = 100 MB` per uploaded file. Uploads are read with a cap of limit + 1 byte, so oversized files are rejected without reading them fully.
- `MAX_MERGE_FILES = 50`.

### Error mapping
Every error response has the JSON body `{"error": "<code>", "message": "<human text>"}`.

| Raised | Status | `error` code |
|---|---|---|
| `InvalidRangeError` | 400 | `invalid_range` |
| `InvalidSplitModeError` | 400 | `invalid_split_mode` |
| `PageOutOfRangeError` | 400 | `page_out_of_range` |
| `InvalidPdfError` | 400 | `invalid_pdf` |
| `EncryptedPdfError` | 400 | `encrypted_pdf` |
| `NoInputFilesError` | 400 | `no_input_files` |
| More than 50 merge files | 400 | `too_many_files` |
| A file over 100 MB | 413 | `file_too_large` |
| Missing/wrong form fields (FastAPI validation) | 422 | `invalid_request` |
| Any other exception (a bug) | 500 | `internal_error` (generic message; details only in the server log) |

The message comes from the domain error (e.g. "Page 12 is out of range: the document has 10 page(s)."), so the UI can show it directly.

### Files
- `api/app.py`: `create_app()` builds the app, registers routes and error handlers, and wires `PypdfReader`/`PypdfWriter`/`ZipPackager` into the services. Module-level `app = create_app()`.
- `api/routes.py`: the two endpoints.
- `api/errors.py`: the error → status/code table and its handlers.
- `api/downloads.py`: builds the download response and `Content-Disposition` header.
- `api/limits.py`: limits and the capped upload reader.

### Run command
`uv run uvicorn treat_pdf.api.app:app --reload`, which listens on `127.0.0.1:8000` by default. `AGENTS.md` currently says `fastapi dev`, but that needs the extra `fastapi[standard]` package, which isn't installed (verified). I'll update `AGENTS.md` to the uvicorn command instead.

**Data flow**
```
browser ──multipart──▶ routes ──InputFile[] / InputFile + mode──▶ MergeService / SplitService
   services ──NamedPdf / NamedPdf[]──▶ routes ──1 → PDF │ 2+ → ZipPackager → ZIP──▶ downloads ──▶ browser
   any exception ──▶ errors.py ──status + {"error","message"}──▶ browser
```

## 3. Scenarios (each becomes at least one test)

All are integration tests with FastAPI's `TestClient` and real PDFs from `tests/fixtures/pdfs.py`.

**Merge**
1. Two PDFs (2 and 3 pages) → 200, `application/pdf`, download name `merged.pdf`, 5 pages in upload order.
2. One PDF → 200, same pages.
3. No `files` field → 422 `invalid_request`.
4. 51 files → 400 `too_many_files`, and nothing is merged.
5. A file over the size limit → 413 `file_too_large`. The test lowers the limit, so it doesn't upload 100 MB.
6. Second file is not a PDF (`notes.pdf`) → 400 `invalid_pdf`, message mentions `notes.pdf`.
7. A password-protected PDF → 400 `encrypted_pdf`.

**Split**
8. `mode=ranges`, `ranges=1-3` on 10 pages → 200 `application/pdf`, name `report_p01-03.pdf`, 3 pages.
9. `mode=ranges`, `ranges=1-3,5` → 200 `application/zip`, name `split.zip`, entries `report_p01-03.pdf`, `report_p05.pdf`.
10. `mode=single_pages` on 3 pages → ZIP with 3 entries.
11. `mode=every_n`, `n=4` on 10 pages → ZIP with 3 entries.
12. `mode=every_n`, `n=10` on 10 pages → a single PDF (1 output).
13. `mode=ranges` with no `ranges` → 400 `invalid_range`, "No page ranges given."
14. `ranges=8-12` on 10 pages → 400 `page_out_of_range`, message mentions 12 and 10.
15. `mode=every_n` with no `n`, or `n=0` → 400 `invalid_split_mode`.
16. `mode=reverse` (unknown) → 422 `invalid_request`.
17. Upload named `informe año.pdf`, one output → `Content-Disposition` has an ASCII `filename=` and `filename*=UTF-8''informe%20a%C3%B1o_p1.pdf`.

**Robustness**
18. An unexpected exception inside a service → 500 `internal_error`, with no exception text or stack trace in the body.

## 4. Decisions

- **One error shape for everything** (`error` code + `message`): the UI shows `message` and can branch on `error`. FastAPI's validation errors are reshaped to match.
- **400 for user-correctable problems, 413 for size, 422 for malformed requests, 500 for bugs**: standard meanings. All domain errors are the user's to fix (wrong ranges, bad file), so they share 400 and are told apart by `error`.
- **Never leak internals on 500**: the generic message avoids exposing paths or stack traces. The full error goes to the server log.
- **Limits as constants (100 MB / 50 files)**: generous for a local tool, and they stop accidental huge uploads from exhausting memory, since everything is processed in memory. A settings file can come later if needed.
- **ZIP named `split.zip`**: simple and predictable. Alternative: `<input name>_split.zip`, which needs `split_service`'s name cleaning to be made public (a change to an implemented module). Say if you prefer it.
- **Sync routes**: pypdf is CPU-bound and synchronous; FastAPI runs sync routes in a thread pool, so one slow split doesn't freeze the server.
- **uvicorn instead of `fastapi dev`**: already installed, so no new dependency.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/integration/test_api_merge.py` (scenarios 1–7), `tests/integration/test_api_split.py` (8–17) and `tests/integration/test_api_errors.py` (18); confirm they fail.
- [x] 5.2 Implement `api/limits.py`, `api/downloads.py`, `api/errors.py`, `api/routes.py`, `api/app.py`; confirm the tests pass.
- [x] 5.3 Update the run command in `AGENTS.md` to `uv run uvicorn treat_pdf.api.app:app --reload`; start it, call `POST /api/merge` once with curl, and confirm a PDF comes back. Then stop the server.
- [x] 5.4 Run `uv run pytest --cov=treat_pdf` (100% of `api`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
