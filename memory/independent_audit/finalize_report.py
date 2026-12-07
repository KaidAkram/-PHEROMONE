from pathlib import Path
import re

root = Path(__file__).resolve().parents[2]
p = root / 'memory/independent_audit/INDEPENDENT_AUDIT.md'
s = p.read_text(encoding='utf-8')
# Repair cramped numerical prose without changing identifiers, hashes, paths or code spans.
def space_prose(line):
    parts = re.split(r'(`[^`]*`|\[[^\]]*\]\([^)]*\))', line)
    for i in range(0, len(parts), 2):
        t = parts[i]
        t = re.sub(r'(?<=[0-9])(?=(?:passed|warnings|failed|skipped|solver|API|contracts|events|decisions|masked|errors|fresh|raw|aggregate|fields|standard|ablation|sensitivity|stress|smoke|distinct|configuration|extra|total|solves|records|rows|tests|saved|fixed|saturated|non-saturated|seeds|shots|node|customer|old|are|and|with|when|is|in|of|has|but|while|instead|feasible|cancelled|reported|produce|acceptance|input|satisfies|solution|control|chunks|viewport|return|already|into|companion|figures))', ' ', t)
        t = re.sub(r'(?<=[A-Za-z])(?=(?:[0-9]+(?:\.[0-9]+)?(?:passed|warnings|failed|skipped|solver|API|contracts|events|decisions|masked|errors|fresh|raw|aggregate|fields|standard|ablation|sensitivity|stress|smoke|distinct|configuration|extra|total|solves|records|rows|tests|saved|fixed|saturated|non-saturated|seeds|shots|node|customer|old|MB|kB|ms|FPS)))', ' ', t)
        for a,b in {'exit0':'exit 0','exit1':'exit 1','index0':'index 0','intra-route2-opt':'intra-route 2-opt','alpha1':'alpha = 1','at1/L':'at 1/L','code1/(nL)':'code 1/(nL)','Python3.13.13':'Python 3.13.13','NumPy2.4.6':'NumPy 2.4.6','SciPy1.18.0':'SciPy 1.18.0','Pydantic2.13.2':'Pydantic 2.13.2','pytest9.1.1':'pytest 9.1.1','FastAPI0.140.0':'FastAPI 0.140.0','Playwright1.65.1':'Playwright 1.65.1','React18':'React 18','React19':'React 19','accessible2D':'accessible 2D','CSS3D':'CSS 3D','all18':'all 18','all66':'all 66','all2483':'all 2483','All66':'All 66','fromJSON':'from JSON','unrounded**':'unrounded **','cost**':'cost **','DP**':'DP **',' tau**':' tau **','residual7':'residual 7','residual6':'residual 6','seq7':'seq 7','seq10':'seq 10','iteration5':'iteration 5','node2':'node 2','node4':'node 4','node1':'node 1','node5':'node 5','node6':'node 6','chooses1':'chooses 1','marks4':'marks 4','old depot_id0':'old depot_id 0','original_id1':'original_id 1','capacity-feasibleunvisited':'capacity-feasible unvisited','and52':'and 52','sensitivity,and':'sensitivity, and','instead of422':'instead of 422','is500':'is 500','and**':'and **','with**':'with **','checked**':'checked **','but**':'but **','vs actual':'vs. actual','same3':'same 3','top45':'top 45','**with':'** with','**when':'** when','**chooses':'** chooses','**;':'**;','is202':'is 202','gap3.39':'gap 3.39','DP59':'DP 59','NFN77':'NFN 77','CW59':'CW 59','AS61':'AS 61','with>500':'with >500','waiting for4173':'waiting for 4173','and8000':'and 8000','at distance10':'at distance 10','HTTP500':'HTTP 500','return500':'return 500','return422':'return 422','cost1199':'cost 1199','trueDP':'true DP','MILP201':'MILP 201','ASrho0':'AS rho=0','ACSrho0':'ACS rho=0','cap20000':'cap 20000','cap200':'cap 200','seq13980':'seq 13980','default25000':'default 25000','emitstream_end':'emit stream_end','fullunvisited':'full unvisited','outermax_passes':'outer max_passes','2optinnerwhileat':'2-opt inner while at ','8node':'8-node','idartifact_instance':'id artifact_instance','nested ':'nested ','summaryJSONis':'summary JSON is','tracechunkfromentry':'trace chunk from entry','nativebuild':'native build','noLS':'without local search','betaInfinity':'beta Infinity','stringInfinity':'string Infinity','POST202/result200withnulltrails/export200containingnonstandardInfinity':'POST 202 / result 200 with null trails / export 200 containing nonstandard Infinity','tau_maxInfinityacceptance':'tau_max Infinity acceptance','1↔2cycle':'1↔2 cycle','cost2':'cost 2','vs actual':'vs. actual','effect1remain':'effect 1 remain','initiallyuniform':'initially uniform','worker sends201events':'worker sends 201 events','has0terminal':'has 0 terminal','retainsall13980andterminal':'retains all 13980 and terminal','first3':'first 3','first45':'first 45','all six':'all six','zero drift':'zero drift'}.items():
            t=t.replace(a,b)
        parts[i]=t
    return ''.join(parts)
s='\n'.join(space_prose(line) for line in s.splitlines())+'\n'
s=s.replace('Arguments shown without compressed spaces in actual log/command.', 'The actual command uses spaced arguments.')
s=s.replace('--ants16 --iterations60 --seed42','--ants 16 --iterations 60 --seed 42')
s=s.replace('Source hashes saved.', 'Source hashes saved; the root verifier rechecked all 121 original source hashes with zero drift before freezing this report.')
s=s.replace('Complete fresh interactive browser sweep did not finish cleanly.', 'Fresh read-only source-server browser checks and responsive sweep completed; the production live-run harness remains incomplete.')
s=s.replace('fresh browser harness coverage remains incomplete.', 'read-only controls and all six viewport widths were freshly checked; complete production live-run coverage remains incomplete.')
lines=s.splitlines()
for i,line in enumerate(lines):
    if line.startswith('| **G4**'):
        lines[i]='| **G4** | Real frontend/API browser verification of every CTA/editor/switch/run/replay/scrub/cancel/toggle/export/navigation/mobile/keyboard/reduced-motion; console/network/overflow and WebGL fallback. | Original E2E **exit 1** during startup (ACL/config and occupied port 8000); isolated harness **exit 1** after live solve/cancel, timing out on Routes after Compare. Extended harness **exit 0** catches its own selector/screenshot errors and is not a clean pass. Supplemental read-only browser script **exit 0** on pre-existing source server 5173: all five routes × six viewports = **30 measured cases**, zero horizontal overflow, empty console/page/HTTP/failed-request error arrays. Selected controls worked; home matrix/grid assertions are false in its report. [browser_existing/report.json](browser_existing/report.json). | **PARTIAL** — substantial fresh browser evidence, not a complete production full-stack pass. |'
    if line.startswith('| **G5**'):
        lines[i]='| **G5** | Visual quality, legibility, framing, contrast, clipping/geometry, motion/device behavior, measured frame times and actual bundle budgets. | Fresh desktop/mobile screenshots reviewed; native-build bundle metrics observed. The 30-case sweep has zero root overflow, but presenter mobile panel clipping/scroll and HUD overlap remain. Historical 26 FPS under SwiftShader was **not freshly reproduced**. No fresh frame-time sample. | **PARTIAL** — responsive root widths verified; visual defects and performance evidence limits remain. |'
s='\n'.join(lines)+'\n'
start=s.index('### Browser limitations to preserve before redesign')
end=s.index('## 3. Quantitative cross-check table',start)
s=s[:start]+'''### Browser evidence and limitations before redesign

The historical `artifacts/verification/browser_qa_report.json` remains historical evidence. The original and isolated E2E runs failed as recorded above; an isolated Routes-click timeout is not by itself a reproduced product defect. The extended harness caught selector and screenshot errors and initially mislabeled a 1920 viewport that actually measured 1440; its exit 0 is not an all-pass result.

The corrected [browser_existing_readonly.py](browser_existing_readonly.py) exited **0** against the pre-existing Vite source server at 5173, with no API writes or process changes. Its [report](browser_existing/report.json) verifies exact root widths 1920, 1440, 1280, 768, 390 and 360 on all five routes: **30 cases, zero horizontal overflow**, `console_errors=[]`, `page_errors=[]`, `http_errors=[]`, `failed_requests=[]`. This is source-dev-server evidence, not a clean production-preview lifecycle pass.

Fresh successful checks include the Act 04 scrubber change, ACS alpha lock, AS inactive-parameter note, custom generation, Compare and Routes controls, all six Research figure tabs, presenter masking/matrix/help/chapter 18, and Docs command palette. The home matrix/grid booleans are **false**, despite the enclosing check being completed. Do not call those assertions passed. Live solve/cancel ran earlier in the isolated harness and was not repeated against the user's API. The generator's invalid payload is independently reproduced; generation alone does not establish solve success. Complete export/reconnect/reduced-motion/focus/WebGL-failure coverage remains unestablished.

### Exact master gate definitions

The following are quoted from the authoritative master specification, rather than treating similarly named historical status labels as equivalent:

'''+ '\n'.join('> '+line for line in (root/'PHEROMONE_Antigravity_Master_Prompt.txt').read_text(encoding='utf-8').splitlines() if re.match(r'^G[0-7] ',line))+'\n\n'+s[end:]
start=s.index('### LOW / technical debt / source-only concerns')
s=s[:start]+'''### LOW / technical debt / source-only concerns

- `solver/fixtures.py:148` and `solver/cli.py:31` do not resolve advertised tiny/CVRPLIB builtin IDs. Both requested builtin solve commands fail with exit 1; path-based equivalents pass with exit 0.
- AS/ACS only close routes when no feasible customer remains (`solver/aco.py:439`). A voluntary early return is absent despite theory/Q&A policy claims. This limits search partitions without making returned routes invalid.
- Baseline/exact `time_budget_sec` is not passed as a solver deadline through `solver/runner.py`; worker deadline handling also uses its cap. This is a source-only concern; baseline timeout behavior was not freshly measured.
- Active SSE callbacks can update Lab state after editor/import/offline controls change `workingInstance`; completion fetch races with `isComputing=false` (`LabPage.tsx:224,326,340,884,1372`). Reused generated IDs weaken Compare's ID-only warning (`:411,1354`); imported JSON has insufficient validation (`:499,1146`). These remain source-only concerns.
- Completed-run SSE may return terminal without `stream_end`, routing the client through error recovery without saving the comparison (`apiClient.ts:148,168`; `LabPage.tsx:359`). This was not reproduced as a browser failure.
- Presenter navigation discards `mode=capture` and does not normalize fractional/nonnumeric chapters (`PresentPage.tsx:600,651`). Keyboard modal focus/recovery needs fuller accessibility checks.
- `docs/STATUS.md` swaps master gate meanings and calls all DONE. The historical audit claims 14 interaction assertions while listing 13 named flags.
- Python dependency declarations are broad lower bounds; React 19 prose contradicts the React 18 dependency. Historical raw records have `git_revision=null` and no immutable source/dependency fingerprint.
- Tuning includes B-n31, also used in ablations (`run_sensitivity_and_ablations.py:23-24`); the explicitly held-out A/F/M/X set is distinct. No frozen parameter-selection manifest binds the protocol. The report emits only the first 45 ablation rows (`generate_report.py:168`), omitting A-n32 table rows that its discussion interprets.
- Figure 3 mixes instances and contended fixed-iteration timing with sequential timing without computing a Pareto frontier. Figure 6 uses varying fixed-iteration budgets, 60 down to 12–15, rather than the equal-time scaling probe advertised by its UI label. Neither establishes an asymptotic scaling law.
- `docs/CASE_STUDY.md:92` overstates nine VRP/SOL pairs: there are eight pairs plus one instance without a SOL. All 12 existing poster hashes match [poster_hashes.json](poster_hashes.json), with `webgl_playwright_capture` provenance and `blender_rendered=false`.
- Studio's eight-shot capture mapping predates the 18-chapter deck. `shot06` now captures TSPLIB rounding (chapter 6), rather than the fleet topic named in the shot configuration. Dry-run success does not verify semantic framing.

### MEDIUM visual weaknesses — screenshot observations

Historical [home desktop](../../artifacts/verification/screenshots/home_top_1440.png) has readable headline/body hierarchy and clear CTAs; architectural blocks have lower contrast than functional nodes. The [360 px mobile home](../../artifacts/verification/screenshots/home_mobile_360.png) preserves readable text and stacked CTAs, with the city below the first screen. These are bounded observations, not an all-content visual pass.

The historical [chapter 4](../../artifacts/verification/screenshots/present_ch4_1440.png) repeats the false 62.33% claim while its trace advances. Large foreground buildings obscure graph regions. Headline, theory drawer, notes and controls compete for space. Bright mint edges dominate the selected graph, weakening projection readability.

Fresh [360 px Research](browser_existing/research_360.png) breaks the heading across six lines. Fresh [360 px presenter](browser_existing/present_360.png) has equation clipping/scroll within its panel and bottom-HUD overlap. Zero document-level overflow does not rule out clipped child content. These are **MEDIUM** presentation defects.

Fresh [Lab 2D](browser_existing/lab_2d.png), after custom generation with no active result and zero events, displays a bright uniform pheromone network. Its source is synthetic default tau 0.001/reconstructed edges, not measured solver telemetry. This corroborates the HIGH replay/provenance finding; generated state must not be presented as learned trail evidence.

No 60 FPS claim is supported by this fresh audit. Historical 26 FPS was measured under software SwiftShader; no fresh GPU/frame-time sampling replaces it. These observations describe the frozen baseline, not subsequent redesign work.

## 5. Scientific and defense-readiness critique

The project has a substantial scientific core: real raw records, multi-seed statistics, separate AS/ACS mechanisms, adversarial fixtures, and an independently recomputed tiny trace. Saved fixed-iteration medians and p-values are internally reproducible. No invented median or fabricated significance test was found. Tiny DP/MILP agreement and the packing-trap distinction were freshly confirmed.

The **H2 negative result is not established by these data**. It is a status/analysis/interpretation error: cancellation can coexist with a valid incumbent. All 66 saved Hybrid budget records report a valid incumbent, and 60 are cancelled. Fresh seed-0 trials independently validate all returned incumbents. A valid reanalysis must distinguish termination reason, incumbent feasibility, completed iterations, and quality at the actual deadline. Including saved valid incumbents changes A/F medians and restores paired equal-time comparisons; this diagnostic is not a replacement controlled multi-seed campaign or proof of end-to-end cap compliance.

Python does impose a speed ceiling through construction scans, matrix rebuilding/validation, local-search loops, trace overhead and final processing. The bounded 199/241-customer probes show few completed iterations, not industrial scalability or superiority against compiled solvers. Three seeds per scaling probe cannot establish population-wide performance or an asymptotic law. Fixed-iteration timings from ten concurrent workers are not uncontended single-core measurements.

H1 is plausible in tested conditions, but the rho=0 AS control still deposits pheromone and cannot prove no-learning behavior. H3 heatmaps show sensitivity; they do not establish every claimed causal entropy/stagnation relationship or a universal optimal interval. H4's named infeasibility fixtures are sound; broad scaling language exceeds the bounded protocol. Historical fixed-fleet BKS comparability needs qualification for two Clarke-Wright baselines (P uses 9 vs historical K=8; F uses 5 vs K=4). All saved final ACO fixed-iteration routes match the historical fleet sizes; this audit does not invalidate those headline medians. Set X permits unrestricted fleet counts, and its filename K is a minimum bin-packing count, not universally a volume ceiling.

Offline final solutions and tested Python trace have strong parity evidence. Intermediate replay trails and presenter sandbox do not. A defense must not use those incorrect values as proof that UI state equals exact solver state. Generated scenarios and advertised CLI examples also need correction before a reliable live defense. Blender absence is honestly disclosed, but dry-run success is neither trace-content verification nor Blender execution.

Primary author/publisher sources corroborate AS 1996, ACS 1997, Bullnheimer 1999, Clarke-Wright 1964 and Uchoa 2017 metadata. Indexed CVRPLIB tables corroborate BKS 247/450/672/784/237/820/27591/58578/123750 and eight proven-optimal flags, with ORTEC unproven. Direct CVRPLIB opens failed; indexed corroboration is not fresh file retrieval. [primary_source_crosswalk.md](primary_source_crosswalk.md) records exact links, access dates and failures. The author-hosted ACS overview confirms tau0=1/(n L_nn); Uchoa's preprint confirms Set X conventions.

**Defense readiness:** a serious research-engineering prototype with reproducible positive evidence, but **not ready for an unqualified independently verified/all-gates-complete claim**. Highest priorities are EXPLICIT node identity, termination/feasibility reporting, trace identity, and generated-scenario contracts. The fresh responsive sweep strengthens layout evidence without closing the complete production/browser/performance gate. Later fixes or redesign require a dated verification addendum; they must not erase this baseline.
'''
p.write_text(s,encoding='utf-8')
print(p)
