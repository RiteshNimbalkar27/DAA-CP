/**
 * app.js — Main application logic.
 * Wires the UI to the Flask API and the canvas renderer.
 */

/* ── Utilities ────────────────────────────────────────── */
function toast(msg, duration=2800) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove('show'), duration);
}

async function api(endpoint, body) {
  const r = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok || data.error) throw new Error(data.error || 'API error');
  return data;
}

function getGraphPayload() {
  return {
    nodes: window.graphState.nodes.map(n => ({ id: n.id, x: n.x, y: n.y })),
    edges: window.graphState.edges.map(e => ({ u: e.u, v: e.v, w: e.w })),
    directed: window.graphState.directed,
  };
}

/* ── Tab routing ─────────────────────────────────────── */
document.querySelectorAll('.tab').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
    // refresh canvas on switch — must resize first so dimensions are correct
    setTimeout(() => {
      if (btn.dataset.tab === 'simulate') { simCanvas._resize(); simCanvas.draw(); }
      if (btn.dataset.tab === 'builder')  { builderCanvas._resize(); builderCanvas.draw(); }
    }, 30);
  });
});

/* ═══════════════════════════════════════════════════════
   BUILDER TAB
═══════════════════════════════════════════════════════ */
let nextNodeId = 0;
let edgeFirstNode = null;
let currentTool = 'edge'; // 'select' | 'node' | 'edge'

const builderCanvas = new GraphCanvas('graph-canvas', {
  reserveTop: 42,
  onDown(e, cx, cy, hit) {
    if (currentTool === 'node' && !hit) {
      const w = builderCanvas.toWorld(cx, cy);
      const n = { id: nextNodeId++, x: w.x, y: w.y };
      window.graphState.nodes.push(n);
      updateStats();
      builderCanvas.draw();
    } else if (currentTool === 'edge') {
      if (hit) {
        if (!edgeFirstNode) {
          edgeFirstNode = hit;
          builderCanvas.selectedNode = hit;
          builderCanvas.draw();
        } else if (edgeFirstNode !== hit) {
          const w = parseFloat(document.getElementById('manual-weight').value) || 1;
          window.graphState.edges.push({ u: edgeFirstNode.id, v: hit.id, w });
          if (!window.graphState.directed) {
            window.graphState.edges.push({ u: hit.id, v: edgeFirstNode.id, w });
          }
          edgeFirstNode = null;
          builderCanvas.selectedNode = null;
          updateStats();
          builderCanvas.draw();
          toast(`Edge ${edgeFirstNode ? edgeFirstNode.id : '?'} ↔ ${hit.id} added`);
        }
      }
    }
  },
});

// Tool buttons
['select','node','edge'].forEach(t => {
  document.getElementById('tool-'+t).addEventListener('click', () => {
    currentTool = t;
    edgeFirstNode = null;
    builderCanvas.selectedNode = null;
    document.querySelectorAll('.tool-btn').forEach(b => b.classList.remove('active'));
    document.getElementById('tool-'+t).classList.add('active');
    document.getElementById('builder-mode-label').innerHTML =
      `Mode: <strong>${{select:'Pan/Select',node:'Add Node',edge:'Add Edge'}[t]}</strong>`;
    builderCanvas.draw();
  });
});

document.getElementById('btn-clear-selection').addEventListener('click', () => {
  edgeFirstNode = null;
  builderCanvas.selectedNode = null;
  builderCanvas.draw();
});

document.getElementById('btn-clear-graph').addEventListener('click', () => {
  window.graphState.nodes = [];
  window.graphState.edges = [];
  nextNodeId = 0;
  edgeFirstNode = null;
  builderCanvas.clearOverlay();
  builderCanvas.selectedNode = null;
  updateStats();
  builderCanvas.draw();
  toast('Graph cleared');
});

// Generator type show/hide extras
document.getElementById('gen-type').addEventListener('change', function() {
  document.getElementById('gen-extra-erdos').style.display = this.value==='erdos_renyi' ? '' : 'none';
  document.getElementById('gen-extra-ba').style.display    = this.value==='barabasi_albert' ? '' : 'none';
  document.getElementById('gen-extra-grid').style.display  = this.value==='grid' ? '' : 'none';
});

document.getElementById('btn-generate').addEventListener('click', async () => {
  const type     = document.getElementById('gen-type').value;
  const V        = +document.getElementById('gen-V').value;
  const seed     = +document.getElementById('gen-seed').value;
  const directed = document.getElementById('gen-directed').checked;
  const body     = { type, V, seed, directed };

  if (type==='erdos_renyi')     body.p    = +document.getElementById('gen-p').value;
  if (type==='barabasi_albert') body.m    = +document.getElementById('gen-m').value;
  if (type==='grid')          { body.rows = +document.getElementById('gen-rows').value;
                                body.cols = +document.getElementById('gen-cols').value; }
  try {
    const res = await api('/api/generate', body);
    nextNodeId = Math.max(...res.graph.nodes.map(n=>n.id)) + 1;
    window.graphState.directed = res.graph.directed;
    builderCanvas.loadGraph(res.graph);
    simCanvas.loadGraph(res.graph);
    updateStats();
    toast(`Generated ${res.graph.nodes.length} nodes, ${res.graph.edges.length} edges`);
  } catch(err) { toast('Error: ' + err.message); }
});

function updateStats() {
  const g = window.graphState;
  const V = g.nodes.length;
  const E = g.edges.length;
  const maxE = V * (V - 1) * (g.directed ? 1 : 0.5);
  const density = maxE > 0 ? (E / maxE).toFixed(2) : '0.00';
  document.getElementById('stat-V').textContent = V;
  document.getElementById('stat-E').textContent = E;
  document.getElementById('stat-D').textContent = density;
  document.getElementById('stat-C').textContent = g.directed ? 'Yes' : 'No';
}

/* ═══════════════════════════════════════════════════════
   SIMULATE TAB
═══════════════════════════════════════════════════════ */
const simCanvas = new GraphCanvas('sim-canvas');
let animSteps   = [];
let animIdx     = -1;
let animTimer   = null;
let animRunning = false;

// Speed slider
const speedSlider = document.getElementById('anim-speed');
speedSlider.addEventListener('input', () => {
  document.getElementById('anim-speed-val').textContent = speedSlider.value + ' ms/step';
});

document.getElementById('btn-run-sim').addEventListener('click', async () => {
  const src   = +document.getElementById('sim-src').value;
  const dst   = +document.getElementById('sim-dst').value;
  const algo  = document.getElementById('sim-algo').value;

  if (!window.graphState.nodes.length) {
    toast('Generate or build a graph first'); return;
  }

  try {
    const res = await api('/api/route', {
      graph: getGraphPayload(), algorithm: algo, source: src, destination: dst,
    });

    // populate result box
    document.getElementById('sim-result-box').style.display = '';
    document.getElementById('res-algo').textContent = res.algorithm;
    document.getElementById('res-path').textContent = res.path.length
      ? res.path.join(' → ') : (res.negative_cycle ? 'Negative Cycle!' : 'Unreachable');
    document.getElementById('res-cost').textContent = res.cost != null ? res.cost.toFixed(3) : '∞';
    document.getElementById('res-hops').textContent = res.path.length > 1 ? res.path.length-1 : '-';
    document.getElementById('res-rt').textContent   = res.runtime_ms.toFixed(4) + ' ms';
    document.getElementById('res-tc').textContent   = res.complexity?.time || '-';

    // setup animation
    animSteps = res.steps || [];
    animIdx   = -1;
    simCanvas.clearOverlay();
    simCanvas.setSrcDst(src, dst);
    simCanvas._resize();
    simCanvas.loadGraph(getGraphPayload());
    simCanvas.draw();

    document.getElementById('step-total').textContent = animSteps.length;
    document.getElementById('step-cur').textContent   = 0;
    document.getElementById('step-log').innerHTML     = '';

    ['btn-anim-play','btn-anim-prev','btn-anim-next','btn-anim-reset'].forEach(id => {
      document.getElementById(id).disabled = false;
    });

    toast(`${res.algorithm}: ${res.path.length > 1 ? 'Path found ✓' : 'No path'}`);
  } catch(err) {
    toast('Error: ' + err.message);
    document.getElementById('sim-result-box').style.display = 'none';
  }
});

function applyStep(step) {
  if (!step) return;
  const log = document.getElementById('step-log');

  if (step.action === 'settle') {
    simCanvas.visited.add(step.node);
    simCanvas.currentNode = step.node;
    const el = document.createElement('div');
    el.className = 'log-entry log-settle';
    el.textContent = `Settle node ${step.node}  dist=${step.dist === 'INF' ? '∞' : +step.dist}`;
    log.prepend(el);

  } else if (step.action === 'relax') {
    const el = document.createElement('div');
    el.className = 'log-entry log-relax';
    const nd = step.new_dist === 'INF' ? '∞' : +step.new_dist;
    el.textContent = `Relax ${step.edge[0]}→${step.edge[1]}  new_dist=${nd}`;
    log.prepend(el);

  } else if (step.action === 'update') {
    const el = document.createElement('div');
    el.className = 'log-entry log-update';
    const nd = step.new_dist === 'INF' ? '∞' : +step.new_dist;
    el.textContent = `FW update dist[${step.i}][${step.j}]=${nd} via ${step.k}`;
    log.prepend(el);

  } else if (step.action === 'negative_cycle_detected') {
    const el = document.createElement('div');
    el.className = 'log-entry log-cycle';
    el.textContent = `⚠ Negative cycle detected on edge ${step.edge[0]}→${step.edge[1]}`;
    log.prepend(el);
  } else if (step.action === 'expand') {
    simCanvas.visited.add(step.node);
    simCanvas.currentNode = step.node;
    const el = document.createElement('div');
    el.className = 'log-entry log-settle';
    el.textContent = `A* expand node ${step.node}  f=${+step.f.toFixed(3)}`;
    log.prepend(el);
  } else if (step.action === 'router_spf') {
    const el = document.createElement('div');
    el.className = 'log-entry log-settle';
    el.textContent = `OSPF: router ${step.router} ran SPF`;
    log.prepend(el);
  }

  // cap log
  while (log.children.length > 60) log.removeChild(log.lastChild);

  simCanvas.draw();
  document.getElementById('step-cur').textContent = animIdx + 1;
}

function stepForward() {
  if (animIdx < animSteps.length - 1) {
    animIdx++;
    applyStep(animSteps[animIdx]);
  } else {
    // show final path
    const src = +document.getElementById('sim-src').value;
    const dst = +document.getElementById('sim-dst').value;
    const pathEl = document.getElementById('res-path').textContent;
    if (pathEl.includes('→')) {
      const path = pathEl.split(' → ').map(Number);
      simCanvas.setPath(path);
      simCanvas.currentNode = null;
      simCanvas.draw();
    }
    pauseAnim();
  }
}

function stepBackward() {
  if (animIdx > 0) {
    animIdx--;
    // replay from start to current
    simCanvas.clearOverlay();
    simCanvas.setSrcDst(
      +document.getElementById('sim-src').value,
      +document.getElementById('sim-dst').value
    );
    document.getElementById('step-log').innerHTML = '';
    for (let i = 0; i <= animIdx; i++) applyStep(animSteps[i]);
  }
}

function playAnim() {
  if (animRunning) return;
  animRunning = true;
  document.getElementById('btn-anim-play').disabled  = true;
  document.getElementById('btn-anim-pause').disabled = false;
  const speed = +document.getElementById('anim-speed').value;
  animTimer = setInterval(() => stepForward(), speed);
}

function pauseAnim() {
  animRunning = false;
  clearInterval(animTimer);
  document.getElementById('btn-anim-play').disabled  = false;
  document.getElementById('btn-anim-pause').disabled = true;
}

function resetAnim() {
  pauseAnim();
  animIdx = -1;
  simCanvas.clearOverlay();
  simCanvas.setSrcDst(
    +document.getElementById('sim-src').value,
    +document.getElementById('sim-dst').value
  );
  simCanvas.draw();
  document.getElementById('step-cur').textContent = 0;
  document.getElementById('step-log').innerHTML = '';
}

document.getElementById('btn-anim-play').addEventListener('click',  playAnim);
document.getElementById('btn-anim-pause').addEventListener('click', pauseAnim);
document.getElementById('btn-anim-next').addEventListener('click',  stepForward);
document.getElementById('btn-anim-prev').addEventListener('click',  stepBackward);
document.getElementById('btn-anim-reset').addEventListener('click', resetAnim);

/* ═══════════════════════════════════════════════════════
   COMPARE TAB
═══════════════════════════════════════════════════════ */
const ALGO_COLORS = {
  'dijkstra':       '#3B82F6',
  'bellman-ford':   '#EF4444',
  'floyd-warshall': '#10B981',
  'astar':          '#F59E0B',
  'ospf':           '#8B5CF6',
};

let chartRuntime = null, chartCost = null;

document.getElementById('btn-compare').addEventListener('click', async () => {
  const src  = +document.getElementById('cmp-src').value;
  const dst  = +document.getElementById('cmp-dst').value;
  const algos = [];
  if (document.getElementById('cmp-dij').checked)  algos.push('dijkstra');
  if (document.getElementById('cmp-bf').checked)   algos.push('bellman-ford');
  if (document.getElementById('cmp-fw').checked)   algos.push('floyd-warshall');
  if (document.getElementById('cmp-as').checked)   algos.push('astar');
  if (document.getElementById('cmp-ospf').checked) algos.push('ospf');

  if (!window.graphState.nodes.length) { toast('Build or generate a graph first'); return; }
  if (!algos.length) { toast('Select at least one algorithm'); return; }

  try {
    const res = await api('/api/compare', {
      graph: getGraphPayload(), source: src, destination: dst, algorithms: algos,
    });

    renderCompareCards(res.results);
    renderCompareCharts(res.results);
    toast(`Compared ${res.results.length} algorithms`);
  } catch(err) { toast('Error: ' + err.message); }
});

function renderCompareCards(results) {
  const grid = document.getElementById('compare-grid');
  grid.innerHTML = '';
  for (const r of results) {
    const card = document.createElement('div');
    card.className = 'algo-card' + (r.error ? ' error-card' : '');
    card.style.setProperty('--card-color', r.color);

    if (r.error) {
      card.innerHTML = `<h4>${r.label || r.algorithm}</h4>
        <p style="color:#EF4444;font-size:.8rem">${r.error}</p>`;
    } else {
      const pathStr = r.path?.length > 1 ? r.path.join(' → ') :
                      r.negative_cycle ? '⚠ Negative Cycle' : '✗ Unreachable';
      card.innerHTML = `
        <h4 style="color:${r.color}">${r.label || r.algorithm}</h4>
        <div class="card-path">${pathStr}</div>
        <div class="card-metrics">
          <div class="card-metric">
            <div class="v" style="color:${r.color}">${r.cost != null ? r.cost.toFixed(2) : '∞'}</div>
            <div class="l">Cost</div>
          </div>
          <div class="card-metric">
            <div class="v">${r.path?.length > 1 ? r.path.length-1 : '-'}</div>
            <div class="l">Hops</div>
          </div>
          <div class="card-metric">
            <div class="v">${r.runtime_ms?.toFixed(3)}</div>
            <div class="l">ms</div>
          </div>
        </div>
        <div class="card-complexity">
          Time: ${r.complexity?.time || '-'} &nbsp; Space: ${r.complexity?.space || '-'}
        </div>`;
    }
    grid.appendChild(card);
  }
}

function renderCompareCharts(results) {
  const labels  = results.map(r => r.label || r.algorithm);
  const rts     = results.map(r => r.runtime_ms ?? 0);
  const costs   = results.map(r => r.cost ?? 0);
  const bgColors = results.map(r => r.color + 'cc');
  const borders  = results.map(r => r.color);

  const cfg = (data, label) => ({
    type: 'bar',
    data: {
      labels,
      datasets: [{ label, data, backgroundColor: bgColors, borderColor: borders, borderWidth: 2, borderRadius: 6 }],
    },
    options: {
      responsive: true, maintainAspectRatio: true,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#94A3B8' }, grid: { color: '#2D3456' } },
        y: { ticks: { color: '#94A3B8' }, grid: { color: '#2D3456' } },
      },
    },
  });

  if (chartRuntime) chartRuntime.destroy();
  if (chartCost)    chartCost.destroy();
  chartRuntime = new Chart(document.getElementById('chart-runtime'), cfg(rts,   'Runtime (ms)'));
  chartCost    = new Chart(document.getElementById('chart-cost'),    cfg(costs, 'Path Cost'));
}

/* ═══════════════════════════════════════════════════════
   BENCHMARK TAB
═══════════════════════════════════════════════════════ */
let chartBench = null;

document.getElementById('btn-benchmark').addEventListener('click', async () => {
  const maxV  = +document.getElementById('bench-maxV').value;
  const algos = [];
  if (document.getElementById('bench-dij').checked) algos.push('dijkstra');
  if (document.getElementById('bench-bf').checked)  algos.push('bellman-ford');
  if (document.getElementById('bench-fw').checked)  algos.push('floyd-warshall');

  if (!algos.length) { toast('Select at least one algorithm'); return; }

  const status = document.getElementById('bench-status');
  status.textContent = 'Running…';
  document.getElementById('btn-benchmark').disabled = true;

  // Compute step sizes
  const steps = 6;
  const sizes = Array.from({length: steps}, (_, i) =>
    Math.round(10 + (maxV - 10) * i / (steps - 1))
  );

  try {
    const res = await api('/api/benchmark', { sizes, algorithms: algos });
    renderBenchChart(res);
    renderBenchTable(res);
    status.textContent = 'Done ✓';
    toast('Benchmark complete');
  } catch(err) {
    toast('Error: ' + err.message);
    status.textContent = 'Failed';
  }
  document.getElementById('btn-benchmark').disabled = false;
});

function renderBenchChart(res) {
  const datasets = Object.entries(res.data).map(([algo, vmap]) => ({
    label: algo,
    data: res.sizes.map(v => vmap[v] ?? null),
    borderColor: ALGO_COLORS[algo] || '#888',
    backgroundColor: (ALGO_COLORS[algo] || '#888') + '33',
    borderWidth: 2.5,
    pointRadius: 4,
    pointHoverRadius: 6,
    fill: true,
    tension: 0.3,
    spanGaps: false,
  }));

  if (chartBench) chartBench.destroy();
  chartBench = new Chart(document.getElementById('chart-bench'), {
    type: 'line',
    data: { labels: res.sizes, datasets },
    options: {
      responsive: true, maintainAspectRatio: true,
      plugins: {
        legend: { labels: { color: '#E2E8F0' } },
        tooltip: { callbacks: { label: ctx => `${ctx.dataset.label}: ${ctx.raw?.toFixed(3)} ms` } },
      },
      scales: {
        x: { title: { display:true, text:'|V| (nodes)', color:'#94A3B8' },
             ticks: { color:'#94A3B8' }, grid: { color:'#2D3456' } },
        y: { title: { display:true, text:'Runtime (ms)', color:'#94A3B8' },
             ticks: { color:'#94A3B8' }, grid: { color:'#2D3456' } },
      },
    },
  });
}

function renderBenchTable(res) {
  const wrap = document.getElementById('bench-table-wrap');
  const algos = Object.keys(res.data);
  let html = '<table><thead><tr><th>|V|</th>';
  algos.forEach(a => html += `<th>${a}</th>`);
  html += '</tr></thead><tbody>';
  for (const v of res.sizes) {
    html += `<tr><td>${v}</td>`;
    algos.forEach(a => {
      const val = res.data[a][v];
      html += `<td>${val != null ? val.toFixed(3)+' ms' : '—'}</td>`;
    });
    html += '</tr>';
  }
  html += '</tbody></table>';
  wrap.innerHTML = html;
}

/* ── Initial state ───────────────────────────────────── */
updateStats();
builderCanvas.draw();
