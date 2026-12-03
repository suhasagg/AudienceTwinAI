import hashlib,importlib.util,json
import pytest
from fastapi.testclient import TestClient
from audiencetwin.demo import snapshot,query
from audiencetwin.models import TwinQuery,Intervention,Snapshot
from audiencetwin.twin import context,scenarios,simulate
from audiencetwin.workflow import run,evidence_audit,simulation_audit
from audiencetwin.graph import Graph
from audiencetwin.store import Store
from audiencetwin.api import create_app

@pytest.fixture(scope='module')
def sample():return snapshot()
@pytest.fixture(scope='module')
def q():return query().model_copy(update={'trials':100})
@pytest.fixture(scope='module')
def result(sample,q):return run(sample,q)

def test_population(result):
    assert result['eligible_count']==380
    b=result['scenarios']['baseline']
    assert sum(x['mean'] for x in b['states'].values())==pytest.approx(380,abs=.001)
    assert all(sum(day[k] for k in ('mean_converted','mean_churned','mean_engaged','mean_inactive'))==pytest.approx(380,abs=.001) for day in b['timeline'])
def test_conservation_all(result):
    for s in result['scenarios']['alternatives']:
        if s['status']=='simulated':
            assert sum(x['mean'] for x in s['metrics']['states'].values())==pytest.approx(380,abs=.001)
            assert 0<=s['probability_positive']<=1
            assert s['incremental_contribution']['p05']<=s['incremental_contribution']['p95']
def test_reproducible(sample,q,result):assert run(sample,q)==result
def test_budget(result):assert next(s for s in result['scenarios']['alternatives'] if s['id']=='ads')['status']=='blocked'
def test_target_consent(sample,q):
    c=context(sample,q,10);g=Graph(sample,q);email=Graph(sample,q.model_copy(update={'purpose':'email'}));target=g.members('loyal')&email.eligible
    assert 'p0031' not in target and c['groups']['discount']['target']==len(target)
    assert c['groups']['personalized']['target']==len(target & g.related(g.members('loyal'))[0]['camera'])
def test_backdated_revocation(sample,q):
    early=q.model_copy(update={'as_of':q.as_of.replace(year=2025,month=2),'purpose':'email'});assert 'p0031' not in Graph(sample,early).eligible

def test_multi_hop(result):assert any(e['claim'].get('entity')=='camera' and 'PERFORMED' in e['claim']['path'] for e in result['evidence'])
def test_overlap(result):assert any(e['type']=='overlap' for e in result['evidence'])
def test_small_cohort(sample,q):
    r=run(sample,q,k=500);assert r['suppressed'] and r['scenarios']['baseline'] is None and r['evidence']==[]
def test_zero_rates(q):
    q=q.model_copy(update={'assumptions':q.assumptions.model_copy(update={'daily_engage':0,'daily_convert':0,'daily_churn':0,'daily_disengage':0})});out,_=simulate([(4,6,False)],q);assert out['states']['converted']['mean']==0 and out['states']['engaged']['mean']==6

def test_invalid_model(q):
    d=q.model_dump();d['interventions'][0]['conversion_multiplier']=99
    with pytest.raises(ValueError):TwinQuery.model_validate(d)
def test_invalid_product(sample,q):
    q=q.model_copy(update={'interventions':(Intervention(id='bad',label='bad',channel='email',product='missing'),)})
    with pytest.raises(ValueError):run(sample,q)
def test_evaluator_tampering(sample,q):
    c=context(sample,q,10);s={'snapshot':sample,'query':q,'k':10,'context':c,'simulation':scenarios(c,q)};assert evidence_audit(s)['evidence_ok'] and simulation_audit(s)['simulation_ok'];s['simulation']['baseline']['population']=1;assert not simulation_audit(s)['simulation_ok'];s['context']={**c,'n':0};assert not evidence_audit(s)['evidence_ok']
def test_no_activation_or_profiles(result):assert result['activation_allowed'] is False and 'p0001' not in json.dumps(result)
def test_stale_revision(sample,tmp_path):
    s=Store(tmp_path/'a.db');rev=s.replace('a',sample);s.replace('a',sample)
    with pytest.raises(RuntimeError):s.record('a','actor',rev,'analytics',{})
def test_tenant(sample,tmp_path):
    s=Store(tmp_path/'a.db');s.replace('a',sample)
    with pytest.raises(LookupError):s.load('b')
def test_api(tmp_path,monkeypatch,q):
    config={hashlib.sha256(key.encode()).hexdigest():{'tenant':tenant,'actor':key,'role':role,'purposes':purposes} for key,tenant,role,purposes in [('a','a','admin',['analytics','email','advertising']),('b','b','admin',['analytics']),('analyst','a','analyst',['analytics'])]};monkeypatch.setenv('TWIN_KEYS',json.dumps(config));monkeypatch.setenv('DATABASE_PATH',str(tmp_path/'api.db'));monkeypatch.setenv('ENABLE_DEMO','true');monkeypatch.setenv('WORKFLOW_ENGINE','local');c=TestClient(create_app());a={'X-API-Key':'a'};b={'X-API-Key':'b'};an={'X-API-Key':'analyst'}
    assert c.post('/v1/demo',headers=an).status_code==403
    assert c.post('/v1/demo',headers=a).status_code==200
    assert c.get('/v1/audiences',headers=b).status_code==404
    assert c.get('/v1/audiences').status_code==401
    assert c.post('/v1/simulations',headers=an,json=q.model_dump(mode='json')).status_code==403
    r=c.post('/v1/simulations',headers=a,json=q.model_dump(mode='json'));assert r.status_code==200 and r.json()['eligible_count']==380 and r.json()['audit_id']
    assert c.get('/v1/adobe/definitions',headers=a).status_code==403
    assert c.get('/').status_code==200
@pytest.mark.skipif(importlib.util.find_spec('langgraph') is None,reason='native dependency unavailable')
def test_native_parity(sample,q):
    a=run(sample,q);b=run(sample,q,engine='langgraph');assert {k:v for k,v in a.items() if k!='engine'}=={k:v for k,v in b.items() if k!='engine'}
