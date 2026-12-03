"""Bounded LangGraph workflow; parallel evidence and simulation audits, synchronized join."""
from typing import TypedDict,Any
from .models import Snapshot,TwinQuery
from .twin import context,scenarios

class State(TypedDict,total=False):
    snapshot:Snapshot
    query:TwinQuery
    k:int
    attempts:int
    context:dict
    simulation:dict
    evidence_ok:bool
    simulation_ok:bool
    passed:bool
    result:dict

def supervisor(s):return {'attempts':s.get('attempts',0)+1}
def retrieval(s):return {'context':context(s['snapshot'],s['query'],s['k'])}
def simulate(s):return {'simulation':scenarios(s['context'],s['query'])}
def evidence_audit(s):return {'evidence_ok':s['context']==context(s['snapshot'],s['query'],s['k'])}
def simulation_audit(s):
    expected=scenarios(s['context'],s['query']);return {'simulation_ok':s['simulation']==expected}
def evaluate(s):return {'passed':s['evidence_ok'] and s['simulation_ok']}
def synthesize(s):
    if not s['passed']:raise RuntimeError('validation failed')
    c=s['context'];q=s['query'];sim=s['simulation'];valid=[r for r in sim['alternatives'] if r['status']=='simulated'];best=max(valid,key=lambda r:r['incremental_contribution']['mean'],default=None)
    recommendation=best['id'] if best and best['incremental_contribution']['mean']>0 else ('baseline' if not c['suppressed'] else None)
    return {'result':{'audience':c['audience'],'label':c['label'],'as_of':q.as_of.isoformat(),'suppressed':c['suppressed'],'eligible_count':None if c['suppressed'] else c['n'],'evidence':c['evidence'],'minimum_cohort':s['k'],'horizon_days':q.horizon_days,'trials':q.trials,'seed':q.seed,'budget':q.budget,'interventions':[i.model_dump() for i in q.interventions],'assumptions':q.assumptions.model_dump(),'scenarios':sim,'recommended_scenario':recommendation,'evaluation_passed':True,'attempts':s['attempts'],'activation_allowed':False,'currency':'USD','model':'aggregate-markov-v1','limitations':['User-supplied transition and treatment assumptions; no causal calibration.','P05/P95 are simulation quantiles, not statistical confidence intervals.','Shared parameter draws; independent process noise across scenarios.','Lifecycle states are synthetic, not actual CDP audience membership forecasts.','Targeting is fixed at simulation start; contact cost is charged once.','No individual export or automatic activation.']}}

def native():
    from langgraph.graph import StateGraph,START,END
    def sub(key,fn):
        schema=TypedDict(key.title()+'Output',{key:Any});b=StateGraph(State,output_schema=schema);b.add_node('compute',fn);b.add_edge(START,'compute');b.add_edge('compute',END);return b.compile()
    g=StateGraph(State)
    for name,fn in [('supervisor',supervisor),('retrieve',sub('context',retrieval)),('simulate',sub('simulation',simulate)),('evidence_audit',sub('evidence_ok',evidence_audit)),('simulation_audit',sub('simulation_ok',simulation_audit)),('evaluate',evaluate),('synthesize',synthesize)]:g.add_node(name,fn)
    g.add_edge(START,'supervisor');g.add_edge('supervisor','retrieve');g.add_edge('retrieve','simulate');g.add_edge('simulate','evidence_audit');g.add_edge('simulate','simulation_audit');g.add_edge(['evidence_audit','simulation_audit'],'evaluate');g.add_conditional_edges('evaluate',lambda s:'retry' if not s['passed'] and s['attempts']<2 else 'finish',{'retry':'supervisor','finish':'synthesize'});g.add_edge('synthesize',END);return g.compile()

def run(snapshot,q,k=10,engine='local'):
    if k<5:raise ValueError('minimum cohort must be >=5')
    s={'snapshot':snapshot,'query':q,'k':k,'attempts':0}
    if engine=='langgraph':s=native().invoke(s,config={'recursion_limit':25})
    elif engine=='local':
        for _ in range(2):
            for fn in (supervisor,retrieval,simulate,evidence_audit,simulation_audit,evaluate):s.update(fn(s))
            if s['passed']:break
        s.update(synthesize(s))
    else:raise ValueError('unknown workflow engine')
    from .llm import advisory
    return {**s['result'],'engine':engine,'advisory':advisory(s['result'],q.question)}
