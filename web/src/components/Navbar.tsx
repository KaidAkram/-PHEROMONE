import { useEffect, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { Command, Menu, X } from 'lucide-react';
import type { QualityPreset } from '../contracts/types';

interface NavbarProps {
  apiOnline: boolean | null;
  quality: QualityPreset;
  onQualityChange: (q: QualityPreset) => void;
  onOpenCommandPalette: () => void;
}

const LINKS = [
  { to: '/', label: 'Overview', cell: 0 },
  { to: '/lab', label: 'Routes & Lab', cell: 3 },
  { to: '/research', label: 'Research', cell: 6 },
  { to: '/present', label: 'Presentation', cell: 5 },
  { to: '/docs', label: 'Docs', cell: 7 },
];

export function Navbar({ apiOnline, quality, onQualityChange, onOpenCommandPalette }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const isLightShell = location.pathname === '/lab' || location.pathname === '/research' || location.pathname === '/docs';
  const selected = LINKS.find((link) => (link.to === '/' ? location.pathname === '/' : location.pathname.startsWith(link.to)));

  useEffect(() => setMobileOpen(false), [location.pathname]);
  useEffect(() => {
    if (!mobileOpen) return;
    const close = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileOpen(false);
    };
    window.addEventListener('keydown', close);
    return () => window.removeEventListener('keydown', close);
  }, [mobileOpen]);

  const qualityControl = (mobile = false) => (
    <label className="nav-quality">
      <span className="sr-only">{mobile ? 'Render quality preset mobile' : 'Render quality preset'}</span>
      <select
        aria-label={mobile ? 'Render quality preset mobile' : 'Render quality preset'}
        value={quality}
        onChange={(event) => onQualityChange(event.target.value as QualityPreset)}
      >
        <option value="high">3D High</option>
        <option value="balanced">3D Balanced</option>
        <option value="low">3D Low</option>
        <option value="2d">2D Accessible</option>
      </select>
    </label>
  );

  return (
    <header
      className={[
        'site-nav',
        location.pathname === '/present' ? 'site-nav--present' : '',
        isLightShell ? 'site-nav--light' : '',
      ]
        .filter(Boolean)
        .join(' ')}
    >
      <div className="site-nav-inner">
        <NavLink to="/" className="brand-lockup" aria-label="PHEROMONE home">
          <span className="brand-matrix" aria-hidden="true">
            {Array.from({ length: 9 }, (_, cell) => (
              <span key={cell} className={cell === selected?.cell ? 'is-active' : ''} />
            ))}
          </span>
          <span>
            PHEROMONE<span className="brand-period">.</span>
          </span>
        </NavLink>

        <nav className="nav-links" aria-label="Primary">
          {LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === '/'}>
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="nav-utilities">
          <span
            className="nav-connection"
            title={apiOnline ? 'Connected to local Python solver API' : 'Precomputed traces ready offline'}
          >
            <span className={apiOnline ? 'connection-dot is-online' : 'connection-dot'} />
            <span>{apiOnline == null ? 'Connecting' : apiOnline ? 'Solver online' : 'Recorded'}</span>
          </span>
          <div className="nav-desktop-quality">{qualityControl()}</div>
          <button
            type="button"
            className="nav-command"
            onClick={onOpenCommandPalette}
            aria-label="Open command palette (Ctrl+K)"
          >
            <Command size={14} />
            <span>K</span>
          </button>
          <Link to="/lab" className="nav-cta-pill hide-xs">
            <span>Open Lab</span>
          </Link>
          <button
            type="button"
            className="nav-menu"
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            onClick={() => setMobileOpen((open) => !open)}
          >
            {mobileOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div id="mobile-navigation" className="nav-mobile-panel">
          <nav aria-label="Mobile primary">
            {LINKS.map((link) => (
              <NavLink key={link.to} to={link.to} end={link.to === '/'}>
                {link.label}
              </NavLink>
            ))}
          </nav>
          <div className="nav-mobile-tools">
            {qualityControl(true)}
            <button
              className="btn"
              type="button"
              onClick={() => {
                setMobileOpen(false);
                onOpenCommandPalette();
              }}
            >
              Commands
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
