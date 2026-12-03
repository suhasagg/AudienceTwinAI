from datetime import datetime, timezone
from typing import Literal, Self
from pydantic import BaseModel, Field, ConfigDict, model_validator, field_validator

Kind = Literal['profile','audience','product','event','campaign','channel']
Relation = Literal['MEMBER_OF','PERFORMED','ABOUT','EXPOSED_TO','ON_CHANNEL','PROMOTES','RELATED_TO']
Purpose = Literal['analytics','email','advertising']
SCHEMA = {'MEMBER_OF':('profile','audience'), 'PERFORMED':('profile','event'), 'ABOUT':('event','product'), 'EXPOSED_TO':('profile','campaign'), 'ON_CHANNEL':('campaign','channel'), 'PROMOTES':('campaign','product'), 'RELATED_TO':('product','product')}

def utc(v: datetime) -> datetime:
    if v.tzinfo is None or v.utcoffset() is None: raise ValueError('timezone required')
    return v.astimezone(timezone.utc)

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, allow_inf_nan=False)

class Node(Strict):
    id: str = Field(pattern=r'^[a-zA-Z0-9_.:-]{1,100}$')
    kind: Kind
    label: str = Field(min_length=1,max_length=120)
    source: str = Field(min_length=1,max_length=200)
    @model_validator(mode='after')
    def private_profile(self) -> Self:
        if self.kind=='profile' and self.label!=self.id: raise ValueError('profile labels must be pseudonymous IDs')
        return self

class Edge(Strict):
    id: str = Field(pattern=r'^[a-zA-Z0-9_.:-]{1,100}$')
    source: str
    target: str
    relation: Relation
    valid_from: datetime
    valid_to: datetime|None=None
    evidence: str = Field(min_length=1,max_length=200)
    @field_validator('valid_from','valid_to')
    @classmethod
    def normalize(cls,v): return utc(v) if v is not None else None
    @model_validator(mode='after')
    def interval(self):
        if self.valid_to is not None and self.valid_to<=self.valid_from: raise ValueError('invalid interval')
        return self

class Consent(Strict):
    profile: str
    purpose: Purpose
    granted: bool
    effective_at: datetime
    @field_validator('effective_at')
    @classmethod
    def normalize(cls,v): return utc(v)

class Snapshot(Strict):
    nodes: tuple[Node,...] = Field(max_length=20000)
    edges: tuple[Edge,...] = Field(max_length=80000)
    consents: tuple[Consent,...] = Field(max_length=80000)
    @model_validator(mode='after')
    def integrity(self):
        nodes={n.id:n.kind for n in self.nodes}
        if len(nodes)!=len(self.nodes) or len({e.id for e in self.edges})!=len(self.edges): raise ValueError('duplicate ID')
        for e in self.edges:
            if (nodes.get(e.source),nodes.get(e.target))!=SCHEMA[e.relation]: raise ValueError('invalid edge endpoints')
        seen=set()
        for c in self.consents:
            k=(c.profile,c.purpose,c.effective_at)
            if nodes.get(c.profile)!='profile' or k in seen: raise ValueError('invalid or ambiguous consent')
            seen.add(k)
        return self

class Query(Strict):
    question: str = Field(min_length=1,max_length=500)
    audience: str|None = Field(default=None,max_length=100)
    compare_to: str|None = Field(default=None,max_length=100)
    purpose: Purpose='analytics'
    as_of: datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
    @field_validator('as_of')
    @classmethod
    def normalize(cls,v): return utc(v)
    @model_validator(mode='after')
    def time_bound(self):
        if self.as_of>datetime.now(timezone.utc): raise ValueError('future queries not supported')
        return self

class Intervention(Strict):
    id: str = Field(pattern=r'^[a-zA-Z0-9_-]{1,40}$')
    label: str = Field(min_length=1,max_length=80)
    channel: Literal['email','advertising']
    product: str|None = Field(default=None,max_length=100)
    engagement_multiplier: float = Field(default=1.2,ge=0,le=3)
    conversion_multiplier: float = Field(default=1.1,ge=0,le=3)
    churn_multiplier: float = Field(default=1,ge=0,le=3)
    contact_cost: float = Field(default=.2,ge=0,le=1000)
    discount_fraction: float = Field(default=0,ge=0,le=.8)

class Assumptions(Strict):
    daily_engage: float = Field(default=.12,ge=0,le=.8)
    daily_convert: float = Field(default=.045,ge=0,le=.8)
    daily_churn: float = Field(default=.012,ge=0,le=.3)
    daily_disengage: float = Field(default=.03,ge=0,le=.3)
    uncertainty: float = Field(default=.20,ge=0,le=.5)
    revenue_per_conversion: float = Field(default=120,ge=0,le=100000)
    gross_margin: float = Field(default=.45,ge=0,le=1)

class TwinQuery(Query):
    purpose: Literal['analytics']='analytics'
    horizon_days: int = Field(default=14,ge=1,le=30)
    trials: int = Field(default=500,ge=100,le=2000)
    seed: int = Field(default=42,ge=0,le=2**32-1)
    budget: float = Field(default=10000,ge=0,le=100000000)
    assumptions: Assumptions = Field(default_factory=Assumptions)
    interventions: tuple[Intervention,...] = Field(min_length=1,max_length=5)
    @model_validator(mode='after')
    def distinct(self):
        ids=[i.id for i in self.interventions]
        if len(ids)!=len(set(ids)) or 'baseline' in ids:raise ValueError('scenario IDs must be unique and not baseline')
        return self
