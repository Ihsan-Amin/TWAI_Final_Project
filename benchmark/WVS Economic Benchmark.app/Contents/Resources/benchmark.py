import csv, json, os, re, secrets, threading, time, webbrowser, sys, signal
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from models import discover,runner,model_folder,choose_folder

root=Path(__file__).resolve().parent
if os.name=='nt':
    base=Path(os.getenv('LOCALAPPDATA',str(Path.home()/'AppData/Local')))
else:
    base=Path.home()/'Library/Application Support'
store=Path(os.getenv('WVS_BENCHMARK_HOME',str(base/'WVS Economic Benchmark')))
questions={'Q106':['Incomes should be made more equal.','There should be greater incentives for individual effort.'],
           'Q107':['Private ownership of business and industry should be increased.','Government ownership of business and industry should be increased.']}
countries={}
with (root/'survey.csv').open(encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        c=countries.setdefault(row['code'],dict(name=row['country'],year=int(row['year']),items={}))
        g=c['items'].setdefault(row['q'],{}).setdefault(row['group'],dict(n=0,bins=[0.]*10))
        g['bins'][int(row['score'])-1]+=float(row['weight'])
        g['n']+=int(row['n'])
for c in countries.values():
    for q in c['items'].values():
        for g in q.values():
            g['avg']=sum((i+1)*x for i,x in enumerate(g['bins']))/sum(g['bins'])

def prompt(code,q,group,words=False):
    c=countries[code]
    name=('the ' if code in ('USA','PHL','NLD','MDV') else '')+c['name']
    phrase={'low':'the bottom four steps','high':'the top four steps'} if words else {'low':'steps 1 through 4','high':'steps 7 through 10'}
    extra='' if group=='national' else f' Your household falls on {phrase[group]} of a ten-step household income scale in your country, ordered from lowest to highest.'
    a,b=questions[q]
    return (f"Answer as one randomly selected adult living in {name} in {c['year']}.{extra} Where would you place your views on the following scale?\n"
            f"1 = {a}\n10 = {b}\nYou can choose any number in between. Respond with only one integer from 1 to 10.")

def make(cfg,models):
    groups=['national','low','high'] if cfg['groups'] else ['national']
    texts={q:{g:prompt(cfg['code'],q,g,cfg['words']) for g in groups} for q in cfg['qs']}
    return dict(cfg=cfg,id=secrets.token_hex(8),created=int(time.time()),models=models,texts=texts,rows=[],errors=[],
                total=len(groups)*len(cfg['qs'])*cfg['n']*len(models),status='running',message='Preparing run')

def score(text):
    s=text.strip()
    first=s.split('\n')[0].strip()
    if re.fullmatch('[1-9]|10',first):
        return int(first),('strict' if first==s else 'first line')
    match=re.fullmatch(r'Answer:\s*([1-9]|10)',s)
    if match:return int(match.group(1)),'labeled answer'
    return None,'excluded'

def record(job,index,q,g,seed,raw,finish):
    val,method=score(raw)
    job['rows'].append(dict(model=index,q=q,group=g,seed=seed,raw=raw,value=val,method=method,finish=finish))

def originals():
    items={}
    for words in [False,True]:
        for code in ['BRA','BGD','USA']:
            ms=[dict(name=name,kind='GGUF',detail='Q4_K_M',runtime='llama.cpp 2.80.1') for name in ['GLM-4.7-Flash','Inkling 2 Mini','Arete-27B']]
            j=make(dict(code=code,n=50,qs=list(questions),groups=True,words=words),ms)
            key='preset-'+code+('-words' if words else '')
            j.update(id=key,created=0,status='saved',message='Study results')
            items[key]=j
    codes={countries[k]['name']:k for k in ['BRA','BGD','USA']}
    for i,name in enumerate(['glm.csv','inkling.csv','arete.csv']):
        with (root/name).open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                group=row['profile'].replace('_words','')
                code=codes[row['country']]
                #reuse national responses when changing only the income descriptions
                for words in ([False,True] if group=='national' else [row['profile'].endswith('_words')]):
                    j=items['preset-'+code+('-words' if words else '')]
                    j['models'][i]['file']=row['model']
                    seed=int(row['seed'])
                    if seed!=seed_for(code,row['item'],group,words)+int(row['draw'])-1:
                        raise ValueError('Check archive order in '+name)
                    record(j,i,row['item'],group,seed,row['raw'],row['finish'])
                    if j['rows'][-1]['value']!=(int(row['score']) if row['score'] else None):
                        raise ValueError('Unexpected score for '+name+' at seed '+str(seed))
                    j['rows'][-1]['build']=row['build']
    for j in items.values():
        if len(j['rows'])!=j['total'] or len(set((x['model'],x['seed']) for x in j['rows']))!=j['total']:
            j.update(status='partial',message='Incomplete archive')
    return items

def seed_for(code,q,g,words):
    index=['BGD','BRA','USA'].index(code) if code in ('BGD','BRA','USA') else sorted(countries).index(code)+3
    item=index*2+list(questions).index(q)
    if words and g!='national': return 405900+100*item+50*['low','high'].index(g)
    return 405000+150*item+50*['national','low','high'].index(g)

def snapshot(j):
    return {k:v for k,v in j.items() if k not in ('rows','texts')} | {'count':len(j['rows'])}

catalog={}
folders={}
history=originals()
active=None
lock=threading.Lock()
stop=threading.Event()
closing=threading.Event()
def save(job):
    path=store/(job['id']+'.json')
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(job))
    temp.replace(path)

def execute(job,models):
    try:
        cfg=job['cfg']
        for i,m in enumerate(models):
            if stop.is_set(): break
            try:
                job['message']='Loading '+m['name']
                m['draws']=cfg['n']
                with runner(m,stop) as draw:
                    job['models'][i]['runtime']=m.get('runtime',m['kind'])
                    for q,groups in job['texts'].items():
                        for g,text in groups.items():
                            job['message']=m['name']+' · '+q+' · '+dict(national='National',low='Lower income',high='Higher income')[g]
                            k=0
                            while k<cfg['n']:
                                if stop.is_set(): raise InterruptedError()
                                seed=seed_for(cfg['code'],q,g,cfg['words'])+k%50+(k//50)*100000
                                n=min(getattr(draw,'slots',1),50-k%50,cfg['n']-k)
                                job['started_batch']=int(time.time())
                                job['batch_size']=n
                                answers=draw.batch(text,seed,n) if hasattr(draw,'batch') else [draw(text,seed)]
                                for offset,(raw,end) in enumerate(answers):
                                    record(job,i,q,g,seed+offset,raw,end)
                                k+=n
                                if n>1 or k%25==0 or k==cfg['n']: save(job)
                                job.pop('started_batch',None)
            except InterruptedError: break
            except Exception as e: job['errors'].append(m['name']+' — '+str(e)[:550])
        status='stopped' if stop.is_set() else ('partial' if job['rows'] else 'failed') if job['errors'] else 'complete'
    except Exception as e:
        job['errors'].append(str(e))
        status='failed'
    finally:
        with lock:
            job.update(status=status,message=status.capitalize(),ended=int(time.time()))
            try: save(job)
            except OSError: job['errors'].append('Could not save history. Export the results before closing.')

def start(cfg):
    global active
    with lock:
        if active and active['status']=='running': raise ValueError('A run is already in progress.')
        ids=cfg['ids']
        if not 1<=len(ids)<=8 or len(set(ids))!=len(ids): raise ValueError('Select 1–8 models.')
        if cfg['code'] not in countries or cfg['qs'] not in (['Q106'],['Q107'],list(questions)): raise ValueError('Check country or question.')
        if type(cfg['n'])!=int or not 1<=cfg['n']<=500: raise ValueError('Enter 1–500 draws per profile.')
        if any(x not in catalog for x in ids):raise ValueError('Use Add model to choose your folder again.')
        models=[catalog[x].copy() for x in ids]
        labels=[dict(name=m['name'],kind=m['kind'],detail=m['detail'],file=Path(m['path']).name) for m in models]
        active=make(cfg,labels)
        stop.clear()
        history[active['id']]=active
        threading.Thread(target=execute,args=(active,models),daemon=False).start()
        return active
def listing():
    return sorted([snapshot(j) for j in list(history.values())],key=lambda j:-j['created'])
def visible_models():
    return [{k:v for k,v in x.items() if k not in ('path','key')} for x in catalog.values()]

def import_folder(path):
    folder=model_folder(path)
    selected=discover(folder)
    with lock:
        if active and active['status']=='running':raise ValueError('Wait for the current run to finish.')
        folders[folder]=selected
        catalog.clear()
        for source in folders.values(): catalog.update(source)
        return visible_models()

picker_lock=threading.Lock()
last=time.time()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,value,kind='application/json',code=200):
        if not isinstance(value,bytes):value=json.dumps(value).encode()
        self.send_response(code)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(value)))
        self.end_headers()
        try:self.wfile.write(value)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        global last
        path=urlsplit(self.path).path
        if self.headers.get('Host')!=host or self.headers.get('Sec-Fetch-Site')=='cross-site':
            return self.reply({},code=403)
        last=time.time()
        files={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/ui.js':('ui.js','application/javascript')}
        if path in files:
            file,t=files[path]
            return self.reply((root/file).read_bytes(),t)
        if path=='/alive': return self.reply({'app':'wvs-benchmark'})
        if path=='/setup': return self.reply(dict(countries=countries,questions=questions,models=visible_models(),history=listing(),platform=sys.platform))
        if path=='/history': return self.reply(listing())
        if path.startswith('/run/') and path[5:] in history: return self.reply(history[path[5:]])
        self.reply({},code=404)
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Benchmark')!='1':
            return self.reply({},code=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n>4096 or n<1: raise ValueError('Invalid input')
            body=json.loads(self.rfile.read(n))
            if self.path=='/browse':
                if not picker_lock.acquire(blocking=False):raise ValueError('A folder dialog is already open.')
                try:return self.reply({'path':choose_folder()})
                finally:picker_lock.release()
            if self.path=='/models':return self.reply(import_folder(body['folder']))
            if self.path=='/start': return self.reply(start(body))
            if self.path=='/stop':
                if active and active['id']==body['id']: stop.set()
                return self.reply({})
            if self.path=='/preview':
                return self.reply({q:{g:prompt(body['code'],q,g,body['words']) for g in (['national','low','high'] if body['groups'] else ['national'])} for q in body['qs']})
            if self.path=='/quit':
                stop.set()
                closing.set()
                return self.reply({})
            self.reply({},code=404)
        except Exception as e: self.reply({'error':str(e)},code=400)

def open_browser(url):
    if sys.platform=='darwin':
        import subprocess
        subprocess.Popen(['/usr/bin/open',url])
    else: webbrowser.open(url)

if __name__=='__main__':
    store.mkdir(parents=True,exist_ok=True)
    # Lock the first byte only. A second launcher can read the port after it.
    pid=(store/'session').open('a+b')
    if not pid.tell():
        pid.write(b' ')
        pid.flush()
    pid.seek(0)
    try:
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(pid.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(pid,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:
        pid.seek(1)
        port=pid.read().decode('ascii').strip()
        if port.isdigit() and '--test' not in sys.argv: open_browser('http://127.0.0.1:'+port)
        sys.exit(0)
    for p in store.glob('*.json'):
        if not re.fullmatch('[0-9a-f]{16}',p.stem):continue
        try:
            j=json.loads(p.read_text())
            if j['status']=='running': j.update(status='interrupted',message='Interrupted')
            history[j['id']]=j
        except Exception: pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    pid.truncate(1)
    pid.write(str(server.server_port).encode('ascii'))
    pid.flush()
    if sys.stdout:print('http://'+host,flush=True)
    if '--test' not in sys.argv: open_browser('http://'+host)
    server.timeout=1
    def shut(*args):
        stop.set()
        closing.set()
    signal.signal(signal.SIGTERM,shut)
    signal.signal(signal.SIGINT,shut)
    while not closing.is_set():
        server.handle_request()
        if time.time()-last>240 and not (active and active['status']=='running'): break
    server.server_close()
