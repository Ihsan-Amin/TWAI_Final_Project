#Ihsan Amin
import csv, json, urllib.request, urllib.error
from pathlib import Path
from collect import design, parse, N, SETTINGS

model = 'NousResearch_Arete-27B-Q4_K_M.gguf'

def collect_arete(url,folder):
    if not url.startswith(('http://127.0.0.1:', 'http://localhost:')):
        raise ValueError('Enter the local server URL')
    folder = Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def post(route,data):
        req = urllib.request.Request(url.rstrip('/')+route,json.dumps(data).encode(),{'Content-Type':'application/json'})
        try:
            with opener.open(req,timeout=900) as f:
                return json.load(f)
        except urllib.error.HTTPError as e:
            print(e.read().decode()[:400])
            raise

    prompts = list(design())
    settings = dict(SETTINGS,n=N)
    info = dict(model=model,settings=settings,draws_per_prompt=N,prompts=prompts)
    file = folder/'design.json'
    if file.exists() and json.loads(file.read_text())!=info:
        raise ValueError('Use a different folder for a new design')
    file.write_text(json.dumps(info,indent=2)+'\n')
    templates = []
    for p in prompts:
        msg = [dict(role='user',content=p['prompt'])]
        text = post('/apply-template',dict(messages=msg,chat_template_kwargs=settings['chat_template_kwargs']))['prompt']
        assert p['prompt'] in text
        templates.append(text)
    (folder/'templates.json').write_text(json.dumps(templates,indent=2)+'\n')

    file = folder/'responses.csv'
    done = list(csv.DictReader(file.open(newline=''))) if file.exists() else []
    assert len(done)%N==0
    for j,row in enumerate(done):
        assert int(row['seed'])==405000+j and row['model']==model
    with file.open('a',newline='') as f:
        writer = csv.writer(f)
        if f.tell()==0:
            writer.writerow(['country','year','item','profile','draw','seed','model','build','raw','score','finish'])
        for i,p in enumerate(prompts):
            if i*N<len(done): continue
            #50 completions for one prompt, consecutive seeds
            seed = 405000+i*N
            msg = [dict(role='user',content=p['prompt'])]
            r = post('/v1/chat/completions',dict(settings,model=model,seed=seed,messages=msg))
            batch = sorted(r['choices'],key=lambda x:x['index'])
            assert [v['index'] for v in batch]==list(range(N))
            for j,v in enumerate(batch):
                answer = v['message'].get('content') or ''
                writer.writerow([p['country'],p['year'],p['item'],p['profile'],j+1,seed+j,
                                 model,r.get('system_fingerprint',''),answer,parse(answer),v['finish_reason']])
            f.flush()
            print((i+1)*N,p['country'],p['item'],p['profile'],flush=True)

if __name__=='__main__':
    collect_arete('http://127.0.0.1:18062','fresh_arete')
