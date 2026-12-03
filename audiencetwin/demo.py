"""Synthetic graph with overlapping segments, product affinities and consent changes."""
from .models import Snapshot, TwinQuery, Intervention

def snapshot():
    nodes=[];edges=[];consents=[]
    def node(id,kind,label=None):nodes.append(dict(id=id,kind=kind,label=label or id,source='synthetic-demo'))
    def edge(s,t,r):edges.append(dict(id=f'e{len(edges)}',source=s,target=t,relation=r,valid_from='2025-01-01T00:00:00Z',evidence='synthetic-demo'))
    for a,l in [('loyal','Loyal customers'),('intent','High purchase intent'),('new','New customers')]:node(a,'audience',l)
    for p,l in [('camera','Cameras'),('lens','Lenses'),('bag','Camera bags')]:node(p,'product',l);node('view-'+p,'event',l+' view');edge('view-'+p,p,'ABOUT')
    node('spring','campaign','Spring campaign');node('email','channel','Email');edge('spring','email','ON_CHANNEL');edge('spring','camera','PROMOTES');edge('camera','lens','RELATED_TO');edge('lens','bag','RELATED_TO')
    for i in range(1,601):
        p=f'p{i:04}';node(p,'profile')
        for a,yes in [('loyal',i<=400),('intent',201<=i<=500),('new',i>450)]:
            if yes:edge(p,a,'MEMBER_OF')
        if i%5!=0:edge(p,'view-camera','PERFORMED')
        if i%3==0:edge(p,'view-lens','PERFORMED')
        if i%7==0:edge(p,'view-bag','PERFORMED')
        if i%4==0:edge(p,'spring','EXPOSED_TO')
        for purpose,granted in [('analytics',i%20!=0),('email',i%6!=0),('advertising',i%7!=0)]:
            consents.append(dict(profile=p,purpose=purpose,granted=granted,effective_at='2025-01-01T00:00:00Z'))
        if i%31==0:consents.append(dict(profile=p,purpose='email',granted=False,effective_at='2025-06-01T00:00:00Z'))
    return Snapshot(nodes=nodes,edges=edges,consents=consents)

def query():
    return TwinQuery(question='Compare offers for loyal customers',audience='loyal',compare_to='intent',as_of='2026-01-01T00:00:00Z',budget=500,interventions=[Intervention(id='discount',label='10% discount',channel='email',engagement_multiplier=1.15,conversion_multiplier=1.35,discount_fraction=.10,contact_cost=.25),Intervention(id='personalized',label='Personalized camera offer',channel='email',product='camera',engagement_multiplier=1.45,conversion_multiplier=1.60,contact_cost=.55),Intervention(id='ads',label='Paid advertising',channel='advertising',engagement_multiplier=1.4,conversion_multiplier=1.25,contact_cost=2.5)])
