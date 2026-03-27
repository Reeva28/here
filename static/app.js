/* ═══════════════════════════════════════════════════════════
   Geo-Trust Pipeline — Frontend Application Logic
   ═══════════════════════════════════════════════════════════ */

// ─── State ──────────────────────────────────────────────────
let map, markerCluster;
let mapInitialized = false;
let allPlaces = [];
let activeFilter = 'all';
let selectedPlaceId = null;
let currentView = 'dashboard';
let allLogs = [];
let activeLogFilter = 'all';

// API Configuration for FastAPI backend
const API_BASE = '';

// ─── App Initialization ────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});

// ═══════════════════════════════════════════════════════════
// VIEW NAVIGATION
// ═══════════════════════════════════════════════════════════

function switchView(view) {
    currentView = view;

    // Update nav tabs
    document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
    const activeTab = document.querySelector(`.nav-tab[data-view="${view}"]`);
    if (activeTab) activeTab.classList.add('active');

    // Switch views
    document.querySelectorAll('.view-panel').forEach(p => p.classList.remove('active'));
    const viewPanel = document.getElementById(`view-${view}`);
    if (viewPanel) viewPanel.classList.add('active');

    // Lazy-init map when first switching to map view
    if (view === 'map' && !mapInitialized) {
        setTimeout(() => {
            initMap();
            mapInitialized = true;
        }, 100);
    }

    // Invalidate map size when switching to map
    if (view === 'map' && map) {
        setTimeout(() => map.invalidateSize(), 200);
    }
}

// ═══════════════════════════════════════════════════════════
// DASHBOARD
// ═══════════════════════════════════════════════════════════

async function loadDashboard() {
    try {
        const res = await fetch(`${API_BASE}/api/dashboard/dataset`);
        const data = await res.json();
        renderDashboard(data);

        // Load logs
        const logsRes = await fetch(`${API_BASE}/api/dashboard/logs`);
        const logsData = await logsRes.json();
        allLogs = logsData.logs || [];
        renderLogs(allLogs);
    } catch (err) {
        console.error('Dashboard load failed:', err);
    }
}

function renderDashboard(data) {
    // Update summary cards
    document.getElementById('dash-total').textContent = data.total?.toLocaleString() || '—';
    document.getElementById('dash-extras').textContent = data.extras_count?.toLocaleString() || '—';
    document.getElementById('dash-missings').textContent = data.missings_count?.toLocaleString() || '—';
    document.getElementById('dash-columns').textContent = data.columns?.length || '—';

    // Render column table
    renderColumnTable(data.columns || []);

    // Render category distribution
    renderCategories(data.category_distribution || {});
}

function renderColumnTable(columns) {
    const container = document.getElementById('dash-column-table');

    if (!columns.length) {
        container.innerHTML = `<div class="empty-state"><div class="icon">📊</div><p>No column data available</p></div>`;
        return;
    }

    // Sort by fill rate descending
    columns.sort((a, b) => b.fill_rate - a.fill_rate);

    container.innerHTML = columns.map(col => {
        const pctClass = col.fill_rate >= 70 ? 'high' : col.fill_rate >= 30 ? 'mid' : 'low';
        const barClass = col.fill_rate >= 70 ? 'high' : col.fill_rate >= 30 ? 'mid' : 'low';
        const sampleStr = col.sample_values?.slice(0, 2).join(', ') || '—';

        return `
            <div class="dash-col-row">
                <span class="dash-col-name">${col.name}</span>
                <div class="dash-col-bar-wrap">
                    <div class="dash-col-bar ${barClass}" style="width:${col.fill_rate}%"></div>
                </div>
                <span class="dash-col-pct ${pctClass}">${col.fill_rate}%</span>
                <span class="dash-col-sample" title="${sampleStr}">${sampleStr}</span>
            </div>
        `;
    }).join('');
}

function renderCategories(catDist) {
    const container = document.getElementById('dash-categories');

    const entries = Object.entries(catDist);
    if (!entries.length) {
        container.innerHTML = `<div class="empty-state"><div class="icon">📊</div><p>No category data</p></div>`;
        return;
    }

    container.innerHTML = entries.map(([name, count]) => `
        <div class="cat-chip">
            <span class="cat-name">${name}</span>
            <span class="cat-count">${count.toLocaleString()}</span>
        </div>
    `).join('');
}

function renderLogs(logs) {
    const container = document.getElementById('dash-log-list');

    if (!logs.length) {
        container.innerHTML = `<div class="empty-state"><div class="icon">📝</div><p>No log entries</p></div>`;
        return;
    }

    container.innerHTML = logs.map(log => {
        const badgeClass = log.type === 'extra' ? 'extra' : 'missing';
        const badgeText = log.type === 'extra' ? 'EXTRA' : 'MISSING';
        const completenessHtml = log.completeness !== undefined
            ? `<div class="log-completeness">
                 <div class="log-completeness-val ${log.completeness < 15 ? 'low' : 'mid'}">${log.completeness}%</div>
               </div>`
            : '';

        return `
            <div class="log-entry" data-type="${log.type}">
                <span class="log-badge ${badgeClass}">${badgeText}</span>
                <div class="log-body">
                    <div class="log-name">${log.name}</div>
                    <div class="log-meta">${log.category}</div>
                    <div class="log-reason">${log.message}</div>
                </div>
                ${completenessHtml}
            </div>
        `;
    }).join('');
}

function filterLogs(type, el) {
    activeLogFilter = type;

    document.querySelectorAll('.dash-log-tab').forEach(t => t.classList.remove('active'));
    el.classList.add('active');

    if (type === 'all') {
        renderLogs(allLogs);
    } else {
        renderLogs(allLogs.filter(l => l.type === type));
    }
}

// ═══════════════════════════════════════════════════════════
// MAP INITIALIZATION
// ═══════════════════════════════════════════════════════════

function initMap() {
    map = L.map('map', {
        center: [1.3521, 103.8198],
        zoom: 12,
        zoomControl: true,
        attributionControl: false,
    });

    L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
        maxZoom: 19,
        subdomains: 'abcd',
    }).addTo(map);

    L.control.attribution({
        prefix: '<a href="https://carto.com/" target="_blank">CARTO</a> | <a href="https://www.openstreetmap.org/copyright" target="_blank">OSM</a>'
    }).addTo(map);

    markerCluster = L.markerClusterGroup({
        maxClusterRadius: 50,
        spiderfyOnMaxZoom: true,
        showCoverageOnHover: false,
        iconCreateFunction: function(cluster) {
            const count = cluster.getChildCount();
            let size = 'small';
            if (count > 50) size = 'large';
            else if (count > 20) size = 'medium';

            return L.divIcon({
                html: `<div class="cluster-icon cluster-${size}">${count}</div>`,
                className: 'custom-cluster',
                iconSize: L.point(40, 40),
            });
        }
    });
    map.addLayer(markerCluster);

    // Add custom cluster styles
    const style = document.createElement('style');
    style.textContent = `
        .custom-cluster { background: transparent !important; }
        .cluster-icon {
            width: 40px; height: 40px;
            display: flex; align-items: center; justify-content: center;
            border-radius: 50%;
            font-size: 13px; font-weight: 700; color: white;
            box-shadow: 0 2px 12px rgba(0,0,0,0.4);
        }
        .cluster-small { background: linear-gradient(135deg, #6366f1, #8b5cf6); }
        .cluster-medium { background: linear-gradient(135deg, #f59e0b, #ef4444); }
        .cluster-large { background: linear-gradient(135deg, #ef4444, #dc2626); }
    `;
    document.head.appendChild(style);
}

// Placeholder for chat functionality
function connectWebSocket() {
    // WebSocket chat will be implemented in future versions
}
}

// Chat functions placeholder
function sendChat() {
    console.log('Chat not yet implemented');
}

function addChatMessage(text, sender) {
    console.log(`Chat message (${sender}): ${text}`);
}

function sendFullChat() {
    console.log('Full chat not yet implemented');
}

function addFullChatMessage(text, sender) {
    console.log(`Full chat message (${sender}): ${text}`);
}

// ═══════════════════════════════════════════════════════════
// PIPELINE EXECUTION
// ═══════════════════════════════════════════════════════════

async function runPipeline() {
    const btn = document.getElementById('btn-run');
    if (!btn) return;
    
    btn.classList.add('loading');
    btn.innerHTML = '⏳ Running...';
    btn.disabled = true;

    try {
        switchView('map');
        console.log('Pipeline execution - FastAPI version not yet implemented');
        alert('Pipeline execution will be implemented in future versions');
    } catch (err) {
        console.error('Pipeline error:', err);
        alert(`Error: ${err.message}`);
    } finally {
        btn.classList.remove('loading');
        btn.innerHTML = '⚡ Run Pipeline';
        btn.disabled = false;
    }
}

// ═══════════════════════════════════════════════════════════
// LOAD & DISPLAY PLACES
// ═══════════════════════════════════════════════════════════

async function loadPlaces() {
    try {
        const res = await fetch(`${API_BASE}/api/places`);
        const data = await res.json();

        if (data.status === 'ok') {
            allPlaces = data.places;
            renderPlaceList(allPlaces);
            renderMarkers(allPlaces);
        }
    } catch (err) {
        console.error('Failed to load places:', err);
    }
}

function renderPlaceList(places) {
    const container = document.getElementById('place-list');

    if (places.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="icon">🔍</div>
                <p>No places match your filters</p>
            </div>
        `;
        return;
    }

    container.innerHTML = places.map(p => {
        const trustClass = p.trust_score >= 0.8 ? 'trust-high' : p.trust_score >= 0.5 ? 'trust-mid' : 'trust-low';
        const trustPercent = Math.round(p.trust_score * 100);
        const trustColor = p.trust_score >= 0.8 ? '#34d399' : p.trust_score >= 0.5 ? '#fbbf24' : '#fb7185';

        return `
            <div class="place-card" data-decision="${p.decision}" data-id="${p.id}" onclick="selectPlace('${p.id}')">
                <div class="name">${p.name || 'Unknown Place'}</div>
                <div class="meta">
                    <span class="badge badge-${p.decision}">${p.decision}</span>
                    <span class="badge badge-${p.change_type}">${formatChangeType(p.change_type)}</span>
                    <div class="trust-bar">
                        <div class="trust-bar-fill" style="width:${trustPercent}%; background:${trustColor};"></div>
                    </div>
                    <span class="${trustClass}" style="font-family:var(--font-mono);font-size:10px;">${trustPercent}%</span>
                </div>
            </div>
        `;
    }).join('');
}

function renderMarkers(places) {
    if (!markerCluster) return;
    markerCluster.clearLayers();

    places.forEach(p => {
        if (!p.latitude || !p.longitude) return;

        const markerColor = p.decision === 'accept' ? 'marker-accept' :
                           p.decision === 'review' ? 'marker-review' : 'marker-reject';

        const icon = L.divIcon({
            className: '',
            html: `<div class="custom-marker ${markerColor}"></div>`,
            iconSize: [28, 28],
            iconAnchor: [14, 14],
        });

        const marker = L.marker([p.latitude, p.longitude], { icon });

        marker.bindPopup(`
            <div class="popup-content">
                <h3>${p.name || 'Unknown'}</h3>
                <div class="popup-meta">
                    <div><span class="label">Category</span> ${p.category || '—'}</div>
                    <div><span class="label">Decision</span> <span class="badge badge-${p.decision}" style="display:inline-block">${p.decision.toUpperCase()}</span></div>
                    <div><span class="label">Change</span> <span class="badge badge-${p.change_type}" style="display:inline-block">${formatChangeType(p.change_type)}</span></div>
                    <div><span class="label">Trust</span> ${Math.round(p.trust_score * 100)}%</div>
                    <div><span class="label">Sources</span> ${p.confirmed_from.join(', ') || '—'}</div>
                </div>
                <div class="popup-actions">
                    <button class="btn btn-sm btn-accept" onclick="submitFeedback('${p.id}', 'accept')">✅ Accept</button>
                    <button class="btn btn-sm btn-review" onclick="submitFeedback('${p.id}', 'review')">🔍 Review</button>
                    <button class="btn btn-sm btn-reject" onclick="submitFeedback('${p.id}', 'reject')">❌ Reject</button>
                </div>
            </div>
        `);

        marker.on('click', () => selectPlace(p.id));
        markerCluster.addLayer(marker);
    });

    if (places.length > 0) {
        const bounds = markerCluster.getBounds();
        if (bounds.isValid()) {
            map.fitBounds(bounds, { padding: [50, 50] });
        }
    }
}

// ═══════════════════════════════════════════════════════════
// PLACE SELECTION & DETAIL
// ═══════════════════════════════════════════════════════════

async function selectPlace(placeId) {
    selectedPlaceId = placeId;

    document.querySelectorAll('.place-card').forEach(c => c.classList.remove('active'));
    const card = document.querySelector(`.place-card[data-id="${placeId}"]`);
    if (card) card.classList.add('active');

    try {
        const res = await fetch(`/api/place/${placeId}`);
        const data = await res.json();

        renderDetail(data);
        renderXAI(data);

        // Reset crowd panel with analyze button (or show cached results)
        if (data.crowd_analysis) {
            renderCrowdPanel({
                crowd_analysis: data.crowd_analysis,
                place_name: data.name,
            });
        } else {
            resetCrowdPanel(placeId, data.name);
        }
    } catch (err) {
        console.error('Failed to load place detail:', err);
    }
}

function renderDetail(data) {
    const panel = document.getElementById('panel-detail');

    panel.innerHTML = `
        <div class="detail-section slide-up">
            <div class="detail-name">${data.name || 'Unknown Place'}</div>
            <div class="detail-category">
                <span class="badge badge-${data.decision}">${data.decision.toUpperCase()}</span>
                <span class="badge badge-${data.change_type}">${formatChangeType(data.change_type)}</span>
            </div>
        </div>

        <div class="detail-section slide-up">
            <h4>Place Information</h4>
            ${detailField('Category', data.category)}
            ${detailField('Subcategory', data.subcategory)}
            ${detailField('Address', data.address)}
            ${detailField('Phone', data.phone)}
            ${detailField('Website', data.website)}
            ${detailField('Hours', data.opening_hours)}
            ${detailField('Coordinates', `${data.latitude?.toFixed(5)}, ${data.longitude?.toFixed(5)}`)}
        </div>

        <div class="detail-section slide-up">
            <h4>Pipeline Analysis</h4>
            ${detailField('Trust Score', `${Math.round(data.trust_score * 100)}%`)}
            ${detailField('Confidence', `${Math.round(data.confidence * 100)}%`)}
            ${detailField('Sources', data.confirmed_from?.join(', ') || '—')}
            ${detailField('Change Type', formatChangeType(data.change_type))}
        </div>

        <div class="detail-section slide-up">
            <h4>Human Feedback</h4>
            <div style="display:flex;gap:8px;margin-top:8px;">
                <button class="btn btn-sm btn-accept" onclick="submitFeedback('${data.id}', 'accept')">✅ Accept</button>
                <button class="btn btn-sm btn-review" onclick="submitFeedback('${data.id}', 'review')">🔍 Review</button>
                <button class="btn btn-sm btn-reject" onclick="submitFeedback('${data.id}', 'reject')">❌ Reject</button>
            </div>
        </div>
    `;

    switchTab('detail');
}

function renderXAI(data) {
    const panel = document.getElementById('panel-xai');

    if (!data.xai) {
        panel.innerHTML = '<div class="empty-state"><div class="icon">🧠</div><p>No XAI data available</p></div>';
        return;
    }

    const xai = data.xai;

    panel.innerHTML = `
        <div class="detail-section slide-up">
            <h4>AI Decision Summary</h4>
            <div style="font-size:13px;color:var(--text-secondary);line-height:1.6;margin-bottom:12px;">
                ${xai.summary}
            </div>
        </div>

        <div class="detail-section slide-up">
            <h4>Contributing Factors</h4>
            ${(xai.factors || []).map(f => `
                <div class="xai-factor">
                    <div class="xai-factor-header">
                        <span class="xai-factor-name">${formatFactorName(f.name)}</span>
                        <span class="xai-factor-value">${(f.value * 100).toFixed(0)}% × ${f.weight}</span>
                    </div>
                    <div class="xai-bar">
                        <div class="xai-bar-fill" style="width:${Math.min(f.value * 100, 100)}%"></div>
                    </div>
                    <div class="xai-explanation">${f.explanation}</div>
                </div>
            `).join('')}
        </div>

        <div class="detail-section slide-up">
            <h4>Reasoning Chain</h4>
            <ul class="reasoning-chain">
                ${(xai.reasoning_chain || []).map(step => `
                    <li>${step}</li>
                `).join('')}
            </ul>
        </div>
    `;
}

function detailField(label, value) {
    if (!value || value === 'None' || value === 'undefined') return '';
    return `
        <div class="detail-field">
            <span class="field-label">${label}</span>
            <span class="field-value">${value}</span>
        </div>
    `;
}

// ═══════════════════════════════════════════════════════════
// FILTERING
// ═══════════════════════════════════════════════════════════

function setFilter(filter, el) {
    activeFilter = filter;

    document.querySelectorAll('.filter-chip').forEach(c => c.classList.remove('active'));
    el.classList.add('active');

    filterPlaces();
}

function filterPlaces() {
    const search = document.getElementById('search-input').value.toLowerCase();

    let filtered = allPlaces;

    if (activeFilter !== 'all') {
        filtered = filtered.filter(p =>
            p.decision === activeFilter || p.change_type === activeFilter
        );
    }

    if (search) {
        filtered = filtered.filter(p =>
            (p.name && p.name.toLowerCase().includes(search)) ||
            (p.category && p.category.toLowerCase().includes(search))
        );
    }

    renderPlaceList(filtered);
    renderMarkers(filtered);
}

// ═══════════════════════════════════════════════════════════
// TAB SWITCHING (Map View Right Panel)
// ═══════════════════════════════════════════════════════════

function switchTab(tab) {
    document.querySelectorAll('.panel-tab').forEach(t => t.classList.remove('active'));
    document.getElementById(`tab-${tab}`).classList.add('active');

    document.getElementById('panel-chat').style.display = tab === 'chat' ? 'flex' : 'none';
    document.getElementById('panel-detail').style.display = tab === 'detail' ? 'block' : 'none';
    document.getElementById('panel-detail').classList.toggle('active', tab === 'detail');
    document.getElementById('panel-xai').style.display = tab === 'xai' ? 'block' : 'none';
    document.getElementById('panel-xai').classList.toggle('active', tab === 'xai');
    document.getElementById('panel-crowd').style.display = tab === 'crowd' ? 'block' : 'none';
    document.getElementById('panel-crowd').classList.toggle('active', tab === 'crowd');
}

// ═══════════════════════════════════════════════════════════
// FEEDBACK
// ═══════════════════════════════════════════════════════════

async function submitFeedback(placeId, decision) {
    try {
        const res = await fetch('/api/feedback', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                place_id: placeId,
                override_decision: decision,
                comment: 'Manual override via UI',
            }),
        });

        const data = await res.json();

        if (data.status === 'updated') {
            addChatMessage(`✅ Decision overridden: ${placeId} → ${decision.toUpperCase()}`, 'bot');

            const placeIdx = allPlaces.findIndex(p => p.id === placeId);
            if (placeIdx !== -1) {
                allPlaces[placeIdx].decision = decision;
            }
            filterPlaces();

            if (selectedPlaceId === placeId) {
                selectPlace(placeId);
            }
        }
    } catch (err) {
        addChatMessage(`❌ Feedback error: ${err.message}`, 'bot');
    }
}

// ═══════════════════════════════════════════════════════════
// HELPERS
// ═══════════════════════════════════════════════════════════

function formatChangeType(type) {
    const map = {
        'new_place': 'New',
        'modified': 'Modified',
        'closed': 'Closed',
        'unchanged': 'Unchanged',
    };
    return map[type] || type;
}

function formatFactorName(name) {
    return name
        .replace(/_/g, ' ')
        .replace(/\b\w/g, c => c.toUpperCase());
}

// ═══════════════════════════════════════════════════════════
// CROWD DETECTION (YOLOv8 + Mapillary)
// ═══════════════════════════════════════════════════════════

async function analyzeCrowd(placeId) {
    const btn = document.getElementById('crowd-analyze-btn');
    if (btn) {
        btn.classList.add('loading');
        btn.innerHTML = '⏳ Downloading images & running YOLO...';
        btn.disabled = true;
    }

    try {
        const res = await fetch(`/api/crowd/${placeId}`);
        const data = await res.json();

        if (data.status === 'ok' && data.crowd_analysis) {
            renderCrowdPanel(data);
            addChatMessage(
                `👥 Crowd analysis for "${data.place_name}":\n` +
                `• Status: ${data.crowd_analysis.crowd_status.toUpperCase()}\n` +
                `• People detected: ${data.crowd_analysis.total_people}\n` +
                `• Images analyzed: ${data.crowd_analysis.total_images}\n` +
                `• Closure signal: ${Math.round(data.crowd_analysis.closure_signal * 100)}%`,
                'bot'
            );
        } else if (data.status === 'no_images') {
            renderCrowdNoImages(data.message);
        } else {
            renderCrowdError(data.message || 'Unknown error');
        }
    } catch (err) {
        renderCrowdError(err.message);
    } finally {
        if (btn) {
            btn.classList.remove('loading');
            btn.innerHTML = '🔍 Analyze Crowd';
            btn.disabled = false;
        }
    }
}

function renderCrowdPanel(data) {
    const ca = data.crowd_analysis;
    document.getElementById('crowd-empty').style.display = 'none';
    document.getElementById('crowd-content').style.display = 'block';

    const statusEmoji = {
        crowded: '🟢', moderate: '🟡', low: '⚪', empty: '🔴', unknown: '❓'
    };

    const statusText = {
        crowded: 'Likely OPEN — Busy foot traffic',
        moderate: 'Likely OPEN — Normal activity',
        low: 'Inconclusive — Low activity',
        empty: 'RISK — No people detected',
        unknown: 'Unknown',
    };

    // Header with status card
    document.getElementById('crowd-header').innerHTML = `
        <div class="crowd-status-card">
            <div class="crowd-status-icon ${ca.crowd_status}">${statusEmoji[ca.crowd_status] || '❓'}</div>
            <div class="crowd-status-body">
                <div class="crowd-status-label ${ca.crowd_status}">${ca.crowd_status}</div>
                <div class="crowd-status-detail">${statusText[ca.crowd_status] || ''}</div>
            </div>
        </div>
        <div class="crowd-stats-row">
            <div class="crowd-stat">
                <div class="crowd-stat-value">${ca.total_people}</div>
                <div class="crowd-stat-label">People</div>
            </div>
            <div class="crowd-stat">
                <div class="crowd-stat-value">${ca.total_images}</div>
                <div class="crowd-stat-label">Images</div>
            </div>
            <div class="crowd-stat">
                <div class="crowd-stat-value">${ca.avg_people}</div>
                <div class="crowd-stat-label">Avg/Image</div>
            </div>
            <div class="crowd-stat">
                <div class="crowd-stat-value">${Math.round(ca.closure_signal * 100)}%</div>
                <div class="crowd-stat-label">Closure Risk</div>
            </div>
        </div>
    `;

    // Annotated images
    const imagesContainer = document.getElementById('crowd-images');
    if (ca.annotated_images && ca.annotated_images.length > 0) {
        imagesContainer.innerHTML = ca.annotated_images.map((img, i) => `
            <div class="crowd-image-card">
                <img src="${img.url}" alt="Crowd analysis image ${i + 1}" loading="lazy">
                <div class="crowd-image-overlay">
                    <span class="crowd-image-count">👥 ${img.person_count} ${img.person_count === 1 ? 'person' : 'people'}</span>
                    <span class="crowd-image-badge ${img.crowd_status}">${img.crowd_status.toUpperCase()}</span>
                </div>
            </div>
        `).join('');
    } else {
        imagesContainer.innerHTML = '<p style="color:var(--text-muted);font-size:12px;padding:8px;">No annotated images available</p>';
    }

    // Reasoning
    document.getElementById('crowd-reasoning').innerHTML = `
        <div class="crowd-reasoning-title">🧠 XAI Crowd Reasoning</div>
        <div class="crowd-reasoning-text">${ca.xai_reasoning}</div>
    `;
}

function renderCrowdNoImages(message) {
    document.getElementById('crowd-empty').style.display = 'none';
    document.getElementById('crowd-content').style.display = 'block';
    document.getElementById('crowd-header').innerHTML = `
        <div class="crowd-status-card">
            <div class="crowd-status-icon unknown">📸</div>
            <div class="crowd-status-body">
                <div class="crowd-status-label unknown">No Imagery</div>
                <div class="crowd-status-detail">${message}</div>
            </div>
        </div>
    `;
    document.getElementById('crowd-images').innerHTML = '';
    document.getElementById('crowd-reasoning').innerHTML = `
        <div class="crowd-reasoning-title">ℹ️ Note</div>
        <div class="crowd-reasoning-text">No Mapillary street-level images are available near this location. This means we cannot perform crowd detection. The place may be in an area with low Mapillary coverage.</div>
    `;
}

function renderCrowdError(message) {
    document.getElementById('crowd-empty').style.display = 'none';
    document.getElementById('crowd-content').style.display = 'block';
    document.getElementById('crowd-header').innerHTML = `
        <div class="crowd-status-card">
            <div class="crowd-status-icon empty">⚠️</div>
            <div class="crowd-status-body">
                <div class="crowd-status-label empty">Error</div>
                <div class="crowd-status-detail">${message}</div>
            </div>
        </div>
    `;
    document.getElementById('crowd-images').innerHTML = '';
    document.getElementById('crowd-reasoning').innerHTML = '';
}

function resetCrowdPanel(placeId, placeName) {
    document.getElementById('crowd-empty').style.display = 'none';
    document.getElementById('crowd-content').style.display = 'block';
    document.getElementById('crowd-header').innerHTML = `
        <div style="text-align:center;padding:12px;">
            <p style="font-size:13px;color:var(--text-secondary);margin-bottom:12px;">
                Analyze crowd activity for <strong>${placeName}</strong> using YOLOv8 people detection on Mapillary street-level images.
            </p>
            <button class="crowd-analyze-btn" id="crowd-analyze-btn" onclick="analyzeCrowd('${placeId}')">
                🔍 Analyze Crowd
            </button>
            <p style="font-size:11px;color:var(--text-muted);margin-top:8px;">
                Downloads up to 5 images • Runs YOLOv8 person detection • ~10s
            </p>
        </div>
    `;
    document.getElementById('crowd-images').innerHTML = '';
    document.getElementById('crowd-reasoning').innerHTML = '';
}
