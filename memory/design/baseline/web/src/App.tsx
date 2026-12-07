import { Suspense, lazy, useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import type { QualityPreset } from './contracts/types';
import { checkApiHealth } from './services/apiClient';
import { Navbar } from './components/Navbar';
import { CommandPalette } from './components/CommandPalette';
import { HomePage } from './pages/HomePage';

const LabPage = lazy(() => import('./pages/LabPage').then((m) => ({ default: m.LabPage })));
const ResearchPage = lazy(() => import('./pages/ResearchPage').then((m) => ({ default: m.ResearchPage })));
const PresentPage = lazy(() => import('./pages/PresentPage').then((m) => ({ default: m.PresentPage })));
const DocsPage = lazy(() => import('./pages/DocsPage').then((m) => ({ default: m.DocsPage })));

export function App() {
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [quality, setQuality] = useState<QualityPreset>('balanced');
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [reducedMotion, setReducedMotion] = useState<boolean>(() =>
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );

  useEffect(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    const onChange = () => setReducedMotion(mq.matches);
    mq.addEventListener?.('change', onChange);
    return () => mq.removeEventListener?.('change', onChange);
  }, []);

  useEffect(() => {
    let mounted = true;
    const probe = () => {
      checkApiHealth(1200).then((h) => {
        if (mounted) setApiOnline(Boolean(h && h.status === 'ok'));
      });
    };
    probe();
    const id = window.setInterval(probe, 15000);
    return () => {
      mounted = false;
      window.clearInterval(id);
    };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  return (
    <BrowserRouter>
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <Navbar
        apiOnline={apiOnline}
        quality={quality}
        onQualityChange={setQuality}
        onOpenCommandPalette={() => setPaletteOpen(true)}
      />
      <main id="main-content">
        <Suspense
          fallback={
            <div style={{ padding: '3rem 1.25rem', textAlign: 'center', color: 'var(--ivory-muted)' }}>
              Loading PHEROMONE module...
            </div>
          }
        >
          <Routes>
            <Route path="/" element={<HomePage quality={quality} reducedMotion={reducedMotion} />} />
            <Route path="/lab" element={<LabPage apiOnline={apiOnline} quality={quality} reducedMotion={reducedMotion} />} />
            <Route path="/research" element={<ResearchPage />} />
            <Route path="/present" element={<PresentPage quality={quality} reducedMotion={reducedMotion} />} />
            <Route path="/docs" element={<DocsPage />} />
          </Routes>
        </Suspense>
      </main>
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} onQualityChange={setQuality} />
    </BrowserRouter>
  );
}

export default App;
