// Language system: texts come from i18n/<lang>.json; elements opt in with
//   data-i18n="key"                     -> element text
//   data-i18n-attr="aria-label:key;..." -> attributes
// The English text written in index.html is the fallback for missing keys
// and for when a language file can't be loaded.
"use strict";

(() => {
  const STORAGE_KEY = "treat_pdf.lang";
  const SUPPORTED = ["en", "es"];
  const english = captureEnglish();
  let current = {};

  function captureEnglish() {
    const texts = {};
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      texts[el.dataset.i18n] = el.textContent;
    });
    document.querySelectorAll("[data-i18n-attr]").forEach((el) => {
      attrPairs(el).forEach(([attr, key]) => {
        texts[key] = el.getAttribute(attr) ?? "";
      });
    });
    return texts;
  }

  function attrPairs(el) {
    return el.dataset.i18nAttr
      .split(";")
      .filter(Boolean)
      .map((pair) => pair.split(":"));
  }

  function t(key) {
    return current[key] ?? english[key] ?? key;
  }

  function initialLanguage() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (SUPPORTED.includes(saved)) return saved;
    } catch {
      // localStorage unavailable (private mode): fall through to the browser language.
    }
    return (navigator.language || "en").toLowerCase().startsWith("es") ? "es" : "en";
  }

  async function loadTexts(lang) {
    const response = await fetch(`i18n/${lang}.json`);
    if (!response.ok) throw new Error(`Cannot load ${lang}.json`);
    return response.json();
  }

  function apply(lang) {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-attr]").forEach((el) => {
      attrPairs(el).forEach(([attr, key]) => el.setAttribute(attr, t(key)));
    });
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-lang]").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.lang === lang));
    });
    document.dispatchEvent(new CustomEvent("languagechange", { detail: { lang } }));
  }

  async function setLanguage(lang, { save }) {
    try {
      current = lang === "en" ? {} : await loadTexts(lang);
    } catch {
      current = {};
      lang = "en"; // keep the English page usable
    }
    apply(lang);
    if (save) {
      try {
        localStorage.setItem(STORAGE_KEY, lang);
      } catch {
        // Not saved: the choice still applies for this visit.
      }
    }
  }

  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.addEventListener("click", () => setLanguage(button.dataset.lang, { save: true }));
  });

  // Small API for the merge and split screens.
  window.treatPdfI18n = { t };

  setLanguage(initialLanguage(), { save: false });
})();
