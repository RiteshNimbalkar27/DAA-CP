/**
 * canvas.js — Rewritten: clean flat graph renderer with proper layout.
 * Key fixes:
 *   - Smaller nodes (14px), no glow blobs
 *   - Auto-layout always recomputes positions (ignores bad server coords)
 *   - Force-spread so nodes never overlap
 *   - Clean flat colors, border-based state indicators
 *   - Readable edge labels, proper arrow sizing
 */

const NODE_R = 16;

const C = {
  // Node fill (flat, no glow)
  nDef:    '#2A2D3E',
  nHover:  '#383B50',
  nVisit:  '#1A4A8A',   // deep blue — visited
  nPath:   '#1A6B45',   // deep green — on path
  nSrc:    '#8B1A1A',   // deep red — source
  nDst:    '#7A5A00',   // deep amber — destination
  nCur:    '#5A1A8B',   // deep purple — currently processing
  nSel:    '#383B50',   // selected (lighter)
  // Node border
  bDef:    '#4A4E6A',
  bVisit:  '#3B82F6',
  bPath:   '#22C55E',
  bSrc:    '#EF4444',
  bDst:    '#EAB308',
  bCur:    '#A855F7',
  // Edges
  eDef:    '#3A3D55',
  ePath:   '#22C55E',
  eFail:   '#EF444440',
  // Labels
  tNode:   '#F0F0F0',
  tEdge:   '#6B7280',
  tPathE:  '#22C55E',
};

// ── Shared graph state ────────────────────────────────
window.graphState = {
  nodes:    [],   // {id, x, y}
  edges:    [],   // {u, v, w}
  directed: true,
};

// ── Layout helper: always compute fresh positions ─────
function computeLayout(nodes, canvasW, canvasH) {
  const n = nodes.length;
  if (!n) return;

  const pad = NODE_R + 20;
  const cx = canvasW / 2;
  const cy = canvasH / 2;
  const minSpacing = NODE_R * 4.5;  // minimum gap between node centers

  if (n === 1) {
    nodes[0].x = cx; nodes[0].y = cy; return;
  }

  // Use circular layout with padding so nodes stay away from edges
  const usableW = canvasW - pad * 2;
  const usableH = canvasH - pad * 2;
  const circumference = n * minSpacing;
  const R = Math.max(Math.min(usableW, usableH) * 0.38, circumference / (2 * Math.PI));

  nodes.forEach((nd, i) => {
    const angle = (2 * Math.PI * i / n) - Math.PI / 2;
    nd.x = cx + R * Math.cos(angle);
    nd.y = cy + R * Math.sin(angle);
  });

  // Run a few force-repulsion iterations to untangle
  for (let iter = 0; iter < 60; iter++) {
    for (let i = 0; i < n; i++) {
      let fx = 0, fy = 0;
      for (let j = 0; j < n; j++) {
        if (i === j) continue;
        const dx = nodes[i].x - nodes[j].x;
        const dy = nodes[i].y - nodes[j].y;
        const dist = Math.hypot(dx, dy) || 1;
        const target = minSpacing * 2.5;
        if (dist < target) {
          const force = (target - dist) / dist * 0.3;
          fx += dx * force;
          fy += dy * force;
        }
      }
      // Spring toward circle position
      const angle = (2 * Math.PI * i / n) - Math.PI / 2;
      const tx = cx + R * Math.cos(angle);
      const ty = cy + R * Math.sin(angle);
      fx += (tx - nodes[i].x) * 0.06;
      fy += (ty - nodes[i].y) * 0.06;
      nodes[i].x += fx;
      nodes[i].y += fy;
    }
  }
}

// ── Canvas class ───────────────────────────────────────
class GraphCanvas {
  constructor(canvasId, opts = {}) {
    this.el  = document.getElementById(canvasId);
    this.ctx = this.el.getContext('2d');
    this.opts = opts;

    this.tx = 0; this.ty = 0; this.scale = 1;
    this.draggingNode = null;
    this.panStart     = null;
    this.hoveredNode  = null;
    this.selectedNode = null;

    // animation overlay
    this.visited     = new Set();
    this.pathNodes   = new Set();
    this.pathEdges   = new Set();
    this.currentNode = null;
    this.failedEdges = new Set();
    this._src = null; this._dst = null;

    this._initEvents();
    this._resize();
    window.addEventListener('resize', () => this._resize());
  }

  _resize() {
    const r = this.el.parentElement.getBoundingClientRect();
    const topRes = this.opts.reserveTop || 0;
    this.el.width  = Math.max(r.width, 100);
    this.el.height = Math.max(r.height - topRes, 100);
    this.draw();
  }

  toWorld(cx, cy) {
    return { x: (cx - this.tx) / this.scale, y: (cy - this.ty) / this.scale };
  }

  nodeAt(cx, cy) {
    const w = this.toWorld(cx, cy);
    for (const n of window.graphState.nodes) {
      if (Math.hypot(n.x - w.x, n.y - w.y) <= (NODE_R + 4) / this.scale) return n;
    }
    return null;
  }

  _initEvents() {
    this.el.addEventListener('mousedown',  e => this._onDown(e));
    this.el.addEventListener('mousemove',  e => this._onMove(e));
    this.el.addEventListener('mouseup',    e => this._onUp(e));
    this.el.addEventListener('mouseleave', () => { this.hoveredNode = null; this.draw(); });
    this.el.addEventListener('wheel',      e => this._onWheel(e), { passive: false });
  }

  _xy(e) {
    const r = this.el.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  }

  _onDown(e) {
    const [cx, cy] = this._xy(e);
    const hit = this.nodeAt(cx, cy);
    this.draggingNode = hit || null;
    if (!hit) this.panStart = [cx - this.tx, cy - this.ty];
    if (this.opts.onDown) this.opts.onDown(e, cx, cy, hit);
  }

  _onMove(e) {
    const [cx, cy] = this._xy(e);
    if (this.draggingNode) {
      const w = this.toWorld(cx, cy);
      this.draggingNode.x = w.x;
      this.draggingNode.y = w.y;
      this.draw();
    } else if (this.panStart) {
      this.tx = cx - this.panStart[0];
      this.ty = cy - this.panStart[1];
      this.draw();
    } else {
      const h = this.nodeAt(cx, cy);
      if (h !== this.hoveredNode) { this.hoveredNode = h; this.draw(); }
    }
  }

  _onUp(e) {
    const [cx, cy] = this._xy(e);
    const hit = this.nodeAt(cx, cy);
    if (this.opts.onUp) this.opts.onUp(e, cx, cy, hit);
    this.draggingNode = null;
    this.panStart     = null;
  }

  _onWheel(e) {
    e.preventDefault();
    const [cx, cy] = this._xy(e);
    const delta = e.deltaY < 0 ? 1.12 : 0.9;
    this.tx    = cx - (cx - this.tx) * delta;
    this.ty    = cy - (cy - this.ty) * delta;
    this.scale *= delta;
    this.draw();
  }

  // Load graph from server data — always recompute layout
  loadGraph(g) {
    window.graphState.nodes    = g.nodes.map(n => ({ id: n.id, x: 0, y: 0 }));
    window.graphState.edges    = g.edges.map(e => ({ u: e.u, v: e.v, w: e.w }));
    window.graphState.directed = g.directed;
    this.clearOverlay();
    this.tx = 0; this.ty = 0; this.scale = 1;
    computeLayout(window.graphState.nodes, this.el.width, this.el.height);
    this.draw();
  }

  clearOverlay() {
    this.visited.clear(); this.pathNodes.clear();
    this.pathEdges.clear(); this.currentNode = null;
    this.failedEdges.clear();
  }

  setPath(arr) {
    this.pathNodes = new Set(arr);
    this.pathEdges = new Set();
    for (let i = 0; i < arr.length - 1; i++) {
      this.pathEdges.add(`${arr[i]}-${arr[i+1]}`);
    }
  }

  setSrcDst(s, d) { this._src = s; this._dst = d; }

  // ── Drawing ───────────────────────────────────────────
  draw() {
    const { ctx, el } = this;
    ctx.clearRect(0, 0, el.width, el.height);

    // Subtle dot grid background
    this._drawGrid();

    ctx.save();
    ctx.translate(this.tx, this.ty);
    ctx.scale(this.scale, this.scale);
    this._drawEdges();
    this._drawNodes();
    ctx.restore();
  }

  _drawGrid() {
    const { ctx, el } = this;
    const step = 30;
    ctx.fillStyle = '#2E3048';
    for (let x = this.tx % step; x < el.width; x += step) {
      for (let y = this.ty % step; y < el.height; y += step) {
        ctx.beginPath();
        ctx.arc(x, y, 0.8, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  _drawEdges() {
    const { ctx } = this;
    const directed = window.graphState.directed;
    const nodeMap = {};
    for (const n of window.graphState.nodes) nodeMap[n.id] = n;

    // Detect parallel edges for offset
    const edgeCount = {};
    for (const e of window.graphState.edges) {
      const key = `${Math.min(e.u,e.v)}-${Math.max(e.u,e.v)}`;
      edgeCount[key] = (edgeCount[key] || 0) + 1;
    }
    const edgeIdx = {};

    for (const e of window.graphState.edges) {
      const src = nodeMap[e.u], dst = nodeMap[e.v];
      if (!src || !dst) continue;

      const isPath   = this.pathEdges.has(`${e.u}-${e.v}`);
      const isFailed = this.failedEdges.has(`${e.u}-${e.v}`);
      const key = `${Math.min(e.u,e.v)}-${Math.max(e.u,e.v)}`;
      edgeIdx[key] = (edgeIdx[key] || 0);

      const dx = dst.x - src.x, dy = dst.y - src.y;
      const len = Math.hypot(dx, dy) || 1;
      // Only offset if there's a reverse edge too
      const hasReverse = edgeCount[key] > 1;
      const offset = hasReverse ? (edgeIdx[key] === 0 ? 7 : -7) : 0;
      edgeIdx[key]++;
      const nx = -dy / len * offset, ny = dx / len * offset;

      // Draw from node border to node border
      const angle = Math.atan2(dst.y - src.y, dst.x - src.x);
      const sx = src.x + Math.cos(angle) * NODE_R + nx;
      const sy = src.y + Math.sin(angle) * NODE_R + ny;
      const ex = dst.x - Math.cos(angle) * (NODE_R + (directed ? 8 : 0)) + nx;
      const ey = dst.y - Math.sin(angle) * (NODE_R + (directed ? 8 : 0)) + ny;

      ctx.beginPath();
      ctx.strokeStyle = isFailed ? C.eFail : isPath ? C.ePath : C.eDef;
      ctx.lineWidth   = isPath ? 2.5 : 1.5;
      ctx.setLineDash(isFailed ? [5, 4] : []);
      ctx.moveTo(sx, sy);
      ctx.lineTo(ex, ey);
      ctx.stroke();
      ctx.setLineDash([]);

      // Arrow head
      if (directed && !isFailed) {
        const ax = ex, ay = ey;
        const arrowLen = 8, arrowWid = 4;
        ctx.beginPath();
        ctx.moveTo(ax, ay);
        ctx.lineTo(ax - arrowLen * Math.cos(angle - 0.38), ay - arrowLen * Math.sin(angle - 0.38));
        ctx.lineTo(ax - arrowLen * Math.cos(angle + 0.38), ay - arrowLen * Math.sin(angle + 0.38));
        ctx.closePath();
        ctx.fillStyle = isPath ? C.ePath : C.eDef;
        ctx.fill();
      }

      // Weight label — midpoint, clean background chip
      const mx = (sx + ex) / 2, my = (sy + ey) / 2;
      const label = String(e.w);
      const fs = Math.max(9, Math.min(11, 11 / this.scale));
      ctx.font = `${fs}px 'Courier New', monospace`;
      const tw = ctx.measureText(label).width;
      ctx.fillStyle = '#1C1E2E';
      ctx.fillRect(mx - tw/2 - 2, my - fs, tw + 4, fs + 2);
      ctx.fillStyle = isPath ? C.tPathE : C.tEdge;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(label, mx, my - fs/2 + 1);
    }
    ctx.textBaseline = 'alphabetic';
  }

  _drawNodes() {
    const { ctx } = this;
    for (const n of window.graphState.nodes) {
      const isSrc  = n.id === this._src;
      const isDst  = n.id === this._dst;
      const isCur  = n.id === this.currentNode;
      const isPath = this.pathNodes.has(n.id) && !isSrc && !isDst;
      const isVis  = this.visited.has(n.id) && !isSrc && !isDst && !isPath;
      const isHov  = n === this.hoveredNode;
      const isSel  = n === this.selectedNode;

      // Determine fill and border
      let fill   = C.nDef;
      let border = C.bDef;
      let borderW = 1.5;

      if (isSrc)       { fill = C.nSrc;   border = C.bSrc;   borderW = 2.5; }
      else if (isDst)  { fill = C.nDst;   border = C.bDst;   borderW = 2.5; }
      else if (isCur)  { fill = C.nCur;   border = C.bCur;   borderW = 2.5; }
      else if (isPath) { fill = C.nPath;  border = C.bPath;  borderW = 2.5; }
      else if (isVis)  { fill = C.nVisit; border = C.bVisit; borderW = 2;   }
      else if (isHov || isSel) { fill = C.nHover; borderW = 2; }

      // If selected (edge-drawing), dashed border
      if (isSel && !isSrc && !isDst) border = '#FFFFFF';

      ctx.beginPath();
      ctx.arc(n.x, n.y, NODE_R, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();

      // Border
      ctx.beginPath();
      ctx.arc(n.x, n.y, NODE_R, 0, Math.PI * 2);
      ctx.strokeStyle = border;
      ctx.lineWidth   = borderW;
      if (isSel) ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      // State indicator tick mark (top-right small dot for visited)
      if (isVis || isPath || isCur) {
        ctx.beginPath();
        ctx.arc(n.x + NODE_R * 0.65, n.y - NODE_R * 0.65, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = border;
        ctx.fill();
      }

      // Node label — ID
      const fs = Math.max(10, Math.min(13, 13 / this.scale));
      ctx.fillStyle = '#FFFFFF';
      ctx.font      = `bold ${fs}px 'Courier New', monospace`;
      ctx.textAlign    = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(n.id, n.x, n.y);
    }
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign    = 'left';
  }
}

window.GraphCanvas = GraphCanvas;
