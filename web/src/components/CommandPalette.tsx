import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Search, X } from 'lucide-react';
import type { QualityPreset } from '../contracts/types';

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  onQualityChange: (q: QualityPreset) => void;
}

interface CommandItem {
  id: string;
  group: string;
  label: string;
  detail: string;
  action: () => void;
}

export function CommandPalette({ open, onClose, onQualityChange }: CommandPaletteProps) {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const inputRef = useRef<HTMLInputElement | null>(null);
  const dialogRef = useRef<HTMLDivElement | null>(null);

  const items = useMemo<CommandItem[]>(
    () => [
      { id: 'r-home', group: 'Routes', label: 'Narrative Experience (/)', detail: '8-act scientific story + 3D/2D matrix', action: () => navigate('/') },
      { id: 'r-lab', group: 'Routes', label: 'Optimization Laboratory (/lab)', detail: 'Live solver, editor, inspector, compare', action: () => navigate('/lab') },
      { id: 'r-res', group: 'Routes', label: 'Research & Benchmarks (/research)', detail: 'Formulations, Wilcoxon tests, 6 CVRPLIB plots', action: () => navigate('/research') },
      { id: 'r-pres', group: 'Routes', label: '18-Chapter Guided Presenter (/present)', detail: 'Interactive theory sandbox with ?chapter=1..18', action: () => navigate('/present') },
      { id: 'r-docs', group: 'Routes', label: 'Architecture & Docs (/docs)', detail: 'Interactive 3D architecture studio, contracts & CLI', action: () => navigate('/docs') },
      { id: 'r-arch3d', group: 'Routes', label: 'Interactive 3D Architecture (/docs#architecture-3d)', detail: 'Spin 5 system tiers, trace SSE & calibration conduits', action: () => navigate('/docs#architecture-3d') },
      { id: 'a-1', group: 'Narrative Acts', label: 'Act 01 · The city wakes', detail: 'Synthetic miniature & spatial matrix intro', action: () => navigate('/#act-01') },
      { id: 'a-4', group: 'Narrative Acts', label: 'Act 04 · Mathematics of a decision', detail: 'Frozen tiny-6 step & capacity mask', action: () => navigate('/#act-04') },
      { id: 'a-6', group: 'Narrative Acts', label: 'Act 06 · Order emerges', detail: 'Baseline vs Hybrid ACO split view', action: () => navigate('/#act-06') },
      { id: 'p-1', group: 'Presenter (18 Chapters)', label: 'Ch 04 · Capacity Masking F_i', detail: '/present?chapter=4 (Interactive step masking)', action: () => navigate('/present?chapter=4') },
      { id: 'p-2', group: 'Presenter (18 Chapters)', label: 'Ch 05 · Transition Rule p_ij(alpha, beta)', detail: '/present?chapter=5 (Live alpha/beta calculator)', action: () => navigate('/present?chapter=5') },
      { id: 'p-3', group: 'Presenter (18 Chapters)', label: 'Ch 08 · Canonical ACS (q0 & xi Decay)', detail: '/present?chapter=8', action: () => navigate('/present?chapter=8') },
      { id: 'p-4', group: 'Presenter (18 Chapters)', label: 'Ch 12 · Inter-Route Relocate & Swap', detail: '/present?chapter=12', action: () => navigate('/present?chapter=12') },
      { id: 'p-5', group: 'Presenter (18 Chapters)', label: 'Ch 15 · Holm-Bonferroni Wilcoxon Tests', detail: '/present?chapter=15', action: () => navigate('/present?chapter=15') },
      { id: 'p-6', group: 'Presenter (18 Chapters)', label: 'Ch 17 · Honest Equal-Budget Tradeoffs', detail: '/present?chapter=17', action: () => navigate('/present?chapter=17') },
      { id: 'p-7', group: 'Presenter (18 Chapters)', label: 'Ch 18 · Validator Axioms & Live Lab', detail: '/present?chapter=18', action: () => navigate('/present?chapter=18') },
      { id: 'q-hi', group: 'Quality Preset', label: 'Preset: 3D High', detail: 'Full DPR, shadows & emissive bloom', action: () => onQualityChange('high') },
      { id: 'q-2d', group: 'Quality Preset', label: 'Preset: 2D Accessible SVG', detail: 'Zero-WebGL crisp vector map', action: () => onQualityChange('2d') },
    ],
    [navigate, onQualityChange]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (i) => i.label.toLowerCase().includes(q) || i.detail.toLowerCase().includes(q) || i.group.toLowerCase().includes(q)
    );
  }, [items, query]);

  useEffect(() => {
    if (open) {
      const previousFocus = document.activeElement as HTMLElement | null;
      setQuery('');
      const timer = window.setTimeout(() => inputRef.current?.focus(), 20);
      return () => { window.clearTimeout(timer); previousFocus?.focus(); };
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'Tab' && dialogRef.current) {
        const elements = Array.from(dialogRef.current.querySelectorAll<HTMLElement>('button:not(:disabled), input'));
        const first = elements[0], last = elements[elements.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last?.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first?.focus(); }
      }
      if (e.key === 'Enter' && document.activeElement === inputRef.current && filtered.length > 0) {
        e.preventDefault(); filtered[0].action(); onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose, filtered]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 'var(--z-modal)' as unknown as number,
        background: 'rgba(4, 7, 12, 0.78)',
        backdropFilter: 'blur(6px)',
        display: 'grid',
        placeItems: 'start center',
        paddingTop: '10vh',
        paddingInline: '1rem',
      }}
    >
      <div
        ref={dialogRef}
        className="panel-solid"
        onClick={(e) => e.stopPropagation()}
        style={{ width: 'min(620px, 100%)', overflow: 'hidden', boxShadow: '0 24px 60px rgba(0,0,0,0.6)' }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.6rem',
            padding: '0.85rem 1rem',
            borderBottom: '1px solid var(--border-subtle)',
          }}
        >
          <Search size={17} color="#C6FF33" aria-hidden="true" />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to route, narrative act, chapter, or quality preset..."
            aria-label="Search commands"
            style={{
              flex: 1,
              background: 'transparent',
              border: 'none',
              outline: 'none',
              color: 'var(--ivory)',
              fontSize: '0.95rem',
            }}
          />
          <button type="button" className="btn" onClick={onClose} aria-label="Close palette" style={{ minHeight: 30, padding: '0.2rem 0.5rem' }}>
            <X size={15} />
          </button>
        </div>
        <div style={{ maxHeight: '55vh', overflowY: 'auto', padding: '0.5rem' }}>
          {filtered.length === 0 ? (
            <div style={{ padding: '1.25rem', textAlign: 'center', color: 'var(--ivory-muted)', fontSize: '0.88rem' }}>
              No matching command.
            </div>
          ) : (
            filtered.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  item.action();
                  onClose();
                }}
                style={{
                  width: '100%',
                  textAlign: 'left',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '0.75rem',
                  padding: '0.65rem 0.75rem',
                  border: 'none',
                  borderRadius: '10px',
                  background: 'transparent',
                  cursor: 'pointer',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(125,57,235,0.2)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                <div>
                  <div style={{ fontSize: '0.7rem', color: '#C6FF33', textTransform: 'uppercase', letterSpacing: '0.06em', fontWeight: 700 }}>
                    {item.group}
                  </div>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', color: '#FFFFFF' }}>{item.label}</div>
                  <div style={{ fontSize: '0.78rem', color: '#C2C6D4' }}>{item.detail}</div>
                </div>
                <ArrowRight size={15} color="#7D39EB" aria-hidden="true" />
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
