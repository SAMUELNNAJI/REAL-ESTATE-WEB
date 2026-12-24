(() => {
  const body = document.body;
  const themeToggle = document.querySelector('#theme-toggle');
  const setTheme = theme => {
    body.dataset.theme = theme;
    if (themeToggle) {
      const nextMode = theme === 'dark' ? 'light' : 'dark';
      themeToggle.setAttribute('aria-label', `Switch to ${nextMode} mode`);
      themeToggle.title = `Switch to ${nextMode} mode`;
    }
  };
  setTheme(localStorage.getItem('norvel-admin-theme') || 'light');
  themeToggle?.addEventListener('click', () => {
    const nextTheme = body.dataset.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('norvel-admin-theme', nextTheme);
    setTheme(nextTheme);
    drawChart();
  });

  const sidebarToggle = document.querySelector('[data-sidebar-toggle]');
  const sidebarClose = document.querySelector('[data-sidebar-close]');
  const closeSidebar = () => {
    body.classList.remove('sidebar-open');
    sidebarToggle?.setAttribute('aria-expanded', 'false');
  };
  sidebarToggle?.addEventListener('click', () => {
    const isOpen = body.classList.toggle('sidebar-open');
    sidebarToggle.setAttribute('aria-expanded', String(isOpen));
  });
  sidebarClose?.addEventListener('click', closeSidebar);
  document.querySelectorAll('.side-link').forEach(link => link.addEventListener('click', closeSidebar));

  const searchInput = document.querySelector('#property-search');
  const statusFilter = document.querySelector('#status-filter');
  const propertyRows = [...document.querySelectorAll('#listing-rows tr[data-status]')];
  const noResults = document.querySelector('#no-results');
  const updateRows = () => {
    if (!searchInput || !statusFilter) return;
    const query = searchInput.value.trim().toLocaleLowerCase();
    const status = statusFilter.value;
    let visibleCount = 0;
    propertyRows.forEach(row => {
      const visible = (status === 'all' || row.dataset.status === status)
        && row.dataset.search.includes(query);
      row.hidden = !visible;
      if (visible) visibleCount += 1;
    });
    if (noResults) noResults.hidden = propertyRows.length === 0 || visibleCount > 0;
  };
  searchInput?.addEventListener('input', updateRows);
  statusFilter?.addEventListener('change', updateRows);

  document.querySelector('#export-listings')?.addEventListener('click', () => {
    const visibleRows = propertyRows.filter(row => !row.hidden);
    if (visibleRows.length === 0) return;
    const csvValue = value => {
      const safeValue = /^[=+\-@]/.test(value) ? `'${value}` : value;
      return `"${safeValue.replaceAll('"', '""')}"`;
    };
    const lines = [
      ['Property', 'Location', 'Type', 'Price', 'Status'].map(csvValue).join(','),
      ...visibleRows.map(row => [
        row.dataset.title, row.dataset.location, row.dataset.type, row.dataset.price, row.dataset.statusLabel,
      ].map(csvValue).join(',')),
    ];
    const csv = new Blob(['\uFEFF', lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const downloadUrl = URL.createObjectURL(csv);
    const download = document.createElement('a');
    download.href = downloadUrl;
    download.download = 'norvel-properties.csv';
    download.click();
    window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 0);
  });

  const chartCanvas = document.querySelector('#listing-chart');
  const chartContext = chartCanvas?.getContext('2d');
  const chartDataElement = document.querySelector('#listing-activity-data');
  const chartData = chartDataElement ? JSON.parse(chartDataElement.textContent) : [];
  const chartPeriod = document.querySelector('#chart-period');
  const chartRange = document.querySelector('#chart-range');
  const statusBars = [...document.querySelectorAll('.status-track span[data-count]')];
  const statusTotal = statusBars.reduce((total, bar) => total + Number(bar.dataset.count), 0);
  statusBars.forEach(bar => {
    bar.style.width = `${statusTotal ? Number(bar.dataset.count) / statusTotal * 100 : 0}%`;
  });

  function drawChart() {
    if (!chartCanvas || !chartContext || !chartPeriod || !chartRange) return;
    const bounds = chartCanvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    const width = Math.max(bounds.width, 1);
    const height = Math.max(bounds.height, 1);
    chartCanvas.width = Math.round(width * ratio);
    chartCanvas.height = Math.round(height * ratio);
    chartContext.setTransform(ratio, 0, 0, ratio, 0, 0);
    chartContext.clearRect(0, 0, width, height);

    const period = Number(chartPeriod.value);
    const data = chartData.slice(-period);
    const darkMode = body.dataset.theme === 'dark';
    const gridColor = darkMode ? '#3b322d' : '#efe7e0';
    const labelColor = darkMode ? '#c2b5ac' : '#6b5e57';
    const accent = darkMode ? '#ff9155' : '#ef6c2f';
    const padding = { top: 14, right: 10, bottom: 32, left: 38 };
    const plotWidth = width - padding.left - padding.right;
    const plotHeight = height - padding.top - padding.bottom;
    const maxValue = Math.max(4, ...data.map(item => item.count));
    const step = Math.max(1, Math.ceil(maxValue / 4));
    const chartMax = step * 4;

    chartContext.font = '600 12px "DM Sans", sans-serif';
    chartContext.textBaseline = 'middle';
    for (let tick = 0; tick <= 4; tick += 1) {
      const y = padding.top + plotHeight - plotHeight * tick / 4;
      chartContext.beginPath();
      chartContext.strokeStyle = gridColor;
      chartContext.lineWidth = 1;
      chartContext.moveTo(padding.left, y);
      chartContext.lineTo(width - padding.right, y);
      chartContext.stroke();
      chartContext.fillStyle = labelColor;
      chartContext.textAlign = 'right';
      chartContext.fillText(String(step * tick), padding.left - 8, y);
    }

    const slot = plotWidth / Math.max(data.length, 1);
    const barWidth = Math.min(25, slot * .5);
    data.forEach((item, index) => {
      const x = padding.left + slot * index + (slot - barWidth) / 2;
      const barHeight = Math.max(item.count ? 3 : 0, plotHeight * item.count / chartMax);
      const y = padding.top + plotHeight - barHeight;
      const gradient = chartContext.createLinearGradient(0, y, 0, padding.top + plotHeight);
      gradient.addColorStop(0, accent);
      gradient.addColorStop(1, darkMode ? 'rgba(255,145,85,.25)' : 'rgba(239,108,47,.12)');
      chartContext.fillStyle = gradient;
      chartContext.beginPath();
      chartContext.roundRect(x, y, barWidth, barHeight, [5, 5, 0, 0]);
      chartContext.fill();
      chartContext.fillStyle = labelColor;
      chartContext.textAlign = 'center';
      chartContext.fillText(item.label, x + barWidth / 2, height - 11);
    });
    const periodLabel = `Last ${period} months`;
    chartRange.textContent = periodLabel;
    chartCanvas.setAttribute('aria-label', `New property listings, ${periodLabel}: ${data.map(item => `${item.label} ${item.count}`).join(', ')}`);
  }
  chartPeriod?.addEventListener('change', drawChart);
  window.addEventListener('resize', drawChart);
  drawChart();

  document.addEventListener('keydown', event => {
    if (event.key === '/' && searchInput && document.activeElement !== searchInput) {
      event.preventDefault();
      searchInput.focus();
    }
  });

  // ── Password show/hide toggles ──────────────────────────────────
  document.querySelectorAll('[data-pwd-toggle]').forEach(btn => {
    const inputId = btn.dataset.pwdToggle;
    const input = inputId ? document.getElementById(inputId) : btn.closest('.pwd-control')?.querySelector('input');
    if (!input) return;
    btn.addEventListener('click', () => {
      const isShowing = input.type === 'text';
      input.type = isShowing ? 'password' : 'text';
      btn.setAttribute('aria-pressed', String(!isShowing));
      btn.setAttribute('aria-label', isShowing ? 'Show password' : 'Hide password');
    });
  });
})();
