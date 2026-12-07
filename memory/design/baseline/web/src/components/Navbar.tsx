import { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { Command, Cpu, Layers, Menu, MonitorPlay, X } from 'lucide-react';
import type { QualityPreset } from '../contracts/types';

interface NavbarProps {
  apiOnline: boolean | null;
  quality: QualityPreset;
  onQualityChange: (q: QualityPreset) => void;
  onOpenCommandPalette: () => void;
}

const LINKS = [
  { to: '/', label: 'Narrative', gridIdx: 0 },
  { to: '/lab', label: 'Lab', gridIdx: 3 },
  { to: '/research', label: 'Research', gridIdx: 6 },
  { to: '/present', label: 'Presenter', gridIdx: 5 },
  { to: '/docs', label: 'Docs', gridIdx: 7 },
];

const TICKER_FACTS = [
  'TSPLIB EUC_2D integer metric verified',
  'A-n32-k5 Hybrid ACO: 0.13% gap to BKS (784)',
  'tiny-6 step seq=7: customer #3 capacity-masked (q=8 > rem=7)',
  'Wilcoxon p_holm = 0.00003 (Hybrid vs ACS on A-n32-k5)',
  '18-chapter interactive theory deck ready on /present',
];

export function Navbar({ apiOnline, quality, onQualityChange, onOpenCommandPalette }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [tickerIdx, setTickerIdx] = useState(0);
  const location = useLocation();

  useEffect(() => {
    const id = window.setInterval(() => {
      setTickerIdx((i) => (i + 1) % TICKER_FACTS.length);
    }, 5200);
    return () => window.clearInterval(id);
  }, []);

  const activeLink = LINKS.find((l) => (l.to === '/' ? location.pathname === '/' : location.pathname.startsWith(l.to)));
  const activeGridIdx = activeLink?.gridIdx ?? 0;

  return (
    <header
      style={{
        position: 'sticky',
        top: 0,
        zIndex: 'var(--z-nav)' as unknown as number,
        background: 'rgba(7, 10, 18, 0.84)',
        backdropFilter: 'blur(14px)',
        borderBottom: '1px solid rgba(148, 179, 255, 0.16)',
      }}
    >
      <div
        style={{
          maxWidth: '1560px',
          margin: '0 auto',
          padding: '0.55rem 1.25rem',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '0.75rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.15rem', minWidth: 0 }}>
          <NavLink
            to="/"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.55rem',
              color: 'var(--ivory)',
              fontWeight: 700,
              fontFamily: 'var(--font-display)',
              letterSpacing: '0.04em',
              fontSize: '0.98rem',
              textDecoration: 'none',
              flexShrink: 0,
            }}
          >
            {/* Architectural 3x3 Miniature Grid Emblem (tubaozkan.com inspired) */}
            <span
              aria-hidden="true"
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 5px)',
                gridTemplateRows: 'repeat(3, 5px)',
                gap: '2px',
              }}
            >
              {Array.from({ length: 9 }, (_, i) => (
                <span
                  key={i}
                  style={{
                    width: 5,
                    height: 5,
                    borderRadius: 1,
                    border: i === activeGridIdx ? '1px solid #38E8B0' : '1px solid rgba(148, 179, 255, 0.42)',
                    background: i === activeGridIdx ? '#38E8B0' : 'transparent',
                    transition: 'all 180ms ease',
                  }}
                />
              ))}
            </span>
            <span>PHEROMONE</span>
          </NavLink>

          <nav
            aria-label="Primary"
            className="desktop-nav"
            style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}
          >
            {LINKS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                style={({ isActive }) => ({
                  padding: '0.34rem 0.68rem',
                  borderRadius: '4px',
                  fontSize: '0.84rem',
                  fontWeight: 500,
                  color: isActive ? 'var(--bg-obsidian)' : 'var(--ivory-muted)',
                  background: isActive ? 'var(--mint)' : 'transparent',
                  border: isActive ? '1px solid var(--mint)' : '1px solid transparent',
                  textDecoration: 'none',
                  transition: 'all 140ms ease',
                })}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          {/* Subtle rotated status ticker on wide desktops */}
          <div
            className="hide-md font-mono"
            title={TICKER_FACTS[tickerIdx]}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.45rem',
              fontSize: '0.71rem',
              color: 'var(--slate-muted)',
              paddingLeft: '0.75rem',
              borderLeft: '1px solid rgba(237, 239, 233, 0.1)',
              maxWidth: '300px',
              overflow: 'hidden',
              whiteSpace: 'nowrap',
              textOverflow: 'ellipsis',
            }}
          >
            <span className="live-square" aria-hidden="true" />
            <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{TICKER_FACTS[tickerIdx]}</span>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexShrink: 0 }}>
          <span
            className={`badge ${apiOnline ? 'badge-mint' : 'badge-blue'}`}
            title={
              apiOnline
                ? 'FastAPI multiprocessing solver worker connected at 127.0.0.1:8000'
                : 'Offline deterministic trace replay active (API offline)'
            }
          >
            <Cpu size={12} aria-hidden="true" />
            <span className="hide-xs">{apiOnline ? 'Live Solver API' : 'Offline Replay'}</span>
          </span>

          {/* Quick 2D | 3D capsule toggle (tubaozkan.com signature) */}
          <div className="seg-capsule hide-md" role="group" aria-label="Quick 2D/3D spatial toggle">
            <button
              type="button"
              className={`seg-btn ${quality === '2d' ? 'active-mint' : ''}`}
              onClick={() => onQualityChange('2d')}
              style={{ minHeight: 22, padding: '0.1rem 0.5rem', fontSize: '0.7rem' }}
            >
              2D
            </button>
            <button
              type="button"
              className={`seg-btn ${quality !== '2d' ? 'active' : ''}`}
              onClick={() => onQualityChange(quality === '2d' ? 'balanced' : quality)}
              style={{ minHeight: 22, padding: '0.1rem 0.5rem', fontSize: '0.7rem' }}
            >
              3D
            </button>
          </div>

          <label
            className="hide-sm"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', fontSize: '0.78rem', color: 'var(--ivory-muted)' }}
          >
            <Layers size={13} aria-hidden="true" />
            <span className="sr-only">Render quality preset</span>
            <select
              aria-label="Render quality preset"
              value={quality}
              onChange={(e) => onQualityChange(e.target.value as QualityPreset)}
              className="field-select"
              style={{ width: 'auto', minHeight: 28, padding: '0.12rem 0.45rem', fontSize: '0.74rem' }}
            >
              <option value="high">3D High</option>
              <option value="balanced">3D Balanced</option>
              <option value="low">3D Low</option>
              <option value="2d">2D Accessible</option>
            </select>
          </label>

          <button
            type="button"
            className="btn hide-sm"
            onClick={onOpenCommandPalette}
            aria-label="Open command palette (Ctrl+K)"
            style={{ minHeight: 28, padding: '0.15rem 0.5rem', fontSize: '0.74rem' }}
          >
            <Command size={12} aria-hidden="true" />
            <span className="font-mono">Ctrl+K</span>
          </button>

          <NavLink
            to="/present"
            className="btn btn-blue hide-md"
            style={{ minHeight: 28, padding: '0.15rem 0.58rem', fontSize: '0.74rem', textDecoration: 'none' }}
          >
            <MonitorPlay size={12} aria-hidden="true" />
            18-Ch Deck
          </NavLink>

          <button
            type="button"
            className="btn show-mobile-only"
            onClick={() => setMobileOpen((v) => !v)}
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileOpen}
            style={{ minHeight: 34, padding: '0.25rem 0.5rem' }}
          >
            {mobileOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div
          style={{
            borderTop: '1px solid var(--border-subtle)',
            padding: '0.75rem 1.25rem 1rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.5rem',
            background: 'var(--bg-panel-solid)',
          }}
        >
          {LINKS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={() => setMobileOpen(false)}
              style={({ isActive }) => ({
                padding: '0.6rem 0.75rem',
                borderRadius: '6px',
                fontWeight: 600,
                color: isActive ? 'var(--bg-obsidian)' : 'var(--ivory)',
                background: isActive ? 'var(--mint)' : 'rgba(21,35,48,0.5)',
              })}
            >
              {item.label}
            </NavLink>
          ))}
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.25rem' }}>
            <select
              aria-label="Render quality preset mobile"
              value={quality}
              onChange={(e) => onQualityChange(e.target.value as QualityPreset)}
              className="field-select"
            >
              <option value="high">3D High</option>
              <option value="balanced">3D Balanced</option>
              <option value="low">3D Low</option>
              <option value="2d">2D Accessible</option>
            </select>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setMobileOpen(false);
                onOpenCommandPalette();
              }}
            >
              Palette
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
