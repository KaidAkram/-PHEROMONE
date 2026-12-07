from pathlib import Path

# Preserve each component's light/dark text contrast while removing the legacy neon palette.
for name in ['web/src/pages/HomePage.tsx', 'web/src/styles/editorial.css', 'web/src/components/spatialMatrix.css', 'web/src/styles/tokens.css']:
    p = Path(name)
    s = p.read_text(encoding='utf-8')
    for a, b in {
        '#7D39EB': '#496C87', '#C6FF33': '#B6DFC3', '#D4FF66': '#CBEAD4', '#A577F5': '#94B2CB',
        '#090A0F': '#0C1421', '#11121B': '#132132', '#12131C': '#172637', '#161722': '#1B2B3C',
        '#F5F6FA': '#F2F4F3', '#F3EEFF': '#E8EEF3', '#F4FFE0': '#E7F3E9', '#65A30D': '#35654D',
        '#C2C6D4': '#AFBECD', '#52576A': '#526473', '#6222D1': '#34546D', '#F3F4F0': '#F2F4F3',
        'rgba(125, 57, 235,': 'rgba(112, 150, 177,', 'rgba(198, 255, 51,': 'rgba(182, 223, 195,',
    }.items(): s = s.replace(a, b)
    p.write_text(s, encoding='utf-8')

p = Path('web/src/three/CityScene3D.tsx')
s = p.read_text(encoding='utf-8')
for a, b in {
    '#7D39EB':'#8AB1D3', '#C6FF33':'#B6DFC3', '#9B6CF2':'#88A8C5', '#9E6BF2':'#789AB9',
    '#3B2863':'#344B61', '#090A0F':'#101B29', '#171822':'#223244', '#202130':'#2C3E52',
    '#1B1C28':'#26384B', '#0E0F17':'#172637', '#050508':'#0C1421', '#120C21':'#152537',
    'rgba(125, 57, 235, 0.34)':'rgba(168,194,213,0.19)', 'rgba(125,57,235,0.45)':'rgba(168,194,213,0.19)',
    'CC0 3D Fleet & Warehouse Models · Graph Distances':'Synthetic geometry · graph distances · illustrative fleet motion',
    '3D Drone Bifurcation · Illustrative Metaphor':'Illustrative feedback model · not CVRP output',
    'borderRadius: 14,':'borderRadius: 2,',
}.items(): s = s.replace(a, b)
p.write_text(s, encoding='utf-8')

p = Path('web/src/components/Navbar.tsx')
s = p.read_text(encoding='utf-8').replace('ArrowRight, ', '')
start = s.index("      {location.pathname === '/' && (")
end = s.index('      <div className="site-nav-inner">', start)
s = s[:start] + s[end:]
s = s.replace('''            <span className="nav-cta-circle" aria-hidden="true">
              <ArrowRight size={13} />
            </span>
''', '')
p.write_text(s, encoding='utf-8')

p = Path('web/src/main.tsx')
s = p.read_text(encoding='utf-8').replace("import './styles/editorial.css';", "import './styles/editorial.css';\nimport './styles/observatory.css';")
p.write_text(s, encoding='utf-8')
