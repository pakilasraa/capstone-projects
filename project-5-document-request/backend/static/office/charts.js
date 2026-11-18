(function () {
  const node = document.getElementById("chart-data");
  if (!node || typeof ApexCharts === "undefined") {
    return;
  }
  const data = JSON.parse(node.textContent);
  const navy = "#142D4E";
  const colors = ["#2563EB", "#D97706", "#3B6EA8", "#142D4E", "#15803D", "#DC2626"];

  function mount(id, options) {
    const target = document.querySelector(id);
    if (!target) {
      return;
    }
    const chart = new ApexCharts(target, options);
    chart.render();
  }

  if (data.status_counts && data.status_counts.some(function (value) { return value > 0; })) {
    mount("#status-chart", {
      chart: { type: "donut", height: 300, fontFamily: "Roboto, sans-serif" },
      series: data.status_counts,
      labels: data.status_labels,
      colors: colors,
      legend: { position: "bottom" },
      dataLabels: { enabled: false },
      stroke: { width: 0 },
    });
  }

  mount("#trend-chart", {
    chart: { type: "area", height: 300, toolbar: { show: false }, fontFamily: "Roboto, sans-serif" },
    series: [{ name: "Requests", data: data.month_counts.length ? data.month_counts : [0] }],
    xaxis: { categories: data.month_labels.length ? data.month_labels : ["No requests yet"] },
    colors: [navy],
    stroke: { curve: "smooth", width: 2 },
    fill: { type: "solid", opacity: 0.12 },
    dataLabels: { enabled: false },
  });
})();
