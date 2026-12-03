import json
from audiencetwin.demo import snapshot,query
from audiencetwin.workflow import run
if __name__=='__main__':print(json.dumps(run(snapshot(),query()),indent=2))
