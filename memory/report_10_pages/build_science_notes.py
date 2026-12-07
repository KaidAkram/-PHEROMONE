"""Read-only extraction of reportable facts from the preserved local project."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
summary = load("artifacts/benchmarks/summary.json")
calibration = load("artifacts/benchmarks/calibration_manifest.json")
home = load("web/src/data/home_traces.json")
tiny = load("artifacts/traces/tiny6_as_teaching.json")
seq7 = next(e for e in tiny["events"] if e["seq"] == 7)
std = summary["standard_summary"]
cols = ("instance_id", "n_customers", "algorithm", "regime", "tag", "n_seeds",
        "feasible_count", "bks_cost", "median_cost", "iqr_cost", "min_cost",
        "median_gap_pct", "termination_counts")
compact = lambda r: {k: r.get(k) for k in cols}
notes = {
  "date": "2026-12-07",
  "scope": "Current local repository and preserved evidence; no new solve, external citation verification, or timing benchmark executed for this extraction.",
  "mathematical_model": {
    "scope": "Static deterministic symmetric single-depot homogeneous-fleet capacitated vehicle routing (CVRP). Customers have finite nonnegative demands, vehicles share capacity Q; costs are EUC_2D or symmetric EXPLICIT matrices.",
    "sets": "V={1,...,n}; depot0; route R_r=(0,v_r1,...,v_rm,0). n counts customers, excluding the depot.",
    "objective_plain": "Minimize total depot-to-depot fleet cost: sum over routes r and consecutive stops (u,v) in R_r of c_uv.",
    "constraints": ["Each customer belongs to exactly one route and is visited exactly once.",
                    "Every route starts and ends at depot0; routes contain at least one customer and no internal depot.",
                    "For every route, sum of customer demands is at most Q.",
                    "When instance fleet policy imposes a cap, number of routes <= K; unrestricted instances do not acquire a hard cap from a filename."],
    "fleet_lower_bound": "ceil(sum_i q_i / Q) is necessary but not sufficient for a fleet cap to be feasible.",
    "packing_counterexample": {"fixture": "stress-packing-trap", "demands": [6,6,6,2], "Q":10,"K":2,
                               "explanation":"Total20 fits2*10 arithmetically, but three demand6 customers each require separate vehicles."},
    "distance_rule":"EUC_2D: floor(hypot(dx,dy)+0.5), not Python round(). EXPLICIT: supplied authoritative symmetric matrix.",
    "distance_unit":"Integer TSPLIB cost units unless an instance explicitly establishes physical units; do not label these distances km.",
    "validator":"solver/validator.py independently rebuilds authoritative costs and checks complete customer partition, capacity, fleet policy, and claimed total cost.",
    "sources":["solver/schemas.py","solver/distances.py","solver/validator.py"]
  },
  "algorithm_explanation": {
    "classification":"ACO is a stochastic population metaheuristic. Pheromone memory changes within a run; this is not a neural network, language model, or learned model requiring retraining.",
    "one_ant":"One artificial ant constructs a complete fleet solution; it is not one physical delivery vehicle.",
    "construction":"Eligible F_i={unvisited j: demand_j <= remaining capacity}; if none fits, close the current route and open another if fleet policy permits.",
    "transition_equation":"p_ij = tau_ij^alpha * eta_ij^beta / sum_{k in F_i}(tau_ik^alpha * eta_ik^beta), j in F_i; otherwise0.",
    "eta":"eta_ij=1/max(c_ij,epsilon); current solver default epsilon=1e-6. Objective distances remain unchanged, including true zero distances.",
    "numerics":"Log-space stabilized probabilities, deterministic PCG64 streams derived through NumPy SeedSequence; fixed-iteration outputs reproducible by seed, wall-clock trajectories depend on runtime conditions.",
    "AS":{"selection":"Roulette over normalized feasible candidates.",
          "update":"Evaporate all off-diagonal trails by(1-rho), then add sum_a C/L_a from all validated feasible ants on used distinct undirected edges.",
          "edge_set_convention":"Each distinct undirected edge receives one deposit per solution; a singleton depot-out-and-back does not double-deposit the same edge."},
    "ACS":{"selection":"Canonical alpha1; draw q, exploit an argmax tau*eta^beta when q<=q0, otherwise roulette.",
           "local_update":"Immediately after traversal, tau_ij=(1-xi)*tau_ij+xi*tau0, symmetrically, including depot arcs; ants construct sequentially.",
           "global_update":"Only chosen reference-best edges: tau_ij=(1-rho)*tau_ij+rho/L_ref; edges outside that solution are not globally evaporated.",
           "initialization":"Default tau0=1/(n*L_init), also used by AS; heuristic baselines initialize trails but do not install an incumbent."},
    "MMAS_adaptation":{"selection":"Roulette; all-edge evaporation plus one reference-best deposit and explicit lower/upper trail clamping.",
                       "initialization":"Default at effective tau_max; explicit tau0 is clamped and actual value recorded.",
                       "bounds":"tau_max=1/(rho_eff*max(L_ref,1e-6)), rho_eff=max(rho,0.02). tau_min uses clipped p_best in[1e-6,0.99], n_eff=max(2,n), avg=max(2,n_eff/2). User bounds may override dynamic values.",
                       "reference_schedule":"Default uses iteration-best, switching to best-so-far every third iteration. iteration_best mode remains iteration-best throughout.",
                       "restart":"Default18 iterations without global improvement resets off-diagonal trails to effective tau_max while retaining incumbent; configurable.",
                       "qualification":"Describe as an explicit CVRP adaptation of MMAS, not an exact canonical TSP implementation or a guaranteed solution-reconstruction probability."},
    "Hybrid":{"operators":["Intra-route2-opt reverses a contiguous segment.","Relocate moves one customer to another capacity-feasible route.","Swap exchanges customers between routes if both capacities permit.","2-opt* exchanges route tails, also checking symmetric reversed recombinations and both loads."],
                "acceptance":"Only strictly improving exact symmetric edge-cost deltas are accepted, then solutions are independently validated.",
                "elite_control":"With ls_top_k, each ant receives intra-route2-opt; full configured cross-route search is applied to the best K colony candidates before reinforcing the polished solution.",
                "interpretation":"Hybrid benefits combine construction and local search. Equal iteration counts do not imply equal computational work, and favorable ablations alone do not isolate a causal pheromone effect."},
    "sources":["solver/aco.py","solver/local_search.py","docs/theory.md"]
  },
  "exact_oracles": {
    "DP":"Held-Karp subset tour costs followed by capacity-feasible set-partitioning dynamic programming. Default guard n<=12 customers.",
    "MILP":"Separate SciPy HiGHS arc-based formulation with load and visit-order constraints; default guard n<=9 customers.",
    "tiny6":"Both exact methods agree on cost59 for tiny-6 in the verified tests; NFN77 and Clarke-Wright59. The archived AS teaching trace ends at61, so do not call that particular trace optimal.",
    "guarantee":"Exact optimum/infeasibility claims require completed exact oracle proof. ACO feasibility, a flat curve, or matching a stored BKS does not make the general heuristic an exact solver.",
    "sources":["solver/exact.py","tests/solver/test_exact_and_baselines.py"]
  },
  "recorded_examples": {
    "tiny6_seq7":{"source":"artifacts/traces/tiny6_as_teaching.json", "event":seq7,
                  "caption":"Recorded AS decision, seed4/iteration1/ant0/seq7: after0→4→2, load8 ofQ15 leaves7. Closest unvisited node3 has demand8 and is masked. Feasible probabilities: node1=51.43%, node5=35.71%, node6=12.86%; selected node1.",
                  "avoid":"The separate hypothetical theory example0→1→2 has remaining6 and node4 probability62.33%; it is not seq7."},
    "city18":{"source":"web/src/data/home_traces.json", "baseline_cost":458,"hybrid_cost":364,
              "absolute_reduction":94,"relative_reduction_pct":100*(458-364)/458,
              "caption":"On the same synthetic18-customer graph, the archived Hybrid route costs364 versus458 for Nearest Feasible Neighbor:20.52% lower graph cost.",
              "hybrid_config":home["traces"]["city_hybrid_aco"]["result"]["config"],
              "avoid":"This is an ACS-backed archived seed42 illustration(6ants,12iterations), not the calibrated MMAS study profile and not measured real-world travel savings."},
    "presenter_A32_archives":{"source_hybrid":"artifacts/traces/an32_hybrid_aco.json","hybrid_cost":785,"hybrid_backbone":"acs",
                             "source_ACS":"artifacts/traces/an32_acs.json","ACS_cost":931,
                             "caption":"The presenter shows actual archived A-n32 traces. The ACS-backed Hybrid example785 is separate from the calibrated MMAS-backed study median784."}
  },
  "empirical_study": {
    "source":"artifacts/benchmarks/summary.json", "generated_at":summary["generated_at"],
    "counts":summary["counts"],"total_executed_outcomes":sum(summary["counts"].values()),
    "count_qualification":"2,759 is executed saved outcomes including infeasible/failed stress cases, not2,759 feasible solutions. Calibration and supplemental verification are not added to this corpus count.",
    "calibration":{"tuning_instances":calibration["tuning_instances"],"held_out_evaluation_instances":calibration["held_out_evaluation_instances"],
                   "profile":calibration["selected_profile_id"],"config":calibration["selected_config"],
                   "seeds":calibration["seeds"],"ants":calibration["ants"],"iterations":calibration["iterations"],
                   "profiles_evaluated":len(calibration["scoreboard"]),
                   "qualification":"Three tuning instances and eight named disjoint held-out instances. P-n16 also appears in standard tables and must be marked tuning/descriptive. This is exploratory study metadata, not external preregistration."},
    "regimes":[{"name":"fixed_iterations_small_medium","instances":["tiny-6","E-n13-k4","P-n16-k8","synthetic-city-18","B-n31-k5","A-n32-k5"],"seeds_each":20,"ants":16,"iterations":60},
               {"name":"fixed_iterations_large","instances":["F-n72-k4","M-n101-k10","X-n101-k25"],"seeds_each":10,"ants":16,"iterations":25},
               {"name":"equal_wall_clock","budgets":{"B-n31-k5":{"seconds":0.8,"seeds":15},"A-n32-k5":{"seconds":0.8,"seeds":15},"F-n72-k4":{"seconds":1.5,"seeds":10},"M-n101-k10":{"seconds":1.8,"seeds":10},"X-n101-k25":{"seconds":1.8,"seeds":10}},"iteration_cap":500,"note":"Recorded sequential wall-clock comparison; valid incumbent and completion of planned iterations are different concepts."},
               {"name":"scaling_probe","instances":["X-n200-k36","ORTEC-n242-k12"],"seconds":4,"seeds_each":3,"iteration_cap":200,"note":"Descriptive low-sample probe, not included in paired significance tests."}],
    "hybrid_fixed_iteration_rows":[compact(r) for r in std if r["algorithm"]=="hybrid_aco" and r["regime"]=="fixed_iterations"],
    "A32_comparison_rows":[compact(r) for r in std if r["instance_id"]=="A-n32-k5"],
    "hybrid_budget_and_probe_rows":[compact(r) for r in std if r["algorithm"]=="hybrid_aco" and r["regime"] in("equal_wall_clock","scaling_probe")],
    "gap_formula":"100*(cost - stored_BKS)/stored_BKS when objective/fleet policy is comparable; synthetic City18 has no verified optimum/BKS gap.",
    "statistics":{"comparisons":len(summary["wilcoxon_tests"]),"fixed_iteration_comparisons":36,"equal_time_comparisons":15,
                  "method":"Two-sided paired Wilcoxon on common seeds with valid incumbents; Holm correction across the complete51-comparison family.",
                  "effect":"Signed rank-biserial r=(W+−W−)/(W++W−) for d=cost_A−cost_B; positive values favor B. Ties and nonsignificant results remain in study.",
                  "A32_tests":[w for w in summary["wilcoxon_tests"] if w["instance_id"]=="A-n32-k5"],
                  "interpretation":"Within-study comparisons under specific seeds/budgets. No universal superiority, industrial SOTA, or population-wide generalization is established."}
  },
  "verification_scope":{
    "python_tests":49,"scope":"Combined solver,API,and contract tests; not49solver-only tests. Current recorded pass includes one upstream Starlette/httpx deprecation warning.",
    "study_recomputation":"All87standard medians/counts checked against raw;12fixed-seed reproductions acrossE13/B31/A32×AS/ACS/MMAS/Hybrid matched saved objectives.",
    "replay":"MMAS:8matrix checkpoints,7forced resets,maximum error0;9existing replay/import checks passed.",
    "qualification":"The full2,759-run corpus was not rerun during the continuation; supplemental samples are separately documented. Do not describe software-WebGL FPS as hardware performance guarantee.",
    "sources":["memory/continuation/science/review.json","memory/continuation/science/study_verification.json","docs/STATUS.md"]
  },
  "avoid_false_claims":[
    "Do not call this neural AI, neural training, or retraining; it is ACO/metaheuristic optimization.",
    "Do not equate ant index with truck/route index.",
    "Do not claim all historical runs are feasible, all51tests significant, or P16is held-out.",
    "Do not conflate current calibrated-study784with archived ACS-backed Hybrid785, or seq7's51.43%with the separate hypothetical62.33%example.",
    "Do not claim exactness or industrial SOTA from heuristic runs. No HGS-CVRP/PyVRP competitive baseline was executed.",
    "Do not infer hard fleet caps from every-kfilename; use each instance's explicit fleet_policy.",
    "Do not claim city streets/geometric arcs are real routing costs, illustrative truck motion is solve time, or integer cost units are km.",
    "Do not claim all original CVRPLIB data is MIT-licensed solely because distribution mirrors have MIT licenses; cite actual source/manifest carefully.",
    "Use solver epsilon1e-6,DPguard12,MILPguard9; older prose includes epsilon1e-9 and broader exact-oracle ranges.",
    "The cited source report has conflicting Potvin/Rousseau metadata; verify the primary DOI before printing.",
    "Rendered motion of tubaozkan.com was unavailable; describe original visual interpretation, not a measured animation reproduction.",
    "Blender outputs were not executed; current images are browser/WebGL screenshots, not Blender renders."
  ],
  "primary_citations_to_verify":[
    {"authors":"Dorigo,Maniezzo,Colorni","year":1996,"title":"Ant System: Optimization by a Colony of Cooperating Agents","journal":"IEEE Transactions on Systems,Man,and Cybernetics PartB26(1):29–41","doi":"10.1109/3477.484436"},
    {"authors":"Dorigo,Gambardella","year":1997,"title":"Ant Colony System: A Cooperative Learning Approach to the Traveling Salesman Problem","journal":"IEEE Transactions on Evolutionary Computation1(1):53–66","doi":"10.1109/4235.585892"},
    {"authors":"Stützle,Hoos","year":2000,"title":"MAX-MIN Ant System","journal":"Future Generation Computer Systems16(8):889–914","doi":"10.1016/S0167-739X(00)00043-1"},
    {"authors":"Bullnheimer,Hartl,Strauss","year":1999,"title":"An Improved Ant System Algorithm for the Vehicle Routing Problem","journal":"Annals of Operations Research89:319–328","doi":"10.1023/A:1018940026670"},
    {"authors":"Clarke,Wright","year":1964,"title":"Scheduling of Vehicles from a Central Depot to a Number of Delivery Points","journal":"Operations Research12(4):568–581","doi":"10.1287/opre.12.4.568"},
    {"authors":"Uchoa,Pecin,Pessoa,Poggi,Vidal,Subramanian","year":2017,"title":"New benchmark instances for the Capacitated Vehicle Routing Problem","journal":"European Journal of Operational Research257(3):845–858","doi":"10.1016/j.ejor.2016.08.012"},
    {"authors":"Potvin,Rousseau","year":1995,"title":"An Exchange Heuristic for Routeing Problems with Time Windows","journal":"Journal of the Operational Research Society46(12):1433–1446","doi":"10.1057/jors.1995.204","warning":"Theory bibliography supplies this; report prose instead suppliesINFORMS7(1):52–60. Verify primary metadata before citing."},
    {"title":"CVRPLIB instance listings","url":"https://galgos.inf.puc-rio.br/cvrplib/en/cvrp/instances","note":"StoredBKSsnapshot,not newly established optimum certificates."}
  ]
}
out=Path(__file__).with_name("science_notes.json")
out.write_text(json.dumps(notes,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps({"path":str(out),"total_runs":notes["empirical_study"]["total_executed_outcomes"],"comparisons":len(summary["wilcoxon_tests"]),"bytes":out.stat().st_size}))
