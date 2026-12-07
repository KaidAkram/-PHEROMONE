from pathlib import Path

for name in ['web/src/pages/LabPage.tsx', 'web/src/components/RouteMap2D.tsx', 'web/src/three/ExternalModels.tsx', 'web/src/styles/presenter.css', 'web/src/pages/LabPage.css']:
    p=Path(name)
    s=p.read_text(encoding='utf-8')
    for a,b in {'#7D39EB':'#496C87','#C6FF33':'#B6DFC3','#A577F5':'#94B2CB','#65A30D':'#35654D','#4D7C0F':'#35654D','#F3EEFF':'#E8EEF3','#F5F6FA':'#F2F4F3','#11121B':'#132132','rgba(125, 57, 235,':'rgba(112, 150, 177,','rgba(198, 255, 51,':'rgba(182, 223, 195,'}.items(): s=s.replace(a,b)
    if name.endswith('LabPage.tsx'):
        s=s.replace('import { getRouteStyle }', 'import { getRouteStyle, getRouteColor }')
        s=s.replace("const routeCol = st.color === '#FFFFFF' ? '#000000' : st.color === '#B6DFC3' ? '#35654D' : st.color;", 'const routeCol = getRouteColor(idx, true);')
    p.write_text(s,encoding='utf-8')

p=Path('web/src/styles/observatory.css')
s=p.read_text(encoding='utf-8').replace('.hero-intro h1 br:nth-of-type(2) { display:none; }', '')
s+='''
.route-swatch--3 { background:#d8b37a; }
.spatial-matrix--3d .spatial-matrix-grid { transform:perspective(1000px) rotateX(var(--atlas-tilt-x,0deg)) rotateY(var(--atlas-tilt-y,0deg)); transform-style:preserve-3d; transition:transform .4s cubic-bezier(.2,.7,.2,1); }
.matrix-prism { transition:transform .45s cubic-bezier(.2,.8,.2,1); }
.spatial-matrix-tile.is-active .matrix-prism { transform:translateY(-5px); }
.spatial-matrix--3d .spatial-matrix-tile { transition:background .25s,border-color .25s,transform .45s cubic-bezier(.2,.8,.2,1); }
.spatial-matrix--3d .spatial-matrix-tile:hover { transform:translateY(-4px) translateZ(12px); }
.spatial-matrix:focus-within .spatial-matrix-grid { transform:none; }
.presenter { background:#0c1421; --present-muted:#afbecb; --present-rule:rgba(175,197,215,.2); }
.presenter-heading h1 { font-weight:400; }
.presenter-stage { border-radius:4px; border-color:rgba(175,197,215,.2); box-shadow:none; background:#101b29; }
.presenter-stage-caption>span:first-child,.presenter-stage-footer strong,.presenter-kicker>:last-child { color:#b6dfc3; font-weight:400; }
.presenter-key-fact { color:#b9d2d6; background:#1c3041; }
.presenter-theory { border-radius:4px; box-shadow:none; border-top-color:#6b91aa; background:#f2f4f3; }
.presenter-controls button,.presenter-tabs button { border-radius:4px; }
.presenter-model { min-height:380px; }
.home-atlas .btn { border-radius:4px; }
.observatory-viewport .city-scene-stage>div:last-child>span { border:0!important; background:rgba(16,27,41,.8)!important; color:#96acbe!important; border-radius:2px!important; font-size:9px!important; padding:4px 6px!important; }
@media(prefers-reduced-motion:reduce) { .spatial-matrix-grid,.matrix-prism { transform:none!important; } }
'''
p.write_text(s,encoding='utf-8')
