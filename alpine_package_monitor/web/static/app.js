// Alpine Package Monitor - Frontend JavaScript

const API_BASE = '/api';
let currentResults = {};
let activeFilters = new Set(['upgrade', 'uptodate', 'downgrade', 'no-version', 'invalid']);

document.addEventListener('DOMContentLoaded', () => {
    setupFilterToggles();
    updateLastRunDisplay();
});

function setupFilterToggles() {
    const filterMap = {
        'filter-upgrade': 'upgrade',
        'filter-uptodate': 'uptodate',
        'filter-downgrade': 'downgrade',
        'filter-no-version': 'no-version',
        'filter-invalid': 'invalid'
    };

    Object.entries(filterMap).forEach(([id, category]) => {
        const checkbox = document.getElementById(id);
        if (checkbox) {
            checkbox.addEventListener('change', () => {
                if (checkbox.checked) {
                    activeFilters.add(category);
                } else {
                    activeFilters.delete(category);
                }
                renderResults();
            });
        }
    });
}

async function runCheck(dryRun = false) {
    const btn = dryRun ? document.getElementById('btn-dry-run') : document.getElementById('btn-run');
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Running...';

    try {
        const response = await fetch(`${API_BASE}/run`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ dry_run: dryRun, format: 'json' })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Request failed');
        }

        currentResults = data;
        updateSummary(data);
        renderResults();
        updateLastRunDisplay();

        showToast(dryRun ? 'Dry run completed' : 'Check completed', 'success');
    } catch (error) {
        showToast('Error: ' + error.message, 'danger');
        console.error(error);
    } finally {
        btn.disabled = false;
        btn.innerHTML = originalText;
    }
}

function updateSummary(results) {
    const categories = ['upgrade', 'uptodate', 'downgrade', 'no-version', 'invalid'];
    let total = 0;

    categories.forEach(cat => {
        const count = results[cat]?.length || 0;
        total += count;
        const el = document.getElementById(`count-${cat.replace('-', '')}`);
        if (el) el.textContent = count;
    });

    document.getElementById('count-total').textContent = total;
}

function renderResults() {
    const tbody = document.getElementById('results-body');
    if (!tbody) return;

    if (!currentResults || Object.keys(currentResults).length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" class="text-center text-muted">No results yet</td></tr>';
        return;
    }

    const categoryLabels = {
        'upgrade': { label: 'Upgrade', class: 'category-upgrade' },
        'uptodate': { label: 'Up to Date', class: 'category-uptodate' },
        'downgrade': { label: 'Downgrade', class: 'category-downgrade' },
        'no-version': { label: 'No Version', class: 'category-no-version' },
        'invalid': { label: 'Invalid', class: 'category-invalid' }
    };

    let html = '';
    let hasVisible = false;

    Object.entries(categoryLabels).forEach(([cat, info]) => {
        if (!activeFilters.has(cat)) return;

        const items = currentResults[cat] || [];
        if (!items.length) return;

        hasVisible = true;
        items.forEach(message => {
            // Parse message to extract package name if possible
            const pkgMatch = message.match(/(?:for|available for)\s+(\S+)/);
            const pkgName = pkgMatch ? pkgMatch[1] : '-';

            html += `
                <tr>
                    <td><span class="category-badge ${info.class}">${info.label}</span></td>
                    <td><strong>${pkgName}</strong></td>
                    <td>${escapeHtml(message)}</td>
                </tr>
            `;
        });
    });

    if (!hasVisible) {
        html = '<tr><td colspan="3" class="text-center text-muted">No results match current filters</td></tr>';
    }

    tbody.innerHTML = html;
}

function updateLastRunDisplay() {
    const el = document.getElementById('last-run');
    if (el) {
        el.textContent = 'Last run: ' + new Date().toLocaleString();
    }
}

function exportJSON() {
    if (!currentResults || Object.keys(currentResults).length === 0) {
        showToast('No data to export', 'warning');
        return;
    }

    const blob = new Blob([JSON.stringify(currentResults, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `apm-results-${Date.now()}.json`);
    showToast('JSON exported', 'success');
}

function exportCSV() {
    if (!currentResults || Object.keys(currentResults).length === 0) {
        showToast('No data to export', 'warning');
        return;
    }

    let csv = 'Category,Message\n';
    Object.entries(currentResults).forEach(([cat, messages]) => {
        messages.forEach(msg => {
            csv += `"${cat}","${msg.replace(/"/g, '""')}"\n`;
        });
    });

    const blob = new Blob([csv], { type: 'text/csv' });
    downloadBlob(blob, `apm-results-${Date.now()}.csv`);
    showToast('CSV exported', 'success');
}

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function showToast(message, type = 'info') {
    const toastContainer = getOrCreateToastContainer();
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${escapeHtml(message)}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    toastContainer.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
    bsToast.show();
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
}

function getOrCreateToastContainer() {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(container);
    }
    return container;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}