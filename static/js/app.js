/**
 * SMPS Test Plan Generator - Client-side SPA
 * Handles navigation, upload, builder drag-drop, spec editing, export, history.
 */

// ── Global State ───────────────────────────────────────────────────
let T = {};          // translations
let parsedData = null;   // { product_info, output_channels, test_items }
let builderState = null; // { FT1: {items:[]}, FT2: {items:[]}, OQC: {items:[]} }
let activeProcess = 'FT1';
let selectedItemIdx = -1;

// ── Init ───────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadLanguage();
    showPage('upload');
});

// ── Navigation ─────────────────────────────────────────────────────
function showPage(name) {
    document.querySelectorAll('.page-section').forEach(p => p.classList.remove('active'));
    const el = document.getElementById('page-' + name);
    if (el) el.classList.add('active');

    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const nav = document.querySelector(`.nav-item[data-page="${name}"]`);
    if (nav) nav.classList.add('active');

    // Refresh page data
    if (name === 'builder' && parsedData) refreshBuilder();
    if (name === 'output' && parsedData && builderState) refreshOutput();
    if (name === 'history') refreshHistory();
}

// ── Language ───────────────────────────────────────────────────────
function loadLanguage() {
    fetch('/api/lang').then(r => r.json()).then(data => {
        T = data.translations;
        document.getElementById('langSelect').value = data.lang;
        applyTranslations();
    });
}

function changeLanguage(lang) {
    fetch('/api/lang', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({lang})
    }).then(r => r.json()).then(data => {
        T = data.translations;
        applyTranslations();
    });
}

function applyTranslations() {
    document.querySelectorAll('[data-t]').forEach(el => {
        const key = el.getAttribute('data-t');
        if (T[key]) el.textContent = T[key];
    });
}

function t(key) { return T[key] || key; }

// ── Upload ─────────────────────────────────────────────────────────
function initUpload() {
    const area = document.getElementById('uploadArea');
    const input = document.getElementById('fileInput');

    area.addEventListener('dragover', e => { e.preventDefault(); area.classList.add('dragover'); });
    area.addEventListener('dragleave', () => area.classList.remove('dragover'));
    area.addEventListener('drop', e => {
        e.preventDefault();
        area.classList.remove('dragover');
        if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
    });
    input.addEventListener('change', () => {
        if (input.files.length) uploadFile(input.files[0]);
    });
}

function uploadFile(file) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        showToast('PDF files only', 'error');
        return;
    }

    showSpinner();

    // Show progress text in upload area
    const area = document.getElementById('uploadArea');
    if (area) {
        area.innerHTML =
            '<div style="text-align:center;padding:30px;">' +
            '<div class="spinner" style="margin:0 auto 16px;"></div>' +
            '<p style="font-weight:600;margin:0 0 4px;">📄 ' + esc(file.name) + '</p>' +
            '<p style="color:#64748b;margin:0;" id="uploadProgress">PDF 파싱 중... (대용량 문서는 30~60초 소요)</p>' +
            '</div>';
    }

    const form = new FormData();
    form.append('file', file);

    fetch('/api/upload', { method: 'POST', body: form })
        .then(r => r.json())
        .then(data => {
            hideSpinner();
            if (data.error) { showToast(data.error, 'error'); return; }

            parsedData = data;
            builderState = null;

            // Show upload success
            const area = document.getElementById('uploadArea');
            const sizeMB = (file.size / 1024 / 1024).toFixed(1);
            area.outerHTML =
                '<div class="upload-success">' +
                '<span style="font-size:24px;">📄</span>' +
                '<div><span class="file-name">' + esc(file.name) + '</span>' +
                '<div class="file-size">' + sizeMB + 'MB - Uploaded successfully</div></div>' +
                '<span class="check">✓</span></div>';

            renderParseResult(data);
            showToast(t('parsing_success') + ' - ' + data.item_count + ' ' + t('items_extracted'), 'success');
        })
        .catch(err => { hideSpinner(); showToast('Upload failed: ' + err, 'error'); });
}

function renderParseResult(data) {
    const el = document.getElementById('parseResult');
    el.classList.remove('hidden');

    // Status bar
    document.getElementById('statusText').textContent =
        t('parsing_success') + ' - ' + data.item_count + ' ' + t('items_extracted');

    // Product info
    renderProductInfo(data.product_info, data.output_channels);

    // Channel specs
    renderChannelSpecs(data.output_channels);

    // Test items table
    renderTestItems(data.test_items);
}

function renderProductInfo(info, channels) {
    const chNames = channels.map(c => c.name).join(', ') || 'N/A';
    const grid = document.getElementById('productInfoGrid');
    grid.innerHTML =
        '<div class="model-info-grid">' +
        infoItem(t('model_name'), info.model_name) +
        infoItem(t('part_number'), info.part_number) +
        infoItem(t('product_type'), info.product_type) +
        infoItem(t('revision'), info.revision) +
        '</div>' +
        '<div class="model-info-grid mt-4">' +
        infoItem(t('input_voltage'), info.input_voltage) +
        infoItem(t('output_channels'), chNames) +
        infoItem(t('applied_to'), info.applied_to) +
        infoItem(t('maker'), info.maker || 'Powernet') +
        '</div>';
}

function infoItem(label, value) {
    return '<div class="info-item"><div class="label">' + esc(label || '') +
        '</div><div class="value">' + esc(value || 'N/A') + '</div></div>';
}

function renderChannelSpecs(channels) {
    const tbody = document.getElementById('channelSpecBody');
    tbody.innerHTML = channels.map(ch =>
        '<tr>' +
        '<td><strong>' + esc(ch.name) + '</strong></td>' +
        '<td>' + esc(ch.voltage_typ) + '</td>' +
        '<td class="spec-value">' + esc(ch.voltage_min) + '</td>' +
        '<td class="spec-value">' + esc(ch.voltage_max) + '</td>' +
        '<td class="spec-value">' + esc(ch.current_min) + '</td>' +
        '<td class="spec-value">' + esc(ch.current_typ) + '</td>' +
        '<td class="spec-value">' + esc(ch.current_max) + '</td>' +
        '<td class="spec-value">' + esc(ch.current_peak) + '</td>' +
        '</tr>'
    ).join('');
}

function renderTestItems(items) {
    const catBadge = { voltage: ['Voltage','badge-voltage'], current: ['Current','badge-current'],
        power: ['Power','badge-power'], safety: ['Safety','badge-protect'] };
    const tbody = document.getElementById('testItemsBody');
    tbody.innerHTML = items.map((item, i) => {
        const [bLabel, bClass] = catBadge[item.category] || [item.category, 'badge-voltage'];
        const specStr = buildSpecStr(item.specs);
        return '<tr>' +
            '<td>' + (i+1) + '</td>' +
            '<td><strong>' + esc(item.name) + '</strong></td>' +
            '<td><span class="badge ' + bClass + '">' + bLabel + '</span></td>' +
            '<td style="white-space:pre-line;">' + esc(item.input_condition) + '</td>' +
            '<td>' + formatLoad(item.output_load) + '</td>' +
            '<td class="spec-value">' + esc(specStr) + '</td>' +
            '<td class="text-sm" style="white-space:pre-line;">' + esc(item.remarks || '') + '</td></tr>';
    }).join('');

    document.getElementById('itemCount').textContent = items.length;
}

function formatLoad(load) {
    if (!load) return '-';
    if (typeof load === 'string') return esc(load);
    // dict: {A13V: "3.59A", Vamp: "0.28A", ...}
    return Object.entries(load).map(([ch, v]) => esc(ch) + ': ' + esc(v)).join('<br>');
}

function buildSpecStr(specs) {
    if (!specs) return '-';
    const parts = [];
    for (const [ch, s] of Object.entries(specs)) {
        if (ch === '_global') {
            if (s.value) parts.push(String(s.value));
            else if (s.min || s.max) parts.push((s.min||'') + '~' + (s.max||'') + (s.unit||''));
        } else if (ch === '_measure') {
            if (s.value) parts.push(s.name + ': ' + s.value + (s.unit||''));
            else if (s.min != null || s.max != null) parts.push(s.name + ': ' + (s.min||'') + '~' + (s.max||'') + (s.unit||''));
        } else {
            parts.push(ch + ': ' + (s.min||'') + '~' + (s.max||'') + (s.unit||''));
        }
    }
    return parts.join(' / ') || '-';
}

// ── Builder ────────────────────────────────────────────────────────
function refreshBuilder() {
    fetch('/api/builder/state').then(r => r.json()).then(data => {
        if (data.error) return;
        builderState = data.builder;
        parsedData = { product_info: data.product_info, output_channels: data.output_channels, test_items: data.items };

        // Breadcrumb
        document.getElementById('builderBreadcrumb').textContent =
            'Home > ' + t('nav_builder') + ' > ' + (data.product_info.model_name || '') + ' (' + (data.product_info.revision || '') + ')';

        renderPool(data.items);
        showBuilderTab(activeProcess);
    });
}

function renderPool(items) {
    const catBadge = { voltage: ['V','badge-voltage'], current: ['I','badge-current'],
        power: ['P','badge-power'], safety: ['S','badge-protect'] };
    const container = document.getElementById('itemPoolList');

    // Group by category
    const groups = {};
    items.forEach(item => {
        const cat = item.category || 'other';
        if (!groups[cat]) groups[cat] = [];
        groups[cat].push(item);
    });

    let html = '';
    for (const [cat, catItems] of Object.entries(groups)) {
        const [bShort, bClass] = catBadge[cat] || ['?', 'badge-voltage'];
        catItems.forEach(item => {
            const inProc = isItemInProcess(item.id, activeProcess);
            html +=
                '<div class="draggable-item' + (inProc ? ' in-process' : '') + '" ' +
                'draggable="true" data-item-id="' + item.id + '" ' +
                'ondragstart="onPoolDragStart(event, \'' + item.id + '\')">' +
                '<span class="grip">☰</span>' +
                '<span class="item-name">' + esc(item.name) + '</span>' +
                '<span class="badge ' + bClass + '">' + bShort + '</span>' +
                '<span class="copy-icon">📋</span></div>';
        });
    }
    container.innerHTML = html;
}

function isItemInProcess(itemId, proc) {
    if (!builderState || !builderState[proc]) return false;
    return builderState[proc].items.some(e => e.item_id === itemId);
}

function showBuilderTab(proc) {
    activeProcess = proc;
    document.querySelectorAll('.builder-tab-btn').forEach(b => b.classList.remove('active'));
    const btn = document.querySelector('.builder-tab-btn[data-proc="' + proc + '"]');
    if (btn) btn.classList.add('active');

    renderProcessZone(proc);
    if (parsedData) renderPool(parsedData.test_items);
}

function renderProcessZone(proc) {
    const zone = document.getElementById('processZone');
    const items = (builderState && builderState[proc]) ? builderState[proc].items : [];
    const itemMap = {};
    if (parsedData) parsedData.test_items.forEach(it => itemMap[it.id] = it);

    const labels = { FT1: ['FT#1', 'zone-ft1'], FT2: ['FT#2', 'zone-ft2'], OQC: ['OQC', 'zone-oqc'] };
    const [label, zoneClass] = labels[proc] || [proc, 'zone-ft1'];

    let html = '<div class="process-zone ' + zoneClass + '">' +
        '<h3><span class="zone-badge">' + label + '</span>' +
        t(proc === 'FT1' ? 'ft1_full' : proc === 'FT2' ? 'ft2_full' : 'oqc_full') +
        '<span class="text-muted text-sm" style="margin-left:8px;">(' + items.length + ' ' + t('items') + ')</span></h3>';

    html += '<div class="drop-area" id="dropArea" ondragover="onDropOver(event)" ondragleave="onDropLeave(event)" ondrop="onDrop(event)">';

    if (items.length === 0) {
        html += '<div class="empty-hint" style="padding:20px;text-align:center;color:#94a3b8;">' + t('pool_hint') + '</div>';
    } else {
        items.forEach((entry, idx) => {
            const item = itemMap[entry.item_id] || { name: entry.item_id };
            const sel = idx === selectedItemIdx ? ' selected' : '';
            html +=
                '<div class="dropped-item' + sel + '" data-idx="' + idx + '" ' +
                'draggable="true" ondragstart="onItemDragStart(event,' + idx + ')" ' +
                'ondragover="onItemDragOver(event,' + idx + ')" ondrop="onItemDrop(event,' + idx + ')" ' +
                'onclick="selectItem(' + idx + ')">' +
                '<span class="order-num">' + (idx+1) + '</span>' +
                '<span class="grip">☰</span>' +
                '<span class="item-label">' + esc(item.name) + '</span>' +
                '<span class="edit-icon" onclick="event.stopPropagation();selectItem(' + idx + ')">✏️</span>' +
                '<span class="remove-btn" onclick="event.stopPropagation();removeItem(' + idx + ')">×</span>' +
                '</div>';

            // Spec edit panel if selected
            if (idx === selectedItemIdx) {
                html += renderSpecEditPanel(idx, item, entry);
            }
        });
    }

    html += '</div></div>';
    zone.innerHTML = html;

    // Update tab counts
    ['FT1','FT2','OQC'].forEach(p => {
        const cnt = builderState && builderState[p] ? builderState[p].items.length : 0;
        const cntEl = document.getElementById('count-' + p);
        if (cntEl) cntEl.textContent = '(' + cnt + ')';
    });
}

function renderSpecEditPanel(idx, item, entry) {
    const specs = item.specs || {};
    const overrides = entry.spec_overrides || {};
    let html = '<div class="spec-edit-panel"><h4>✏️ Edit Spec: ' + esc(item.name) + '</h4>';
    html += '<div class="spec-edit-grid">';

    if (specs._global) {
        const g = specs._global;
        const o = overrides._global || {};
        html += specField('Value', o.value || g.value || '', 'override_' + idx + '__global_value');
        html += specField('MIN', o.min ?? g.min ?? '', 'override_' + idx + '__global_min');
        html += specField('MAX', o.max ?? g.max ?? '', 'override_' + idx + '__global_max');
    }

    for (const [ch, s] of Object.entries(specs)) {
        if (ch === '_global') continue;
        const o = overrides[ch] || {};
        html += specField(ch + ' MIN', o.min ?? s.min ?? '', 'override_' + idx + '_' + ch + '_min');
        html += specField(ch + ' MAX', o.max ?? s.max ?? '', 'override_' + idx + '_' + ch + '_max');
        html += specField(ch + ' Unit', s.unit || '', 'override_' + idx + '_' + ch + '_unit', true);
    }

    html += '</div>';
    html += '<div class="spec-edit-actions">' +
        '<button class="btn btn-secondary btn-sm" onclick="resetSpec(' + idx + ')">Reset</button>' +
        '<button class="btn btn-primary btn-sm" onclick="applySpec(' + idx + ')">Apply</button>' +
        '</div></div>';
    return html;
}

function specField(label, value, id, disabled) {
    return '<div class="spec-field"><label>' + esc(label) + '</label>' +
        '<input type="text" id="' + id + '" value="' + esc(String(value)) + '"' +
        (disabled ? ' disabled style="background:#f1f5f9;"' : '') + '></div>';
}

function selectItem(idx) {
    selectedItemIdx = selectedItemIdx === idx ? -1 : idx;
    renderProcessZone(activeProcess);
}

// ── Drag & Drop (Pool → Zone) ──────────────────────────────────────
let dragItemId = null;
let dragFromIdx = -1;

function onPoolDragStart(e, itemId) {
    dragItemId = itemId;
    dragFromIdx = -1;
    e.dataTransfer.effectAllowed = 'copy';
    e.target.classList.add('dragging');
    setTimeout(() => e.target.classList.remove('dragging'), 200);
}

function onItemDragStart(e, idx) {
    dragItemId = null;
    dragFromIdx = idx;
    e.dataTransfer.effectAllowed = 'move';
}

function onDropOver(e) { e.preventDefault(); e.currentTarget.classList.add('dragover'); }
function onDropLeave(e) { e.currentTarget.classList.remove('dragover'); }

function onDrop(e) {
    e.preventDefault();
    e.currentTarget.classList.remove('dragover');

    if (dragItemId) {
        // Add from pool
        fetch('/api/builder/add', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ process: activeProcess, item_id: dragItemId })
        }).then(r => r.json()).then(data => {
            if (data.ok) { builderState = data.builder; selectedItemIdx = -1; renderProcessZone(activeProcess); renderPool(parsedData.test_items); }
        });
    }
    dragItemId = null;
}

function onItemDragOver(e, idx) {
    e.preventDefault();
    document.querySelectorAll('.dropped-item').forEach(d => {
        d.classList.remove('drag-over-above', 'drag-over-below');
    });
    if (dragFromIdx >= 0 && dragFromIdx !== idx) {
        const el = e.currentTarget;
        if (dragFromIdx < idx) el.classList.add('drag-over-below');
        else el.classList.add('drag-over-above');
    }
}

function onItemDrop(e, toIdx) {
    e.preventDefault(); e.stopPropagation();
    if (dragFromIdx >= 0 && dragFromIdx !== toIdx) {
        // Reorder within zone
        fetch('/api/builder/move', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ process: activeProcess, from: dragFromIdx, to: toIdx })
        }).then(r => r.json()).then(data => {
            if (data.ok) { builderState = data.builder; selectedItemIdx = -1; renderProcessZone(activeProcess); }
        });
        dragFromIdx = -1;
    } else if (dragItemId) {
        // Add from pool (dropped on existing item)
        fetch('/api/builder/add', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ process: activeProcess, item_id: dragItemId })
        }).then(r => r.json()).then(data => {
            if (data.ok) { builderState = data.builder; selectedItemIdx = -1; renderProcessZone(activeProcess); renderPool(parsedData.test_items); }
        });
        dragItemId = null;
    }
}

function removeItem(idx) {
    fetch('/api/builder/remove', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ process: activeProcess, index: idx })
    }).then(r => r.json()).then(data => {
        if (data.ok) {
            builderState = data.builder;
            selectedItemIdx = -1;
            renderProcessZone(activeProcess);
            renderPool(parsedData.test_items);
        }
    });
}

function applySpec(idx) {
    const entry = builderState[activeProcess].items[idx];
    const item = parsedData.test_items.find(it => it.id === entry.item_id);
    const specs = item ? item.specs : {};
    const overrides = {};

    // Collect from inputs
    if (specs._global) {
        const val = document.getElementById('override_' + idx + '__global_value')?.value;
        const mn = document.getElementById('override_' + idx + '__global_min')?.value;
        const mx = document.getElementById('override_' + idx + '__global_max')?.value;
        const o = {};
        if (val) o.value = val;
        if (mn) o.min = isNaN(mn) ? mn : parseFloat(mn);
        if (mx) o.max = isNaN(mx) ? mx : parseFloat(mx);
        if (Object.keys(o).length) overrides._global = o;
    }

    for (const ch of Object.keys(specs)) {
        if (ch === '_global') continue;
        const mn = document.getElementById('override_' + idx + '_' + ch + '_min')?.value;
        const mx = document.getElementById('override_' + idx + '_' + ch + '_max')?.value;
        const o = {};
        if (mn) o.min = isNaN(mn) ? mn : parseFloat(mn);
        if (mx) o.max = isNaN(mx) ? mx : parseFloat(mx);
        if (Object.keys(o).length) overrides[ch] = o;
    }

    fetch('/api/builder/update-spec', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ process: activeProcess, index: idx, overrides })
    }).then(r => r.json()).then(data => {
        if (data.ok) {
            builderState[activeProcess].items[idx].spec_overrides = overrides;
            showToast('Spec updated', 'success');
        }
    });
}

function resetSpec(idx) {
    fetch('/api/builder/update-spec', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ process: activeProcess, index: idx, overrides: {} })
    }).then(r => r.json()).then(data => {
        if (data.ok) {
            builderState[activeProcess].items[idx].spec_overrides = {};
            renderProcessZone(activeProcess);
            showToast('Spec reset', 'success');
        }
    });
}

function resetBuilder() {
    fetch('/api/builder/reset', { method: 'POST' })
        .then(r => r.json()).then(data => {
            if (data.ok) { builderState = data.builder; selectedItemIdx = -1; showBuilderTab(activeProcess); showToast('Reset to default', 'success'); }
        });
}

function saveDraft() {
    fetch('/api/builder/save', { method: 'POST' })
        .then(r => r.json()).then(data => {
            if (data.ok) showToast(data.msg, 'success');
            else showToast(data.error, 'error');
        });
}

// ── Output Preview ─────────────────────────────────────────────────
let activeOutputProc = 'FT1';

function refreshOutput() {
    if (!parsedData || !builderState) return;
    const info = parsedData.product_info;

    document.getElementById('outputBreadcrumb').textContent =
        'Home > ' + t('nav_output') + ' > ' + (info.model_name || '') + ' (' + (info.revision || '') + ')';
    document.getElementById('outputTitle').textContent =
        activeOutputProc.replace('FT1','FT#1').replace('FT2','FT#2') +
        ' ' + t('test_plan') + ' - ' + (info.model_name||'') + ' (' + (info.part_number||'') + ') Rev ' + (info.revision||'');

    showOutputTab(activeOutputProc);
}

function showOutputTab(proc) {
    activeOutputProc = proc;
    document.querySelectorAll('.output-tab-btn').forEach(b => b.classList.remove('active'));
    const btn = document.querySelector('.output-tab-btn[data-proc="' + proc + '"]');
    if (btn) btn.classList.add('active');
    renderOutputTable(proc);
}

function renderOutputTable(proc) {
    const container = document.getElementById('outputTableContainer');
    if (!builderState || !builderState[proc]) {
        container.innerHTML = '<p class="text-muted" style="padding:20px;">No items assigned.</p>';
        return;
    }

    const items = builderState[proc].items;
    const channels = parsedData.output_channels;
    const itemMap = {};
    parsedData.test_items.forEach(it => itemMap[it.id] = it);

    // Check if any item has _measure spec
    let hasMeasure = false;
    items.forEach(entry => {
        const item = itemMap[entry.item_id];
        if (item && item.specs && item.specs._measure) hasMeasure = true;
    });

    // Build header row 1
    let h1 = '<th rowspan="2" style="width:35px;">NO</th>' +
        '<th rowspan="2" style="width:160px;">' + t('test_item') + '</th>' +
        '<th rowspan="2" style="width:100px;">' + t('input_condition') + '</th>';

    if (channels.length) {
        h1 += '<th colspan="' + channels.length + '" class="group-header">' + t('output_condition') + '</th>';
        if (hasMeasure) h1 += '<th colspan="2" class="group-header">Measure</th>';
        h1 += '<th colspan="' + (channels.length * 2) + '" class="group-header">' + t('spec_criteria') + '</th>';
    }
    h1 += '<th rowspan="2" style="width:120px;">' + t('remarks') + '</th>';

    // Build header row 2
    let h2 = '';
    channels.forEach(ch => { h2 += '<th>' + esc(ch.name) + '</th>'; });
    if (hasMeasure) { h2 += '<th>MIN</th><th>MAX</th>'; }
    channels.forEach(ch => { h2 += '<th>' + esc(ch.name) + ' MIN</th><th>' + esc(ch.name) + ' MAX</th>'; });

    // Build rows
    let rows = '';
    items.forEach((entry, i) => {
        const item = itemMap[entry.item_id];
        if (!item) return;
        const ov = entry.spec_overrides || {};
        let cells = '<td>' + (i+1) + '</td>' +
            '<td style="text-align:left;white-space:pre-line;"><strong>' + esc(item.name) + '</strong></td>' +
            '<td style="white-space:pre-line;">' + esc(item.input_condition) + '</td>';

        // Output load per channel
        channels.forEach(ch => {
            cells += '<td>' + esc(getItemLoad(item, ch.name)) + '</td>';
        });

        // Measure columns (if any item has _measure)
        if (hasMeasure) {
            const m = item.specs?._measure;
            if (m) {
                if (m.value) {
                    cells += '<td colspan="2" style="text-align:center;">' + esc(m.value) + '</td>';
                } else {
                    cells += '<td>' + esc(m.min != null ? m.min : '') + '</td>';
                    cells += '<td>' + esc(m.max != null ? m.max : '') + '</td>';
                }
            } else {
                cells += '<td></td><td></td>';
            }
        }

        // Spec per channel (MIN/MAX)
        channels.forEach(ch => {
            const ovCh = ov[ch.name] || {};
            const minVal = ovCh.min != null ? ovCh.min : getSpecVal(item, ch.name, 'min');
            const maxVal = ovCh.max != null ? ovCh.max : getSpecVal(item, ch.name, 'max');
            const minStyle = ovCh.min != null ? ' style="color:#2563eb;font-weight:600;"' : '';
            const maxStyle = ovCh.max != null ? ' style="color:#2563eb;font-weight:600;"' : '';
            cells += '<td' + minStyle + '>' + esc(minVal) + '</td>';
            cells += '<td' + maxStyle + '>' + esc(maxVal) + '</td>';
        });

        cells += '<td class="text-sm" style="white-space:pre-line;">' + esc(item.remarks || '') + '</td>';
        rows += '<tr>' + cells + '</tr>';
    });

    container.innerHTML =
        '<table class="output-table"><thead><tr>' + h1 + '</tr><tr>' + h2 + '</tr></thead>' +
        '<tbody>' + rows + '</tbody></table>';
}

function getItemLoad(item, chName) {
    const load = item.output_load;
    if (!load) return '-';
    // Dict format: {A13V: "3.59A", Vamp: "0.28A", ...}
    if (typeof load === 'object') return load[chName] || '-';
    // Legacy string format
    if (!parsedData) return load;
    const ch = parsedData.output_channels.find(c => c.name === chName);
    if (!ch) return load;
    return load;
}

function getSpecVal(item, chName, field) {
    const specs = item.specs || {};
    if (specs[chName]) {
        const v = specs[chName][field];
        if (v != null && v !== 0) return v + (specs[chName].unit || '');
    }
    if (specs._global) {
        const g = specs._global;
        if (field === 'min' && g.value) return String(g.value);
        const v = g[field];
        if (v != null && v !== 0) return v + (g.unit || '');
    }
    return '';
}

function exportExcel() { window.open('/api/export/excel', '_blank'); }
function exportPdf() { window.open('/api/export/pdf', '_blank'); }

// ── History ────────────────────────────────────────────────────────
function refreshHistory() {
    fetch('/api/history').then(r => r.json()).then(data => {
        renderHistoryTable(data.projects);
        renderCompareSelects(data.projects);
    });
}

function renderHistoryTable(projects) {
    const tbody = document.getElementById('historyBody');
    let html = '';
    projects.forEach(proj => {
        proj.revisions.forEach(rev => {
            html += '<tr>' +
                '<td><strong>' + esc(proj.model_name) + '</strong></td>' +
                '<td>' + esc(proj.part_number) + '</td>' +
                '<td>' + esc(rev.product_type || '-') + '</td>' +
                '<td><span class="rev-badge">' + esc(rev.revision) + '</span></td>' +
                '<td>' + esc(rev.parse_date || '-') + '</td>' +
                '<td>' +
                '<button class="btn btn-secondary btn-sm" onclick="loadProject(\'' +
                    esc(proj.model_name) + "','" + esc(proj.part_number) + "','" + esc(rev.revision) +
                    '\')">Open</button> ' +
                '<button class="btn btn-danger btn-sm" onclick="deleteProject(\'' +
                    esc(proj.model_name) + "','" + esc(proj.part_number) + "','" + esc(rev.revision) +
                    '\')">Delete</button>' +
                '</td></tr>';
        });
    });
    tbody.innerHTML = html || '<tr><td colspan="6" class="text-muted" style="text-align:center;">No saved models</td></tr>';
}

function renderCompareSelects(projects) {
    const options = [];
    projects.forEach(proj => {
        proj.revisions.forEach(rev => {
            options.push({ label: proj.model_name + ' / ' + rev.revision,
                model: proj.model_name, pn: proj.part_number, rev: rev.revision });
        });
    });

    const selA = document.getElementById('compareA');
    const selB = document.getElementById('compareB');
    const optHtml = options.map((o, i) =>
        '<option value="' + i + '">' + esc(o.label) + '</option>').join('');
    selA.innerHTML = optHtml;
    selB.innerHTML = optHtml;
    if (options.length > 1) selB.selectedIndex = 1;

    window._compareOptions = options;
}

function runCompare() {
    const opts = window._compareOptions;
    if (!opts || opts.length < 2) return;
    const a = opts[document.getElementById('compareA').value];
    const b = opts[document.getElementById('compareB').value];
    if (a.model !== b.model) { showToast('Select same model to compare', 'error'); return; }

    fetch('/api/history/compare', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ model: a.model, part_number: a.pn, rev_a: a.rev, rev_b: b.rev })
    }).then(r => r.json()).then(data => {
        renderCompareResult(data.diffs, a.rev, b.rev);
    });
}

function renderCompareResult(diffs, revA, revB) {
    const container = document.getElementById('compareResult');
    if (!diffs || diffs.length === 0) {
        container.innerHTML = '<div class="status-bar"><div class="dot"></div><span>' + t('no_change') + '</span></div>';
        return;
    }

    let rows = '';
    diffs.forEach(d => {
        if (d.status === 'added') {
            rows += '<tr class="diff-added"><td><strong>' + esc(d.item_name) + '</strong></td><td>-</td><td>-</td>' +
                '<td style="color:#16a34a;font-weight:600;">NEW</td><td style="color:#16a34a;">+ Added</td></tr>';
        } else if (d.status === 'removed') {
            rows += '<tr class="diff-changed"><td><strong>' + esc(d.item_name) + '</strong></td><td>-</td><td>EXISTS</td>' +
                '<td>-</td><td style="color:#dc2626;">- Removed</td></tr>';
        } else if (d.status === 'changed') {
            d.details.forEach(det => {
                rows += '<tr class="diff-changed"><td><strong>' + esc(d.item_name) + '</strong></td>' +
                    '<td>' + esc(det.channel) + ' / ' + esc(det.field) + '</td>' +
                    '<td>' + esc(det.old) + '</td>' +
                    '<td style="color:#dc2626;font-weight:600;">' + esc(det.new) + '</td>' +
                    '<td style="color:#dc2626;">Changed</td></tr>';
            });
        }
    });

    container.innerHTML =
        '<table class="items-table"><thead><tr>' +
        '<th>' + t('test_item') + '</th><th>' + t('parameter') + '</th>' +
        '<th>Rev ' + esc(revA) + '</th><th>Rev ' + esc(revB) + '</th>' +
        '<th>' + t('change') + '</th></tr></thead><tbody>' + rows + '</tbody></table>';
}

function loadProject(model, pn, rev) {
    showSpinner();
    fetch('/api/history/load', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ model, part_number: pn, revision: rev })
    }).then(r => r.json()).then(data => {
        hideSpinner();
        if (data.error) { showToast(data.error, 'error'); return; }
        parsedData = data;
        builderState = data.builder;
        renderParseResult(data);
        showPage('upload');
        showToast('Loaded: ' + model + ' / ' + rev, 'success');
    });
}

function deleteProject(model, pn, rev) {
    if (!confirm('Delete ' + model + ' / ' + rev + '?')) return;
    fetch('/api/history/delete', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ model, part_number: pn, revision: rev })
    }).then(r => r.json()).then(() => { refreshHistory(); showToast('Deleted', 'success'); });
}

// ── UI Helpers ─────────────────────────────────────────────────────
function esc(val) {
    if (val == null || val === 'None' || val === 'undefined') return '-';
    const s = String(val);
    const div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML || '-';
}

function showSpinner() {
    document.getElementById('spinner').classList.remove('hidden');
}
function hideSpinner() {
    document.getElementById('spinner').classList.add('hidden');
}

function showToast(msg, type) {
    const toast = document.createElement('div');
    toast.className = 'toast ' + type;
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

// Init upload handlers after DOM ready
document.addEventListener('DOMContentLoaded', initUpload);
