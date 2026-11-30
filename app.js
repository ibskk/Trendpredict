import { mountRail } from "./rail.js";

const REPORT_URL = "data/latest_signals.json";
const stage = document.getElementById("stage");
const label = document.getElementById("category");
const search = document.getElementById("search");
const results = document.getElementById("results");
const note = document.getElementById("note");

const rail = mountRail(stage);
rail.onChange((name) => {
  label.textContent = name;
});

document.getElementById("prev").addEventListener("click", () => rail.prev());
document.getElementById("next").addEventListener("click", () => rail.next());
window.addEventListener("keydown", (event) => {
  if (event.target === search) {
    if (event.key === "Enter") {
      event.preventDefault();
      chooseFirstCategory();
    }
    return;
  }
  if (event.key === "ArrowRight") rail.next();
  if (event.key === "ArrowLeft") rail.prev();
});

let report = null;

search.addEventListener("input", () => renderResults(search.value));
document.getElementById("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  chooseFirstCategory();
});

fetch(REPORT_URL, { cache: "no-store" })
  .then((response) => {
    if (!response.ok) throw new Error("HTTP " + response.status);
    return response.json();
  })
  .then((payload) => {
    report = payload;
    if (search.value.trim()) renderResults(search.value);
  })
  .catch(() => {
    report = null;
  });

function chooseFirstCategory() {
  const hit = find(search.value).find((item) => item.index != null);
  if (hit) rail.goTo(hit.index);
}

function renderResults(raw) {
  results.replaceChildren();
  note.textContent = "";
  const query = raw.trim();
  if (!query) return;
  if (!report) {
    note.textContent = "The signal notes are not available from this page.";
  }
  const hits = find(query);
  if (!hits.length && report) {
    note.textContent = "Nothing in the rail or the signal notes matches that.";
    return;
  }
  hits.forEach((hit) => {
    const item = document.createElement("li");
    const kind = document.createElement("span");
    kind.className = "kind";
    kind.textContent = hit.kind;
    item.append(kind, document.createTextNode(hit.label));
    if (hit.detail) {
      const detail = document.createElement("div");
      detail.className = "detail";
      detail.textContent = hit.detail;
      item.append(detail);
    }
    if (hit.index != null) {
      item.dataset.clickable = "1";
      item.addEventListener("click", () => rail.goTo(hit.index));
    }
    results.append(item);
  });
}

function find(raw) {
  const query = raw.trim().toLowerCase();
  if (!query) return [];
  const hits = [];
  rail.categories.forEach((name, index) => {
    if (name.toLowerCase().includes(query)) {
      hits.push({ kind: "Rail", label: name, index });
    }
  });
  if (!report) return hits.slice(0, 8);
  (report.hypotheses || []).forEach((item) => {
    const blob = [
      item.hero_piece,
      ...(item.colors || []),
      ...(item.fibers || []),
      ...(item.aesthetics || []),
    ]
      .join(" ")
      .toLowerCase();
    if (blob.includes(query)) {
      hits.push({
        kind: "Notes",
        label: item.hero_piece,
        detail: item.mentions + " mentions in this run's public text",
      });
    }
  });
  (report.signals || []).forEach((signal) => {
    const counts = (signal.reading && signal.reading.term_counts) || {};
    const terms = Object.values(counts)
      .flatMap((group) => Object.keys(group || {}))
      .join(" ");
    const blob = [signal.signal_class, signal.id, signal.predicts, signal.note, terms]
      .join(" ")
      .toLowerCase();
    if (blob.includes(query)) {
      hits.push({
        kind: signal.signal_class,
        label: signal.id.replaceAll("_", " "),
        detail: signal.predicts,
      });
    }
  });
  return hits.slice(0, 8);
}

window.__trendRail = rail;
