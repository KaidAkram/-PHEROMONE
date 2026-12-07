from pathlib import Path

p=Path('web/src/styles/global.css')
s=p.read_text(encoding='utf-8')
for a,b in {'#7D39EB':'#496C87','#C6FF33':'#B6DFC3','#A577F5':'#94B2CB'}.items():s=s.replace(a,b)
p.write_text(s,encoding='utf-8')
p=Path('web/src/styles/presenter.css')
s=p.read_text(encoding='utf-8')
s=s.replace('''  background:
    radial-gradient(circle at 82% 18%, rgba(112, 150, 177, 0.24), transparent 48%),
    #000000;''','  background: #0C1421;')
s=s.replace('border-radius: 18px;','border-radius: 4px;').replace('box-shadow: 0 22px 60px rgba(0, 0, 0, 0.45);','box-shadow: none;').replace('box-shadow: 0 22px 60px rgba(0, 0, 0, 0.35);','box-shadow: none;')
s=s.replace('font-weight: 700; margin: 0; max-width: 1000px;', 'font-weight: 400; margin: 0; max-width: 1000px;')
s=s.replace('#D8C5FF','#BCD3D9').replace('#F7F4FF','#EAF0ED')
p.write_text(s,encoding='utf-8')
p=Path('web/src/pages/LabPage.css')
s=p.read_text(encoding='utf-8').replace('#F4F5FA','#F2F4F3').replace('#0A0B0F','#132132').replace('#14151E','#1C3042').replace('border-radius: 18px;','border-radius: 4px;').replace('border-radius: 16px;','border-radius: 4px;').replace('border-radius: 14px;','border-radius: 4px;')
p.write_text(s,encoding='utf-8')
p=Path('web/src/styles/observatory.css')
s=p.read_text(encoding='utf-8')+'''
.site-nav--light .nav-links { background:transparent; border:0; padding:0; }
.lab-workbench .lab-controls .field-label { font-size:14px; }
.lab-workbench .lab-controls .field-input,.lab-workbench .lab-controls .field-select { font-size:14px; border-radius:4px; }
.lab-workbench .btn { border-radius:4px; }
.observatory-route-list button { min-height:32px; }
.observatory-scene-tools button { min-width:34px; min-height:34px; }
'''
p.write_text(s,encoding='utf-8')
p=Path('web/src/pages/HomePage.tsx')
s=p.read_text(encoding='utf-8').replace('Canonical MMAS / City-18','MMAS adaptation / City-18').replace("'Frozen Lock-In' : macroRho <= 0.35 ? 'Balanced Convergence' : 'Fast Forgetting'", "'No evaporation' : macroRho <= 0.35 ? 'Moderate decay' : 'Rapid decay'")
p.write_text(s,encoding='utf-8')
