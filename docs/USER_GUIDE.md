# treat_pdf — User Guide

*[Leer en español](GUIA_DE_USUARIO.md)*

treat_pdf **merges** several PDFs into one and **splits** a PDF into smaller PDFs.
Everything runs on your own computer: your files are never uploaded to the internet.

---

## 1. Install and open the app

**The app (Mac and Windows)**

- **Mac** (Apple Silicon): `brew install --cask herneygarcia/tap/treat-pdf`, or download the zip from [Releases](https://github.com/herneygarcia/treat_pdf/releases/latest).
- **Windows**: `scoop install herneygarcia/treat-pdf` (after adding the bucket), or download the `.exe` from [Releases](https://github.com/herneygarcia/treat_pdf/releases/latest).
- **The first time** you open it, your computer warns that the app isn't signed yet. On a Mac: **System Settings → Privacy & Security → Open Anyway**. On Windows: **More info → Run anyway**. Only once.

All the details, including updating, removing and what to do if it doesn't open, are in the README's [Install section](../README.md#install).

Opening treat_pdf shows the page in its own window. Closing the window quits the app.

**Or run it from the source code**

*One-time setup*

1. Install **uv** by following the instructions at <https://docs.astral.sh/uv/getting-started/installation/>.
2. Open a terminal in the `treat_pdf` folder and run:
   ```bash
   uv sync
   ```

*Every time you want to use it*

1. In a terminal, in the `treat_pdf` folder, run:
   ```bash
   uv run uvicorn treat_pdf.api.app:app
   ```
   Wait until you see `Uvicorn running on http://127.0.0.1:8000`.
2. Open this address in your browser: **<http://127.0.0.1:8000/>**
3. When you're done, go back to the terminal and press **Ctrl + C** to stop the app.

The page has two windows, **Merge PDFs** and **Split a PDF**. The **ES / EN** button at the top right switches between Spanish and English; the page remembers your choice.

---

## 2. Merge PDFs

In the **Merge PDFs** window:

1. Drag your PDFs onto the dashed box, or click the box to choose them. You can add more at any time.
2. Put them in order. **The order of the list is the order of the pages in the result.**
   - Drag a row up or down, or use the **↑** and **↓** buttons.
   - **×** removes a file from the list.
3. Click **Merge PDFs**.
4. Click **Download**. You get `merged.pdf`.

Changing the list after merging clears the old result, so the download always matches what you see.

---

## 3. Split a PDF

In the **Split a PDF** window:

1. Drag one PDF onto the dashed box, or click the box to choose it. Choosing another PDF replaces it; **×** removes it.
2. Under **How do you want to split it?**, pick one option:

| I want to… | Option | Then |
|---|---|---|
| Take out specific pages | **Page ranges** | Type the pages in **Pages to keep**, e.g. `3-4` or `1-3,5` |
| Get one file per page | **Every page on its own** | Nothing to type |
| Cut it every N pages | **Every N pages** | Type N in **Pages per file (N)**, e.g. `4` |

3. Read the blue sentence: it tells you whether you'll get **one PDF** or a **ZIP** with several.
4. Click **Split PDF**, then **Download**.

Only the box for the option you picked is shown and used, so a leftover value in another option can't change the result.

### How to write ranges

- `3-4`: pages 3 to 4, in **one** file.
- `3,4`: page 3 and page 4, in **two** separate files.
- `1-3,5,8-10`: three files: pages 1–3, page 5, and pages 8–10.
- Pages start at 1. Spaces are fine (`1 - 3, 5`). Each comma-separated part becomes its own file, in the order you type them.

---

## 4. Quick recipes

| Goal | Option | Type |
|---|---|---|
| Extract pages 3–4 as one PDF | Page ranges | `3-4` |
| Pages 3 and 4 as separate PDFs | Page ranges | `3,4` |
| Remove the first page of a 10-page PDF | Page ranges | `2-10` |
| Keep only the last page of a 10-page PDF | Page ranges | `10` |
| Split a 120-page scan into 4 chapters | Page ranges | `1-30,31-60,61-90,91-120` |
| One file per page | Every page on its own | — |
| Cut into pieces of 5 pages | Every N pages | `5` |

> Don't know how many pages your PDF has? Choose **Page ranges**, type `999` and split: the error message tells you the page count.

---

## 5. What you get back

- **One resulting file** → you download a **PDF**.
- **Two or more files** → you download **`split.zip`**. Open it to find the PDFs.

**File names** come from your original file name:

| Original | Result | Name |
|---|---|---|
| `report.pdf` (9 pages) | page 5 | `report_p5.pdf` |
| `report.pdf` (9 pages) | pages 3–4 | `report_p3-4.pdf` |
| `report.pdf` (120 pages) | page 5 | `report_p005.pdf`. Zeros are added so files sort in page order. |
| `report.pdf` | the same range twice | `report_p3-4.pdf`, `report_p3-4_2.pdf` |

---

## 6. Use the terminal instead (optional)

If you prefer typing commands, run them in the `treat_pdf` folder:

```bash
uv run treat-pdf merge a.pdf b.pdf -o result.pdf
uv run treat-pdf split report.pdf --ranges "3-4" -d output_folder
uv run treat-pdf split report.pdf --single-pages -d output_folder
uv run treat-pdf split report.pdf --every 5 -d output_folder
```

- With split, each result is saved as its own PDF in the folder (no ZIP). The folder is created if needed.
- Existing files are **never overwritten** unless you add `--force`.
- `uv run treat-pdf --help` shows all options.

---

## 7. Other way: the `/docs` form (optional)

The app also has a plain built-in form at <http://127.0.0.1:8000/docs> (only when you run it from the source code: the desktop app uses a different address each time). It does the same work as the page, with technical field names:

- Merge: **POST /api/merge** → **Try it out** → one **files** field per PDF (**Add string item** adds another) → **Execute** → **Download file**.
- Split: **POST /api/split** → **Try it out** → **file**, **mode** (`ranges`, `single_pages` or `every_n`) and **ranges** or **n** → **Execute** → **Download file**.

> ⚠️ In this form all fields are always visible, but **only the ones for the chosen mode are used**. For example, `mode = single_pages` with `ranges = 3-4` still gives you every page as a separate file.

This form needs an internet connection to show its look and buttons (see section 9).

---

## 8. When something goes wrong

On the page, an error appears in a red box: a short explanation and what to do, with the app's exact message in small text underneath. Here is what each exact message means:

| Message (starts with) | What it means | What to do |
|---|---|---|
| `'file.pdf' is not a valid or readable PDF.` | The file is damaged, incomplete, empty, or not really a PDF. | Open it in your PDF viewer. If it opens there, export or "print to PDF" again and retry. |
| `'file.pdf' is encrypted and cannot be processed.` | The PDF needs a password to open. | Open it with the password in your viewer, save a copy without a password, and use that. |
| `Page 12 is out of range: the document has 10 page(s).` | You asked for a page that doesn't exist. | Use page numbers up to the number shown. |
| `Invalid item 'x' at position 2…` | Something in the pages you typed isn't a page or a span. | Use only numbers, `-` and `,`, e.g. `1-3,5`. |
| `Empty item at position 2.` | Two commas together, or a comma at the end (`1,,3` or `1-3,`). | Remove the extra comma. |
| `Page range end (2) must not be before its start (4).` | A span is written backwards (`4-2`). | Write it as `2-4`. |
| `No page ranges given.` *(/docs form or terminal)* | No pages were given for a ranges split. | Type the pages you want. On the page, **Split PDF** stays disabled until you do. |
| `n is required when mode is every_n.` *(/docs form)* | N is missing. | Fill in **n**. |
| `Chunk size must be 1 or more, got 0.` *(/docs form or terminal)* | N is 0 or negative. | Use 1 or more. The page doesn't let you split until N is valid. |
| `'file.pdf' is larger than the 100 MB limit.` *(/docs form)* | The file is too big for the web. | Use the terminal (section 6); it has no size limit. |
| `51 files were sent; the limit is 50.` *(/docs form)* | Too many files in one merge. | Merge in groups, then merge the results. |
| `… already exists (use --force to overwrite).` *(terminal)* | A result file with that name is already there. | Choose another name/folder, or add `--force`. |
| `Something went wrong on the server.` | An unexpected problem in the app. | Please report it, along with what you were doing. |

The page also shows these messages of its own, before sending anything:

| Message | What it means | What to do |
|---|---|---|
| `… was skipped: only PDF files can be added.` | The file's name doesn't end in `.pdf`. | Choose a PDF. |
| `… was skipped: it is larger than 100 MB.` | The file is too big for the web page. | Use the terminal (section 6). |
| `… was skipped: you can merge up to 50 files at once.` | The Merge list already has 50 files. | Merge in groups, then merge the results. |
| `… was skipped: you can split one PDF at a time.` | You dropped several files on the Split window; the first PDF was used. | Split the others one by one. |
| **Can't reach the app** | The app isn't running (the terminal was closed or stopped). | Start it again (section 1) and reload the page. |

---

## 9. Good to know

- **Limits on the web page and `/docs`:** 100 MB per file, 50 files per merge. The terminal has no limits.
- **Not kept in the results:** bookmarks (the outline/table of contents panel) and document properties such as title and author. The pages themselves, including links on them, are kept.
- **Protection:** a PDF that opens without a password but is protected against editing can still be merged and split. The results are **not** protected.
- **Privacy:** the app only listens on your own computer (`127.0.0.1`). Nobody else on the network can reach it.
- **Internet:** the web page works **without internet**: everything it needs comes from your computer. Only the `/docs` form loads its look and buttons from the internet (cdn.jsdelivr.net), so it needs a connection to appear; your PDFs are never sent there.
