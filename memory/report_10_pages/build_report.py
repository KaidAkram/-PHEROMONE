"""Build a ten-page illustrated report and a self-contained editable HTML companion."""
from pathlib import Path
from datetime import datetime, timezone
import base64
import html
import json
import re

import matplotlib
matplotlib.use('Agg')
from matplotlib import mathtext
from matplotlib.font_manager import FontProperties
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, Image, Paragraph, Table, TableStyle

ROOT=Path(__file__).resolve().parents[2]
WORK=Path(__file__).resolve().parent
ASSETS=WORK/'assets'
FINAL=ROOT/'output'/'pdf'
FINAL.mkdir(parents=True,exist_ok=True)
PDF=FINAL/'PHEROMONE_Project_Report.pdf'
HTML=FINAL/'PHEROMONE_Project_Report.html'
summary=json.loads((ROOT/'artifacts/benchmarks/summary.json').read_text(encoding='utf-8'))
capture=json.loads((ASSETS/'capture_manifest.json').read_text(encoding='utf-8'))
live=capture['live_run']
fontdir=Path(matplotlib.get_data_path())/'fonts/ttf'
for name,file in [('Report','DejaVuSans.ttf'),('ReportBold','DejaVuSans-Bold.ttf'),('ReportItalic','DejaVuSans-Oblique.ttf'),('ReportMono','DejaVuSansMono.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
pdfmetrics.registerFontFamily('Report',normal='Report',bold='ReportBold',italic='ReportItalic',boldItalic='ReportBold')

WIDTH,HEIGHT=612,792
LEFT,TOP,BOTTOM=48,746,47
CONTENT=516
styles={
    'title':ParagraphStyle('Title',fontName='ReportBold',fontSize=27,leading=32,textColor=colors.black,spaceAfter=11),
    'h1':ParagraphStyle('H1',fontName='ReportBold',fontSize=21,leading=25,textColor=colors.black,spaceAfter=13),
    'h2':ParagraphStyle('H2',fontName='ReportBold',fontSize=12,leading=15,textColor=colors.black,spaceBefore=7,spaceAfter=6),
    'body':ParagraphStyle('Body',fontName='Report',fontSize=11,leading=14.6,textColor=colors.HexColor('#121820'),spaceAfter=8,alignment=TA_LEFT),
    'small':ParagraphStyle('Small',fontName='Report',fontSize=9.2,leading=12,textColor=colors.HexColor('#3B4550'),spaceAfter=7),
    'caption':ParagraphStyle('Caption',fontName='Report',fontSize=8.8,leading=11.3,textColor=colors.HexColor('#48545E'),spaceAfter=9),
    'meta':ParagraphStyle('Meta',fontName='Report',fontSize=9,leading=12,textColor=colors.black,spaceAfter=9),
    'subtitle':ParagraphStyle('Subtitle',fontName='Report',fontSize=14,leading=18,textColor=colors.black,spaceAfter=12),
    'code':ParagraphStyle('Code',fontName='ReportMono',fontSize=9.1,leading=13,textColor=colors.black,spaceAfter=9),
    'cell':ParagraphStyle('Cell',fontName='Report',fontSize=9.2,leading=11.8,textColor=colors.black),
    'th':ParagraphStyle('TH',fontName='ReportBold',fontSize=9.2,leading=11.8,textColor=colors.white),
    'ref':ParagraphStyle('Reference',fontName='Report',fontSize=8.7,leading=11.8,textColor=colors.HexColor('#202932'),spaceAfter=6),
}

def text(value,style='body'):return {'kind':'text','text':value,'style':style}
def h(value):return text(value,'h2')
def pic(file,max_height=210,width=CONTENT):return {'kind':'image','file':file+'.png','max_height':max_height,'width':width}
def caption(value):return text(value,'caption')
def table(rows,widths):return {'kind':'table','rows':rows,'widths':widths}
def pair(files,widths,max_height):return {'kind':'pair','files':[f+'.png' for f in files],'widths':widths,'max_height':max_height}
def equation(name,latex,max_height=38):
    path=ASSETS/(name+'.png')
    mathtext.math_to_image('$'+latex+'$',str(path),prop=FontProperties(size=14),dpi=320,color='black')
    return {'kind':'image','file':path.name,'max_height':max_height,'width':CONTENT,'equation':True}

objective=equation('eq_objective',r'L=\sum_{r=1}^{m}\sum_{t=0}^{s_r}c_{v_{r,t},v_{r,t+1}}',34)
capacity=equation('eq_capacity',r'\sum_{i\in S_r}q_i\leq Q,\qquad m\leq K\ \mathrm{when\ a\ fleet\ cap\ applies}',27)
transition=equation('eq_transition',r'p_{ij}=\frac{\tau_{ij}^{\alpha}\eta_{ij}^{\beta}}{\sum_{k\in F_i}\tau_{ik}^{\alpha}\eta_{ik}^{\beta}},\quad j\in F_i;\qquad p_{ij}=0\quad j\notin F_i',42)
as_update=equation('eq_as_update',r'\tau_{ij}\leftarrow(1-\rho)\tau_{ij}+\sum_{a\in A_{\mathrm{valid}}}\frac{C}{L_a}\,\mathbf{1}_{\{i,j\}\in E_a}',38)

class Architecture(Flowable):
    def __init__(self):
        super().__init__()
        self.width=CONTENT
        self.height=149
    def draw(self):
        c=self.canv
        def box(x,y,w,hh,title,detail):
            c.setFillColor(colors.white);c.setStrokeColor(colors.HexColor('#A9B3BB'));c.setLineWidth(.65);c.rect(x,y,w,hh,fill=1,stroke=1)
            c.setFillColor(colors.black);c.setFont('ReportBold',10);c.drawCentredString(x+w/2,y+hh-15,title)
            c.setFont('Report',8.2);c.drawCentredString(x+w/2,y+9,detail)
        def arrow(x,y1,y2):
            c.setStrokeColor(colors.HexColor('#42657D'));c.setLineWidth(1);c.line(x,y1,x,y2)
            sign=1 if y2>y1 else -1;c.line(x,y2,x-3,y2-sign*4);c.line(x,y2,x+3,y2-sign*4)
        box(0,111,CONTENT,36,'React and TypeScript website','Overview   |   Lab   |   Research   |   Presenter   |   Docs')
        box(0,56,250,37,'FastAPI and worker processes','Run queue   |   cancellation   |   SQLite and exports')
        box(266,56,250,37,'Recorded research artifacts','Instances   |   traces   |   summaries   |   figures')
        box(0,0,CONTENT,37,'Pure Python solver and independent validator','Distances   |   baselines   |   AS   ACS   MMAS   Hybrid   |   exact tiny oracles')
        arrow(125,111,93);arrow(391,93,111);arrow(125,56,37);arrow(391,37,56)
        c.setFillColor(colors.black);c.setFont('Report',7.5)
        c.drawString(132,99,'REST and SSE');c.drawString(398,99,'recorded playback')
        c.drawString(132,43,'solve and validate');c.drawString(398,43,'batch experiments')

class ImagePair(Flowable):
    def __init__(self,files,widths,max_height):
        super().__init__();self.width=CONTENT;self.items=[]
        for file,width in zip(files,widths):
            im=Image(str(ASSETS/file));scale=min(width/im.imageWidth,max_height/im.imageHeight)
            self.items.append((im,width,im.imageWidth*scale,im.imageHeight*scale))
        self.height=max(i[3] for i in self.items)
    def draw(self):
        x=0
        for image,column,w,hh in self.items:
            image.drawWidth=w;image.drawHeight=hh;image.drawOn(self.canv,x+(column-w)/2,self.height-hh)
            x+=column+12

def fixed_rows():
    ids=['tiny-6','E-n13-k4','P-n16-k8','B-n31-k5','A-n32-k5','F-n72-k4','M-n101-k10','X-n101-k25']
    rows=[['Instance','Seeds','BKS','AS','ACS','MMAS','Hybrid','Gap %']]
    for name in ids:
        by={r['algorithm']:r for r in summary['standard_summary'] if r['regime']=='fixed_iterations' and r['instance_id']==name}
        row=by['hybrid_aco']
        rows.append([name,str(row['n_seeds']),f"{row['bks_cost']:g}",*[f"{by[a]['median_cost']:g}" for a in ['as','acs','mmas','hybrid_aco']],f"{row['median_gap_pct']:.2f}"])
    return rows

pages=[
{'title':'PHEROMONE Project Report','blocks':[
    text('Ant colony optimization for capacitated vehicle routing','subtitle'),
    text('Research methods, implementation, experimental evidence and website guide<br/>7 December 2026 | Local project edition | Ten pages','meta'),
    text('PHEROMONE combines an original Python optimization kernel with an interactive research website. It investigates how a population of simple artificial ants can build capacity-feasible delivery routes, share information through pheromone trails, and improve those routes through local search. The project makes the search process inspectable through recorded decisions, independent validation, comparative experiments and a navigable 3D city.'),
    pic('home_city',231),
    caption('<b>Figure 1.</b> The routing observatory on the overview page. This saved City-18 example is an <b>ACS-backed Hybrid</b> run, seed 42: cost 364 versus greedy NFN cost 458, a 20.52% reduction. Decorative streets and moving vehicles illustrate a graph; the numbers come from solver output.'),
    h('Purpose and contribution'),
    text('The contribution is an executable, explainable research system rather than a new claim of industrial routing superiority. The solver implements established ant colony methods, the study records both successes and failures, and the interface connects equations to actual events and solutions. A reader can move from a visual overview to a live experiment, examine the evidence, and reproduce the work from documented commands.'),
    table([['Recorded executions','Website areas','Verified Python checks'],['2,759 outcomes','5 connected routes','49 solver API and contract tests']],[172,172,172]),
    text('<b>Reading guide.</b> Pages 2-4 explain the problem, algorithms and software. Pages 5-9 explain the website and its evidence. Page 10 discusses limitations, future work and references. The preserved experiment corpus is separate from the supplemental live solve captured for this report.','small'),
]},
{'title':'The capacitated vehicle routing problem','blocks':[
    text('The scientific task is the static, deterministic, symmetric, single-depot, homogeneous-fleet Capacitated Vehicle Routing Problem (CVRP). Customers V = {1, ..., n} have demands q<sub>i</sub>; depot 0 dispatches identical vehicles with capacity Q. One solution contains several depot-to-depot routes. An artificial ant constructs an entire fleet solution, not one physical truck. [P1]'),
    objective,
    text('Here v<sub>r,t</sub> is stop t on route r and c<sub>ij</sub> is its authoritative edge cost. Each customer must appear exactly once across the fleet; every route begins and ends at the depot; route demand must fit capacity. A fleet limit K is enforced only when the instance policy defines it. Minimizing distance and minimizing vehicle count are different objectives.'),
    capacity,
    h('A real decision with an infeasible nearest customer'),
    text('In the recorded tiny-6 AS example, the ant has visited 0 → 4 → 2. Its load is 8 of Q = 15, leaving 7 units. Customer 3 is nearby but demands 8, so its probability is zero. Customer 4 is already visited and is also masked. The remaining probabilities sum to one: customer 1 has 51.43%, customer 5 has 35.71%, and customer 6 has 12.86%. The recorded random draw selects customer 1.'),
    pic('decision_probabilities',152),
    caption('<b>Figure 2.</b> Actual Presenter chapter 4 probability table, seed 4, iteration 1, ant 0, event sequence 7. “Recorded p” is solver evidence; “What-if p” is a separately labeled counterfactual calculator. At its default parameters they agree.'),
    h('Cost units and feasibility'),
    text('EUC_2D uses TSPLIB rounding, floor(Euclidean distance + 0.5); EXPLICIT instances use their supplied symmetric matrix. These are cost units, not automatically kilometres. The volume lower bound ceil(total demand / Q) is necessary but insufficient: demands 6, 6, 6 and 2 cannot fit two vehicles of capacity 10 because each demand-6 customer needs a separate vehicle. Local masking therefore cannot guarantee completion under a fixed fleet cap. A heuristic failure to find a solution is not a proof of infeasibility.'),
]},
{'title':'Ant colony algorithms and local search','blocks':[
    text('ACO is a stochastic population metaheuristic. Within a run, pheromone memory τ and a distance heuristic η influence feasible choices. It is not a neural network or language model requiring retraining. The project uses reproducible seeded random streams for fixed-iteration runs; time-limited trajectories can also depend on the execution environment. [R1-R3, P1]'),
    transition,
    text('F<sub>i</sub> contains unvisited customers whose demand fits the remaining capacity. The exponent α weights trail memory and β weights distance preference. The heuristic is η = 1 / max(c, ε), with solver default ε = 10<super>-6</super>; this stabilizes selection without changing the true objective, including zero-distance edges. Log-space normalization reduces numerical overflow.'),
    table([
      ['Method','Construction and memory policy'],
      ['Ant System','Roulette selection over feasible customers; all valid ants reinforce their distinct undirected solution edges after global evaporation.'],
      ['Ant Colony System','Canonical α = 1; q0 chooses exploitation or roulette; online local decay ξ diversifies construction; reference-best edges receive the global update.'],
      ['MMAS adaptation','Roulette construction, all-edge evaporation, one reference-best deposit, explicit trail bounds and configurable stagnation resets.'],
      ['Hybrid ACO','A selected ACO backbone plus exact-delta local search; an elite top-K policy limits the more expensive cross-route search.'],
    ],[105,411]),
    as_update,
    text('The displayed update is AS: C is the deposit constant, L<sub>a</sub> is ant a’s valid solution cost, and E<sub>a</sub> is its distinct undirected edge set. ACS has its own local and best-edge updates rather than silently sharing this AS equation.'),
    h('Why the Hybrid searches across routes'),
    text('Intra-route 2-opt reverses a segment to remove inefficient ordering. Relocate moves a customer between routes; swap exchanges customers; 2-opt* exchanges route tails. Cross-route moves address allocation and packing, which 2-opt alone cannot fix. Improving moves use exact symmetric cost deltas and capacity checks; accepted solutions are independently validated. [R6]'),
    text('The calibrated profile uses an MMAS backbone, α = 1, β = 3.5, ρ = 0.15, all four neighborhoods and elite K = 4. Its disclosed MMAS conventions include an effective evaporation floor of 0.02 for dynamic bounds, iteration-best reinforcement with best-so-far every third iteration, and a default restart limit of 18 stagnant iterations. It is a CVRP adaptation, not an unmodified canonical TSP implementation.','small'),
]},
{'title':'Software architecture and data provenance','blocks':[
    text('A Python kernel computes routes independently of their animation. React 18, TypeScript and Vite provide presentation and control; Three.js/React Three Fiber renders the city, GSAP organizes the overview narrative, and KaTeX renders equations. [P1]'),
    {'kind':'diagram'},
    caption('<b>Figure 3.</b> REST and Server-Sent Events (SSE) connect live runs. Recorded bundles support playback without the API; batch experiments produce research summaries and figures.'),
    h('A traceable contract between computation and display'),
    table([
      ['Object','Information that keeps the workflow auditable'],
      ['Instance','Depot, normalized node IDs, demands, capacity, fleet policy, cost matrix and provenance.'],
      ['RunConfig','Algorithm and backbone, seed, ant count, iteration/time budget, trail settings and local-search options.'],
      ['TraceEvent','Run ID, monotonic sequence, iteration, ant ID, event type and a structured payload.'],
      ['RunResult','Termination status, best solution, route loads and segment costs, metrics and independent validation.'],
    ],[103,413]),
    h('Live run lifecycle'),
    text('FastAPI validates configurations and dispatches CPU-heavy solves to a bounded process pool. Queue state, cancellation and SSE expose progress. Events include candidates_scored, edge_selected, best_updated and run_finished. The browser rebuilds the selected replay state; SQLite and JSON/CSV exports preserve results.'),
    h('Validation and honest recovery'),
    text('The validator independently recomputes cost and checks coverage, depot closure, capacity and fleet policy. Exact subset dynamic programming and HiGHS MILP cross-check tiny fixtures. MMAS telemetry records effective bounds and resets; unavailable historical states remain unavailable. Feasible incumbents, completion, cancellation and errors stay distinct. Large heuristic results carry no global optimality certificate.'),
]},
{'title':'The overview and interactive 3D observatory','blocks':[
    text('<b>Website route:</b> /','meta'),
    text('Eight overview acts connect the city, capacity constraints, the colony metaphor, a recorded decision, shared memory, a baseline comparison, experimental evidence and an invitation to experiment.'),
    pic('home_city',180),
    pic('home_camera_controls',39),
    caption('<b>Figure 4.</b> The synthetic city and camera instruments. Buildings, parks and the depot provide spatial context; route colors and line patterns preserve route identity.'),
    h('How to inspect the saved solution'),
    text('Drag to orbit, zoom with the wheel or buttons, and reset to fit the miniature. Select a customer to read demand and route assignment; select a route chip or vehicle to isolate its route. The inspector shows ordered stops, exact cost and capacity usage. Focus frames the selection; Follow vehicle tracks illustrative fleet motion. Stop buttons also open customer inspection.'),
    pic('home_route_inspector',60),
    caption('<b>Figure 5.</b> Archived route 1 carries 40/40 units and costs 99. Stop buttons inspect customer records; the bar represents vehicle load.'),
    h('Layers and spatial navigation'),
    text('Toggle architecture, labels and pheromone overlays; lift visual layers without changing solver coordinates or costs. Fleet pace controls playback, and fullscreen expands the scene. The 3D Matrix and 2D Grid link to nine project topics. Reduced motion, keyboard selectors and SVG fallback support access without continuous animation or WebGL.'),
]},
{'title':'The optimization laboratory','blocks':[
    text('<b>Website route:</b> /lab','meta'),
    text('The laboratory turns the research kernel into a controllable experiment. The configuration rail selects the instance, capacity, fleet policy, algorithm, seed and budget; the central stage shows routes and replay; the inspector explains nodes, trails and route audits. It supports both live Python runs and clearly identified recorded playback.'),
    pair(['lab_scene','lab_inspector'],[326,178],170),
    caption(f'<b>Figure 6.</b> Fresh supplemental live example captured for this report: tiny-6, Hybrid MMAS, seed {live["config"]["seed"]}, {live["config"]["ants"]} ants and {live["config"]["iterations"]} iterations. The independently validated cost is <b>{live["cost"]:g}</b>. The map and route inspector show this same result; this run was not added to the preserved benchmark corpus.'),
    h('A complete experiment workflow'),
    text('<b>1 Configure.</b> Choose a benchmark or synthetic scenario and select AS, ACS, MMAS, Hybrid or a baseline. Controls expose the parameters that actually apply: canonical ACS locks α, while q0 and ξ are inactive for AS and MMAS. Apply Tuned selects the documented Hybrid profile; manually changing a budget still creates a distinct run.'),
    text('<b>2 Solve and inspect.</b> Start a live solve and watch streamed events or cancel it. A valid incumbent is useful even when a run is interrupted, but it is not an optimality certificate. The route inspector reports exact costs, load, utilization and validator outcomes; the node/probability and pheromone views explain the current selection or matrix state.'),
    text('<b>3 Replay and compare.</b> Play, pause, step, move between iterations or scrub the actual event sequence. “Best at this event” must remain separate from the final validated result. Convergence comparison is meaningful only for compatible instance definitions and objectives, not merely matching names.'),
    h('Editing and exporting'),
    text('The Editor creates or imports a scenario and changes customer positions and demands under explicit editing controls. Clustered and other generators produce labeled synthetic instances. Active runs retain their immutable input rather than silently absorbing edits. JSON exports preserve instance, configuration, result and replay events; result-only JSON supports validation, and CSV exposes iteration metrics. An exported run can therefore be inspected outside the 3D interface.'),
]},
{'title':'Experimental design and measured results','blocks':[
    text('<b>Website route:</b> /research','meta'),
    text('Research connects formulations, six figures, benchmarks, sensitivity/ablation studies, stress outcomes and paired statistics. The corpus contains 887 standard, 1,510 sensitivity/ablation, 295 stress and 67 smoke executions: 2,759 outcomes, including failures. [P2]'),
    pic('research_summary',40),
    caption('<b>Figure 7.</b> Research counters. “13/33 significant” is the Hybrid subset of the full 51-comparison Holm family.'),
    table(fixed_rows(),[94,45,51,58,58,62,66,82]),
    caption('<b>Table 1.</b> Fixed-iteration medians in cost units; Gap is Hybrid gap to the stored best-known solution (BKS). Seeds are paired. P-n16-k8 belongs to tuning; equal-time results are separate.'),
    h('Calibration and fair budget comparisons'),
    text('Five seeds on P-n16-k8, synthetic-clustered-24 and synthetic-radial-20 selected the profile. Eight named evaluation instances are disjoint from tuning; other descriptive rows, including tiny-6 and City-18, are not automatically held out. The split is recorded internally, not externally preregistered. [R5]'),
    text('Fixed iterations do not equalize compute when Hybrid adds local search, so equal-time comparisons are separate. A-n32-k5 Hybrid reaches median 784 across 20 fixed-iteration seeds, versus 785 across 15 seeds with a 0.8-second budget. These estimates belong to different regimes.'),
    h('What the statistics support'),
    text('The 51 paired Wilcoxon/Holm comparisons comprise 36 fixed-iteration and 15 equal-time tests. A-n32-k5 ACS versus Hybrid has adjusted p = 0.000097 and 0.003052 respectively. Four of nine fixed-iteration Hybrid-versus-ACS comparisons pass the adjusted threshold. Ties and nonsignificant cases remain visible. Rank-biserial effects describe nonzero paired differences; significance does not establish industrial superiority or generalization.'),
]},
{'title':'The interactive research presentation','blocks':[
    text('<b>Website route:</b> /present?chapter=1','meta'),
    text('The eighteen-chapter presenter supports a guided technical defense. Its scene stays connected to the selected instance and configuration; the theory panel offers Equations, Interactive and Code views. The chapter index provides direct navigation.'),
    pic('presenter_model',170),
    pic('presenter_toolbar',34),
    pic('presenter_replay',58),
    caption('<b>Figure 8.</b> Presenter chapter 1, camera toolbar and replay. The saved City-18 NFN example costs 458. Final solutions and event positions are distinct views; manual cameras work while paused.'),
    h('From the problem to an evidence-based defense'),
    text('Opening chapters establish the depot, customers, capacity and greedy construction. Theory explains masking, probabilities, memory and algorithm variants. Later chapters cover exact checking, local search, results, paired comparisons and limitations, ending with validation and live experimentation.'),
    text('Explore, Plan and Story change the camera; selectors, zoom, reset, layers, focus and follow enable inspection. Replay selects actual events, including single-event steps. Chapters four/five pin their teaching decision to its probability snapshot, keeping mathematics attached to the recorded data.'),
    h('Using the presentation during a pitch'),
    text('Start with a saved result, open Interactive to explain a decision, and move to the lab for a new solve. Recorded and what-if probabilities are labeled separately. The archived A-n32 ACS-backed Hybrid costs 785; the current calibrated MMAS study median is 784. Keyboard navigation, help, theory visibility, fullscreen and 2D/3D controls support audience questions.'),
]},
{'title':'Documentation, reproduction and verification','blocks':[
    text('<b>Website route:</b> /docs','meta'),
    text('The documentation page makes the system reproducible. Its modules cover local launch and CLI commands, solver/validator architecture, scope boundaries, and primary citations and datasets. Copy actions expose executable commands with success or failure feedback. A screenshot is useful context; the code and preserved records remain the evidence. [P1-P4]'),
    pic('docs_launch',99),
    caption('<b>Figure 9.</b> The website’s local launch instructions. The project also includes a single-command launcher, shown below, that checks API and website readiness and stops its owned processes on Ctrl+C.'),
    text('python scripts/dev.py<br/>python -m pytest tests/solver/ tests/api/ tests/contracts/<br/>npm.cmd --prefix web run build','code'),
    text('The website serves at http://127.0.0.1:5173; the API uses port 8000. Install Python 3.11+, Node.js 20+, project dependencies and the Playwright browser for browser checks. Windows npm.cmd avoids the npm.ps1 execution-policy issue.'),
    table([
      ['Verification checkpoint','Recorded evidence'],
      ['Scientific and API tests','49 passing solver, API and contract cases at the preserved checkpoint.'],
      ['Independent study checks','87 standard aggregate medians/counts recomputed; 12 fixed-seed solves reproduced saved costs.'],
      ['MMAS replay','Eight authoritative matrix checkpoints and seven forced resets; maximum matrix error 0.'],
      ['Website regression','14 full-stack interaction checks; five routes across six sizes; no recorded console, page or request errors.'],
      ['Scene interaction','Ten focused checks, including rendered camera differences and responsive layouts.'],
    ],[155,361]),
    h('What to preserve when reproducing a result'),
    text('Keep the exact instance and its cost/fleet conventions, algorithm and backbone, seed, budgets, local-search settings and runtime metadata. Separate complete experiments from supplemental demonstrations. Preserve failed outcomes and source hashes. The recent scene work checked 34 solver/API/experiment and bundled-data files against their earlier hashes; the visualization changes did not rewrite that scientific evidence. This report’s extra tiny-6 live solve is documented separately in its capture manifest.'),
]},
{'title':'Conclusions, limitations and references','blocks':[
    text('PHEROMONE is a coherent research and explanation platform: its kernel produces solutions, its validator checks them, its experiments characterize behavior, and its website exposes the process. Its strongest pitch is inspectability: a viewer can follow a route, interrogate a decision, compare a benchmark regime and reproduce a command. The study shows useful behavior on its recorded instances while retaining the qualifications needed for a credible technical discussion.'),
    h('Limitations and next research steps'),
    text('The implemented scope excludes time windows, heterogeneous fleets, asymmetric road speeds and dynamic requests. The city’s streets and fleet motion are illustrative, and cost units are not automatically physical distance. Larger ACO runs provide feasible upper bounds rather than global optimality certificates. The calibration split is internal; no industrial HGS/PyVRP comparison was executed.'),
    text('A next study should add strong contemporary baselines under a common objective and controlled time budget, expand held-out instance coverage, report more seed distributions and uncertainty, and profile compute costs separately from rendering. Road-network costs or richer routing variants would require new data and constraints. These are proposed extensions, not capabilities claimed by the current project.'),
    h('Primary literature'),
    text('[R1] Dorigo M, Maniezzo V and Colorni A. 1996. Ant system: optimization by a colony of cooperating agents. <i>IEEE Transactions on Systems Man and Cybernetics B</i> 26(1), 29-41. <link href="https://doi.org/10.1109/3477.484436" color="#294F6B">doi:10.1109/3477.484436</link>','ref'),
    text('[R2] Dorigo M and Gambardella LM. 1997. Ant colony system: a cooperative learning approach to the traveling salesman problem. <i>IEEE Transactions on Evolutionary Computation</i> 1(1), 53-66. <link href="https://doi.org/10.1109/4235.585892" color="#294F6B">doi:10.1109/4235.585892</link>','ref'),
    text('[R3] Stützle T and Hoos HH. 2000. MAX-MIN Ant System. <i>Future Generation Computer Systems</i> 16(8), 889-914. <link href="https://doi.org/10.1016/S0167-739X(00)00043-1" color="#294F6B">doi:10.1016/S0167-739X(00)00043-1</link>','ref'),
    text('[R4] Clarke G and Wright JW. 1964. Scheduling of vehicles from a central depot to a number of delivery points. <i>Operations Research</i> 12(4), 568-581. <link href="https://doi.org/10.1287/opre.12.4.568" color="#294F6B">doi:10.1287/opre.12.4.568</link>','ref'),
    text('[R5] Uchoa E et al. 2017. New benchmark instances for the Capacitated Vehicle Routing Problem. <i>European Journal of Operational Research</i> 257(3), 845-858. <link href="https://doi.org/10.1016/j.ejor.2016.08.012" color="#294F6B">doi:10.1016/j.ejor.2016.08.012</link>','ref'),
    text('[R6] Potvin JY and Rousseau JM. 1995. An exchange heuristic for routeing problems with time windows. <i>Journal of the Operational Research Society</i> 46(12), 1433-1446. <link href="https://www.jstor.org/stable/2584063" color="#294F6B">JSTOR 2584063</link>','ref'),
    h('Project evidence'),
    text('[P1] solver/, api/, web/src/ and docs/theory.md. [P2] artifacts/benchmarks/summary.json and calibration_manifest.json. [P3] memory/report_10_pages/assets/capture_manifest.json and live_tiny6_result.json. [P4] docs/STATUS.md, memory/continuation/science/ and memory/scene_upgrade/verification.json. Screenshots were captured from the running local website on 7 December 2026.','ref'),
]},
]

def make_flow(block):
    if block['kind']=='text':return Paragraph(block['text'],styles[block['style']])
    if block['kind']=='image':
        image=Image(str(ASSETS/block['file']))
        scale=min(block['width']/image.imageWidth,block['max_height']/image.imageHeight)
        image.drawWidth=image.imageWidth*scale;image.drawHeight=image.imageHeight*scale
        return image
    if block['kind']=='pair':return ImagePair(block['files'],block['widths'],block['max_height'])
    if block['kind']=='diagram':return Architecture()
    if block['kind']=='table':
        rows=[[Paragraph(str(cell),styles['th' if index==0 else 'cell']) for cell in row] for index,row in enumerate(block['rows'])]
        tab=Table(rows,colWidths=block['widths'],hAlign='LEFT')
        tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#19384D')),('GRID',(0,0),(-1,-1),.5,colors.HexColor('#D9D9D9')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F1F5F7')]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        return tab
    raise ValueError(block)

def data_uri(path):
    return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')

def html_content(block):
    kind=block['kind']
    if kind=='text':
        value=block['text'].replace('<super>','<sup>').replace('</super>','</sup>')
        value=re.sub(r'<link href="([^"]+)" color="[^"]+">',r'<a href="\1">',value).replace('</link>','</a>')
        return '<div>'+value+'</div>'
    if kind=='image':return f'<img alt="{html.escape(block.get("file","Figure"))}" src="{data_uri(ASSETS/block["file"])}" style="height:100%;width:100%;object-fit:contain">'
    if kind=='pair':
        return '<div style="display:flex;gap:12pt;height:100%">'+''.join(f'<div style="width:{width}pt;height:100%"><img alt="{html.escape(file)}" src="{data_uri(ASSETS/file)}" style="height:100%;width:100%;object-fit:contain;object-position:top"></div>' for file,width in zip(block['files'],block['widths']))+'</div>'
    if kind=='table':
        rows=block['rows']
        return '<table><colgroup>'+''.join(f'<col style="width:{w}pt">' for w in block['widths'])+'</colgroup>'+''.join('<tr>'+''.join(f'<{"th" if i==0 else "td"}>{str(cell)}</{"th" if i==0 else "td"}>' for cell in row)+'</tr>' for i,row in enumerate(rows))+'</table>'
    return '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 516 149" width="100%" height="100%" role="img" aria-label="Architecture: website, API, solver and recorded artifacts"><g fill="white" stroke="#a9b3bb"><rect x="0" y="2" width="516" height="36"/><rect x="0" y="56" width="250" height="37"/><rect x="266" y="56" width="250" height="37"/><rect x="0" y="112" width="516" height="37"/></g><g stroke="#42657d"><path d="M125 38v18m266 0V38M125 93v19m266 0V93"/></g><g text-anchor="middle" font-family="ReportBold" font-size="10"><text x="258" y="17">React and TypeScript website</text><text x="125" y="72">FastAPI and worker processes</text><text x="391" y="72">Recorded research artifacts</text><text x="258" y="128">Pure Python solver and independent validator</text></g><g text-anchor="middle" font-family="Report" font-size="8"><text x="258" y="30">Overview | Lab | Research | Presenter | Docs</text><text x="125" y="85">Queue | cancellation | SQLite and exports</text><text x="391" y="85">Instances | traces | summaries | figures</text><text x="258" y="142">Distances | baselines | AS ACS MMAS Hybrid | exact tiny oracles</text></g></svg>'''

def main():
    layouts=[];stats=[]
    for number,page in enumerate(pages,1):
        y=TOP;layout=[]
        all_blocks=[text(page['title'],'title' if number==1 else 'h1')]+page['blocks']
        for block in all_blocks:
            flow=make_flow(block)
            before=styles[block['style']].spaceBefore if block['kind']=='text' else 0
            after=styles[block['style']].spaceAfter if block['kind']=='text' else 8
            w,hh=flow.wrap(CONTENT,1000)
            y-=before
            x=LEFT+(CONTENT-w)/2 if block['kind']=='image' else LEFT
            layout.append((block,flow,x,y-hh,w,hh))
            y-=hh+after
        stats.append({'page':number,'title':page['title'],'bottom_content_y':round(y,1),'used_points':round(TOP-y,1)})
        if y<BOTTOM:raise ValueError(f'Page {number} over budget by {BOTTOM-y:.1f}pt: {page["title"]}')
        layouts.append(layout)
    c=canvas.Canvas(str(PDF),pagesize=(WIDTH,HEIGHT),pageCompression=1)
    c.setTitle('PHEROMONE Project Report')
    c.setAuthor('PHEROMONE project')
    c.setSubject('Ten-page research and website report with verified screenshots and results')
    html_pages=[]
    font_css={'title':('ReportBold',27,32),'h1':('ReportBold',21,25),'h2':('ReportBold',12,15),'body':('Report',11,14.6),'small':('Report',9.2,12),'caption':('Report',8.8,11.3),'meta':('Report',9,12),'subtitle':('Report',14,18),'code':('ReportMono',9.1,13),'ref':('Report',8.7,11.8)}
    for index,layout in enumerate(layouts,1):
        c.bookmarkPage(f'page{index}');c.addOutlineEntry(pages[index-1]['title'],f'page{index}',level=0)
        c.setFont('Report',8);c.setFillColor(colors.HexColor('#68747D'))
        c.drawString(LEFT,24,'PHEROMONE  |  Project research and website report')
        c.drawRightString(WIDTH-LEFT,24,f'{index} / 10')
        html_blocks=[]
        for block,flow,x,y,w,hh in layout:
            flow.drawOn(c,x,y)
            style=''
            if block['kind']=='text':
                family,size,leading=font_css[block['style']]
                style=f'font-family:{family};font-size:{size}pt;line-height:{leading}pt;'
                if family=='ReportBold':style+='font-weight:700;'
            html_blocks.append(f'<div class="block" style="left:{x}pt;top:{HEIGHT-y-hh}pt;width:{w}pt;height:{hh}pt;{style}">{html_content(block)}</div>')
        html_pages.append(f'<section class="page" aria-label="Page {index}"><div class="editable" contenteditable="true">'+''.join(html_blocks)+f'</div><footer>PHEROMONE | Project research and website report <span>{index} / 10</span></footer></section>')
        c.showPage()
    c.save()
    fonts=''.join(f'@font-face{{font-family:{name};src:url(data:font/ttf;base64,{base64.b64encode((fontdir/file).read_bytes()).decode("ascii")})}}' for name,file in [('Report','DejaVuSans.ttf'),('ReportBold','DejaVuSans-Bold.ttf'),('ReportMono','DejaVuSansMono.ttf')])
    HTML.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>PHEROMONE Project Report</title><style>'+fonts+'''*{box-sizing:border-box}body{margin:0;background:#e3e8ec;color:#121820}.page{position:relative;width:612pt;height:792pt;background:white;margin:18pt auto;box-shadow:0 3pt 14pt #0002;break-after:page}.block{position:absolute}p,div{margin:0}b,strong{font-family:ReportBold}i{font-style:italic}table{border-collapse:collapse;table-layout:fixed;width:100%;font:9.2pt/11.8pt Report}td,th{border:.5pt solid #d9d9d9;padding:5pt 6pt;text-align:left;vertical-align:middle}th{background:#19384d;color:white;font-family:ReportBold}tr:nth-child(2n+1) td{background:#f1f5f7}a{color:#294f6b}footer{position:absolute;left:48pt;right:48pt;bottom:19pt;font:8pt Report;color:#68747d}footer span{float:right}@page{size:letter;margin:0}@media print{body{background:white}.page{margin:0;box-shadow:none}.page:last-child{break-after:auto}} </style></head><body>'''+''.join(html_pages)+'</body></html>',encoding='utf-8')
    (WORK/'report_content.json').write_text(json.dumps(pages,indent=2,ensure_ascii=False),encoding='utf-8')
    words=sum(len(re.sub('<[^>]+>',' ',b.get('text','')).split()) for page in pages for b in page['blocks'])
    (WORK/'layout.json').write_text(json.dumps({'pages':stats,'prose_word_count':words,'pdf':str(PDF),'html':str(HTML)},indent=2),encoding='utf-8')
    print(json.dumps({'pages':stats,'prose_word_count':words,'pdf':str(PDF),'html':str(HTML)},indent=2))

if __name__=='__main__':main()
