"""Graph-grounded cohort construction and bounded stochastic population simulation.
No individual trajectories or audience activation are exported. Parameters are assumptions.
"""
from collections import Counter
import numpy as np
from .graph import Graph

STATES=('inactive','engaged','converted','churned')

def context(snapshot,q,k):
    g=Graph(snapshot,q);a=g.resolve(q);members=g.members(a);n=len(members)
    if n<k:return {'audience':a,'label':g.nodes[a].label,'suppressed':True,'evidence':[]}
    products,campaigns,_=g.related(members)
    # Engagement is an observed event proxy, not an inferred conversion probability.
    engaged=set().union(*products.values()) if products else set()
    ev=[{'id':f'E{i+1}','type':'affinity','claim':c} for i,c in enumerate(g.affinities(a,k))]
    overlap=g.overlap(a,q.compare_to,k)
    if overlap and not overlap['suppressed']:ev.append({'id':f'E{len(ev)+1}','type':'overlap','claim':overlap})
    groups={};blocked={}
    for s in q.interventions:
        if s.product is not None and (s.product not in g.nodes or g.nodes[s.product].kind!='product'):raise ValueError('unknown product')
        # Intersect analytics eligibility, channel consent at both times, and optional observed product affinity.
        channel=Graph(snapshot,q.model_copy(update={'purpose':s.channel}));target=members & channel.eligible
        if s.product:target &= products.get(s.product,set())
        count=len(target)
        if count<k or 0<n-count<k:
            blocked[s.id]='target or complement below minimum cohort';continue
        cost=count*s.contact_cost
        if cost>q.budget:
            blocked[s.id]='contact cost exceeds scenario budget';continue
        groups[s.id]={'target':count,'cost':cost,'groups':[(len(target-engaged),len(target&engaged),True),(len((members-target)-engaged),len((members-target)&engaged),False)]}
    return {'audience':a,'label':g.nodes[a].label,'suppressed':False,'n':n,'engaged':len(members&engaged),'evidence':ev,'groups':groups,'blocked':blocked}

def interval(values):
    return {'mean':round(float(np.mean(values)),4),'p05':round(float(np.quantile(values,.05)),4),'p95':round(float(np.quantile(values,.95)),4)}

def simulate(groups,q,intervention=None,cost=0):
    # Common parameter draws across scenarios; independent process draws by scenario index seed.
    a=q.assumptions;rng=np.random.default_rng(q.seed);u=rng.uniform(1-a.uncertainty,1+a.uncertainty,(4,q.trials))
    idx=0 if intervention is None else next(i+1 for i,s in enumerate(q.interventions) if s.id==intervention.id)
    process=np.random.default_rng(np.random.SeedSequence([q.seed,idx,71]))
    result=np.zeros((q.trials,4),dtype=np.int64);timeline=[]
    counts=[];treated_conversions=np.zeros(q.trials,dtype=np.int64)
    for inactive,engaged,treated in groups:
        counts.append(np.tile(np.array([inactive,engaged,0,0],dtype=np.int64),(q.trials,1)))
    population=sum(i+e for i,e,_ in groups)
    for day in range(1,q.horizon_days+1):
        for ix,(_,_,treated) in enumerate(groups):
            c=counts[ix];m=intervention if treated else None
            engage=np.clip(a.daily_engage*u[0]*(m.engagement_multiplier if m else 1),0,1)
            convert=np.clip(a.daily_convert*u[1]*(m.conversion_multiplier if m else 1),0,1)
            churn=np.clip(a.daily_churn*u[2]*(m.churn_multiplier if m else 1),0,1)
            disengage=np.clip(a.daily_disengage*u[3],0,1)
            # Competing exits drawn sequentially; all transitions use day-start counts.
            lost_i=process.binomial(c[:,0],churn);activate=process.binomial(c[:,0]-lost_i,engage)
            lost_e=process.binomial(c[:,1],churn);buy=process.binomial(c[:,1]-lost_e,convert)
            diseng=process.binomial(c[:,1]-lost_e-buy,disengage)
            c[:,0]+=diseng-lost_i-activate;c[:,1]+=activate-lost_e-buy-diseng;c[:,2]+=buy;c[:,3]+=lost_i+lost_e
            if m:treated_conversions+=buy
        result=sum(counts)
        if np.any(result<0) or np.any(result.sum(axis=1)!=population):raise RuntimeError('population conservation failed')
        timeline.append({'day':day,'mean_converted':round(float(result[:,2].mean()),4),'mean_churned':round(float(result[:,3].mean()),4),'mean_engaged':round(float(result[:,1].mean()),4),'mean_inactive':round(float(result[:,0].mean()),4)})
    discount=intervention.discount_fraction if intervention else 0
    revenue=(result[:,2]-treated_conversions*discount)*a.revenue_per_conversion
    contribution=result[:,2]*a.revenue_per_conversion*a.gross_margin-treated_conversions*discount*a.revenue_per_conversion-cost
    return {'population':population,'states':{s:interval(result[:,i]) for i,s in enumerate(STATES)},'conversion_rate':interval(result[:,2]/population),'revenue':interval(revenue),'contribution':interval(contribution),'contact_cost':round(cost,4),'timeline':timeline},contribution

def scenarios(c,q):
    if c['suppressed']:return {'baseline':None,'alternatives':[]}
    baseline,base_draws=simulate([(c['n']-c['engaged'],c['engaged'],False)],q)
    alternatives=[]
    for s in q.interventions:
        if s.id in c['blocked']:
            alternatives.append({'id':s.id,'label':s.label,'status':'blocked','reason':c['blocked'][s.id]});continue
        group=c['groups'][s.id];out,draws=simulate(group['groups'],q,s,group['cost'])
        diff=draws-base_draws
        alternatives.append({'id':s.id,'label':s.label,'status':'simulated','eligible_target':group['target'],'metrics':out,'incremental_contribution':interval(diff),'probability_positive':round(float(np.mean(diff>0)),4),'mean_incremental_conversions':round(out['states']['converted']['mean']-baseline['states']['converted']['mean'],4)})
    return {'baseline':baseline,'alternatives':alternatives}
