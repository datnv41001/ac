"""Create two independently approved boards in one brand and a board in a second tenant."""
import json
from uuid import uuid4
from test_video_storyboard import CASES,start,work
from test_storyboard_distribution import approved_destination
from test_c3_authority import doc_and_decision
from test_claim_desk import reader
from c3_fixtures import capture
from knowledge_fixtures import accepted
from test_workforce import DATA
from pool_lab import Lab

def prepare(api,dsn,clip,second):
    case=next(c for c in CASES if c['id']==('rhythm-class' if clip==18 else 'index-tray'))
    lab=Lab(api,dsn,workflow='dynamic-v1')
    try:
        base,owner,buyer,prep,snap,queued=start(lab,case)
        qa=reader(api,owner,'admin')
        headers=owner['headers']; scope=prep['params']['target']
        def sign(run):
            rid=run['id']
            for stage in ('director','storyboard'):
                work(lab,rid,stage,[])
            doc,pins=doc_and_decision(lab,base,owner,rid)
            edition=accepted(api.post(base+'/workforce/runs/'+rid+'/storyboard-edition',headers=headers,json={k:v for k,v in pins.items() if k.startswith('expected_')}|{'hook_variant':'audience'}))
            pins.update(expected_qa_revision=edition['revision'],expected_content_digest=edition['content_digest'])
            accepted(api.post(doc+'/submit',headers=headers))
            accepted(api.post(doc+'/review',headers=qa['headers'],json=pins))
            return dict(storyboard_document_id=doc.split('/')[-1],expected_run_id=rid,expected_revision=edition['revision'],expected_content_digest=edition['content_digest'])
        boards=[sign(queued)]
        if second:
            briefs=base+'/workforce/briefs'
            brief=accepted(api.post(briefs,headers=headers,json=dict(campaign_id=scope['campaign_id'],recipient_id=buyer['id'],title=case['objective'])))
            intent=snap['projection']['task_intent']
            accepted(api.put(briefs+'/'+brief['id']+'/submission',headers=buyer['headers'],json=DATA|{'task_intent':intent}))
            sel=prep['params']|dict(key=uuid4().hex,target=scope|dict(brief_id=brief['id']))
            ss=capture(api,owner,prep|{'params':sel})
            queued2=accepted(api.post(briefs+'/'+brief['id']+'/run',headers=headers,json=dict(workflow='dynamic-v1',registry_workflow=sel['workflow'],budget_microusd=0,knowledge_manifest={'id':ss['id'],'digest':ss['digest']})))
            boards.append(sign(queued2))
        landing_url,landing,plan=approved_destination(lab,base,owner,buyer,prep,snap,qa)
        brand=lab.owner.execute('select brand_id from campaigns where id=%s',(scope['campaign_id'],)).fetchone()[0]
        return dict(base=base,tenant=owner['tenant'],scope=dict(client_id=lab.cases[0][3],brand_id=brand,campaign_id=scope['campaign_id'],tenant_id=owner['tenant']),
                    headers=headers,qa=qa['headers'],boards=[b|dict(expected_landing_digest=landing['digest'],style='parts') for b in boards],url=landing_url+'/storyboard-distributions')
    finally:
        # Normal Lab.close deletes/retire fixture state. Keep the approved state until this isolated cluster is stopped.
        lab.release_connections()
