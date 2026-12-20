# Spec: windows_install

**Status:** Implemented

## 1. Why and scope

Mac users install treat_pdf with one Homebrew line (`homebrew_tap`). Homebrew casks don't exist on Windows, so Windows users still download the `.exe` by hand. Scoop is Windows' closest equivalent to a Homebrew tap: our own repo (a **bucket**) that Scoop reads install instructions from.

```powershell
scoop bucket add herneygarcia https://github.com/herneygarcia/scoop-bucket
scoop install herneygarcia/treat-pdf
```

**Responsibility (one):** keep a Scoop manifest for treat_pdf that installs the latest published Windows release.

**In scope**
- The public repo `herneygarcia/scoop-bucket` with `bucket/treat-pdf.json`, a README, and a CI workflow that installs the app with Scoop on Windows and runs its smoke test.
- `packaging/make_scoop_manifest.py`: writes the manifest from a version and a checksum.
- `packaging/update_bucket.py`: run on this Mac after a release is published; points the bucket at that release (the same way `update_tap.py` updates the Homebrew tap).

**Out of scope:** winget and Chocolatey; the official Scoop buckets (`main`, `extras`); code signing; removing the SmartScreen warning; the README (`readme_download`).

## 2. Technical Spec

### The manifest (`bucket/treat-pdf.json` in the bucket)
```json
{
    "version": "0.1.0",
    "description": "Merge and split PDF files on your own computer",
    "homepage": "https://github.com/herneygarcia/treat_pdf",
    "architecture": {
        "64bit": {
            "url": "https://github.com/herneygarcia/treat_pdf/releases/download/v0.1.0/treat_pdf-0.1.0-windows-x64.exe#/treat_pdf.exe",
            "hash": "<sha256 of treat_pdf-0.1.0-windows-x64.exe>"
        }
    },
    "shortcuts": [["treat_pdf.exe", "treat_pdf"]]
}
```
- `#/treat_pdf.exe` makes Scoop save the download as `treat_pdf.exe`, so the shortcut name never changes between versions.
- `shortcuts` adds **treat_pdf** to the Start menu. No `bin`: it's a window app, not a terminal command.
- No `license` field: the treat_pdf repo has no license yet. Scoop allows that in our own bucket; it can be added once you choose a license (separate decision).
- 64-bit only, matching the release.

### `packaging/make_scoop_manifest.py <version> <sha256> [output]`
- Prints the manifest above (4-space JSON, ending in a newline), or writes it to `output`.
- Same input checks as `make_cask.py`: version `X.Y.Z`, sha256 64 hex characters (lowercased). Anything else → stderr message, exit 1, nothing written.

### `packaging/update_bucket.py <version>` (run on this Mac)
- Uses your own `gh` login: no token.
- Steps:
  1. read release `v<version>`; it must be published and hold `treat_pdf-<version>-windows-x64.exe`; SHA-256 from GitHub's `digest`.
  2. shallow clone `herneygarcia/scoop-bucket` into a temporary folder.
  3. write `bucket/treat-pdf.json`; unchanged → "already up to date", stop (exit 0).
  4. download the `.exe` and compare its SHA-256 with the manifest's (what `scoop install` checks).
  5. commit `treat-pdf <version>` and push to the bucket's `main`.
- Shares the release-reading and download-check code with `update_tap.py`. `sha_from_release` becomes `asset_sha(release, name)`; `update_tap.py` keeps working unchanged for you.

### Bucket CI (`.github/workflows/test.yml` in the bucket)
- On pushes to `main` that change `bucket/` or the workflow, and on manual runs, on `windows-latest`:
  1. install Scoop
  2. `scoop bucket add herneygarcia https://github.com/herneygarcia/scoop-bucket`: the address users type (Scoop only adds buckets from Git URLs, not a local folder; found on the first run)
  3. `scoop install herneygarcia/treat-pdf`
  4. run the installed `treat_pdf.exe --smoke-test` and require exit 0
  5. check that the Start menu shortcut exists
  6. `scoop uninstall treat-pdf`
- This is the only real Windows check: there is no Windows PC for a test by hand.

### The bucket repo (`herneygarcia/scoop-bucket`)
- Public. Contains `bucket/treat-pdf.json`, the CI workflow and a `README.md`:
  - installing Scoop first (`irm get.scoop.sh | iex`, from scoop.sh)
  - add bucket, install, update (`scoop update treat-pdf`), uninstall (`scoop uninstall treat-pdf`)
  - the SmartScreen note: **More info → Run anyway** on first open
- Created by me with `gh repo create`, after asking you.

### Errors and edge cases
- **Release is a draft, a pre-release, missing, or has no `.exe`** → the script stops with that reason; the bucket is unchanged.
- **Wrong checksum or URL** → the download check in step 4 fails; nothing is pushed.
- **`gh` without push rights to the bucket** → stops at clone or push, saying which.
- **Run twice for the same version** → "already up to date", no commit.
- **Pushed manifest that fails to install on Windows** (e.g. Scoop rejects a field) → the bucket's CI goes red. Users could hit it until it's fixed, since the script can't run Scoop from a Mac. The script prints the CI link after pushing so it can be watched.
- **SmartScreen** → still shows "Windows protected your PC" on first open (unsigned); README explains **More info → Run anyway**.
- **Uninstall** → removes the app and shortcut. The log folder `%LOCALAPPDATA%\treat_pdf` stays (Scoop has no `zap`); the README says where it is.
- **Antivirus flags the unsigned one-file `.exe`** → outside our control; README mentions it, as `desktop_build` does.

## 3. Scenarios

**Python tests** (`tests/unit/test_make_scoop_manifest.py`, `tests/unit/test_update_tap.py`)
1. `make_scoop_manifest.py 0.1.0 <sha>` prints valid JSON with `version`, the `64bit` `url` ending `#/treat_pdf.exe`, `hash`, `description`, `homepage` and the `shortcuts` entry.
2. With an output path, the file has the same text.
3. Upper-case checksum → lower case.
4. Bad version → exit 1, no file.
5. Bad checksum → exit 1, no file.
6. `asset_sha(release, "treat_pdf-0.1.0-windows-x64.exe")` returns that file's digest; draft, pre-release, missing file and missing digest raise, as in `homebrew_tap` scenarios 6–8 (which keep passing).

**Real runs**
7. `update_bucket.py 0.1.0` pushes one commit `treat-pdf 0.1.0`; running it again → "already up to date".
8. The bucket's CI passes on that commit: Scoop installs treat_pdf, the smoke test exits 0, the shortcut exists, uninstall works.

## 4. Decisions
- **Scoop bucket** (your choice, option A): the same model as the Homebrew tap, under your control, no review, testable on GitHub's Windows machines. winget (no Scoop needed, but Microsoft review per version) can come later.
- **Script on this Mac + CI in the bucket**: the push uses your `gh` login like `update_tap.py`; the Windows install test runs where Windows is.
- **Download check before pushing**: catches a wrong URL or checksum without Windows.
- **Shared release code** between `update_tap.py` and `update_bucket.py`: one place reads releases and checks downloads.

## 5. Tasks (test-first)
- [x] 8.1 Write the scenario 1–6 tests; confirm they fail.
- [x] 8.2 `make_scoop_manifest.py`, `asset_sha`, `update_bucket.py`; tests pass.
- [x] 8.3 I ask before creating `herneygarcia/scoop-bucket` (README + CI) and pushing to it; then run the script for v0.1.0 (scenarios 7–8).
- [x] 8.4 Update `packaging/README.md` (both scripts after each release).
- [x] 8.5 Run pytest, ruff and mypy; I ask before committing, pushing and opening the pull request.
