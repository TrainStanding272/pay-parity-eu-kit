(function () {
  "use strict";

  const SAMPLE_CSV = [
    "employee_id,gender,job_category,base_pay,variable_pay",
    "E001,M,Engineering,62000,8000",
    "E002,M,Engineering,65000,9500",
    "E003,F,Engineering,58000,5500",
    "E004,F,Engineering,59000,6000",
    "E005,M,Operations,42000,2000",
    "E006,F,Operations,41000,1900",
    "E007,M,Operations,44000,2500",
    "E008,F,Operations,43000,2400",
    "E009,M,Sales,52000,12000",
    "E010,M,Sales,54000,14000",
    "E011,F,Sales,46000,7000",
    "E012,F,Sales,47000,8000",
    "E013,M,Support,34000,0",
    "E014,F,Support,33500,0",
    "E015,M,Support,36000,1000",
    "E016,F,Support,35500,900"
  ].join("\n");

  function mean(arr) {
    if (!arr.length) return 0;
    return arr.reduce((a, b) => a + b, 0) / arr.length;
  }

  function median(arr) {
    if (!arr.length) return 0;
    const s = [...arr].sort((a, b) => a - b);
    const mid = Math.floor(s.length / 2);
    return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
  }

  function gapPct(mVal, fVal) {
    if (mVal <= 0) return 0;
    return ((mVal - fVal) / mVal) * 100;
  }

  function parseCSV(text) {
    const lines = text.trim().split(/\r?\n/).filter(l => l.trim());
    if (lines.length < 2) throw new Error("Provide a header row and at least one data row.");
    const hdr = lines[0].split(",").map(s => s.trim().toLowerCase());
    const idx = {
      id: hdr.indexOf("employee_id"),
      gender: hdr.indexOf("gender"),
      cat: hdr.indexOf("job_category"),
      base: hdr.indexOf("base_pay"),
      varp: hdr.indexOf("variable_pay")
    };
    if (idx.gender < 0 || idx.cat < 0 || idx.base < 0) {
      throw new Error("CSV requires columns: gender, job_category, base_pay (optional: employee_id, variable_pay).");
    }
    const rows = [];
    for (let i = 1; i < lines.length; i++) {
      const cols = lines[i].split(",").map(s => s.trim());
      const g = (cols[idx.gender] || "").toUpperCase().startsWith("F") ? "F" : ((cols[idx.gender] || "").toUpperCase().startsWith("M") ? "M" : "");
      if (!g) continue;
      const base = parseFloat(cols[idx.base]) || 0;
      const varp = idx.varp >= 0 ? (parseFloat(cols[idx.varp]) || 0) : 0;
      rows.push({
        id: idx.id >= 0 ? cols[idx.id] : ("R" + i),
        gender: g,
        category: cols[idx.cat] || "Unassigned",
        base,
        variable: varp,
        total: base + varp
      });
    }
    if (!rows.length) throw new Error("No valid M/F rows found.");
    return rows;
  }

  function analysePayGap(rows) {
    const males = rows.filter(r => r.gender === "M");
    const females = rows.filter(r => r.gender === "F");
    const meanBaseGap = gapPct(mean(males.map(r => r.base)), mean(females.map(r => r.base)));
    const medianBaseGap = gapPct(median(males.map(r => r.base)), median(females.map(r => r.base)));
    const meanVarGap = gapPct(mean(males.map(r => r.variable)), mean(females.map(r => r.variable)));
    const medianVarGap = gapPct(median(males.map(r => r.variable)), median(females.map(r => r.variable)));
    const maleVarShare = males.length ? (males.filter(r => r.variable > 0).length / males.length) * 100 : 0;
    const femaleVarShare = females.length ? (females.filter(r => r.variable > 0).length / females.length) * 100 : 0;

    // Quartiles based on total pay ascending (Q1 lowest -> Q4 highest)
    const sorted = [...rows].sort((a, b) => a.total - b.total);
    const n = sorted.length;
    const quartiles = [1, 2, 3, 4].map(q => {
      const start = Math.floor(((q - 1) * n) / 4);
      const end = Math.floor((q * n) / 4);
      const slice = sorted.slice(start, end);
      const mCnt = slice.filter(r => r.gender === "M").length;
      const fCnt = slice.filter(r => r.gender === "F").length;
      const tot = slice.length || 1;
      return {
        quartile: "Q" + q,
        count: slice.length,
        malePct: (mCnt / tot) * 100,
        femalePct: (fCnt / tot) * 100
      };
    });

    // Per-category breakdown & >=5% trigger check
    const cats = [...new Set(rows.map(r => r.category))].sort();
    const categories = cats.map(c => {
      const sub = rows.filter(r => r.category === c);
      const ms = sub.filter(r => r.gender === "M");
      const fs = sub.filter(r => r.gender === "F");
      const mbGap = (ms.length && fs.length) ? gapPct(mean(ms.map(r => r.base)), mean(fs.map(r => r.base))) : 0;
      const medGap = (ms.length && fs.length) ? gapPct(median(ms.map(r => r.base)), median(fs.map(r => r.base))) : 0;
      const triggered = Math.abs(mbGap) >= 5.0;
      return { category: c, count: sub.length, males: ms.length, females: fs.length, meanBaseGap: mbGap, medianBaseGap: medGap, triggered };
    });

    const triggerCount = categories.filter(c => c.triggered).length;
    return {
      totalWorkers: rows.length,
      males: males.length,
      females: females.length,
      meanBaseGap,
      medianBaseGap,
      meanVarGap,
      medianVarGap,
      maleVarShare,
      femaleVarShare,
      quartiles,
      categories,
      triggerCount
    };
  }

  function fmt(n) {
    return (n >= 0 ? "" : "") + n.toFixed(1) + "%";
  }

  function render() {
    const raw = document.getElementById("csv-input").value;
    let res;
    try {
      res = analysePayGap(parseCSV(raw));
    } catch (e) {
      document.getElementById("alert-banner").innerHTML = '<div class="alert-box"><strong>Input Error:</strong> ' + e.message + '</div>';
      return null;
    }
    window.__lastPayReport = res;

    document.getElementById("alert-banner").innerHTML = res.triggerCount > 0
      ? '<div class="alert-box"><strong>Art. 10 Joint Pay Assessment Triggered:</strong> ' + res.triggerCount + ' job category/categories show a &ge;5% gender pay gap. If unjustified by objective gender-neutral factors and not remedied within <strong>6 months</strong>, a Joint Pay Assessment with worker representatives is required.</div>'
      : '<div class="ok-box"><strong>No &ge;5% category triggers detected.</strong> Continue monitoring Art. 9 metrics and respond to Art. 7 employee requests within 2 months.</div>';

    document.getElementById("kpi-row").innerHTML =
      '<div class="kpi"><div class="label">Mean Base Gap</div><div class="val">' + fmt(res.meanBaseGap) + '</div></div>' +
      '<div class="kpi"><div class="label">Median Base Gap</div><div class="val">' + fmt(res.medianBaseGap) + '</div></div>' +
      '<div class="kpi"><div class="label">Mean Variable Gap</div><div class="val">' + fmt(res.meanVarGap) + '</div></div>' +
      '<div class="kpi"><div class="label">Median Variable Gap</div><div class="val">' + fmt(res.medianVarGap) + '</div></div>' +
      '<div class="kpi"><div class="label">Receiving Var (M / F)</div><div class="val">' + res.maleVarShare.toFixed(0) + '% / ' + res.femaleVarShare.toFixed(0) + '%</div></div>' +
      '<div class="kpi"><div class="label">Categories &ge;5%</div><div class="val">' + res.triggerCount + '</div></div>';

    document.getElementById("quartiles-table").innerHTML =
      "<table><thead><tr><th>Quartile</th><th>Workers</th><th>Male %</th><th>Female %</th></tr></thead><tbody>" +
      res.quartiles.map(q => "<tr><td>" + q.quartile + "</td><td>" + q.count + "</td><td>" + q.malePct.toFixed(1) + "%</td><td>" + q.femalePct.toFixed(1) + "%</td></tr>").join("") +
      "</tbody></table>";

    document.getElementById("category-table").innerHTML =
      "<table><thead><tr><th>Job Category</th><th>M / F</th><th>Mean Base Gap</th><th>Median Base Gap</th><th>Art. 10 Status</th></tr></thead><tbody>" +
      res.categories.map(c =>
        "<tr><td>" + c.category + "</td><td>" + c.males + " / " + c.females + "</td><td>" + fmt(c.meanBaseGap) + "</td><td>" + fmt(c.medianBaseGap) + "</td><td>" +
        (c.triggered ? '<span class="badge badge-err">>=5% Trigger (6-mo remedy)</span>' : '<span class="badge badge-ok">Within 5%</span>') +
        "</td></tr>"
      ).join("") +
      "</tbody></table>";
    return res;
  }

  function downloadFile(name, content, type) {
    const blob = new Blob([content], { type });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { parseCSV, analysePayGap, SAMPLE_CSV };
    return;
  }

  document.getElementById("btn-sample").addEventListener("click", () => {
    document.getElementById("csv-input").value = SAMPLE_CSV;
    render();
  });
  document.getElementById("csv-file").addEventListener("change", ev => {
    const f = ev.target.files && ev.target.files[0];
    if (!f) return;
    const reader = new FileReader();
    reader.onload = () => {
      document.getElementById("csv-input").value = String(reader.result || "");
      render();
    };
    reader.readAsText(f);
  });
  document.getElementById("btn-analyse").addEventListener("click", render);
  document.getElementById("btn-export-json").addEventListener("click", () => {
    const r = render();
    if (r) downloadFile("payparity_eu_art9_report.json", JSON.stringify(r, null, 2), "application/json");
  });
  document.getElementById("btn-export-csv").addEventListener("click", () => {
    const r = render();
    if (!r) return;
    const lines = ["category,workers,males,females,mean_base_gap_pct,median_base_gap_pct,art10_trigger"];
    r.categories.forEach(c => lines.push([c.category, c.count, c.males, c.females, c.meanBaseGap.toFixed(2), c.medianBaseGap.toFixed(2), c.triggered ? "YES" : "NO"].join(",")));
    downloadFile("payparity_eu_art9_categories.csv", lines.join("\n"), "text/csv");
  });

  document.getElementById("csv-input").value = SAMPLE_CSV;
  render();
})();
