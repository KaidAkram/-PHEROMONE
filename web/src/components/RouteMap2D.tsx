import { useMemo } from 'react';
import {
  getRouteStyle,
  getRouteColor,
  type CandidatesScoredPayload,
  type EdgePheromone,
  type Instance,
  type RouteDetail,
} from '../contracts/types';

export interface RouteMap2DProps {
  instance: Instance;
  routes: number[][];
  routeDetails?: RouteDetail[];
  pheromoneEdges?: EdgePheromone[];
  candidates?: CandidatesScoredPayload | null;
  selectedNode?: number | null;
  highlightRouteIdx?: number | null;
  highlightNode?: number | null;
  onSelectNode?: (index: number) => void;
  onSelectRoute?: (index: number | null) => void;
  showDepotCustomers?: boolean;
  showRoutes?: boolean;
  showPheromone?: boolean;
  showDemandLabels?: boolean;
  showRejectedCandidates?: boolean;
  pheromoneScale?: 'linear' | 'log';
  editable?: boolean;
  onAddCustomerAt?: (x: number, y: number) => void;
  theme?: 'dark' | 'light';
  title?: string;
  height?: number;
  fitContainer?: boolean;
}

export function RouteMap2D({
  instance,
  routes,
  pheromoneEdges = [],
  candidates = null,
  selectedNode = null,
  highlightRouteIdx = null,
  highlightNode = null,
  onSelectNode,
  onSelectRoute,
  showDepotCustomers = true,
  showRoutes = true,
  showPheromone = true,
  showDemandLabels = true,
  showRejectedCandidates = true,
  pheromoneScale = 'linear',
  editable = false,
  onAddCustomerAt,
  theme = 'dark',
  title = 'CVRP Graph & Pheromone Projection (2D Vector)',
  height = 420,
  fitContainer = false,
}: RouteMap2DProps) {
  const isLight = theme === 'light';
  const width = 680;
  const pad = 48;

  // Deterministic circular layout if explicit matrix has no coordinates
  const coords = useMemo(() => {
    const hasCoords = instance.nodes.every((n) => n.x != null && n.y != null);
    if (hasCoords) {
      return instance.nodes.map((n) => ({ index: n.index, x: n.x as number, y: n.y as number }));
    }
    const nTot = instance.nodes.length;
    return instance.nodes.map((_, idx) => {
      if (idx === 0) return { index: 0, x: 50, y: 50 };
      const angle = ((idx - 1) / Math.max(1, nTot - 1)) * Math.PI * 2;
      return { index: idx, x: 50 + Math.cos(angle) * 38, y: 50 + Math.sin(angle) * 38 };
    });
  }, [instance]);

  const bounds = useMemo(() => {
    let minX = Infinity,
      maxX = -Infinity,
      minY = Infinity,
      maxY = -Infinity;
    for (const c of coords) {
      minX = Math.min(minX, c.x);
      maxX = Math.max(maxX, c.x);
      minY = Math.min(minY, c.y);
      maxY = Math.max(maxY, c.y);
    }
    if (!Number.isFinite(minX)) {
      minX = 0; maxX = 100; minY = 0; maxY = 100;
    }
    const spanX = Math.max(10, maxX - minX);
    const spanY = Math.max(10, maxY - minY);
    const scale = Math.min((width - pad * 2) / spanX, (height - pad * 2) / spanY);
    const ox = (width - spanX * scale) / 2;
    const oy = (height - spanY * scale) / 2;
    const toSvg = (x: number, y: number) => ({
      sx: ox + (x - minX) * scale,
      sy: height - (oy + (y - minY) * scale),
    });
    const toData = (sx: number, sy: number) => ({
      x: Math.round(minX + (sx - ox) / scale),
      y: Math.round(minY + (height - sy - oy) / scale),
    });
    return { toSvg, toData };
  }, [coords, height]);

  const maxTau = useMemo(
    () => pheromoneEdges.reduce((m, e) => Math.max(m, e.tau), 1e-12),
    [pheromoneEdges]
  );

  const candMap = useMemo(() => {
    const map = new Map<number, { feasible: boolean; reason: string | null; prob: number }>();
    if (candidates) {
      for (const c of candidates.candidates) {
        map.set(c.node, { feasible: c.feasible, reason: c.mask_reason, prob: c.prob });
      }
    }
    return map;
  }, [candidates]);

  const handleSvgClick = (e: React.MouseEvent<SVGSVGElement>) => {
    if (!editable || !onAddCustomerAt) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const sx = ((e.clientX - rect.left) / rect.width) * width;
    const sy = ((e.clientY - rect.top) / rect.height) * height;
    const pt = bounds.toData(sx, sy);
    onAddCustomerAt(pt.x, pt.y);
  };

  return (
    <div style={{ width: '100%', height: fitContainer ? '100%' : undefined, display: fitContainer ? 'flex' : undefined, flexDirection: 'column', minHeight: 0 }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="route-map-vector"
        role={onSelectNode || editable ? 'group' : 'img'}
        aria-label={title}
        onClick={handleSvgClick}
        style={{
          width: '100%',
          height: fitContainer ? '100%' : 'auto',
          minHeight: 0,
          flex: fitContainer ? '1 1 0' : undefined,
          display: 'block',
          background: isLight ? '#F8F9FD' : '#090A0F',
          borderRadius: 12,
          border: isLight ? '1px solid #DCDFE9' : '1px solid rgba(112, 150, 177, 0.34)',
          cursor: editable ? 'crosshair' : 'default',
        }}
      >
        {/* Subtle grid */}
        {Array.from({ length: 11 }, (_, i) => {
          const x = (width / 10) * i;
          return <line key={`gx-${i}`} x1={x} y1={0} x2={x} y2={height} stroke={isLight ? 'rgba(125,57,235,0.08)' : 'rgba(255,255,255,0.045)'} />;
        })}
        {Array.from({ length: 7 }, (_, i) => {
          const y = (height / 6) * i;
          return <line key={`gy-${i}`} x1={0} y1={y} x2={width} y2={y} stroke={isLight ? 'rgba(125,57,235,0.08)' : 'rgba(255,255,255,0.045)'} />;
        })}

        {/* Layer 1: Independent Pheromone Matrix Edges */}
        {showPheromone &&
          pheromoneEdges.map((ed) => {
            const cu = coords[ed.u];
            const cv = coords[ed.v];
            if (!cu || !cv) return null;
            const pu = bounds.toSvg(cu.x, cu.y);
            const pv = bounds.toSvg(cv.x, cv.y);
            const ratio =
              pheromoneScale === 'log'
                ? Math.log10(1 + (9 * ed.tau) / maxTau)
                : Math.min(1, ed.tau / maxTau);
            if (ratio < 0.03) return null;
            return (
              <line
                key={`tau-${ed.u}-${ed.v}`}
                x1={pu.sx}
                y1={pu.sy}
                x2={pv.sx}
                y2={pv.sy}
                stroke={isLight ? (ratio > 0.55 ? '#35654D' : '#496C87') : (ratio > 0.55 ? '#B6DFC3' : '#496C87')}
                strokeOpacity={0.1 + ratio * 0.42}
                strokeWidth={0.7 + ratio * 2.4}
                strokeLinecap="round"
              />
            );
          })}

        {/* Layer 2: Validated Piecewise Routes */}
        {showRoutes &&
          routes.map((stops, rIdx) => {
            if (!stops.length) return null;
            const style = getRouteStyle(rIdx);
            const routeStroke = getRouteColor(rIdx, isLight);
            const dimmed = highlightRouteIdx != null && highlightRouteIdx !== rIdx;
            const focused = highlightRouteIdx === rIdx;
            const full = [0, ...stops, 0];
            if (full.some((idx) => !coords[idx])) return null;
            const d = full
              .map((idx, k) => {
                const c = coords[idx];
                const pt = bounds.toSvg(c.x, c.y);
                return `${k === 0 ? 'M' : 'L'} ${pt.sx.toFixed(1)} ${pt.sy.toFixed(1)}`;
              })
              .join(' ');
            return (
              <path
                key={`route-${rIdx}`}
                d={d}
                fill="none"
                stroke={routeStroke}
                strokeWidth={focused ? 3.8 : dimmed ? 1.4 : 2.7}
                strokeDasharray={style.dashArray === 'none' ? undefined : style.dashArray}
                strokeLinejoin="round"
                strokeOpacity={dimmed ? 0.22 : 0.96}
                onClick={onSelectRoute ? (e) => { e.stopPropagation(); onSelectRoute(focused ? null : rIdx); } : undefined}
                style={{ cursor: onSelectRoute ? 'pointer' : undefined }}
              />
            );
          })}

        {/* Layer 3: Rejected / Masked Candidate Highlight */}
        {showRejectedCandidates &&
          candidates &&
          coords[candidates.current_node] &&
          candidates.candidates.map((cand) => {
            const fromPt = bounds.toSvg(
              coords[candidates.current_node].x,
              coords[candidates.current_node].y
            );
            const toPt = bounds.toSvg(coords[cand.node].x, coords[cand.node].y);
            if (!cand.feasible && cand.mask_reason === 'exceeds_capacity') {
              return (
                <g key={`rej-${cand.node}`}>
                  <line
                    x1={fromPt.sx}
                    y1={fromPt.sy}
                    x2={toPt.sx}
                    y2={toPt.sy}
                    stroke="#EF4444"
                    strokeWidth={1.7}
                    strokeDasharray="4 4"
                    strokeOpacity={0.8}
                  />
                  <circle
                    cx={toPt.sx}
                    cy={toPt.sy}
                    r={13}
                    fill="none"
                    stroke="#EF4444"
                    strokeWidth={1.7}
                    strokeDasharray="3 2"
                  />
                </g>
              );
            }
            if (cand.feasible && cand.node === candidates.chosen_node) {
              return (
                <line
                  key={`chosen-${cand.node}`}
                  x1={fromPt.sx}
                  y1={fromPt.sy}
                  x2={toPt.sx}
                  y2={toPt.sy}
                  stroke={isLight ? '#000000' : '#B6DFC3'}
                  strokeWidth={3.4}
                />
              );
            }
            return null;
          })}

        {/* Layer 4: Depot & Customers with smart bounds/collision avoidance */}
        {showDepotCustomers && (() => {
          const placedBoxes: { x0: number; y0: number; x1: number; y1: number }[] = [];
          const svgPts = instance.nodes.map((node) => {
            const c = coords[node.index];
            return c ? bounds.toSvg(c.x, c.y) : null;
          });
          // Register all node circles so demand labels never overlap adjacent circles
          svgPts.forEach((pt, idx) => {
            if (!pt) return;
            const rr = idx === 0 ? 12 : Math.max(5.5, Math.min(11, 4.5 + (instance.nodes[idx].demand / Math.max(1, instance.capacity)) * 10));
            placedBoxes.push({ x0: pt.sx - rr - 2, y0: pt.sy - rr - 2, x1: pt.sx + rr + 2, y1: pt.sy + rr + 2 });
          });

          const overlaps = (box: { x0: number; y0: number; x1: number; y1: number }) =>
            box.x0 < 6 || box.x1 > width - 6 || box.y0 < 8 || box.y1 > height - 6 ||
            placedBoxes.some((b) => !(box.x1 < b.x0 || box.x0 > b.x1 || box.y1 < b.y0 || box.y0 > b.y1));

          const depotPt = svgPts[0];
          const depotBelowClear = depotPt ? !overlaps({ x0: depotPt.sx - 38, y0: depotPt.sy + 12, x1: depotPt.sx + 38, y1: depotPt.sy + 27 }) : true;
          const depotLabelY = depotPt ? (depotBelowClear ? Math.min(height - 10, depotPt.sy + 21) : Math.max(16, depotPt.sy - 15)) : 0;
          if (depotPt) {
            placedBoxes.push({ x0: depotPt.sx - 40, y0: depotLabelY - 11, x1: depotPt.sx + 40, y1: depotLabelY + 4 });
          }

          return instance.nodes.map((node) => {
            const pt = svgPts[node.index];
            if (!pt) return null;
            const isSel = selectedNode === node.index || highlightNode === node.index;
            const candInfo = candMap.get(node.index);

            if (node.is_depot) {
              return (
                <g
                  key="depot"
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelectNode?.(0);
                  }}
                  role={onSelectNode ? 'button' : undefined}
                  tabIndex={onSelectNode ? 0 : undefined}
                  aria-label={`Depot ${String(node.original_id)}`}
                  onKeyDown={(event) => { if (onSelectNode && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); onSelectNode(0); } }}
                  style={{ cursor: onSelectNode ? 'pointer' : 'default' }}
                >
                  <rect
                    x={pt.sx - 10}
                    y={pt.sy - 10}
                    width={20}
                    height={20}
                    rx={6}
                    fill="#496C87"
                    stroke={isSel ? '#B6DFC3' : (isLight ? '#000000' : '#FFFFFF')}
                    strokeWidth={isSel ? 2.8 : 1.6}
                  />
                  <text
                    x={pt.sx}
                    y={pt.sy + 3.5}
                    textAnchor="middle"
                    fontSize={10}
                    fontWeight={700}
                    fill="#FFFFFF"
                    className="font-mono"
                  >
                    0
                  </text>
                  <text
                    x={pt.sx}
                    y={depotLabelY}
                    textAnchor="middle"
                    fontSize={11}
                    fontWeight={700}
                    fill={isLight ? '#000000' : '#B6DFC3'}
                    className="font-mono"
                    style={{ paintOrder: 'stroke', stroke: isLight ? '#F8F9FD' : '#090A0F', strokeWidth: 3 }}
                  >
                    DEPOT ({String(node.original_id)})
                  </text>
                </g>
              );
            }

            const r = Math.max(5.5, Math.min(11, 4.5 + (node.demand / Math.max(1, instance.capacity)) * 10));
            let qPos: { x: number; y: number } | null = null;
            if (showDemandLabels) {
              const offsets = [
                { x: pt.sx, y: pt.sy + r + 11 },
                { x: pt.sx, y: pt.sy - r - 6 },
                { x: pt.sx + r + 15, y: pt.sy + 4 },
                { x: pt.sx - r - 15, y: pt.sy + 4 },
              ];
              for (const candOff of offsets) {
                const box = { x0: candOff.x - 16, y0: candOff.y - 9, x1: candOff.x + 16, y1: candOff.y + 3 };
                if (!overlaps(box)) {
                  qPos = candOff;
                  placedBoxes.push(box);
                  break;
                }
              }
            }

            return (
              <g
                key={`node-${node.index}`}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectNode?.(node.index);
                }}
                role={onSelectNode ? 'button' : undefined}
                tabIndex={onSelectNode ? 0 : undefined}
                aria-label={`Customer ${node.index}, demand ${node.demand}`}
                onKeyDown={(event) => { if (onSelectNode && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); onSelectNode(node.index); } }}
                style={{ cursor: onSelectNode ? 'pointer' : 'default' }}
              >
                {isSel && <circle cx={pt.sx} cy={pt.sy} r={r + 5.5} fill="none" stroke="#B6DFC3" strokeWidth={2.5} />}
                <circle
                  cx={pt.sx}
                  cy={pt.sy}
                  r={r}
                  fill={
                    candidates?.current_node === node.index
                      ? '#B6DFC3'
                      : candInfo && !candInfo.feasible && candInfo.reason === 'exceeds_capacity'
                        ? (isLight ? '#FEE2E2' : '#331A22')
                        : (isLight ? '#FFFFFF' : '#132132')
                  }
                  stroke={
                    candInfo && !candInfo.feasible && candInfo.reason === 'exceeds_capacity'
                      ? '#EF4444'
                      : highlightNode === node.index
                        ? '#B6DFC3'
                        : (isLight ? '#496C87' : '#B6DFC3')
                  }
                  strokeWidth={2}
                />
                <text
                  x={pt.sx}
                  y={pt.sy + 3.2}
                  textAnchor="middle"
                  fontSize={10.5}
                  fontWeight={600}
                  fill={candidates?.current_node === node.index ? '#000000' : (isLight ? '#000000' : '#FFFFFF')}
                  className="font-mono"
                >
                  {node.index}
                </text>
                {qPos && (
                  <text
                    x={qPos.x}
                    y={qPos.y}
                    textAnchor="middle"
                    fontSize={10.5}
                    fill={isLight ? '#52576A' : '#C2C6D4'}
                    className="font-mono"
                  >
                    q={node.demand}
                  </text>
                )}
              </g>
            );
          });
        })()}
      </svg>

      {routes.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '0.45rem',
            marginTop: '0.5rem',
            alignItems: 'center',
            flexShrink: 0,
          }}
        >
          {routes.map((r, idx) => {
            const st = getRouteStyle(idx);
            const routeChipCol = getRouteColor(idx, isLight);
            return (
              <span
                key={`leg-${idx}`}
                className="badge"
                style={{
                  borderColor: routeChipCol,
                  color: routeChipCol,
                  background: isLight ? '#FFFFFF' : 'rgba(0,0,0,0.75)',
                  fontSize: '0.7rem',
                }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    width: 14,
                    height: 0,
                    borderTop: `2.5px ${st.dashArray === 'none' ? 'solid' : st.patternLabel === 'Dotted' ? 'dotted' : 'dashed'} ${routeChipCol}`,
                    display: 'inline-block',
                  }}
                />
                {st.badgeCode} ({st.patternLabel}) · {r.length} stops
              </span>
            );
          })}
        </div>
      )}
    </div>
  );
}
