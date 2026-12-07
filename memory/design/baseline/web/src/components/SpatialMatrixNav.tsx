import { useState } from 'react';
import { Link } from 'react-router-dom';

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

const DEFAULT_TILES: SpatialMatrixTile[] = [
  {
    id: 'm1',
    kicker: 'ACT I · PROBLEM',
    title: 'The City & Greedy Chaos',
    subtitle: 'NFN cost 458 vs optimal 2-route partitioning',
    to: '/present?chapter=1',
    col: 0,
    row: 0,
    heightRatio: 0.72,
    calloutSide: 'left',
  },
  {
    id: 'm2',
    kicker: 'ACT II · THEORY',
    title: 'Capacity Masking F_i',
    subtitle: 'Frozen tiny-6 step: p(2→4)=62.33%',
    to: '/present?chapter=4',
    col: 1,
    row: 0,
    heightRatio: 1.0,
    highlight: true,
    calloutSide: 'right',
  },
  {
    id: 'm3',
    kicker: 'ACT II · MEMORY',
    title: 'AS vs. ACS Equations',
    subtitle: 'Multi-ant deposit vs. q0 & xi local decay',
    to: '/present?chapter=8',
    col: 2,
    row: 0,
    heightRatio: 0.62,
  },
  {
    id: 'm4',
    kicker: 'FEATURED WORKBENCH',
    title: 'Interactive ACO Lab',
    subtitle: 'Live FastAPI SSE · Trace scrubber & Editor',
    to: '/lab',
    col: 0,
    row: 1,
    heightRatio: 0.88,
    highlight: true,
    calloutSide: 'left',
  },
  {
    id: 'm5',
    kicker: 'ACT III · HYBRID',
    title: '2-opt · Relocate · Swap',
    subtitle: 'Exact-delta basins: 458 → 364 (-20.52%)',
    to: '/present?chapter=12',
    col: 1,
    row: 1,
    heightRatio: 0.55,
  },
  {
    id: 'm6',
    kicker: 'FULL TALK · 18 CHAPTERS',
    title: 'Guided Deck Presenter',
    subtitle: '22m Lecture & 6m Cut · Theory Sandbox',
    to: '/present?chapter=1',
    col: 2,
    row: 1,
    heightRatio: 0.94,
    highlight: true,
    calloutSide: 'right',
  },
  {
    id: 'm7',
    kicker: 'STATISTICS & PROOFS',
    title: 'Research & Wilcoxon',
    subtitle: '2,483 runs · A-n32-k5 0.13% BKS gap',
    to: '/research',
    col: 0,
    row: 2,
    heightRatio: 0.65,
    calloutSide: 'left',
  },
  {
    id: 'm8',
    kicker: 'ARCHITECTURE',
    title: 'Docs, Schemas & CLI',
    subtitle: 'TSPLIB EUC_2D · HiGHS MILP & Validator',
    to: '/docs',
    col: 1,
    row: 2,
    heightRatio: 0.78,
  },
  {
    id: 'm9',
    kicker: 'HONEST LIMITS',
    title: 'Equal-Budget Tradeoffs',
    subtitle: '1.8s overhead at n≥100 · Scope bounds',
    to: '/present?chapter=17',
    col: 2,
    row: 2,
    heightRatio: 0.5,
    calloutSide: 'right',
  },
];

/**
 * Architectural 3x3 wireframe spatial navigator inspired by tubaozkan.com's 2D <-> 3D tile matrix.
 * Morphs cleanly between isometric 3D extruded wireframe prisms and an editorial 2D skewed grid.
 */
export function SpatialMatrixNav({
  mode,
  onSelectTile,
}: {
  mode: '2d' | '3d';
  onSelectTile?: (tile: SpatialMatrixTile) => void;
}) {
  const [hovered, setHovered] = useState<string | null>('m2');
  const activeTile = DEFAULT_TILES.find((t) => t.id === hovered) ?? DEFAULT_TILES[1];

  return (
    <div style={{ position: 'relative', width: '100%', padding: '0.5rem 0' }}>
      {/* Outer stage with perspective morph */}
      <div
        style={{
          position: 'relative',
          minHeight: 390,
          display: 'grid',
          placeItems: 'center',
          perspective: '1100px',
          overflow: 'visible',
        }}
      >
        {/* Subtle floating leader callouts on wide screens matching tubaozkan.com wireframe aesthetic */}
        <div
          className="hide-sm"
          style={{
            position: 'relative',
            width: 'min(100%, 440px)',
            aspectRatio: '1 / 1',
            display: 'grid',
            gridTemplateColumns: 'repeat(3, 1fr)',
            gridTemplateRows: 'repeat(3, 1fr)',
            gap: mode === '3d' ? '0.65rem' : '0.45rem',
            transform:
              mode === '3d'
                ? 'rotateX(52deg) rotateZ(-36deg) scale(0.84)'
                : 'perspective(900px) rotateX(4deg) skewX(-5deg) scale(0.95)',
            transformStyle: 'preserve-3d',
            transition: 'transform 620ms var(--ease-out-expo), gap 400ms ease',
          }}
        >
          {DEFAULT_TILES.map((t) => {
            const isHover = hovered === t.id;
            const depthPx = mode === '3d' ? Math.round(t.heightRatio * 48 + (isHover ? 18 : 0)) : 0;
            const skewMap = [
              'polygon(2% 4%, 98% 0%, 96% 97%, 0% 95%)',
              'polygon(0% 0%, 97% 4%, 100% 98%, 2% 96%)',
              'polygon(2% 2%, 96% 6%, 99% 95%, 1% 100%)',
            ];
            return (
              <Link
                key={t.id}
                to={t.to}
                onMouseEnter={() => setHovered(t.id)}
                onFocus={() => setHovered(t.id)}
                onClick={() => onSelectTile?.(t)}
                aria-label={`${t.kicker}: ${t.title}`}
                style={{
                  position: 'relative',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  padding: '0.6rem',
                  textDecoration: 'none',
                  color: 'var(--ivory)',
                  clipPath: mode === '2d' ? skewMap[(t.col + t.row) % skewMap.length] : undefined,
                  border: isHover
                    ? '1.5px solid rgba(56, 232, 176, 0.85)'
                    : t.highlight
                      ? '1px solid rgba(148, 179, 255, 0.45)'
                      : '1px solid rgba(148, 179, 255, 0.2)',
                  background: isHover
                    ? 'linear-gradient(155deg, rgba(44, 78, 168, 0.62), rgba(56, 232, 176, 0.18))'
                    : t.highlight
                      ? 'linear-gradient(160deg, rgba(31, 56, 122, 0.46), rgba(10, 17, 32, 0.82))'
                      : 'rgba(10, 18, 36, 0.65)',
                  boxShadow:
                    mode === '3d'
                      ? `${-depthPx * 0.35}px ${depthPx * 0.55}px 0px rgba(17, 34, 76, 0.85), ${
                          isHover ? '0 0 28px rgba(56, 232, 176, 0.22)' : '0 12px 24px rgba(2, 6, 16, 0.65)'
                        }`
                      : isHover
                        ? '0 0 24px rgba(92, 184, 255, 0.2)'
                        : 'none',
                  transform: `translateZ(${depthPx}px)`,
                  transformStyle: 'preserve-3d',
                  transition:
                    'transform 380ms var(--ease-out-expo), border-color 180ms ease, background 200ms ease, box-shadow 260ms ease',
                }}
              >
                <span
                  className="font-mono"
                  style={{
                    fontSize: '0.58rem',
                    letterSpacing: '0.07em',
                    color: isHover ? 'var(--mint)' : 'var(--blue)',
                    opacity: isHover || t.highlight || mode === '2d' ? 0.95 : 0.45,
                  }}
                >
                  {t.kicker.split('·')[0].trim()}
                </span>
                <span
                  style={{
                    fontFamily: 'var(--font-display)',
                    fontSize: '0.72rem',
                    fontWeight: 600,
                    lineHeight: 1.15,
                    color: isHover || mode === '2d' ? 'var(--ivory)' : 'rgba(237,239,233,0.7)',
                  }}
                >
                  {t.title}
                </span>
              </Link>
            );
          })}
        </div>

        {/* Mobile Fallback 3x3 Compact Grid */}
        <div
          className="show-mobile-flex"
          style={{
            width: '100%',
            display: undefined,
            flexWrap: 'wrap',
            gap: '0.5rem',
          }}
        >
          {DEFAULT_TILES.slice(0, 6).map((t) => (
            <Link
              key={t.id}
              to={t.to}
              className="wireframe-card"
              style={{
                flex: '1 1 46%',
                padding: '0.65rem',
                textDecoration: 'none',
                color: 'var(--ivory)',
              }}
            >
              <div className="font-mono" style={{ fontSize: '0.62rem', color: 'var(--mint)' }}>
                {t.kicker}
              </div>
              <div style={{ fontSize: '0.82rem', fontWeight: 600, marginTop: '0.2rem' }}>{t.title}</div>
            </Link>
          ))}
        </div>
      </div>

      {/* Leader Callout Caption Readout */}
      <div
        className="wireframe-card"
        style={{
          marginTop: '0.45rem',
          padding: '0.65rem 0.9rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '0.5rem',
        }}
      >
        <div>
          <span className="font-mono" style={{ fontSize: '0.68rem', color: 'var(--mint)', letterSpacing: '0.06em' }}>
            {activeTile.kicker}
          </span>
          <div style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--ivory)' }}>{activeTile.title}</div>
          <div style={{ fontSize: '0.76rem', color: 'var(--ivory-muted)' }}>{activeTile.subtitle}</div>
        </div>
        <Link to={activeTile.to} className="btn btn-ghost" style={{ minHeight: 30, padding: '0.2rem 0.7rem', fontSize: '0.76rem' }}>
          Open Module →
        </Link>
      </div>
    </div>
  );
}
