// Shared by the merge and split screens: send a form, read the answer,
// translate errors, and offer the result as a download.

const i18n = () => window.treatPdfI18n;

/** Translated text for `key`, with {placeholders} filled from `params`. */
export function t(key, params = {}) {
  const text = i18n()?.t(key) ?? key;
  return text.replace(/\{(\w+)\}/g, (match, name) => (name in params ? String(params[name]) : match));
}

/**
 * POST a FormData. Returns {ok: true, blob, filename} or {ok: false, code, message}.
 * A network failure (e.g. the server was stopped) gives code "network_error".
 */
export async function postForm(url, formData) {
  let response;
  try {
    response = await fetch(url, { method: "POST", body: formData });
  } catch {
    return { ok: false, code: "network_error", message: "" };
  }
  if (response.ok) {
    const filename = filenameFrom(response.headers.get("Content-Disposition"));
    return { ok: true, blob: await response.blob(), filename };
  }
  try {
    const body = await response.json();
    return { ok: false, code: body.error ?? "unknown", message: body.message ?? "" };
  } catch {
    return { ok: false, code: "unknown", message: `HTTP ${response.status}` };
  }
}

function filenameFrom(header) {
  if (!header) return "download";
  const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(header);
  if (utf8) return decodeURIComponent(utf8[1]);
  const plain = /filename="([^"]+)"/i.exec(header);
  return plain ? plain[1] : "download";
}

/** Translated title and hint for an error code, plus the server's exact message. */
export function errorTexts(code, message) {
  const known = i18n()?.has(`err_${code}_title`) ? code : "unknown";
  return { title: t(`err_${known}_title`), hint: t(`err_${known}_hint`), detail: message };
}

/** Render an error box into `container`. Returns the box (focusable). */
export function renderError(container, { code, message }) {
  const { title, hint, detail } = errorTexts(code, message);
  const box = document.createElement("div");
  box.className = "result result-error";
  box.tabIndex = -1;
  box.append(element("b", title), element("p", hint));
  if (detail) box.append(element("code", detail, "result-detail"));
  container.replaceChildren(box);
  return box;
}

// One object URL per result blob, reused across re-renders and released when dropped.
const urls = new Map();

/** Render "✓ name" and a Download button into `container`. Returns the button. */
export function offerDownload(container, blob, filename) {
  if (!urls.has(blob)) urls.set(blob, URL.createObjectURL(blob));
  const box = document.createElement("div");
  box.className = "result result-success";
  const link = element("a", t("download"), "btn btn-secondary");
  link.href = urls.get(blob);
  link.download = filename;
  box.append(element("span", t("result_ready", { name: filename })), link);
  container.replaceChildren(box);
  return link;
}

/** Free the object URL of a result that is no longer shown. */
export function releaseDownload(blob) {
  if (blob && urls.has(blob)) {
    URL.revokeObjectURL(urls.get(blob));
    urls.delete(blob);
  }
}

/** Human-readable size, e.g. "820 KB" or "1.2 MB", in the page's language. */
export function formatSize(bytes) {
  const lang = i18n()?.lang() ?? "en";
  const mb = bytes / (1024 * 1024);
  const [value, unit] = mb >= 1 ? [mb, "MB"] : [Math.max(bytes / 1024, 0.1), "KB"];
  return `${value.toLocaleString(lang, { maximumFractionDigits: 1 })} ${unit}`;
}

export function element(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
