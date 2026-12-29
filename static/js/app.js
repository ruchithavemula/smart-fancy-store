document.querySelectorAll("form[data-confirm]").forEach(f =>
  f.addEventListener("submit", e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
document.getElementById("print")?.addEventListener("click", () => window.print());
const sale = document.getElementById("sale");
if (sale) {
  const total = () => {
    let sum = 0;
    sale.querySelectorAll(".line").forEach(l => {
      const option = l.querySelector("select").selectedOptions[0];
      sum += (option ? +option.dataset.price : 0) * +l.querySelector("input").value;
    });
    document.getElementById("total").textContent = sum.toFixed(2);
  };
  document.getElementById("add").onclick = () => {
    const rows = document.getElementById("rows");
    rows.append(rows.firstElementChild.cloneNode(true));
    total();
  };
  sale.addEventListener("input", total);
  total();
}
const chart = document.getElementById("chart");
if (chart && window.Chart) {
  const data = JSON.parse(chart.dataset.months);
  new Chart(chart, { type: "bar", data: { labels: Object.keys(data),
    datasets: [{ label: "Sales (₹)", data: Object.values(data), backgroundColor: "#7c4dbe" }] } });
}
