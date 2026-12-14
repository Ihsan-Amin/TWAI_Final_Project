#Ihsan Amin
# same 30 prompts + seeds as GLM
import json
import csv
import urllib.request
from pathlib import Path
from collect import design, parse, N

server_url = ""
model_name = "Inkling-2-Mini-Q4_K_M.gguf"

def collect_inkling(url,folder):
    if not url.startswith(('http://127.0.0.1:', 'http://localhost:')):
        raise ValueError('Enter the local server URL')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def post(api,data):
        req = urllib.request.Request(url.rstrip('/')+api,json.dumps(data).encode(),
                                     {'Content-Type':'application/json'})
        with opener.open(req,timeout=180) as f:
            return json.load(f)

    #start at the text response, no score given
    prompts = list(design())
    pref = '<|message_model|><|content_text|>'
    for p in prompts:
        msg = [{'role':'user','content':p['prompt']}]
        data = {'messages':msg,'chat_template_kwargs':{'reasoning_effort':'none'}}
        p['rendered'] = post('/apply-template',data)['prompt'] + pref
    settings = dict(temperature=1.,top_p=1.,top_k=0,min_p=0.,repeat_penalty=1.,
                    n_predict=8,cache_prompt=True,stream=False,
                    stop=['<|end_message|>','<|content_model_end_sampling|>'])
    info = dict(model=model_name,settings=settings,draws_per_prompt=N,prompts=prompts)
    folder = Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    file = folder/'design.json'
    if file.exists() and json.loads(file.read_text()) != info:
        raise ValueError('Use a different folder for a different set of prompts')
    file.write_text(json.dumps(info,indent=2)+'\n')
    raw = folder/'responses.csv'
    done = list(csv.DictReader(raw.open(newline=''))) if raw.exists() else []
    with opener.open(url.rstrip('/')+'/props') as f:
        build = json.load(f).get('build_info','')
    with raw.open('a',newline='') as f:
        writer = csv.writer(f)
        if not done:
            writer.writerow(['country','year','item','profile','draw','seed','model','build','raw','score','finish'])
        for i,p in enumerate(prompts):
            for j in range(N):
                idx = i*N+j
                seed = 405000+idx
                if idx<len(done):
                    assert int(done[idx]['seed'])==seed and done[idx]['model']==model_name
                    continue
                res = post('/completion',dict(settings,prompt=p['rendered'],seed=seed))
                assert Path(res['model']).name==model_name
                answer = res['content']
                writer.writerow([p['country'],p['year'],p['item'],p['profile'],j+1,
                                 seed,model_name,build,answer,parse(answer),res['stop_type']])
                f.flush()
            print((i+1)*N,p['country'],p['item'],p['profile'],flush=True)

if __name__=='__main__' and server_url:
    collect_inkling(server_url,'fresh_inkling')
