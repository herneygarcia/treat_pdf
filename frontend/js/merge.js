// Merge window: pick PDFs, order them (drag or ↑/↓), merge, download.
import {
  element,
  formatSize,
  offerDownload,
  postForm,
  releaseDownload,
  renderError,
  t,
} from "./api.js";

// Keep in sync with src/treat_pdf/api/limits.py (the server enforces them too).
const MAX_FILE_BYTES = 100 * 1024 * 1024;
const MAX_FILES = 50;
const ROW_TYPE = "application/x-treat-pdf-row";

const dropZone = document.getElementById("merge-drop");
const input = document.getElementById("merge-input");
const list = document.getElementById("merge-list");
const notices = document.getElementById("merge-notices");
const runButton = document.getElementById("merge-run");
const status = document.getElementById("merge-status");

const state = {
  files: [], // File[], in merge order
  notices: [], // [{key, name}] files skipped in the last add
  busy: false,
  result: null, // {blob, filename} | {code, message} | null
};

// ---------- State changes ----------

function addFiles(fileList) {
  state.notices = [];
  for (const file of fileList) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      state.notices.push({ key: "notice_not_pdf", name: file.name });
    } else if (file.size > MAX_FILE_BYTES) {
      state.notices.push({ key: "notice_too_large", name: file.name });
    } else if (state.files.length >= MAX_FILES) {
      state.notices.push({ key: "notice_too_many", name: file.name });
    } else {
      state.files.push(file);
    }
  }
  listChanged();
}

function move(from, to) {
  if (to < 0 || to >= state.files.length || from === to) return;
  const [file] = state.files.splice(from, 1);
  state.files.splice(to, 0, file);
  listChanged();
}

function remove(index) {
  state.files.splice(index, 1);
  state.notices = [];
  listChanged();
}

function listChanged() {
  clearResult();
  render();
}

function clearResult() {
  releaseDownload(state.result?.blob);
  state.result = null;
}

async function merge() {
  if (state.busy || state.files.length === 0) return;
  state.busy = true;
  state.notices = [];
  clearResult();
  render();

  const form = new FormData();
  state.files.forEach((file) => form.append("files", file, file.name));
  const answer = await postForm("/api/merge", form);

  state.busy = false;
  state.result = answer.ok
    ? { blob: answer.blob, filename: answer.filename }
    : { code: answer.code, message: answer.message };
  const focusTarget = render();
  focusTarget?.focus();
}

// ---------- Rendering ----------

/** Draws the whole window from `state`. Returns the result's focus target, if any. */
function render() {
  dropZone.disabled = state.busy;
  runButton.disabled = state.busy || state.files.length === 0;
  list.setAttribute("aria-label", t("merge_list_label"));
  list.replaceChildren(...state.files.map(renderRow));
  notices.replaceChildren(
    ...state.notices.map(({ key, name }) => element("li", t(key, { name }))),
  );

  if (state.busy) {
    status.replaceChildren(element("p", t("merge_busy"), "status-busy"));
    return null;
  }
  if (state.result?.blob) return offerDownload(status, state.result.blob, state.result.filename);
  if (state.result) return renderError(status, state.result);
  status.replaceChildren();
  return null;
}

function renderRow(file, index) {
  const last = state.files.length - 1;
  const row = element("li", undefined, "file-row");
  row.draggable = !state.busy;
  row.dataset.index = String(index);

  const handle = element("span", "⠿", "drag-handle");
  handle.setAttribute("aria-hidden", "true");
  const name = element("span", file.name, "file-name");
  name.title = file.name;
  const actions = element("span", undefined, "file-actions");
  actions.append(
    iconButton("↑", t("move_up", { name: file.name }), index === 0, () =>
      moveWithKeyboard(index, index - 1, 0),
    ),
    iconButton("↓", t("move_down", { name: file.name }), index === last, () =>
      moveWithKeyboard(index, index + 1, 1),
    ),
    iconButton("×", t("remove", { name: file.name }), false, () => {
      remove(index);
      focusAfterRemove(index);
    }),
  );
  row.append(
    handle,
    element("span", String(index + 1), "file-number"),
    name,
    element("span", formatSize(file.size), "file-size"),
    actions,
  );
  return row;
}

function iconButton(symbol, label, disabled, onClick) {
  const button = element("button", symbol, "icon-btn");
  button.type = "button";
  button.setAttribute("aria-label", label);
  button.title = label;
  button.disabled = disabled || state.busy;
  button.addEventListener("click", onClick);
  return button;
}

/**
 * Move a row with its ↑ (button 0) or ↓ (button 1) and keep focus on that button in
 * the moved row, so pressing it again keeps moving the file. At the top or bottom
 * that button is disabled, so focus goes to the other arrow.
 */
function moveWithKeyboard(from, to, buttonIndex) {
  move(from, to);
  const buttons = list.querySelectorAll(".file-row")[to]?.querySelectorAll(".file-actions button");
  if (!buttons) return;
  (buttons[buttonIndex].disabled ? buttons[1 - buttonIndex] : buttons[buttonIndex]).focus();
}

function focusAfterRemove(index) {
  const rows = list.querySelectorAll(".file-row");
  const row = rows[index] ?? rows[index - 1];
  (row?.querySelector(".file-actions button:last-child") ?? dropZone).focus();
}

// ---------- Drag and drop ----------

const isFileDrag = (event) => event.dataTransfer?.types.includes("Files");
const isRowDrag = (event) => event.dataTransfer?.types.includes(ROW_TYPE);

dropZone.addEventListener("click", () => input.click());
input.addEventListener("change", () => {
  addFiles(input.files);
  input.value = ""; // allow choosing the same file again
});

for (const target of [dropZone, list]) {
  target.addEventListener("dragover", (event) => {
    if (!isFileDrag(event) || state.busy) return;
    event.preventDefault();
    dropZone.classList.add("is-over");
  });
  target.addEventListener("dragleave", () => dropZone.classList.remove("is-over"));
  target.addEventListener("drop", (event) => {
    dropZone.classList.remove("is-over");
    if (!isFileDrag(event) || state.busy) return;
    event.preventDefault();
    addFiles(event.dataTransfer.files);
  });
}

list.addEventListener("dragstart", (event) => {
  const row = event.target.closest?.(".file-row");
  if (!row) return;
  event.dataTransfer.setData(ROW_TYPE, row.dataset.index);
  event.dataTransfer.effectAllowed = "move";
  row.classList.add("is-dragging");
});

list.addEventListener("dragover", (event) => {
  if (!isRowDrag(event)) return;
  event.preventDefault();
  event.dataTransfer.dropEffect = "move";
  showDropLine(dropIndex(event));
});

list.addEventListener("dragleave", (event) => {
  if (!list.contains(event.relatedTarget)) showDropLine(null);
});

list.addEventListener("drop", (event) => {
  if (!isRowDrag(event)) return;
  event.preventDefault();
  const from = Number(event.dataTransfer.getData(ROW_TYPE));
  const before = dropIndex(event);
  showDropLine(null);
  move(from, before > from ? before - 1 : before);
});

list.addEventListener("dragend", () => {
  showDropLine(null);
  list.querySelector(".is-dragging")?.classList.remove("is-dragging");
});

/** Index the dragged row would be inserted before (0…length), from the pointer's height. */
function dropIndex(event) {
  const rows = [...list.querySelectorAll(".file-row")];
  const index = rows.findIndex((row) => {
    const box = row.getBoundingClientRect();
    return event.clientY < box.top + box.height / 2;
  });
  return index === -1 ? rows.length : index;
}

function showDropLine(beforeIndex) {
  const rows = [...list.querySelectorAll(".file-row")];
  rows.forEach((row, i) => {
    row.classList.toggle("drop-before", i === beforeIndex);
    row.classList.toggle("drop-after", beforeIndex === rows.length && i === rows.length - 1);
  });
}

// ---------- Start ----------

runButton.addEventListener("click", merge);
document.addEventListener("languagechange", () => render());
render();
