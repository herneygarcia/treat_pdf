# Spec: zip_packager

**Status:** Implemented

## 1. Why and scope

When a split in the web UI gives two or more PDFs, the browser can only download one file, so the API sends one ZIP containing them all (the split output rule in AGENTS.md). Building that ZIP is file-format work, so it belongs in an adapter, the only place that touches `zipfile`.

**Responsibility (one):** pack an ordered list of named files into one ZIP archive, returned as bytes.

**In scope**
- Building the ZIP in memory, in the given order, with the given names.
- A last-line check that names are safe and unique (defense in depth; `split_service` already makes them so).

**Out of scope**
- Deciding when to zip, or naming the ZIP file itself (api).
- Writing to disk (the CLI never zips).
- Passwords or encryption of the ZIP.

## 2. Technical Spec

**Inputs**
- `files: Sequence[NamedFile]`. `NamedFile` is a `typing.Protocol` in `adapters/zip_packager.py` with `filename: str` and `data: bytes`. `NamedPdf` from `services` already matches it, so the adapter never imports from `services` (dependencies keep pointing inward).

**Outputs**
- `bytes`: a complete ZIP archive.
- Public API: `ZipPackager().pack(files) -> bytes`. It is a class, so the api can receive it by injection and tests can swap it.

**Logic flow**
1. If `files` is empty → `NoInputFilesError`.
2. Check every name before writing anything (step 4 below).
3. Create a `zipfile.ZipFile` over an in-memory buffer, with DEFLATE compression.
4. Add each file as one entry, in order, at the top level of the archive (no folders), with the current local time as its date.
5. Close the archive and return the buffer's bytes.

**Name checks** (each failure → `ValueError`, a programming error, not a user error):
- Empty name.
- Contains `/` or `\` (would create folders or escape on extract).
- Is `.` or `..`, or starts with `.`.
- The same name twice (the second would hide the first on extract).

**Error handling**
- No files → `NoInputFilesError`.
- Unsafe or duplicate name → `ValueError` naming the bad name. It isn't a domain error, because a user can't cause it: `split_service` sanitizes and de-duplicates names first. If it ever fires, it's a bug to fix.
- `zipfile` errors writing to memory are not expected and are not caught.

**Edge cases**
- A single file → a valid ZIP with one entry. The adapter doesn't enforce "2+"; that's the api's rule.
- Non-English names (`informe año 2024_p1.pdf`) → stored as UTF-8, so Windows, macOS and Linux show them correctly.
- Empty file data (0 bytes) → stored as a 0-byte entry.
- Very large total size → `zipfile` switches to ZIP64 automatically; memory use grows with size (limits are in the api spec).

**Data flow**
```
split_service ──NamedPdf[] (2+)──▶ api ──▶ ZipPackager.pack ──bytes──▶ api (ZIP download)
                                               └── NoInputFilesError / ValueError (bug)
```

## 3. Scenarios (each becomes at least one test)

**Happy path**
1. Given `a.pdf` and `b.pdf` → a ZIP that `zipfile` opens, listing exactly `a.pdf`, `b.pdf` in that order, with each entry's bytes equal to the input.
2. Given one file → a valid one-entry ZIP.
3. Given `informe año 2024_p1.pdf` → the entry name reads back exactly, and is flagged as UTF-8.
4. Given an entry with 0 bytes of data → read back as 0 bytes.
5. Entries are compressed with DEFLATE.
6. `NamedPdf` objects from `split_service` are accepted as-is.

**Errors**
7. Given no files → `NoInputFilesError`.
8. Given a name that is empty, `x/y.pdf`, `x\y.pdf`, `..`, `.` or `.hidden.pdf` → `ValueError` naming it.
9. Given `a.pdf` twice → `ValueError` naming `a.pdf`.
10. Given a good first file and a bad second name → `ValueError`, raised before any entry is written.

## 4. Decisions

- **`NamedFile` Protocol instead of importing `NamedPdf`**: adapters must not depend on services (AGENTS.md: dependencies point inward). The Protocol describes what the adapter needs, and `NamedPdf` fits it without either side knowing about the other.
- **`ValueError` for bad names, not a domain error**: domain errors are for things users can cause and the api turns them into 4xx responses. A bad name here can only come from a bug, so it should surface as a 500 and be fixed, not shown to the user as their mistake.
- **DEFLATE compression**: supported by every unzip tool. PDFs are often already compressed, so the gain varies, but the extra CPU is small for local use. Alternative: no compression (`ZIP_STORED`), which is faster but bigger for simple PDFs.
- **Flat archive, current time as date**: users unzip and see the PDFs directly, with sensible dates. A fixed date would make byte-identical ZIPs (handy for tests), but users would see 1980 as the file date.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/unit/adapters/test_zip_packager.py` covering scenarios 1–10; confirm they fail.
- [x] 5.2 Implement `src/treat_pdf/adapters/zip_packager.py` (`NamedFile`, `ZipPackager`); confirm the tests pass.
- [x] 5.3 Run `uv run pytest --cov=treat_pdf` (100% of `adapters/zip_packager.py`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
