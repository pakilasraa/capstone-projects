(function () {
  const node = document.getElementById("chart-data");
  if (!node || typeof ApexCharts === "undefined") {
    return;
  }

  const data = JSON.parse(node.textContent);
  const navy = "#102A43";
  const royal = "#3B82C4";
  const teal = "#269C91";
  // Order matches DocumentRequest.Status.choices from the API.
  const statusColors = {
    Submitted: "#3B82C4",
    "Under Verification": "#D9A441",
    "For Processing": "#269C91",
    "Ready for Release": "#1D4E89",
    Released: "#238B65",
    Rejected: "#D9534F",
  };
  const fallbackPalette = ["#3B82C4", "#D9A441", "#269C91", "#1D4E89", "#238B65", "#D9534F"];

  function paletteFor(labels) {
    return (labels || []).map(function (label, index) {
      return statusColors[label] || fallbackPalette[index % fallbackPalette.length];
    });
  }

  function mount(id, options) {
    const target = document.querySelector(id);
    if (!target) {
      return;
    }
    const chart = new ApexCharts(target, options);
    chart.render();
    return chart;
  }

  function buildStatusLegend(labels, counts, palette) {
    const legend = document.getElementById("status-legend");
    if (!legend) {
      return;
    }
    legend.innerHTML = "";
    labels.forEach(function (label, index) {
      const count = counts[index] || 0;
      if (!count) {
        return;
      }
      const item = document.createElement("li");
      item.innerHTML =
        '<span class="swatch" style="background:' +
        palette[index % palette.length] +
        '"></span><span>' +
        label +
        '</span><span class="count">' +
        count +
        "</span>";
      legend.appendChild(item);
    });
  }

  if (data.status_counts && data.status_counts.some(function (value) {
    return value > 0;
  })) {
    const allLabels = data.status_labels || [];
    const allCounts = data.status_counts || [];
    const allColors = paletteFor(allLabels);
    const active = [];
    allLabels.forEach(function (label, index) {
      const count = allCounts[index] || 0;
      if (count > 0) {
        active.push({
          label: label,
          count: count,
          color: allColors[index],
        });
      }
    });
    const labels = active.map(function (row) {
      return row.label;
    });
    const counts = active.map(function (row) {
      return row.count;
    });
    const colors = active.map(function (row) {
      return row.color;
    });
    buildStatusLegend(allLabels, allCounts, allColors);
    mount("#status-chart", {
      chart: {
        type: "donut",
        height: 236,
        fontFamily: "Plus Jakarta Sans, Segoe UI, sans-serif",
        animations: { enabled: false },
      },
      series: counts,
      labels: labels,
      colors: colors,
      legend: { show: false },
      dataLabels: { enabled: false },
      stroke: { width: 2, colors: ["#ffffff"] },
      plotOptions: {
        pie: {
          donut: {
            size: "70%",
            labels: {
              show: true,
              name: { show: false },
              value: {
                show: true,
                fontSize: "1.4rem",
                fontWeight: 800,
                color: navy,
                formatter: function (val) {
                  return val;
                },
              },
              total: {
                show: true,
                label: "Total",
                fontSize: "0.72rem",
                fontWeight: 600,
                color: "#64748B",
                formatter: function (w) {
                  return w.globals.seriesTotals.reduce(function (a, b) {
                    return a + b;
                  }, 0);
                },
              },
            },
          },
        },
      },
      tooltip: {
        y: {
          formatter: function (value) {
            return value + " request" + (value === 1 ? "" : "s");
          },
        },
      },
    });
  }

  const trendTarget = document.querySelector("#trend-chart");
  const trendEmpty = document.getElementById("trend-empty");
  const hasTrend = data.month_labels && data.month_labels.length > 0;

  if (!hasTrend) {
    if (trendTarget) {
      trendTarget.hidden = true;
    }
    if (trendEmpty) {
      trendEmpty.hidden = false;
    }
    return;
  }

  mount("#trend-chart", {
    chart: {
      type: "area",
      height: 260,
      toolbar: { show: false },
      fontFamily: "Plus Jakarta Sans, Segoe UI, sans-serif",
      zoom: { enabled: false },
      animations: { enabled: false },
    },
    series: [{ name: "Requests", data: data.month_counts }],
    xaxis: {
      categories: data.month_labels,
      labels: {
        style: { colors: "#64748B", fontSize: "11px", fontWeight: 600 },
      },
      axisBorder: { show: false },
      axisTicks: { show: false },
      title: {
        text: "Month",
        style: { color: "#64748B", fontSize: "11px", fontWeight: 600 },
      },
    },
    yaxis: {
      min: 0,
      forceNiceScale: true,
      labels: {
        style: { colors: "#64748B", fontSize: "11px", fontWeight: 600 },
        formatter: function (value) {
          return Math.round(value);
        },
      },
      title: {
        text: "Requests",
        style: { color: "#64748B", fontSize: "11px", fontWeight: 600 },
      },
    },
    colors: [teal],
    stroke: {
      curve: "smooth",
      width: 3,
      colors: [navy],
    },
    fill: {
      type: "gradient",
      gradient: {
        shadeIntensity: 1,
        type: "vertical",
        gradientToColors: [royal],
        inverseColors: false,
        opacityFrom: 0.32,
        opacityTo: 0.04,
        stops: [0, 85, 100],
      },
    },
    dataLabels: { enabled: false },
    grid: {
      borderColor: "#E2E8F0",
      strokeDashArray: 4,
      padding: { left: 10, right: 10 },
    },
    markers: {
      size: data.month_counts.length === 1 ? 5 : 3.5,
      colors: [navy],
      strokeWidth: 2,
      strokeColors: "#ffffff",
      hover: { size: 6 },
    },
    tooltip: {
      theme: "light",
      y: {
        formatter: function (value) {
          return value + " request" + (value === 1 ? "" : "s");
        },
      },
    },
  });
})();
