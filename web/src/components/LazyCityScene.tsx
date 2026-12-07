import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import type { CityScene3DProps } from '../three/CityScene3D';
import { RouteMap2D } from './RouteMap2D';

const LazyScene = lazy(() =>
  import('../three/CityScene3D').then((mod) => ({ default: mod.CityScene3D }))
);

export function LazyCityScene(props: CityScene3DProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [hasEntered, setHasEntered] = useState(false);
  useEffect(() => { if (props.quality === '2d') props.onRendererChange?.('2d'); }, [props.quality, props.onRendererChange]);
  useEffect(() => {
    const host = hostRef.current;
    if (!host || hasEntered) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setHasEntered(true); observer.disconnect(); }
    }, { rootMargin: '250px' });
    observer.observe(host);
    return () => observer.disconnect();
  }, [hasEntered, props.quality]);
  if (props.quality === '2d') {
    return (
      <RouteMap2D
        instance={props.instance}
        routes={props.routes}
        routeDetails={props.routeDetails}
        pheromoneEdges={props.pheromoneEdges}
        candidates={props.candidates}
        selectedNode={props.selectedNode}
        highlightRouteIdx={props.selectedRouteIdx}
        onSelectNode={props.onSelectNode}
        onSelectRoute={props.onSelectRoute}
        showDepotCustomers={props.showDepotCustomers}
        showRoutes={props.showRoutes}
        showPheromone={props.showPheromone}
        showDemandLabels={props.showDemandLabels}
        showRejectedCandidates={props.showRejectedCandidates}
        pheromoneScale={props.pheromoneScale}
        theme={props.theme}
        title={props.title}
        height={typeof props.height === 'number' ? props.height : 430}
        fitContainer={typeof props.height === 'string'}
      />
    );
  }

  const placeholder = (
    <RouteMap2D instance={props.instance} routes={props.routes} pheromoneEdges={props.pheromoneEdges}
      theme={props.theme} height={typeof props.height === 'number' ? props.height : 430}
      fitContainer={typeof props.height === 'string'} title="Preparing the city view" />
  );

  return (
    <div ref={hostRef} style={{ width: '100%', height: props.height ?? 430, minHeight: 0 }}>
    {hasEntered ?
    <Suspense
      fallback={
        <div style={{ position: 'relative', height: typeof props.height === 'string' ? '100%' : undefined }}>
          <RouteMap2D
            instance={props.instance}
            routes={props.routes}
            pheromoneEdges={props.pheromoneEdges}
            theme={props.theme}
            height={typeof props.height === 'number' ? props.height : 430}
            fitContainer={typeof props.height === 'string'}
            title="Loading 3D WebGL stage..."
          />
        </div>
      }
    >
      <LazyScene {...props} />
    </Suspense> : placeholder}
    </div>
  );
}
