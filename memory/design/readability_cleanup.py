from pathlib import Path
import re
p = Path('web/src/pages/ResearchPage.tsx')
s = p.read_text(encoding='utf-8')
s = re.sub(r"fontSize: '0\.[678][0-9]*rem'", "fontSize: '0.875rem'", s)
p.write_text(s,encoding='utf-8')
p = Path('web/src/pages/PresentPage.tsx')
s = p.read_text(encoding='utf-8').replace('<select value={decisionMode}', '<select aria-label="Recorded decision" value={decisionMode}')
s = s.replace('<p>tiny-6 · seq {decisionEvent.seq} · current #{decision.current_node} · remaining capacity {decision.remaining_capacity}</p>', '<p>tiny-6 · seq {decisionEvent.seq} · current #{decision.current_node} · remaining capacity {decision.remaining_capacity}</p><p className="presenter-decision-summary">Recorded choice #{decision.chosen_node} · masked {decision.candidates.filter(c => !c.feasible).map(c => `#${c.node} (${c.mask_reason?.replaceAll("_", " ")})`).join(", ")}</p>')
p.write_text(s,encoding='utf-8')
