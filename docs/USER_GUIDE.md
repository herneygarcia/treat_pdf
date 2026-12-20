# treat_pdf — User Guide

*[Leer en español](GUIA_DE_USUARIO.md)*

treat_pdf **merges** several PDFs into one and **splits** a PDF into smaller PDFs.
Everything runs on your own computer: your files are never uploaded to the internet.

---

## 1. Start the app

**One-time setup**

1. Install **uv** by following the instructions at <https://docs.astral.sh/uv/getting-started/installation/>.
2. Open a terminal in the `treat_pdf` folder and run:
   ```bash
   uv sync
   ```

**Every time you want to use it**

1. In a terminal, in the `treat_pdf` folder, run:
   ```bash
   uv run uvicorn treat_pdf.api.app:app
   ```
   Wait until you see `Uvicorn running on http://127.0.0.1:8000`.
2. Open this address in your browser: **<http://127.0.0.1:8000/docs>**
3. When you're done, go back to the terminal and press **Ctrl + C** to stop the app.

> The page at `/docs` is a simple built-in form. A friendlier web page is coming; this guide will be updated when it arrives.

---

## 2. Merge PDFs

1. Click **POST /api/merge** to open it, then click **Try it out**.
2. In **files**, click **Choose File** and pick the first PDF. Click **Add string item** to add another field, and pick the next PDF there. Repeat for each file.
   **The order of the fields is the order of the pages in the result.**
3. Click **Execute**.
4. Under **Responses**, click **Download file**. You get `merged.pdf`.

---

## 3. Split a PDF

1. Click **POST /api/split**, then **Try it out**.
2. In **file**, choose your PDF.
3. In **mode**, pick **what kind of split you want**. Then fill in **only** the field that mode uses:

| I want to… | mode | Fill in | Leave alone |
|---|---|---|---|
| Take out specific pages | `ranges` | **ranges**, e.g. `3-4` or `1-3,5` | n |
| Get one file per page | `single_pages` | nothing | ranges, n |
| Cut it every N pages | `every_n` | **n**, e.g. `4` | ranges |

4. Click **Execute**, then **Download file**.

> ⚠️ **The mode decides.** Fields that don't belong to the chosen mode are ignored.
> For example, `mode = single_pages` with `ranges = 3-4` still gives you **every page** as a separate file.
> If you want pages 3-4, the mode must be `ranges`.

### How to write ranges

- `3-4`: pages 3 to 4, in **one** file.
- `3,4`: page 3 and page 4, in **two** separate files.
- `1-3,5,8-10`: three files: pages 1–3, page 5, and pages 8–10.
- Pages start at 1. Spaces are fine (`1 - 3, 5`). Each comma-separated part becomes its own file, in the order you type them.

---

## 4. Quick recipes

| Goal | mode | ranges / n |
|---|---|---|
| Extract pages 3–4 as one PDF | `ranges` | ranges = `3-4` |
| Pages 3 and 4 as separate PDFs | `ranges` | ranges = `3,4` |
| Remove the first page of a 10-page PDF | `ranges` | ranges = `2-10` |
| Keep only the last page of a 10-page PDF | `ranges` | ranges = `10` |
| Split a 120-page scan into 4 chapters | `ranges` | ranges = `1-30,31-60,61-90,91-120` |
| One file per page | `single_pages` | — |
| Cut into pieces of 5 pages | `every_n` | n = `5` |

> Don't know how many pages your PDF has? Try `ranges = 999`: the error message tells you the page count.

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

## 7. When something goes wrong

The app tells you what went wrong. Here is what each message means and what to do:

| Message (starts with) | What it means | What to do |
|---|---|---|
| `'file.pdf' is not a valid or readable PDF.` | The file is damaged, incomplete, empty, or not really a PDF. | Open it in your PDF viewer. If it opens there, export or "print to PDF" again and retry. |
| `'file.pdf' is encrypted and cannot be processed.` | The PDF needs a password to open. | Open it with the password in your viewer, save a copy without a password, and use that. |
| `Page 12 is out of range: the document has 10 page(s).` | You asked for a page that doesn't exist. | Use page numbers up to the number shown. |
| `Invalid item 'x' at position 2…` | Something in **ranges** isn't a page or a span. | Use only numbers, `-` and `,`, e.g. `1-3,5`. |
| `Empty item at position 2.` | Two commas together, or a comma at the end (`1,,3` or `1-3,`). | Remove the extra comma. |
| `No page ranges given.` | Mode is `ranges` but **ranges** is empty. | Type the pages you want. |
| `Page range end (2) must not be before its start (4).` | A span is written backwards (`4-2`). | Write it as `2-4`. |
| `n is required when mode is every_n.` | Mode is `every_n` but **n** is empty. | Fill in **n**. |
| `Chunk size must be 1 or more, got 0.` | **n** is 0 or negative. | Use 1 or more. |
| `'file.pdf' is larger than the 100 MB limit.` | The file is too big for the web form. | Use the terminal (section 6); it has no size limit. |
| `51 files were sent; the limit is 50.` | Too many files in one merge. | Merge in groups, then merge the results. |
| `… already exists (use --force to overwrite).` *(terminal)* | A result file with that name is already there. | Choose another name/folder, or add `--force`. |
| `Something went wrong on the server.` | An unexpected problem in the app. | Please report it, along with what you were doing. |

---

## 8. Good to know

- **Limits in the web form:** 100 MB per file, 50 files per merge. The terminal has no limits.
- **Not kept in the results:** bookmarks (the outline/table of contents panel) and document properties such as title and author. The pages themselves, including links on them, are kept.
- **Protection:** a PDF that opens without a password but is protected against editing can still be merged and split. The results are **not** protected.
- **Privacy:** the app only listens on your own computer (`127.0.0.1`). Nobody else on the network can reach it.
- **Internet for the `/docs` page:** the form's look and buttons are loaded from the internet (cdn.jsdelivr.net), so that page needs a connection to appear. Your PDFs are still processed only on your computer and are never sent there. Offline? Use the terminal (section 6).
