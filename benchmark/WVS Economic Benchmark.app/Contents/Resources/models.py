"""Local model discovery and inference. No model downloads."""
import sys, contextlib, hashlib, http.client, json, os, re, secrets, shutil, socket, subprocess, tempfile, time
from pathlib import Path

home = Path.home()
studio = home/'.lmstudio'
lms = studio/'bin/lms'
ollama = 11434

def api(port, path, data=None, timeout=180, token=''):
    conn = http.client.HTTPConnection('127.0.0.1',port,timeout=timeout)
    try:
        headers={'Content-Type':'application/json'}
        if token: headers['Authorization']='Bearer '+token
        conn.request('POST' if data is not None else 'GET',path,
                     None if data is None else json.dumps(data),headers)
        r=conn.getresponse()
        body=r.read()
        if r.status>=300:
            raise RuntimeError('Local runtime HTTP %s: %s'%(r.status,body.decode(errors='replace')[:350]))
        return json.loads(body)
    finally:
        conn.close()

def servers():
    binary='llama-server.exe' if os.name=='nt' else 'llama-server'
    paths=list((studio/'extensions/backends').glob('llama.cpp-*/'+binary))
    paths.sort(key=lambda x:tuple(map(int,re.findall(r'\d+',x.parent.name)[-3:])), reverse=True)
    return paths + [Path(x) for x in [shutil.which(binary),'/opt/homebrew/bin/llama-server','/usr/local/bin/llama-server'] if x and Path(x).is_file()]

def choose_folder():
    """Only invoked by the Browse button. Never pass a user-supplied path to a shell."""
    if sys.platform == 'darwin':
        script = """try
        activate
        return POSIX path of (choose folder with prompt "Choose the folder containing manifests and blobs, or a local model folder" with invisibles)
        on error number -128
        return ""
        end try"""
        cmd = ['/usr/bin/osascript','-e',script]
    elif os.name == 'nt':
        script = """
        $ErrorActionPreference = 'Stop'
        Add-Type -AssemblyName System.Windows.Forms
        [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
        $picker = New-Object System.Windows.Forms.FolderBrowserDialog
        $picker.Description = 'Select your Ollama models folder (manifests and blobs) or a GGUF folder.'
        $picker.ShowNewFolderButton = $false
        if ($picker.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
            [Console]::Write($picker.SelectedPath)
        }
        $picker.Dispose()
        """
        cmd = [str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),
               '-NoProfile','-NonInteractive','-STA','-Command',script]
    else:
        raise ValueError('Paste the full path to your local models folder.')
    try:
        result = subprocess.run(cmd,capture_output=True,timeout=180,check=True,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return result.stdout.decode('utf-8-sig').rstrip('\r\n')
    except (OSError,subprocess.SubprocessError,UnicodeError):
        raise ValueError('The system picker could not open. Paste the full folder path instead.')

def model_folder(raw):
    raw=raw.strip().strip('"').strip("'")
    if not raw or any(ord(c)<32 for c in raw):
        raise ValueError('Choose a folder or paste its full path.')
    if os.name=='nt':
        if raw.lower().startswith('%userprofile%'):
            raw=str(Path.home())+raw[13:]
        if raw.startswith(('\\\\','//')):
            raise ValueError('Choose a local drive.')
    elif raw.startswith('$HOME/'):
        raw=str(Path.home())+raw[5:]
    path=Path(raw).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise ValueError('Folder not found. Check the path and choose the models folder.')
    path=path.resolve()
    if path in (Path.home().resolve(),Path(path.anchor)):
        raise ValueError('Choose a specific models folder, not your home folder or drive.')
    if path.name.lower() in ('blobs','manifests'):
        raise ValueError('Choose the parent models folder containing both manifests and blobs.')
    return path

def discover(root):
    """Read only the folder chosen by the user, with no calls to any runtime."""
    items={}
    def add(name,kind,path,size,detail='',key=''):
        uid=hashlib.sha256((kind+str(path)).encode()).hexdigest()[:16]
        items[uid]=dict(id=uid,name=name,kind=kind,path=str(path),size=round(size/1e9,1),detail=detail,key=key)
    manifests=root/'manifests'
    if manifests.is_dir() or (root/'blobs').is_dir():
        if not manifests.is_dir() or not (root/'blobs').is_dir():
            raise ValueError('This folder needs both manifests and blobs. Check your Ollama installation.')
        for f in manifests.glob('*/*/*/*'):
            try:
                reg,org,model,tag=f.relative_to(manifests).parts
                if not f.is_file() or f.stat().st_size>4_000_000: continue
                if not all(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*',s) for s in (reg,org,model,tag)): continue
                name=(reg+'/' if reg!='registry.ollama.ai' else '')+('' if org=='library' and reg=='registry.ollama.ai' else org+'/')+model+':'+tag
                if re.search(r'cloud|embed|rerank',name,re.I): continue
                raw=f.read_bytes()
                info=json.loads(raw)
                if info.get('remote_host') or info.get('remote_model'): continue
                layers=[l for l in info['layers'] if l['mediaType']=='application/vnd.ollama.image.model']
                if not layers: continue
                size=0
                for layer in layers:
                    digest=layer['digest']
                    if not re.fullmatch(r'sha256:[0-9a-f]{64}',digest): raise ValueError()
                    blob=root/'blobs'/digest.replace(':','-')
                    if not blob.is_file() or blob.stat().st_size!=int(layer['size']): raise ValueError()
                    size+=blob.stat().st_size
                if size: add(name,'Ollama',f,size,'',hashlib.sha256(raw).hexdigest())
            except (OSError,ValueError,KeyError,TypeError,AttributeError): continue
        if not items:
            raise ValueError('No complete local Ollama text models found. Download a model and select the folder again.')
    else:
        # GGUF and Apple MLX imports are limited to the chosen directory and its subfolders.
        for count,(base,dirs,files) in enumerate(os.walk(root)):
            directory=Path(base)
            if count>3000: raise ValueError('Select a narrower model folder.')
            dirs[:]=[d for d in dirs if not d.startswith('.') and not (directory/d).is_symlink()
                     and len(directory.relative_to(root).parts)<5]
            for filename in files:
                f=directory/filename
                if f.suffix.lower()!='.gguf' or f.is_symlink():continue
                if re.search('mmproj|embedding|moss-image|projector|rerank|vision-encoder',f.name,re.I):continue
                if '-of-' in f.stem and '-00001-of-' not in f.stem:continue
                try:
                    with f.open('rb') as stream:
                        if stream.read(4)!=b'GGUF':continue
                    name=re.sub(r'[-_.](I?Q[0-9][\w_-]*|BF16|F16|F32)$','',f.stem,flags=re.I)
                    qt=f.stem[len(name):].lstrip('-_.')
                    label={'Inkling-2-Mini':'Inkling 2 Mini','GLM-4.7-Flash':'GLM-4.7-Flash'}.get(name,name.replace('-',' '))
                    if re.search(r'arete[-_ ]27b$',name,re.I): label='Arete-27B'
                    add(label,'GGUF',f,f.stat().st_size,qt)
                except OSError:continue
            if sys.platform=='darwin' and 'config.json' in files:
                weights=[directory/s for s in files if s.endswith('.safetensors')]
                if weights and re.fullmatch(r'[\w.][\w.-]*',directory.parent.name):
                    add(directory.name,'MLX',directory,sum(f.stat().st_size for f in weights),'',directory.parent.name+'/'+directory.name)
    if not items:
        raise ValueError('No supported models found. Select the folder with manifests and blobs, or a folder containing GGUF files.')
    return dict(sorted(items.items(),key=lambda x:x[1]['name'].lower()))

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]

def end(proc):
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

@contextlib.contextmanager
def gguf(m,stop):
    bins=servers()
    if not bins: raise RuntimeError('Install LM Studio’s llama.cpp runtime or llama-server, then try again.')
    # Match the reference backend when installed.
    if m['name'] in ('GLM-4.7-Flash','Inkling 2 Mini','Arete-27B'):
        bins.sort(key=lambda p:'2.80.1' not in str(p))
    binary=bins[0]
    token=secrets.token_hex(20)
    port=free_port()
    args=[str(binary),'-m',m['path'],'-t','4','-c','1024','-np','1','-ngl','0','--host','127.0.0.1','--port',str(port),
          '--device','none','--fit','off','--no-op-offload','--no-kv-offload','--no-webui','--reasoning','off','--jinja','--api-key',token]
    #Each parallel choice needs its own recurrent state.
    slots=1
    if m['name']=='Arete-27B':
        try:
            gb=int(subprocess.check_output(['/usr/sbin/sysctl','-n','hw.memsize'],stderr=subprocess.DEVNULL))/(1024**3) if sys.platform=='darwin' else 0
        except (OSError,ValueError,subprocess.CalledProcessError): gb=0
        slots=min(m.get('draws',50),50 if gb>=48 else 25 if gb>=32 else 5 if gb>=24 else 1)
        args[args.index('-np')+1]=str(slots)
        args[args.index('-c')+1]=str(max(1024,slots*256))
        args+=['--no-repack','--no-warmup','-kvu','-cram','0','-ctxcp','0']
        if '2.80.1' in str(binary): args+=['--load-mode','mmap']
    with tempfile.TemporaryFile() as log:
        p=subprocess.Popen(args,stdout=log,stderr=log,stdin=subprocess.DEVNULL)
        try:
            def request(route,data=None,timeout=180):
                return api(port,route,data,timeout,token)
            for i in range(900):
                if stop.is_set(): raise InterruptedError()
                if p.poll() is not None:
                    log.seek(0)
                    msg=log.read().decode(errors='replace').replace(token,'').strip()[-350:]
                    raise RuntimeError('Could not load GGUF. Check available RAM and the llama.cpp runtime. '+msg)
                try:
                    if request('/health',timeout=1).get('status')=='ok': break
                except Exception: pass
                time.sleep(.2)
            else: raise RuntimeError('Model load timed out after 3 minutes.')
            m['runtime']=binary.parent.name
            rendered={}
            def batch(text,seed,n):
                data=dict(model=Path(m['path']).name,messages=[dict(role='user',content=text)],
                          seed=seed,n=n,temperature=1.,top_p=1.,top_k=0,min_p=0.,repeat_penalty=1.,
                          stream=False,cache_prompt=True,max_tokens=8,chat_template_kwargs={'enable_thinking':False})
                r=request('/v1/chat/completions',data,timeout=900)
                choices=sorted(r['choices'],key=lambda c:c['index'])
                if [c['index'] for c in choices]!=list(range(n)):
                    raise ValueError('Unexpected choice indices from the local server.')
                return [(c['message'].get('content') or '',c.get('finish_reason','')) for c in choices]
            def draw(text,seed):
                msg=[dict(role='user',content=text)]
                opts=dict(seed=seed,temperature=1.,top_p=1.,top_k=0,min_p=0.,repeat_penalty=1.,stream=False,cache_prompt=True)
                if 'inkling' in m['name'].lower():
                    if text not in rendered:
                        data=dict(messages=msg,chat_template_kwargs={'reasoning_effort':'none'})
                        rendered[text]=request('/apply-template',data)['prompt']+'<|message_model|><|content_text|>'
                    r=request('/completion',dict(opts,prompt=rendered[text],n_predict=8,stop=['<|end_message|>','<|content_model_end_sampling|>']))
                    return r['content'],r.get('stop_type','')
                r=request('/v1/chat/completions',dict(opts,model=Path(m['path']).name,messages=msg,max_tokens=8,chat_template_kwargs={'enable_thinking':False}))
                c=r['choices'][0]
                return c['message'].get('content') or '',c.get('finish_reason','')
            if m['name']=='Arete-27B':
                draw.batch=batch
                draw.slots=slots
            yield draw
        finally: end(p)

@contextlib.contextmanager
def runner(m,stop):
    if m['kind']=='GGUF':
        with gguf(m,stop) as draw: yield draw
        return
    if m['kind']=='Ollama':
        # A selected tag must refer to the same manifest in the running local server.
        try:
            matches=[t for t in api(ollama,'/api/tags',timeout=10)['models']
                     if t.get('name')==m['name'] and t.get('digest','').split(':')[-1]==m['key']]
        except Exception as e:
            raise RuntimeError('Open Ollama on this computer (port 11434) and try again.') from e
        if not matches:
            raise RuntimeError('Ollama is not serving this exact model. Check OLLAMA_MODELS, restart Ollama, then use Add model again.')
        if matches[0].get('remote_host') or matches[0].get('remote_model'):
            raise RuntimeError('Select a local model.')
        try: info=api(ollama,'/api/show',dict(model=m['name']),10)
        except Exception as e: raise RuntimeError('Start Ollama on port 11434 and check that this model is installed. '+str(e))
        if info.get('remote_model') or info.get('remote_host'): raise RuntimeError('Choose local weights instead of a cloud model.')
        def draw(text,seed):
            data=dict(model=m['name'],messages=[dict(role='user',content=text)],stream=False,
                      options=dict(temperature=1.,top_p=1.,top_k=0,repeat_penalty=1.,seed=seed,num_predict=8),keep_alive='2m')
            if 'thinking' in info.get('capabilities',[]): data['think']=False
            r=api(ollama,'/api/chat',data)
            return r['message'].get('content',''),r.get('done_reason','')
        yield draw
        return
    # Use a dedicated short-lived MLX instance on the user's local LM Studio server.
    try: api(1234,'/v1/models',timeout=3)
    except Exception: raise RuntimeError('MLX requires LM Studio. In Developer, start its local server on port 1234 and run again.')
    if not lms.is_file(): raise RuntimeError('Enable the lms CLI in LM Studio to load MLX weights.')
    ident='wvs-'+secrets.token_hex(5)
    cmd=[str(lms),'load',m['key'],'--identifier',ident,'--ttl','180','-c','1024','-y']
    subprocess.run(cmd,timeout=180,check=True,capture_output=True)
    try:
        def draw(text,seed):
            data=dict(model=ident,messages=[dict(role='user',content=text)],temperature=1.,top_p=1.,seed=seed,max_tokens=8,stream=False,reasoning_effort='none')
            c=api(1234,'/v1/chat/completions',data)['choices'][0]
            return c['message'].get('content') or '',c.get('finish_reason','')
        yield draw
    finally:
        subprocess.run([str(lms),'unload',ident],timeout=30,capture_output=True)
