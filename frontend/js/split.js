// Split window: choose one PDF and a split option, split, download.
import {
  element,
  formatSize,
  offerDownload,
  postForm,
  releaseDownload,
  renderError,
  t,
} from "./api.js";

// Keep in sync with src/treat_pdf/api/limits.py (the server enforces it too).
const MAX_FILE_BYTES = 100 * 1024 * 1024;

const dropZone = document.getElementById("split-drop");
const dropTitle = document.getElementById("split-drop-title");
const input = document.getElementById("split-input");
const notices = document.getElementById("split-notices");
const fileList = document.getElementById("split-file");
const modeInputs = [...document.querySelectorAll('input[name="split-mode"]')];
const rangesField = document.getElementById("split-ranges-field");
const rangesInput = document.getElementById("split-ranges");
const rangesHint = document.getElementById("split-ranges-hint");
const nField = document.getElementById("split-n-field");
const nInput = document.getElementById("split-n");
const nHint = document.getElementById("split-n-hint");
const outcome = document.getElementById("split-outcome");
const runButton = document.getElementById("split-run");
const status = document.getElementById("split-status");

const state = {
  file: null, // File | null
  notices: [], // [{key, name}]
  mode: "ranges", // "ranges" | "single_pages" | "every_n"
  rangesTouched: false, // mark the box invalid only after the user has typed in it
  busy: false,
  result: null, // {blob, filename} | {code, message} | null
};

// ---------- Rules ----------

const rangesText = () => rangesInput.value.trim();
const rangesValid = () => rangesText() !== "";
/** N as a whole number ≥ 1, or null. */
function nValue() {
  const text = nInput.value.trim();
  return /^\d+$/.test(text) && Number(text) >= 1 ? Number(text) : null;
}

function optionValid() {
  if (state.mode === "ranges") return rangesValid();
  if (state.mode === "every_n") return nValue() !== null;
  return true;
}

function outcomeText() {
  if (state.mode === "single_pages") return t("outcome_single_pages");
  if (state.mode === "every_n") {
    const n = nValue();
    return n === null ? "" : t("outcome_every_n", { n });
  }
  if (!rangesValid()) return "";
  return rangesText().includes(",") ? t("outcome_ranges_many") : t("outcome_ranges_one");
}

// ---------- State changes ----------

function chooseFiles(fileList) {
  state.notices = [];
  let chosen = null;
  for (const file of fileList) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      state.notices.push({ key: "notice_not_pdf", name: file.name });
    } else if (file.size > MAX_FILE_BYTES) {
      state.notices.push({ key: "notice_too_large", name: file.name });
    } else if (chosen) {
      state.notices.push({ key: "notice_one_file", name: file.name });
    } else {
      chosen = file;
    }
  }
  if (chosen) state.file = chosen;
  changed();
}

function removeFile() {
  state.file = null;
  state.notices = [];
  changed();
  dropZone.focus();
}

function changed() {
  releaseDownload(state.result?.blob);
  state.result = null;
  render();
}

async function split() {
  if (state.busy || !state.file || !optionValid()) return;
  state.busy = true;
  state.notices = [];
  changed();

  const form = new FormData();
  form.append("file", state.file, state.file.name);
  form.append("mode", state.mode);
  if (state.mode === "ranges") form.append("ranges", rangesText());
  if (state.mode === "every_n") form.append("n", String(nValue()));
  const answer = await postForm("/api/split", form);

  state.busy = false;
  state.result = answer.ok
    ? { blob: answer.blob, filename: answer.filename }
    : { code: answer.code, message: answer.message };
  render()?.focus();
}

// ---------- Rendering ----------

/** Draws the whole window from `state`. Returns the result's focus target, if any. */
function render() {
  const { busy } = state;
  dropZone.disabled = busy;
  dropTitle.textContent = t(state.file ? "split_drop_replace" : "split_drop");
  notices.replaceChildren(
    ...state.notices.map(({ key, name }) => element("li", t(key, { name }))),
  );
  fileList.replaceChildren(...(state.file ? [renderFileRow(state.file)] : []));

  modeInputs.forEach((radio) => {
    radio.disabled = busy;
    radio.checked = radio.value === state.mode;
  });
  rangesField.hidden = state.mode !== "ranges";
  nField.hidden = state.mode !== "every_n";
  rangesInput.disabled = nInput.disabled = busy;

  rangesHint.textContent = t("ranges_hint");
  setInvalid(rangesInput, state.rangesTouched && !rangesValid());
  const nOk = nValue() !== null;
  nHint.textContent = t(nOk ? "n_hint" : "n_invalid");
  setInvalid(nInput, !nOk);

  outcome.textContent = state.file ? outcomeText() : "";
  runButton.disabled = busy || !state.file || !optionValid();

  if (busy) {
    status.replaceChildren(element("p", t("split_busy"), "status-busy"));
    return null;
  }
  if (state.result?.blob) return offerDownload(status, state.result.blob, state.result.filename);
  if (state.result) return renderError(status, state.result);
  status.replaceChildren();
  return null;
}

function setInvalid(field, invalid) {
  if (invalid) field.setAttribute("aria-invalid", "true");
  else field.removeAttribute("aria-invalid");
  field.nextElementSibling?.classList.toggle("is-invalid", invalid);
}

function renderFileRow(file) {
  const row = element("li", undefined, "file-row file-row-single");
  const name = element("span", file.name, "file-name");
  name.title = file.name;
  const remove = element("button", "×", "icon-btn");
  remove.type = "button";
  remove.setAttribute("aria-label", t("remove", { name: file.name }));
  remove.title = remove.getAttribute("aria-label");
  remove.disabled = state.busy;
  remove.addEventListener("click", removeFile);
  const actions = element("span", undefined, "file-actions");
  actions.append(remove);
  row.append(name, element("span", formatSize(file.size), "file-size"), actions);
  return row;
}

// ---------- Events ----------

dropZone.addEventListener("click", () => input.click());
input.addEventListener("change", () => {
  chooseFiles(input.files);
  input.value = ""; // allow choosing the same file again
});

const isFileDrag = (event) => event.dataTransfer?.types.includes("Files");
dropZone.addEventListener("dragover", (event) => {
  if (!isFileDrag(event) || state.busy) return;
  event.preventDefault();
  dropZone.classList.add("is-over");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("is-over"));
dropZone.addEventListener("drop", (event) => {
  dropZone.classList.remove("is-over");
  if (!isFileDrag(event) || state.busy) return;
  event.preventDefault();
  chooseFiles(event.dataTransfer.files);
});

modeInputs.forEach((radio) =>
  radio.addEventListener("change", () => {
    state.mode = radio.value;
    changed();
  }),
);
rangesInput.addEventListener("input", () => {
  state.rangesTouched = true;
  changed();
});
nInput.addEventListener("input", changed);
runButton.addEventListener("click", split);
document.addEventListener("languagechange", () => render());
render();
