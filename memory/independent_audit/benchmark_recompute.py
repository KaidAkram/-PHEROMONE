"""Read-only independent recomputation; writes only its audit result file."""
from __future__ import annotations
import csv, hashlib, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import rankdata, wilcoxon

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def number(v): return None if v is None or v == '' else float(v)
def stats(vs):
    if not vs: return dict.fromkeys(('min','q25','median','q75','iqr','mean','std','max'))
    a=np.asarray(vs, float); q25,med,q75=np.percentile(a,[25,50,75])
    vals=dict(min=a.min(),q25=q25,median=med,q75=q75,iqr=q75-q25,mean=a.mean(),std=a.std(ddof=1) if len(a)>1 else 0.,max=a.max())
    return {k:round(float(v),4) for k,v in vals.items()}

def read(suite):
    p=ROOT/'artifacts/benchmarks/raw'/f'{suite}_runs.csv'
    with p.open(encoding='utf8',newline='') as f: rows=list(csv.DictReader(f))
    jp=p.with_suffix('.jsonl'); js=[json.loads(x) for x in jp.read_text(encoding='utf8').splitlines() if x.strip()]
    errs=[]
    for i,(a,b) in enumerate(zip(rows,js)):
        for k,v in a.items():
            w=b.get(k)
            if v=='': ok=w is None or w==''
            elif isinstance(w,bool): ok=v==str(w)
            elif isinstance(w,(int,float)): ok=float(v)==w
            else: ok=v==str(w)
            if not ok: errs.append([i,k,v,w])
    info={'csv_count':len(rows),'jsonl_count':len(js),'csv_jsonl_mismatches':errs,'csv_sha256':sha(p),'jsonl_sha256':sha(jp),'statuses':dict(Counter(r['status'] for r in rows)), 'distinct_run_ids':len({r['run_id'] for r in rows})}
    for r in rows:
        for k in ('feasible','validation_valid','bks_comparable','bks_proven_optimal'): r[k]=r[k]=='True'
        for k in ('cost','gap_pct','imp_over_nn_pct','total_elapsed_ms','time_to_first_feasible_ms','time_to_best_ms','evaluations','bks_cost','capacity','baseline_cost','tau0','alpha','beta','rho','q0','xi','effective_alpha','max_vehicles','time_budget_sec'):
            r[k]=number(r.get(k))
        for k in ('seed','n_customers','vehicle_count','ants','iterations_config','iterations_completed','feasible_constructions','failed_constructions'):
            r[k]=int(float(r[k])) if r.get(k) else None
    return rows,info

def aggregate(rows,keys):
    groups=defaultdict(list)
    for r in rows: groups[tuple(r[k] for k in keys)].append(r)
    result={}
    for key,grp in groups.items():
        feasible=[r for r in grp if r['feasible'] and r['cost'] is not None]
        cs=stats([r['cost'] for r in feasible]); gs=stats([r['gap_pct'] for r in feasible if r['gap_pct'] is not None])
        val={**dict(zip(keys,key)), 'n_customers':grp[0]['n_customers'],'n_seeds':len(grp),'feasible_count':len(feasible),'failed_count':len(grp)-len(feasible),'feasible_rate':round(len(feasible)/len(grp),4),'bks_cost':grp[0]['bks_cost'],'bks_comparable':grp[0]['bks_comparable']}
        val.update({f'{k}_cost':cs[k] for k in ('min','q25','median','q75','iqr','mean','std')})
        val.update(median_gap_pct=gs['median'],iqr_gap_pct=gs['iqr'],mean_gap_pct=gs['mean'])
        for out,k,source in [('median_imp_over_nn_pct','imp_over_nn_pct',feasible),('median_elapsed_ms','total_elapsed_ms',grp),('median_ttff_ms','time_to_first_feasible_ms',feasible),('median_time_to_best_ms','time_to_best_ms',feasible),('median_evaluations','evaluations',grp)]:
            val[out]=stats([r[k] for r in source if r[k] is not None])['median']
        result[key]=val
    return result

def tests(rows):
    costs={(r['regime'],r['instance_id'],r['algorithm'],r['seed']):r['cost'] for r in rows if r['feasible'] and r['cost'] is not None}
    instances=sorted({r['instance_id'] for r in rows if r['regime'] in ('fixed_iterations','equal_wall_clock')})
    results=[]
    for regime,a,b in [('fixed_iterations','as','acs'),('fixed_iterations','acs','hybrid_aco'),('equal_wall_clock','as','hybrid_aco'),('equal_wall_clock','acs','hybrid_aco')]:
        for iid in instances:
            aa={k[3]:v for k,v in costs.items() if k[:3]==(regime,iid,a)}; bb={k[3]:v for k,v in costs.items() if k[:3]==(regime,iid,b)}
            seeds=sorted(aa.keys()&bb.keys())
            if len(seeds)<6: continue
            xa=np.array([aa[s] for s in seeds]); xb=np.array([bb[s] for s in seeds]); d=xa-xb; dn=d[np.abs(d)>1e-12]
            if len(dn):
                w,p=map(float,wilcoxon(xa,xb,zero_method='wilcox',alternative='two-sided'))
                ranks=rankdata(abs(dn),method='average'); wp=float(ranks[dn>0].sum()); wn=float(ranks[dn<0].sum()); effect=(wp-wn)/(wp+wn)
                sign=float((sum(dn>0)-sum(dn<0))/len(dn))
            else: w,p,effect,sign,wp,wn=0.,1.,0.,0.,0.,0.
            results.append(dict(regime=regime,instance_id=iid,algo_a=a,algo_b=b,n_paired_seeds=len(seeds),seeds=seeds,median_a=float(np.median(xa)),median_b=float(np.median(xb)),median_diff_a_minus_b=float(np.median(d)),wilcoxon_W=w,p_unrounded=p,rank_sum_positive=wp,rank_sum_negative=wn,true_rank_biserial=round(effect,6),sign_imbalance=round(sign,4)))
    order=sorted(range(len(results)),key=lambda i:results[i]['p_unrounded']); highest=0
    for i,idx in enumerate(order):
        r=results[idx]; highest=max(highest,min(1,r['p_unrounded']*(len(results)-i))); r['p_holm_unrounded']=highest; r['p_holm']=round(highest,6); r['p_value']=round(r['p_unrounded'],6); r['significant_holm_0_05']=highest<.05
    return results

def main():
    summary_path=ROOT/'artifacts/benchmarks/summary.json'; summary=json.loads(summary_path.read_text())
    suites={}; infos={}
    for name in ('smoke','standard','sensitivity_ablation','stress'): suites[name],infos[name]=read(name)
    allrows=[r for rs in suites.values() for r in rs]
    keys=('instance_id','regime','tag','algorithm'); specs=[('standard_summary',suites['standard'],keys),('ablation_summary',[r for r in suites['sensitivity_ablation'] if r['suite']=='ablation'],keys),('sensitivity_summary',[r for r in suites['sensitivity_ablation'] if r['suite']=='sensitivity'],keys),('stress_summary',suites['stress'],('instance_id','algorithm','status'))]
    differences=[]; aggregate_counts={}; comparisons=0
    for name,rows,ks in specs:
        actual=aggregate(rows,ks); expected={tuple(x[k] for k in ks):x for x in summary[name]}; aggregate_counts[name]=[len(actual),len(expected)]
        for key in actual.keys()|expected.keys():
            if key not in actual or key not in expected: differences.append([name,key,'missing_row']); continue
            for k in actual[key].keys()|expected[key].keys():
                comparisons+=1
                if actual[key].get(k)!=expected[key].get(k): differences.append([name,key,k,actual[key].get(k),expected[key].get(k)])
    wt=tests(suites['standard']); wdiff=[]
    for a in wt:
        b=next((b for b in summary['wilcoxon_tests'] if all(b[k]==a[k] for k in ('regime','instance_id','algo_a','algo_b'))),None)
        if b is None: wdiff.append(['missing',a]); continue
        for k in ('n_paired_seeds','median_a','median_b','median_diff_a_minus_b','wilcoxon_W','p_value','p_holm','significant_holm_0_05'):
            if a[k]!=b[k]: wdiff.append([a['instance_id'],a['algo_a'],a['algo_b'],k,a[k],b[k]])
    config_keys=('instance_id','algorithm','seed','ants','iterations_config','time_budget_sec','alpha','beta','rho','q0','xi','local_search','candidate_list_size','aco_variant')
    config_counts=Counter(tuple(r.get(k) for k in config_keys) for r in allrows)
    repeated=[dict(config=dict(zip(config_keys,k)),count=n) for k,n in config_counts.items() if n>1]
    h2=[]
    for iid in ('B-n31-k5','A-n32-k5','F-n72-k4','M-n101-k10','X-n101-k25','X-n200-k36','ORTEC-n242-k12'):
        for algo in ('as','acs','hybrid_aco'):
            rows=[r for r in suites['standard'] if r['instance_id']==iid and r['algorithm']==algo and r['regime'] in ('equal_wall_clock','scaling_probe')]
            if not rows: continue
            h2.append(dict(instance_id=iid,algorithm=algo,n=len(rows),status_counts=dict(Counter(r['status'] for r in rows)),validation_valid=sum(r['validation_valid'] for r in rows),cost_present=sum(r['cost'] is not None for r in rows),iterations_completed=[r['iterations_completed'] for r in rows],elapsed_ms=stats([r['total_elapsed_ms'] for r in rows]),all_valid_cost_median=stats([r['cost'] for r in rows if r['validation_valid'] and r['cost'] is not None])['median'],reported_feasible_count=sum(r['feasible'] for r in rows),feasible_constructions=[r['feasible_constructions'] for r in rows],time_budget_sec=rows[0]['time_budget_sec']))
    copies=[]
    for rel in ('web/src/data/benchmark_summary.json',):
        p=ROOT/rel; copies.append(dict(path=rel,byte_equal=p.read_bytes()==summary_path.read_bytes(),semantic_equal=json.loads(p.read_text())==summary,sha256=sha(p)))
    scalar_errors=[]
    for r in allrows:
        if r['cost'] is not None and r['bks_comparable'] and r['bks_cost'] and r['gap_pct'] is not None:
            ex=100*(r['cost']-r['bks_cost'])/r['bks_cost']
            if abs(ex-r['gap_pct'])>1e-10: scalar_errors.append([r['run_id'],'gap',ex,r['gap_pct']])
        if r['cost'] is not None and r['baseline_cost'] and r['imp_over_nn_pct'] is not None:
            ex=100*(r['baseline_cost']-r['cost'])/r['baseline_cost']
            if abs(ex-r['imp_over_nn_pct'])>1e-10: scalar_errors.append([r['run_id'],'improvement',ex,r['imp_over_nn_pct']])
    result=dict(suites=infos,total_runs=len(allrows),distinct_run_ids=len({r['run_id'] for r in allrows}),duplicate_run_ids=[k for k,n in Counter(r['run_id'] for r in allrows).items() if n>1],unique_full_configurations=len(config_counts),repeated_configuration_groups=len(repeated),repeated_configuration_excess=sum(r['count']-1 for r in repeated),aggregate_row_counts=aggregate_counts,aggregate_field_comparisons=comparisons,aggregate_differences=differences,wilcoxon_recomputed=wt,wilcoxon_pvalue_differences=wdiff,scalar_metric_errors=scalar_errors,summary_sha256=sha(summary_path),summary_copies=copies,deadline_groups=h2,raw_data_fields=list(suites['standard'][0]),sources_sha256={rel:sha(ROOT/rel) for rel in ('experiments/analyze.py','experiments/common.py','experiments/run_standard.py','solver/aco.py')})
    (OUT/'benchmark_recompute.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:result[k] for k in ('total_runs','distinct_run_ids','duplicate_run_ids','unique_full_configurations','repeated_configuration_groups','repeated_configuration_excess','aggregate_row_counts','aggregate_field_comparisons','aggregate_differences','wilcoxon_pvalue_differences','scalar_metric_errors','summary_sha256','summary_copies')},indent=2))
    print('DEADLINE_GROUPS',json.dumps(h2,indent=2)); print('EFFECTS',json.dumps(wt,indent=2))
    return 0

if __name__=='__main__': sys.exit(main())
