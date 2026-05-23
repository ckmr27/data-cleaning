const fileInput = document.getElementById('fileInput');
const exportCsvBtn = document.getElementById('exportCsvBtn');
const recordCountEl = document.getElementById('recordCount');
const duplicateCountEl = document.getElementById('duplicateCount');
const missingCountEl = document.getElementById('missingCount');
const issueCountEl = document.getElementById('issueCount');
const outputTable = document.getElementById('outputTable');

let currentHeaders = [];
let currentDataset = '';

fileInput.addEventListener('change', async (event) => {
  const file = event.target.files[0];
  if (!file) return;

  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch('/api/upload', {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    alert(error.error || 'Upload failed');
    return;
  }

  const payload = await response.json();
  currentHeaders = payload.headers;
  currentDataset = payload.datasetName;

  renderTable(currentHeaders, payload.sampleRows);
  updateSummary(payload.metrics);
  exportCsvBtn.disabled = false;
});

exportCsvBtn.addEventListener('click', async () => {
  if (!currentDataset) return;

  const response = await fetch(`/api/download?dataset=${encodeURIComponent(currentDataset)}`);
  if (!response.ok) {
    const error = await response.json();
    alert(error.error || 'Download failed');
    return;
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'cleaned_data.csv';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
});

function renderTable(headers, rows) {
  const thead = outputTable.querySelector('thead');
  const tbody = outputTable.querySelector('tbody');
  thead.innerHTML = '';
  tbody.innerHTML = '';

  const headerRow = document.createElement('tr');
  headers.forEach((header) => {
    const th = document.createElement('th');
    th.textContent = header;
    headerRow.appendChild(th);
  });
  thead.appendChild(headerRow);

  rows.forEach((row) => {
    const tr = document.createElement('tr');
    headers.forEach((header) => {
      const td = document.createElement('td');
      td.textContent = row[header] ?? '';
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
}

function updateSummary(metrics) {
  recordCountEl.textContent = metrics.totalRecords;
  duplicateCountEl.textContent = metrics.duplicateCount;
  missingCountEl.textContent = metrics.missingCount;
  issueCountEl.textContent = metrics.issueCount;
}
