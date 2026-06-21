function numberValue(el) {
  const value = parseFloat(el && el.value ? el.value : "0");
  return Number.isFinite(value) ? value : 0;
}

function formatLakh(value) {
  if (Math.abs(value) >= 100000) return `Rs ${(value / 100000).toFixed(2)}L`;
  return `Rs ${Math.round(value).toLocaleString("en-IN")}`;
}

function updateDispatchConversion() {
  const form = document.querySelector("[data-dispatch-form]");
  if (!form) return;
  const qty = numberValue(form.querySelector("[data-qty]"));
  const unit = form.querySelector("input[name='unit']:checked")?.value || "MT";
  const mt = unit === "MT" ? qty : qty / 40;
  const bags = unit === "MT" ? qty * 40 : qty;
  const target = form.querySelector("[data-conversion]");
  if (target) target.textContent = `${mt.toFixed(2)} MT = ${Math.round(bags).toLocaleString("en-IN")} bags`;
}

function bindSegmentedControls() {
  document.querySelectorAll(".segmented input").forEach((input) => {
    input.addEventListener("change", () => {
      const groupName = input.name;
      document.querySelectorAll(`input[name='${groupName}']`).forEach((peer) => {
        peer.closest("label")?.classList.toggle("selected", peer.checked);
      });
      updateDispatchConversion();
    });
  });
  document.querySelectorAll(".material-card input").forEach((input) => {
    input.addEventListener("change", () => {
      document.querySelectorAll(".material-card").forEach((card) => card.classList.remove("selected"));
      input.closest(".material-card")?.classList.add("selected");
    });
  });
}

function updateImportPreview() {
  const form = document.querySelector("[data-import-form]");
  if (!form) return;
  const qty = numberValue(form.querySelector("[data-import-qty]"));
  const unit = form.querySelector("[data-import-unit]")?.value || "MT";
  const cost = numberValue(form.querySelector("[data-import-cost]"));
  const mt = unit === "MT" ? qty : qty / 40;
  const bags = unit === "MT" ? qty * 40 : qty;
  const value = mt * 1000 * cost;
  form.querySelector("[data-preview-mt]").textContent = `${mt.toFixed(2)} MT`;
  form.querySelector("[data-preview-bags]").textContent = `${Math.round(bags).toLocaleString("en-IN")} bags`;
  form.querySelector("[data-preview-cost]").textContent = `Rs ${cost.toFixed(0)}/kg`;
  form.querySelector("[data-preview-value]").textContent = formatLakh(value);
}

function updateRepackTotals() {
  const form = document.querySelector("[data-repack-form]");
  if (!form) return;
  const input = numberValue(form.querySelector("[data-repack-input]"));
  const normal = [...form.querySelectorAll("[data-normal-output]")].reduce((sum, el) => sum + numberValue(el), 0);
  const excess = [...form.querySelectorAll("[data-excess-output]")].reduce((sum, el) => sum + numberValue(el), 0);
  form.querySelector("[data-normal-total]").textContent = `${normal.toFixed(2)} MT`;
  form.querySelector("[data-excess-total]").textContent = `${excess.toFixed(2)} MT`;
  form.querySelector("[data-yield-normal]").textContent = input > 0 ? `${((normal / input) * 100).toFixed(1)}%` : "0%";
  form.querySelector("[data-yield-excess]").textContent = `${excess.toFixed(2)} MT`;
}

function bindTableSearch() {
  document.querySelectorAll("[data-table-search]").forEach((input) => {
    input.addEventListener("input", () => {
      const table = document.querySelector(input.dataset.tableSearch);
      const needle = input.value.toLowerCase();
      table?.querySelectorAll("tbody tr").forEach((row) => {
        row.style.display = row.textContent.toLowerCase().includes(needle) ? "" : "none";
      });
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  bindSegmentedControls();
  bindTableSearch();
  updateDispatchConversion();
  updateImportPreview();
  updateRepackTotals();
  document.querySelectorAll("[data-dispatch-form] input").forEach((el) => el.addEventListener("input", updateDispatchConversion));
  document.querySelectorAll("[data-import-form] input, [data-import-form] select").forEach((el) => el.addEventListener("input", updateImportPreview));
  document.querySelectorAll("[data-repack-form] input").forEach((el) => el.addEventListener("input", updateRepackTotals));
});
