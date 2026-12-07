import { useMemo } from 'react';
import type { IterationStats } from '../contracts/types';

interface SeriesInput {
  label: string;
  color: string;
  history: IterationStats[];
  dashed?: boolean;
}

interface ConvergenceChartProps {
  series: SeriesInput[];
  bksCost?: number | null;
  height?: number;
  showEntropy?: boolean;
  theme?: 'dark' | 'light';
  title?: string;
}

export function ConvergenceChart({
  series,
  bksCost = null,
  height = 220,
  showEntropy = true,
  theme = 'dark',
  title = 'Objective Cost Convergence (Validated Best-So-Far)',
}: ConvergenceChartProps) {
  const isLight = theme === 'light';
  const width = 620;
  const pad = { top: 24, right: showEntropy ? 48 : 20, bottom: 32, left: 52 };

  const layout = useMemo(() => {
    const validSeries = series.filter((s) => s.history.length > 0);
    if (validSeries.length === 0) {
      return null;
    }
    let minIter = Infinity;
    let maxIter = -Infinity;
    let minCost = bksCost != null && bksCost > 0 ? bksCost : Infinity;
    let maxCost = -Infinity;

    for (const s of validSeries) {
      for (const h of s.history) {
        minIter = Math.min(minIter, h.iteration);
        maxIter = Math.max(maxIter, h.iteration);
        if (h.best_cost != null) {
          minCost = Math.min(minCost, h.best_cost);
          maxCost = Math.max(maxCost, h.best_cost);
        }
        if (h.iter_best_cost != null) {
          maxCost = Math.max(maxCost, h.iter_best_cost);
          minCost = Math.min(minCost, h.iter_best_cost);
        }
      }
    }

    if (!Number.isFinite(minCost) || !Number.isFinite(maxCost)) return null;
    if (maxIter === minIter) maxIter = minIter + 1;
    if (maxCost === minCost) {
      maxCost += 10;
      minCost = Math.max(0, minCost - 10);
    }
    const costSpan = maxCost - minCost;
    const yMin = Math.max(0, minCost - costSpan * 0.08);
    const yMax = maxCost + costSpan * 0.08;

    const plotW = width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;

    const sx = (iter: number) => pad.left + ((iter - minIter) / (maxIter - minIter)) * plotW;
    const sy = (cost: number) => pad.top + (1 - (cost - yMin) / (yMax - yMin)) * plotH;
    const syEnt = (ent: number) => pad.top + (1 - Math.max(0, Math.min(1, ent))) * plotH;

    return { validSeries, minIter, maxIter, yMin, yMax, sx, sy, syEnt, plotW, plotH };
  }, [series, bksCost, height, pad.bottom, pad.left, pad.right, pad.top]);

  if (!layout) {
    return (
      <div
        className="panel-solid"
        style={{
          height,
          display: 'grid',
          placeItems: 'center',
          color: 'var(--ivory-muted)',
          fontSize: '0.84rem',
          padding: '1rem',
        }}
      >
        No iteration history recorded yet — run an ACO solver or select a trace.
      </div>
    );
  }

  const { validSeries, minIter, maxIter, yMin, yMax, sx, sy, syEnt, plotW, plotH } = layout;
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => yMin + t * (yMax - yMin));
  const xTicks = [minIter, Math.round((minIter + maxIter) / 2), maxIter];

  return (
    <div style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem', flexWrap: 'wrap', gap: '0.4rem' }}>
        <span style={{ fontSize: '0.78rem', fontWeight: 600, color: isLight ? '#000000' : '#FFFFFF' }}>{title}</span>
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', fontSize: '0.72rem' }}>
          {validSeries.map((s) => (
            <span key={s.label} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', color: isLight ? '#52576A' : '#C2C6D4' }}>
              <span style={{ width: 12, height: 3, background: s.color, display: 'inline-block' }} />
              {s.label}
            </span>
          ))}
          {bksCost != null && (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', color: '#7D39EB', fontWeight: 600 }}>
              <span style={{ width: 12, borderTop: '2px dashed #7D39EB', display: 'inline-block' }} />
              BKS ({bksCost})
            </span>
          )}
        </div>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={title}
        style={{
          width: '100%',
          height: 'auto',
          display: 'block',
          background: isLight ? '#FFFFFF' : '#090A0F',
          borderRadius: 12,
          border: isLight ? '1px solid #DCDFE9' : '1px solid rgba(125, 57, 235, 0.3)',
        }}
      >
        {yTicks.map((val, idx) => {
          const y = sy(val);
          return (
            <g key={idx}>
              <line x1={pad.left} y1={y} x2={pad.left + plotW} y2={y} stroke={isLight ? '#ECEEF6' : 'rgba(255,255,255,0.08)'} />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize={10} fill={isLight ? '#52576A' : '#C2C6D4'} className="font-mono">
                {Math.round(val)}
              </text>
            </g>
          );
        })}

        {xTicks.map((it, idx) => {
          const x = sx(it);
          return (
            <g key={idx}>
              <line x1={x} y1={pad.top} x2={x} y2={pad.top + plotH} stroke={isLight ? '#F1F2F8' : 'rgba(255,255,255,0.05)'} />
              <text x={x} y={height - 10} textAnchor="middle" fontSize={10} fill={isLight ? '#52576A' : '#C2C6D4'} className="font-mono">
                it {it}
              </text>
            </g>
          );
        })}

        {bksCost != null && bksCost >= yMin && bksCost <= yMax && (
          <g>
            <line
              x1={pad.left}
              y1={sy(bksCost)}
              x2={pad.left + plotW}
              y2={sy(bksCost)}
              stroke="#7D39EB"
              strokeDasharray="6 4"
              strokeWidth={1.6}
            />
          </g>
        )}

        {showEntropy && validSeries[0].history.length > 1 && (
          <path
            d={validSeries[0].history
              .map((h, i) => `${i === 0 ? 'M' : 'L'} ${sx(h.iteration).toFixed(1)} ${syEnt(h.normalized_entropy).toFixed(1)}`)
              .join(' ')}
            fill="none"
            stroke={isLight ? 'rgba(125, 57, 235, 0.35)' : 'rgba(198, 255, 51, 0.35)'}
            strokeWidth={1.3}
            strokeDasharray="3 3"
          />
        )}

        {validSeries.map((s) => {
          const bestPts = s.history.filter((h) => h.best_cost != null);
          const iterPts = s.history.filter((h) => h.iter_best_cost != null);
          return (
            <g key={s.label}>
              {validSeries.length === 1 && iterPts.length > 1 && (
                <path
                  d={iterPts
                    .map((h, i) => `${i === 0 ? 'M' : 'L'} ${sx(h.iteration).toFixed(1)} ${sy(h.iter_best_cost!).toFixed(1)}`)
                    .join(' ')}
                  fill="none"
                  stroke={s.color}
                  strokeOpacity={0.35}
                  strokeWidth={1.2}
                />
              )}
              {bestPts.length > 0 && (
                <path
                  d={bestPts
                    .map((h, i) => `${i === 0 ? 'M' : 'L'} ${sx(h.iteration).toFixed(1)} ${sy(h.best_cost!).toFixed(1)}`)
                    .join(' ')}
                  fill="none"
                  stroke={s.color}
                  strokeWidth={2.2}
                  strokeDasharray={s.dashed ? '6 4' : undefined}
                />
              )}
            </g>
          );
        })}

        {showEntropy && (
          <text x={width - 6} y={pad.top + 8} textAnchor="end" fontSize={9.5} fill="#94A3B8" className="font-mono">
            H_norm
          </text>
        )}
      </svg>
    </div>
  );
}
