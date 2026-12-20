# Spec: homebrew_tap

**Status:** Implemented

## 1. Why and scope

Many Mac users install apps with Homebrew. Homebrew's main catalogue (`homebrew/cask`) is dropping apps that aren't signed and notarized by Apple, and treat_pdf isn't (see `desktop_build`). So it goes in **our own tap**, a GitHub repo Homebrew reads install instructions from:

```bash
brew install --cask herneygarcia/tap/treat-pdf
```

**Responsibility (one):** keep a Homebrew cask for treat_pdf that installs the latest published macOS release.

**In scope**
- The public repo `herneygarcia/homebrew-tap` with `Casks/treat-pdf.rb`.
- `packaging/make_cask.py`: writes the cask from a version and a checksum.
- `packaging/update_tap.py`: run on this Mac after a release is published; points the tap's cask at that release, the way midudev updates `midudev/homebrew-tap` from his `scripts/release.sh`.

**Out of scope:** `homebrew/cask` (needs signing); a Homebrew formula for the CLI; Intel Macs, Linux and Windows; code signing; removing the "downloaded from the internet" mark; the README (`readme_download`).

## 2. Technical Spec

### The cask (`Casks/treat-pdf.rb` in the tap)
```ruby
cask "treat-pdf" do
  version "0.1.0"
  sha256 "<sha256 of treat_pdf-0.1.0-macos-arm64.zip>"

  url "https://github.com/herneygarcia/treat_pdf/releases/download/v#{version}/treat_pdf-#{version}-macos-arm64.zip"
  name "treat_pdf"
  desc "Merge and split PDF files on your own computer"
  homepage "https://github.com/herneygarcia/treat_pdf"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: :monterey

  app "treat_pdf.app"

  zap trash: [
    "~/Library/Caches/io.github.herneygarcia.treat_pdf",
    "~/Library/Logs/treat_pdf",
    "~/Library/Preferences/io.github.herneygarcia.treat_pdf.plist",
    "~/Library/WebKit/io.github.herneygarcia.treat_pdf",
  ]
end
```
- Token `treat-pdf`, Homebrew's naming rule (lowercase, `_` → `-`). The app keeps the name `treat_pdf.app`.
- The `zap` paths are the folders the app created on this Mac (checked). `brew uninstall --zap treat-pdf` removes them.

### `packaging/make_cask.py <version> <sha256> [output]`
- Prints the cask above with the version and checksum filled in, or writes it to `output`.
- Checks its inputs: version is `X.Y.Z` (digits); sha256 is 64 hex characters (lowercased). Anything else → message on stderr, exit 1, nothing written.

### `packaging/update_tap.py <version>` (run on this Mac)
- Uses your own `gh` login (it must be allowed to push to the tap): no token, no GitHub workflow.
- Steps:
  1. read release `v<version>` from GitHub (`gh api`). It must be published (not a draft or pre-release) and hold `treat_pdf-<version>-macos-arm64.zip`; its SHA-256 comes from the `digest` GitHub records for that file.
  2. clone `herneygarcia/homebrew-tap` into a temporary folder (`gh repo clone`, shallow).
  3. `make_cask.py <version> <sha256>` → `Casks/treat-pdf.rb` in the clone.
  4. cask unchanged → print "already up to date" and stop (exit 0).
  5. check before pushing: `brew style` on the cask (in a throwaway local tap, removed afterwards; the Homebrew developer setting is passed to that command only), and the script downloads the cask's URL and compares its SHA-256 with the cask's (what `brew fetch` would check, without Homebrew's tap "trust", which would leave a lasting entry in `~/.homebrew/trust.json`).
  6. commit `treat-pdf <version>` and push to the tap's `main`.
- Its pure part, `sha_from_release(release, version)`, is unit-tested; the rest runs for real (scenario 10).
- Run it after pressing **Publish** on a release, by you or by me when you ask.

### The tap repo (`herneygarcia/homebrew-tap`)
- Public; the name must start with `homebrew-` for `herneygarcia/tap` to work.
- Contains `Casks/treat-pdf.rb` and a short `README.md`: the install, upgrade and uninstall commands, the Open Anyway note, and Homebrew 7's tap "trust": installing with the full name (`herneygarcia/tap/treat-pdf`) grants it; short names need `brew tap` + `brew trust` first (as in midudev's tap README).
- Created by me with `gh repo create`, after asking you.

### Errors and edge cases
- **Release is a draft, a pre-release, missing, or has no macOS zip** → the script stops with that reason before cloning; the tap is unchanged.
- **Wrong checksum or URL** (a replaced asset, a typo) → the download check in step 5 fails, so nothing is pushed.
- **`gh` not logged in, or without push rights to the tap** → the script stops at clone or push, saying which; the tap is unchanged.
- **Run twice for the same version** → same cask; "already up to date", no commit.
- **First open after `brew install`** → macOS still blocks it once (Homebrew marks downloads as from the internet); the user clicks **Open Anyway**, as in `desktop_build`. The cask does not strip that mark.
- **Intel Mac** → `brew` refuses with "requires arm64"; those users run from source.
- **Already installed from the zip** → `brew install` stops because `/Applications/treat_pdf.app` exists; the tap README says to delete it first or use `--force`.
- **Upgrades** → `brew upgrade --cask treat-pdf` once the tap has the new version.

## 3. Scenarios

**Python tests** (`tests/unit/test_make_cask.py`)
1. `make_cask.py 0.1.0 <sha>` prints a cask containing `version "0.1.0"`, `sha256 "<sha>"`, the release URL pattern, `app "treat_pdf.app"`, `depends_on arch: :arm64`, and the four zap paths.
2. With an output path, the file is written with the same text.
3. An upper-case checksum is written in lower case.
4. Bad version (`v0.1.0`, `0.1`, `abc`) → exit 1 and no file.
5. Bad checksum (63 characters, non-hex) → exit 1 and no file.

**Python tests** (`tests/unit/test_update_tap.py`)
6. `sha_from_release` returns the macOS zip's SHA-256 (from `digest: "sha256:…"`) for a published release.
7. A draft or a pre-release → error naming which.
8. No macOS zip, or a zip without a digest → error naming the file.

**Checks on this Mac**
9. `brew style` passes on a cask generated for v0.1.0.
10. `update_tap.py 0.1.0` → the tap gets one commit `treat-pdf 0.1.0`; running it again → "already up to date", no new commit.
11. `brew install --cask herneygarcia/tap/treat-pdf` → Open Anyway → merge, split and download work → `brew uninstall --zap --cask treat-pdf` removes the app and the four folders.

## 4. Decisions
- **Own tap, not `homebrew/cask`**: the main catalogue rejects unsigned apps; a tap needs no review and no signing.
- **Cask, not formula**: a cask installs the same tested `.app` people download; a formula would rebuild the Python app with pywebview on each Mac.
- **Update after publish, not on the draft**: the cask must point at a public download, and you stay the one who makes a version public.
- **Script on this Mac, not a GitHub workflow** (changed after the first APROBADO, to match midudev): no cross-repo token to create, store and renew; the push uses your own `gh` login. Cost: the tap updates when the script is run, not by itself.
- **Keep Gatekeeper's mark**: stripping it in the cask would silently turn off a macOS protection on other people's computers.
- **Download check before pushing**: proves the URL and checksum, so a broken cask never reaches users, without installing over an app you may already have or adding a lasting tap trust.
- **`depends_on macos: :monterey`** (changed after APROBADO; was `">= :monterey"`): `brew style` requires this form; it means the same, macOS 12 or newer.

## 5. Tasks (test-first)
- [x] 7.1 Write the scenario 1–5 tests; confirm they fail.
- [x] 7.2 `make_cask.py`; tests pass; scenario 9 on this Mac.
- [x] 7.3 Write the scenario 6–8 tests; confirm they fail.
- [x] 7.4 `update_tap.py`; tests pass.
- [x] 7.5 I ask before creating `herneygarcia/homebrew-tap` (public, with README) and pushing to it; then run the script for v0.1.0 (scenario 10).
- [x] 7.6 Check 11 on this Mac; report.
- [x] 7.7 I ask before pushing `feat/homebrew-tap` and opening a pull request to `main`.
- [x] 7.8 Run pytest, ruff and mypy; report.
