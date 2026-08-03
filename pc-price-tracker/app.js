(() => {
  "use strict";

  const STORAGE_KEY = "pcPriceTracker.v1";
  const CATEGORIES = ["CPU", "Motherboard", "GPU", "RAM", "Storage", "PSU", "Case", "Cooler", "Monitor", "Other"];

  const els = {
    body: document.getElementById("partsBody"),
    totalCell: document.getElementById("totalCell"),
    addRowBtn: document.getElementById("addRowBtn"),
    importBtn: document.getElementById("importBtn"),
    exportBtn: document.getElementById("exportBtn"),
    importFile: document.getElementById("importFile"),
    budgetInput: document.getElementById("budgetInput"),
    budgetDelta: document.getElementById("budgetDelta"),
    chartSelect: document.getElementById("chartSelect"),
    chartHost: document.getElementById("chartHost"),
    themeToggle: document.getElementById("themeToggle"),
    importModal: document.getElementById("importModal"),
    importText: document.getElementById("importText"),
    importCancel: document.getElementById("importCancel"),
    importConfirm: document.getElementById("importConfirm"),
  };

  let state = loadState();

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (e) { /* ignore corrupt storage */ }
    return { parts: [], budget: null, totalHistory: [] };
  }

  function saveState() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  function uid() {
    return Math.random().toString(36).slice(2, 10);
  }

  function today() {
    return new Date().toISOString().slice(0, 10);
  }

  function extractASIN(url) {
    if (!url) return null;
    const m = url.match(/\/(?:dp|gp\/product|product)\/([A-Z0-9]{10})/i);
    if (m) return m[1].toUpperCase();
    if (/^[A-Z0-9]{10}$/i.test(url.trim())) return url.trim().toUpperCase();
    return null;
  }

  function amazonUrlFor(part) {
    const asin = extractASIN(part.url);
    if (asin) return `https://www.amazon.in/dp/${asin}`;
    if (part.url && /^https?:\/\//i.test(part.url)) return part.url;
    if (part.name) return `https://www.amazon.in/s?k=${encodeURIComponent(part.name)}`;
    return null;
  }

  function addPart(part) {
    state.parts.push(Object.assign({
      id: uid(),
      category: "Other",
      name: "",
      url: "",
      price: null,
      qty: 1,
      history: [],
    }, part));
    saveState();
    render();
  }

  function removePart(id) {
    state.parts = state.parts.filter(p => p.id !== id);
    saveState();
    render();
  }

  function updatePart(id, field, value) {
    const part = state.parts.find(p => p.id === id);
    if (!part) return;
    part[field] = value;
    saveState();
    renderTotals();
  }

  function logPrice(id) {
    const part = state.parts.find(p => p.id === id);
    if (!part) return;
    const price = parseFloat(part.price);
    if (isNaN(price) || price < 0) {
      alert("Enter a valid price before logging it.");
      return;
    }
    part.history.push({ date: today(), price });
    const total = computeTotal();
    state.totalHistory.push({ date: today(), price: total });
    saveState();
    render();
    els.chartSelect.value = id;
    drawChartFor(id);
  }

  function computeTotal() {
    return state.parts.reduce((sum, p) => {
      const price = parseFloat(p.price) || 0;
      const qty = parseFloat(p.qty) || 0;
      return sum + price * qty;
    }, 0);
  }

  function formatINR(n) {
    return "₹" + Math.round(n).toLocaleString("en-IN");
  }

  function render() {
    renderRows();
    renderTotals();
    renderChartOptions();
  }

  function renderRows() {
    els.body.innerHTML = "";
    if (state.parts.length === 0) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="7" style="text-align:center; color:var(--muted); padding:24px;">
        No parts yet. Click <strong>+ Add Part</strong> or <strong>Bulk Import</strong> to paste your PCPartPicker list.
      </td>`;
      els.body.appendChild(tr);
      return;
    }

    for (const part of state.parts) {
      const tr = document.createElement("tr");

      const catCell = document.createElement("td");
      catCell.className = "col-cat";
      const catSelect = document.createElement("select");
      for (const c of CATEGORIES) {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        if (c === part.category) opt.selected = true;
        catSelect.appendChild(opt);
      }
      catSelect.addEventListener("change", e => updatePart(part.id, "category", e.target.value));
      catCell.appendChild(catSelect);

      const nameCell = document.createElement("td");
      nameCell.className = "col-name";
      const nameInput = document.createElement("input");
      nameInput.type = "text";
      nameInput.placeholder = "Product name";
      nameInput.value = part.name || "";
      nameInput.addEventListener("input", e => updatePart(part.id, "name", e.target.value));
      nameCell.appendChild(nameInput);

      const urlCell = document.createElement("td");
      urlCell.className = "col-url";
      const urlWrap = document.createElement("div");
      urlWrap.style.display = "flex";
      urlWrap.style.alignItems = "center";
      const urlInput = document.createElement("input");
      urlInput.type = "text";
      urlInput.placeholder = "amazon.in link or ASIN";
      urlInput.value = part.url || "";
      urlInput.addEventListener("input", e => {
        updatePart(part.id, "url", e.target.value);
        refreshAmazonLink(link, part);
      });
      const link = document.createElement("a");
      link.className = "amazon-link";
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      refreshAmazonLink(link, part);
      urlWrap.appendChild(urlInput);
      urlWrap.appendChild(link);
      urlCell.appendChild(urlWrap);

      const priceCell = document.createElement("td");
      priceCell.className = "col-price";
      const priceInput = document.createElement("input");
      priceInput.type = "number";
      priceInput.min = "0";
      priceInput.placeholder = "0";
      priceInput.value = part.price === null || part.price === undefined ? "" : part.price;
      priceInput.addEventListener("input", e => updatePart(part.id, "price", e.target.value));
      priceCell.appendChild(priceInput);

      const qtyCell = document.createElement("td");
      qtyCell.className = "col-qty";
      const qtyInput = document.createElement("input");
      qtyInput.type = "number";
      qtyInput.min = "1";
      qtyInput.value = part.qty || 1;
      qtyInput.addEventListener("input", e => updatePart(part.id, "qty", e.target.value));
      qtyCell.appendChild(qtyInput);

      const subCell = document.createElement("td");
      subCell.className = "col-sub";
      const price = parseFloat(part.price) || 0;
      const qty = parseFloat(part.qty) || 0;
      subCell.textContent = formatINR(price * qty);

      const actionsCell = document.createElement("td");
      actionsCell.className = "col-actions";
      const logBtn = document.createElement("button");
      logBtn.className = "btn small";
      logBtn.textContent = "Log";
      logBtn.title = "Save today's price as a history point";
      logBtn.addEventListener("click", () => logPrice(part.id));
      const delBtn = document.createElement("button");
      delBtn.className = "btn small danger";
      delBtn.textContent = "✕";
      delBtn.title = "Remove part";
      delBtn.addEventListener("click", () => {
        if (confirm(`Remove "${part.name || "this part"}"?`)) removePart(part.id);
      });
      actionsCell.appendChild(logBtn);
      actionsCell.appendChild(delBtn);

      tr.appendChild(catCell);
      tr.appendChild(nameCell);
      tr.appendChild(urlCell);
      tr.appendChild(priceCell);
      tr.appendChild(qtyCell);
      tr.appendChild(subCell);
      tr.appendChild(actionsCell);
      els.body.appendChild(tr);
    }
  }

  function refreshAmazonLink(linkEl, part) {
    const url = amazonUrlFor(part);
    if (url) {
      linkEl.href = url;
      linkEl.textContent = extractASIN(part.url) ? "Open ↗" : (part.url ? "Open ↗" : "Search ↗");
      linkEl.style.display = "inline";
    } else {
      linkEl.style.display = "none";
    }
  }

  function renderTotals() {
    const total = computeTotal();
    els.totalCell.textContent = formatINR(total);

    const budget = parseFloat(els.budgetInput.value);
    if (!isNaN(budget) && budget > 0) {
      const diff = budget - total;
      els.budgetDelta.textContent = diff >= 0
        ? `${formatINR(diff)} under budget`
        : `${formatINR(-diff)} over budget`;
      els.budgetDelta.className = "budget-delta " + (diff >= 0 ? "under" : "over");
    } else {
      els.budgetDelta.textContent = "";
      els.budgetDelta.className = "budget-delta";
    }
  }

  function renderChartOptions() {
    const current = els.chartSelect.value;
    els.chartSelect.innerHTML = `<option value="__total__">Total build cost</option>`;
    for (const part of state.parts) {
      const opt = document.createElement("option");
      opt.value = part.id;
      opt.textContent = part.name || "(unnamed part)";
      els.chartSelect.appendChild(opt);
    }
    const stillExists = current === "__total__" || state.parts.some(p => p.id === current);
    els.chartSelect.value = stillExists ? current : "__total__";
    drawChartFor(els.chartSelect.value);
  }

  function drawChartFor(id) {
    let history, label;
    if (id === "__total__") {
      history = state.totalHistory;
      label = "Total build cost";
    } else {
      const part = state.parts.find(p => p.id === id);
      history = part ? part.history : [];
      label = part ? (part.name || "Part") : "";
    }
    renderChart(history, label);
  }

  function renderChart(history, label) {
    els.chartHost.innerHTML = "";
    if (!history || history.length === 0) {
      const p = document.createElement("p");
      p.className = "empty-state";
      p.textContent = "No price logs yet. Click \"Log\" next to a part after checking its price on Amazon.";
      els.chartHost.appendChild(p);
      return;
    }

    const w = els.chartHost.clientWidth || 800;
    const h = 240;
    const padL = 60, padR = 20, padT = 20, padB = 30;
    const prices = history.map(pt => pt.price);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const range = max - min || 1;

    const xStep = history.length > 1 ? (w - padL - padR) / (history.length - 1) : 0;
    const points = history.map((pt, i) => {
      const x = padL + i * xStep;
      const y = padT + (h - padT - padB) * (1 - (pt.price - min) / range);
      return { x, y, ...pt };
    });

    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("class", "chart");
    svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    svg.setAttribute("preserveAspectRatio", "none");

    for (let i = 0; i <= 4; i++) {
      const y = padT + ((h - padT - padB) / 4) * i;
      const line = document.createElementNS(svgNS, "line");
      line.setAttribute("class", "grid-line");
      line.setAttribute("x1", padL); line.setAttribute("x2", w - padR);
      line.setAttribute("y1", y); line.setAttribute("y2", y);
      svg.appendChild(line);

      const val = max - (range / 4) * i;
      const text = document.createElementNS(svgNS, "text");
      text.setAttribute("x", padL - 8);
      text.setAttribute("y", y + 3);
      text.setAttribute("text-anchor", "end");
      text.textContent = formatINR(val);
      svg.appendChild(text);
    }

    const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x},${p.y}`).join(" ");
    const areaPath = `${linePath} L${points[points.length - 1].x},${h - padB} L${points[0].x},${h - padB} Z`;

    const area = document.createElementNS(svgNS, "path");
    area.setAttribute("class", "price-area");
    area.setAttribute("d", areaPath);
    svg.appendChild(area);

    const line = document.createElementNS(svgNS, "path");
    line.setAttribute("class", "price-line");
    line.setAttribute("d", linePath);
    svg.appendChild(line);

    points.forEach(p => {
      const dot = document.createElementNS(svgNS, "circle");
      dot.setAttribute("class", "price-dot");
      dot.setAttribute("cx", p.x);
      dot.setAttribute("cy", p.y);
      dot.setAttribute("r", 3);
      const titleEl = document.createElementNS(svgNS, "title");
      titleEl.textContent = `${p.date}: ${formatINR(p.price)}`;
      dot.appendChild(titleEl);
      svg.appendChild(dot);

      if (history.length <= 12) {
        const text = document.createElementNS(svgNS, "text");
        text.setAttribute("x", p.x);
        text.setAttribute("y", h - padB + 14);
        text.setAttribute("text-anchor", "middle");
        text.textContent = p.date.slice(5);
        svg.appendChild(text);
      }
    });

    els.chartHost.appendChild(svg);
  }

  function bulkImport(text) {
    const lines = text.split("\n").map(l => l.trim()).filter(Boolean);
    let added = 0;
    for (const line of lines) {
      let category = "Other", name = "", price = null;
      let m = line.match(/^([^:,-]{2,20})[:\-]\s*(.+)$/);
      if (m && CATEGORIES.some(c => c.toLowerCase() === m[1].trim().toLowerCase())) {
        category = CATEGORIES.find(c => c.toLowerCase() === m[1].trim().toLowerCase());
        name = m[2].trim();
      } else {
        name = line;
      }
      const csv = name.split(",").map(s => s.trim());
      if (csv.length >= 2) {
        name = csv[0];
        if (CATEGORIES.some(c => c.toLowerCase() === csv[0].toLowerCase())) {
          category = csv[0];
          name = csv[1];
          if (csv[2] && !isNaN(parseFloat(csv[2]))) price = parseFloat(csv[2]);
        } else if (!isNaN(parseFloat(csv[csv.length - 1]))) {
          price = parseFloat(csv[csv.length - 1]);
          name = csv.slice(0, -1).join(", ");
        }
      }
      if (!name) continue;
      addPartQuiet({ category, name, price });
      added++;
    }
    saveState();
    render();
    return added;
  }

  function addPartQuiet(part) {
    state.parts.push(Object.assign({
      id: uid(),
      category: "Other",
      name: "",
      url: "",
      price: null,
      qty: 1,
      history: [],
    }, part));
  }

  function exportData() {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "pc-build-price-tracker.json";
    a.click();
    URL.revokeObjectURL(a.href);
  }

  function importData(json) {
    try {
      const parsed = JSON.parse(json);
      if (!parsed.parts) throw new Error("Invalid file");
      state = { parts: parsed.parts, budget: parsed.budget || null, totalHistory: parsed.totalHistory || [] };
      saveState();
      if (state.budget) els.budgetInput.value = state.budget;
      render();
    } catch (e) {
      alert("Could not import that file: " + e.message);
    }
  }

  // Event wiring
  els.addRowBtn.addEventListener("click", () => addPart({}));

  els.importBtn.addEventListener("click", () => {
    els.importText.value = "";
    els.importModal.classList.remove("hidden");
  });
  els.importCancel.addEventListener("click", () => els.importModal.classList.add("hidden"));
  els.importConfirm.addEventListener("click", () => {
    const count = bulkImport(els.importText.value);
    els.importModal.classList.add("hidden");
    if (count === 0) alert("No parts recognized. Try one per line, e.g. \"CPU: Ryzen 5 7600\".");
  });

  els.exportBtn.addEventListener("click", exportData);
  els.importFile.addEventListener("change", e => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => importData(reader.result);
    reader.readAsText(file);
    e.target.value = "";
  });

  els.budgetInput.addEventListener("input", () => {
    state.budget = parseFloat(els.budgetInput.value) || null;
    saveState();
    renderTotals();
  });

  els.chartSelect.addEventListener("change", () => drawChartFor(els.chartSelect.value));
  window.addEventListener("resize", () => drawChartFor(els.chartSelect.value));

  els.themeToggle.addEventListener("click", () => {
    const root = document.documentElement;
    const current = root.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    els.themeToggle.textContent = next === "dark" ? "☀️" : "🌙";
    localStorage.setItem("pcPriceTracker.theme", next);
  });

  (function initTheme() {
    const saved = localStorage.getItem("pcPriceTracker.theme");
    const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    const theme = saved || (prefersDark ? "dark" : "light");
    document.documentElement.setAttribute("data-theme", theme);
    els.themeToggle.textContent = theme === "dark" ? "☀️" : "🌙";
  })();

  if (state.budget) els.budgetInput.value = state.budget;
  render();
})();
