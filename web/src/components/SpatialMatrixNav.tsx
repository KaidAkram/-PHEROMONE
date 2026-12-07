import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import './spatialMatrix.css';

export interface SpatialMatrixTile {
  id: string;
  kicker: string;
  title: string;
  subtitle: string;
  to: string;
  col: number;
  row: number;
  heightRatio: number;
  highlight?: boolean;
  calloutSide?: 'left' | 'right';
}

// Navigation descriptions carry no manually transcribed scientific measurements.
const TILES: SpatialMatrixTile[] = [
  { id: 'problem', kicker: 'Problem', title: 'The routing problem', subtitle: 'One depot, many customers, a shared vehicle capacity.', to: '/present?chapter=1', col: 0, row: 0, heightRatio: .56 },
  { id: 'decision', kicker: 'Decision', title: 'A feasible decision', subtitle: 'Inspect an actual recorded choice and its capacity mask.', to: '/present?chapter=4', col: 1, row: 0, heightRatio: .92 },
  { id: 'memory', kicker: 'Memory', title: 'AS & ACS', subtitle: 'Two distinct ways to construct solutions and update shared trails.', to: '/present?chapter=8', col: 2, row: 0, heightRatio: .66 },
  { id: 'search', kicker: 'Refinement', title: 'Local search', subtitle: '2-opt, relocate and swap improve validated route assignments.', to: '/present?chapter=12', col: 0, row: 1, heightRatio: .72 },
  { id: 'proof', kicker: 'Correctness', title: 'Exact proof', subtitle: 'Understand the tiny-instance DP and independent MILP oracle.', to: '/present?chapter=9', col: 1, row: 1, heightRatio: .46 },
  { id: 'laboratory', kicker: 'Explore', title: 'Live laboratory', subtitle: 'Edit a scenario, run the solver and inspect the resulting events.', to: '/lab', col: 2, row: 1, heightRatio: 1, highlight: true },
  { id: 'evidence', kicker: 'Experiments', title: 'Research evidence', subtitle: 'Compare budgets, seed distributions and the limits of the results.', to: '/research', col: 0, row: 2, heightRatio: .64 },
  { id: 'presenter', kicker: 'Explain', title: '18-chapter defense', subtitle: 'A guided argument with equations, recorded traces and a theory sandbox.', to: '/present?chapter=1', col: 1, row: 2, heightRatio: .84 },
  { id: 'reproduce', kicker: 'Methods', title: 'Reproduce the work', subtitle: 'Find the contracts, local launch commands and scientific boundaries.', to: '/docs', col: 2, row: 2, heightRatio: .48 },
];

function Prism({ mode, heightRatio, selected }: { mode: '2d' | '3d'; heightRatio: number; selected: boolean }) {
  const rise = mode === '3d' ? 9 + heightRatio * 24 + (selected ? 5 : 0) : 0;
  const base = mode === '3d' ? [[20, 58], [97, 38], [142, 56], [65, 78]] : [[23, 34], [137, 34], [137, 78], [23, 78]];
  const top = base.map(([x, y]) => [x, y - rise]);
  const points = (arr: number[][]) => arr.map(p => p.join(',')).join(' ');
  return (
    <svg viewBox="0 0 160 100" className="matrix-prism" aria-hidden="true">
      <path d="M12 84H149" className="matrix-datum" />
      <polygon points={points([top[2], top[3], base[3], base[2]])} className="matrix-prism-front" />
      <polygon points={points([top[0], top[3], base[3], base[0]])} className="matrix-prism-side" />
      <polygon points={points(top)} className="matrix-prism-top" />
      {mode === '3d' && <path d={`M${top[1].join(',')}L${base[1].join(',')}`} className="matrix-hidden-edge" />}
      <circle cx={(top[0][0] + top[2][0]) / 2} cy={(top[0][1] + top[2][1]) / 2} r={selected ? 3 : 2} className="matrix-point" />
    </svg>
  );
}

/** Original architectural index; the prisms are navigation, never solver telemetry. */
export function SpatialMatrixNav({ mode, onSelectTile }: { mode: '2d' | '3d'; onSelectTile?: (tile: SpatialMatrixTile) => void }) {
  const planeRef = useRef<HTMLDivElement | null>(null);
  const [activeId, setActiveId] = useState('laboratory');
  const active = TILES.find(t => t.id === activeId) ?? TILES[5];
  return (
    <div ref={planeRef} className={`spatial-matrix spatial-matrix--${mode}`}
      onPointerMove={(event) => {
        if (mode !== '3d' || event.pointerType !== 'mouse' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
        const rect = event.currentTarget.getBoundingClientRect();
        event.currentTarget.style.setProperty('--atlas-tilt-x', `${-((event.clientY - rect.top) / rect.height - .5) * 7}deg`);
        event.currentTarget.style.setProperty('--atlas-tilt-y', `${((event.clientX - rect.left) / rect.width - .5) * 9}deg`);
      }}
      onPointerLeave={() => { planeRef.current?.style.setProperty('--atlas-tilt-x', '0deg'); planeRef.current?.style.setProperty('--atlas-tilt-y', '0deg'); }}>
      <div className="spatial-matrix-heading"><span>Research atlas</span><span>{mode === '3d' ? 'Spatial index' : 'Plan view'}</span></div>
      <nav className="spatial-matrix-grid" aria-label="PHEROMONE research modules">
        {TILES.map(tile => (
          <Link key={tile.id} to={tile.to} className={`spatial-matrix-tile${activeId === tile.id ? ' is-active' : ''}`}
            aria-label={`${tile.kicker}: ${tile.title}`} onMouseEnter={() => setActiveId(tile.id)} onFocus={() => setActiveId(tile.id)} onClick={() => onSelectTile?.(tile)}>
            <Prism mode={mode} heightRatio={tile.heightRatio} selected={activeId === tile.id} />
            <span className="matrix-tile-category">{tile.kicker}</span><span className="matrix-tile-title">{tile.title}</span>
          </Link>
        ))}
      </nav>
      <div className="spatial-matrix-caption"><div><strong>{active.title}</strong><p>{active.subtitle}</p></div><Link className="matrix-open-link" to={active.to}>Explore module</Link></div>
    </div>
  );
}
