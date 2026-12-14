const $=id=>document.getElementById(id)
const paths={power:'M12 2v10 M6 5a9 9 0 1 0 12 0',globe:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M3 12h18 M12 3q-8 9 0 18 8-9 0-18',settings:'M3 6h5m4 0h9M3 17h10m4 0h4 M8 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0M13 17a2 2 0 1 0 4 0 2 2 0 1 0-4 0',refresh:'M20 4v6h-6M4 20v-6h6M5 9a8 8 0 0 1 15 1M4 14a8 8 0 0 0 15 1',close:'M6 6l12 12M6 18L18 6',lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3',play:'M6 4l13 8-13 8z',plus:'M12 4v16M4 12h16',check:'M5 12l5 5 10-11',down:'M12 3v12M7 10l5 5 5-5M4 16v4h16v-4',stop:'M5 5h14v14H5z',arrow:'M4 12h16m-6-6 6 6-6 6'}
const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="'+(['play','stop'].includes(k)?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>'
document.querySelectorAll('[data-icon]').forEach(x=>x.innerHTML=icon(x.dataset.icon))
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;")
const palette=['#c15c18','#208048','#7751bc','#377bc9','#c44186','#936121','#637624','#88539a']
const dot=i=>'<i class="dot" style="--color:'+color(i)+'"></i>'
const color=i=>i<0?'#316898':palette[i%8]
const tag=(s,t='')=>'<span class="tag '+t+'">'+esc(s)+'</span>'
const fmt=v=>v==null?'—':v.toFixed(2)
const signed=v=>v==null?'—':(v>=0.005?'+':v<=-.005?'−':'')+Math.abs(v).toFixed(2)
const label={Q106:'Income equality',Q107:'Business ownership',national:'National',low:'Lower income',high:'Higher income',gap:'Income gap'}
let restored=false,data,models=[],chosen=[],code='BRA',job,q='Q106',view='delta',profile='national',timer,toastTimer,pending=false
const active=()=>job?.status==='running'
const country=c=>data.countries[c]
const flags=Object.fromEntries('AND AD ARG AR ARM AM AUS AU BGD BD BOL BO BRA BR CAN CA CHL CL CHN CN COL CO CYP CY CZE CZ DEU DE ECU EC EGY EG ETH ET GBR GB GRC GR GTM GT HKG HK IDN ID IND IN IRN IR IRQ IQ JOR JO JPN JP KAZ KZ KEN KE KGZ KG KOR KR LBN LB LBY LY MAC MO MAR MA MDV MV MEX MX MMR MM MNG MN MYS MY NGA NG NIC NI NIR GB NLD NL NZL NZ PAK PK PER PE PHL PH PRI PR ROU RO RUS RU SGP SG SRB RS SVK SK THA TH TJK TJ TUN TN TUR TR TWN TW UKR UA URY UY USA US UZB UZ VEN VE VNM VN ZWE ZW'.match(/\w+ \w+/g).map(x=>x.split(' ')))
function flag(c){return String.fromCodePoint(...[...flags[c]].map(x=>127397+x.charCodeAt(0)))}
async function api(path,body){
 const r=await fetch('/'+path,body?{method:'POST',headers:{'Content-Type':'application/json','X-Benchmark':'1'},body:JSON.stringify(body)}:{})
 const x=await r.json()
 if(!r.ok)throw Error(x.error||'Request failed. Reopen WVS Economic Benchmark.')
 return x
}
function notify(s){clearTimeout(toastTimer);$('toast').textContent=s;$('toast').hidden=false;toastTimer=setTimeout(()=>$('toast').hidden=true,3800)}
function modal(title,html){menus();$('title').textContent=title;$('body').innerHTML=html;if(!$('dialog').open)$('dialog').showModal();$('dialog').scrollTop=0}
$('close').onclick=()=>$('dialog').close()
$('dialog').onclick=e=>{
 if(e.target===$('dialog')){let r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close()}}
function menus(id){
 for(let [btn,panel] of [['country','countries'],['models','modelmenu']]){
  const on=id===btn && $(panel).hidden
  $(panel).hidden=!on
  $(btn).setAttribute('aria-expanded',String(on))
  if(on)requestAnimationFrame(()=>$(panel).scrollIntoView({block:'nearest'}))
  if(on && btn==='country'){$('search').value='';places();$('search').focus()}
 }
}
document.addEventListener('click',e=>{if(!e.target.closest('.pick'))menus()})
document.addEventListener('keydown',e=>{if(e.key==='Escape')menus()})
$('country').onclick=()=>menus('country')
$('models').onclick=()=>models.length?menus('models'):addModel()
function places(){
 const query=$('search').value.toLowerCase().trim()
 $('places').innerHTML=Object.keys(data.countries).sort((a,b)=>country(a).name.localeCompare(country(b).name)).filter(c=>(country(c).name+' '+c+' '+(c==='GBR'?'uk united kingdom':'')).toLowerCase().includes(query)).map(c=>'<button class="row '+(code===c?'chosen':'')+'" data-place="'+c+'">'+flag(c)+' '+country(c).name+' <small>'+country(c).year+'</small></button>').join('')||'<p>No matching survey</p>'
}
$('search').oninput=places
$('search').onkeydown=e=>{if(e.key==='Enter')$('places').querySelector('button')?.click()}
$('places').onclick=e=>{let b=e.target.closest('[data-place]');if(b){code=b.dataset.place;menus();update();sync()}}
function cfg(){
 const item=$('questions').value
 return {ids:chosen,code,n:Number($('n').value),qs:item==='both'?['Q106','Q107']:[item],groups:$('groups').checked,words:$('groups').checked && $('word').value==='words'}
}
function sync(){
 if(active()||pending)return
 restored=false
 const x=cfg()
 if(!x.qs.includes(q))q=x.qs[0]
 if(!x.groups)profile='national'
 if(!chosen.length && ['BRA','USA','BGD'].includes(code) && x.n===50 && x.groups){
  const id='preset-'+code+(x.words?'-words':'')
  if(job?.id!==id){job=null;render();load(id,false);return}
  restored=true
 }
 if(job && (job.cfg.code!==code || !job.cfg.qs.includes(q)))job=null
 render()
}
function selected(){return chosen.map(id=>models.find(x=>x.id===id)).filter(Boolean)}
function update(){
 const x=cfg()
 $('country').innerHTML='<span>'+flag(code)+' &nbsp;'+country(code).name+'</span><small>'+country(code).year+'</small>'
 $('models').textContent=chosen.length?chosen.length+' model'+(chosen.length===1?'':'s')+' selected':models.length?'Select models':'Choose model folder…'
 $('selected').innerHTML=selected().map((m,i)=>'<div class="chip">'+dot(i)+'<span title="'+esc(m.name)+'">'+esc(m.name)+'</span><button data-remove="'+m.id+'" aria-label="Remove '+esc(m.name)+'">'+icon('close')+'</button></div>').join('')
 const y=$('modelmenu').querySelector('.scroll')?.scrollTop||0
 $('modelmenu').innerHTML='<div class="scroll">'+(models.map(m=>'<button class="row '+(chosen.includes(m.id)?'chosen':'')+'" aria-pressed="'+chosen.includes(m.id)+'" data-model="'+m.id+'"><span class="tick">'+(chosen.includes(m.id)?icon('check'):'')+'</span><span>'+esc(m.name)+'<small>'+esc([m.kind,m.detail,m.size+' GB'].filter(Boolean).join(' · '))+'</small></span></button>').join('')||'<p class="row">No folder selected.</p>')+'</div><button class="row install" id="addMore">'+icon('plus')+' Add model</button>'
 $('modelmenu').querySelector('.scroll').scrollTop=y
 $('addMore').onclick=addModel
 $('hint').textContent=selected().some(m=>m.kind==='MLX')?'MLX needs the LM Studio server on port 1234.':selected().some(m=>m.kind==='Ollama')?'Keep Ollama running during this test.':!models.length?'Add a folder to run your own models. Saved results are ready to explore.':!chosen.length?'Select one or more models to benchmark.':''
 $('word').disabled=!x.groups
 const valid=Number.isInteger(x.n)&&x.n>0&&x.n<=500
 $('count').textContent=!valid?'Enter 1–500 draws':chosen.length?(chosen.length*x.n*x.qs.length*(x.groups?3:1)).toLocaleString()+' total draws':'No local model selected'
 $('run').disabled=pending||(!active()&&(!valid||!chosen.length))
 $('controls').disabled=pending||active()
 $('run').classList.toggle('stop',active())
 $('run').innerHTML=active()?icon('stop')+' Stop run':icon('play')+' Run benchmark'
}
function toggle(id){
 if(chosen.includes(id))chosen=chosen.filter(x=>x!==id)
 else if(chosen.length<8)chosen.push(id)
 else return notify('Select up to eight models at once.')
 update();sync()
}
$('modelmenu').onclick=e=>{const b=e.target.closest('[data-model]');if(b)toggle(b.dataset.model)}
$('selected').onclick=e=>{let b=e.target.closest('[data-remove]');if(b)toggle(b.dataset.remove)}
$('add').onclick=addModel
for(const id of ['questions','groups','word','n'])$(id).oninput=()=>{update();sync()}
for(const [id,k] of [['less',-1],['more',1]])$(id).onclick=()=>{$('n').value=Math.max(1,Math.min(500,+$('n').value+k*(+$('n').value<=5?1:5)));update();sync()}
function settings(j){
 const x=j.cfg
 code=x.code;q=x.qs[0];profile='national'
 $('n').value=x.n;$('questions').value=x.qs.length>1?'both':q
 $('groups').checked=x.groups;$('word').value=x.words?'words':'numbers'
 chosen=(x.ids||[]).filter(id=>models.some(v=>v.id===id))
 update()
}
function matches(){
 const a=cfg(),b=job.cfg
 return code===b.code && a.qs.every(i=>b.qs.includes(i)) && a.n===b.n && a.groups===b.groups && a.words===b.words && job.models.length===chosen.length && selected().every((m,i)=>m.name===job.models[i].name && m.detail===job.models[i].detail && m.kind===job.models[i].kind)
}
function stats(j,item,group,i){
 if(group==='gap'){
  const hi=stats(j,item,'high',i),lo=stats(j,item,'low',i)
  return {avg:hi.avg==null||lo.avg==null?null:hi.avg-lo.avg,n:Math.min(hi.n,lo.n)}
 }
 if(i<0)return country(j.cfg.code).items[item][group]
 const rows=j.rows.filter(r=>r.q===item&&r.model===i&&r.group===group)
 const vals=rows.filter(r=>r.value!=null).map(r=>r.value)
 const bins=Array(10).fill(0)
 vals.forEach(x=>bins[x-1]++)
 return {avg:vals.length?vals.reduce((a,b)=>a+b,0)/vals.length:null,n:vals.length,bins,total:rows.length}
}
const diff=(a,b)=>a==null||b==null?null:a-b
const ns=x=>x.toLocaleString('en-US')
const list=(items,fn)=>items.map(fn).join('')
function legend(all){return '<div class="legend">'+all.map(r=>'<span>'+dot(r.i)+esc(r.name)+'</span>').join('')+'</div>'}
function deltaChart(all,groups){
 let values=groups.flatMap(g=>all.slice(1).map(r=>Math.abs(diff(r[g].avg,all[0][g].avg)||0)))
 let max=Math.max(...values,0.3)
 let limit=[.5,1,1.5,2,2.5,3,4,5,6,8,10,12,14].find(v=>v>=max*1.26)||16
 const ticks=[0,25,50,75,100]
 return '<div class="plot"><div class="ticks"><div></div><div class="numbers">'+list(ticks,v=>'<span style="left:'+v+'%">'+(v===50?'0':(v<50?'−':'+')+Math.abs((v-50)*limit/50))+'</span>')+'</div></div>'+
 list(groups,g=>'<div class="line"><div class="name">'+label[g]+'<p class="note">WVS '+fmt(all[0][g].avg)+'</p></div><div class="track">'+list(ticks,v=>'<div class="gridline '+(v===50?'middle':'')+'" style="left:'+v+'%"></div>')+list(all.slice(1),r=>{
 const d=diff(r[g].avg,all[0][g].avg),w=Math.abs(d)*50/limit
 return '<div class="barrow" style="--color:'+color(r.i)+'" title="'+esc(r.name)+' · '+label[g]+' · Mean '+fmt(r[g].avg)+' · Δ '+signed(d)+'">'+(d==null?'':'<div class="bar '+(d<0?'neg':'')+'" style="'+(d<0?'right':'left')+':50%;width:'+w+'%"></div>')+'<b style="'+(d<0?'right':'left')+':calc('+(50+w)+'% + 6px)">'+signed(d)+'</b></div>'})
 +'</div></div>')+'</div>'+legend(all.slice(1))
}
function distribution(all,groups){
 const bins=all.map(r=>{const b=r[profile].bins,total=b.reduce((a,b)=>a+b,0);return b.map(v=>total?100*v/total:0)})
 const max=Math.max(20,Math.ceil(Math.max(...bins.flat())/20)*20)
 return (groups.length>1?'<div class="band under">'+list(groups,g=>'<button data-group="'+g+'" class="'+(g===profile?'text':'note')+'">'+label[g]+'</button>')+'</div>':'')+
 '<div class="hist">'+list([0,1,2,3,4],v=>'<div class="hline" style="bottom:'+v*25+'%"><span>'+v*max/4+'%</span></div>')+
 list(Array.from({length:10},(_,i)=>i),i=>'<div class="cluster" title="Score '+(i+1)+'&#10;'+all.map((r,k)=>esc(r.name)+': '+(r[profile].n?bins[k][i].toFixed(1)+'%':'—')).join('&#10;')+'">'+list(all,(r,k)=>'<i style="height:'+bins[k][i]*100/max+'%;background:'+color(r.i)+'"></i>')+'<b>'+(i+1)+'</b></div>')+
 '</div><div class="scale">'+(q==='Q106'?'Equal incomes<span>Greater incentives</span>':'Private ownership<span>Government ownership</span>')+'</div>'+legend(all)
}
function render(){
 if(!data)return
 const show=job && (active()||restored||matches())
 const c=country(code)
 const cfgNow=cfg()
 if(!chosen.length){
  $('count').textContent=show?job.rows.filter(r=>cfgNow.qs.includes(r.q)).length.toLocaleString()+' saved draws':'Survey preview'
 }
 const groups=cfgNow.groups?['national','low','high']:['national']
 if(!groups.includes(profile))profile='national'
 const all=[{name:'WVS average',i:-1},...(show?job.models.map((m,i)=>({...m,i})):[])]
 const sample=show?job:{cfg:cfgNow}
 const fields=[...groups,...(groups.length>1?['gap']:[])]
 for(const r of all)for(const g of fields)r[g]=stats(sample,q,g,r.i)
 const real=all[0].national
 const invalid=all.slice(1).some(r=>groups.some(g=>r[g].total>r[g].n))
 const stamp=show?(job.status==='saved'?(job.cfg.words?'Study · Words':'Study · Numbered steps'):active()?'Running':job.status[0].toUpperCase()+job.status.slice(1)):'Survey baseline'
 const desc=show && job.created?new Date(job.created*1000).toLocaleString():''
 let html=show?list(job.errors,e=>'<div class="alert">'+esc(e)+'</div>'):''
 html+='<section><div class="between"><div><h2 class="countryTitle">'+flag(code)+' '+c.name+' · '+c.year+' '+tag(stamp,active()?'purple':stamp==='Complete'?'green':'')+'</h2>'+(desc?'<p class="note">'+desc+'</p>':'')+'</div>'+
 (show?'<button class="outline" id="export">'+icon('down')+' Export</button>':'')+'</div>'+
 '<div class="tabs">'+list(cfgNow.qs,k=>'<button data-q="'+k+'" class="'+(q===k?'active':'')+'">'+label[k]+' <small>'+k+'</small></button>')+'</div>'
 html+='<div class="cards '+(all.length===4?'four':'')+'">'+list(all,r=>{
 const v=r.national,d=diff(v.avg,real.avg)
 return '<div class="metric" style="--color:'+color(r.i)+';--bg:'+color(r.i)+'16"><div class="name">'+dot(r.i)+'<span title="'+esc(r.name)+'">'+esc(r.name)+'</span></div><div class="band"><strong>'+fmt(v.avg)+'</strong>'+(r.i<0?'<span class="note">/ 10</span>':d==null?'':'<span class="delta">'+signed(d)+'</span>')+'</div><div class="note">'+(r.i<0?ns(v.n)+' respondents':v.total?'<span class="'+(v.n<v.total?'warn':'')+'">'+v.n+' of '+v.total+' valid</span>':active()?'Waiting for draws':'No responses')+'</div></div>'
 })+'</div>'
 let dist=!show||view==='dist'
 html+='<div class="between"><h3>'+(dist?'Response distribution':'Difference from WVS')+'</h3>'+(show?'<div class="pill"><button data-view="delta" class="'+(!dist?'active':'')+'">Delta</button><button data-view="dist" class="'+(dist?'active':'')+'">Distribution</button></div>':'')+'</div>'+
 '<p class="sub">'+(dist?'Share of valid answers at each point on the scale.':'Model minus WVS, in points. Zero means an exact match.')+'</p>'+
 (dist?distribution(all,groups):deltaChart(all,fields))
 if(!show)html+='<p class="sub under">Run the benchmark to compare your selection with the survey.</p>'
 html+='</section><section><div class="between"><h2>Score breakdown</h2>'+(show?'<button class="text" id="raw">Inspect responses '+icon('arrow')+'</button>':'')+'</div>'+
 '<div class="tablebox"><table><thead><tr><th>Profile</th><th>WVS</th>'+list(all.slice(1),r=>'<th>'+dot(r.i)+esc(r.name)+'</th>')+'</tr></thead><tbody>'+
 list(fields,g=>'<tr><td>'+label[g]+'</td>'+list(all,r=>'<td>'+fmt(r[g].avg)+(g==='gap'?'':' <span class="note '+(r.i>=0 && r[g].n<r[g].total?'warn':'')+'">'+(r.i<0?'n='+ns(r[g].n):r[g].n+'/'+r[g].total)+'</span>')+'</td>')+'</tr>')+'</tbody></table></div>'+
 '<p class="note under">'+(groups.length>1?'Income gap = higher income mean − lower income mean. ':'')+'WVS means are weighted. Counts show valid responses'+(show?' and total model draws.':'.')+'</p>'
 if(invalid)html+='<p class="alert under">Only scorable replies count toward each mean. Use Inspect responses to see exclusions and how each score was read.</p>'
 html+='</section>'
 $('output').innerHTML=html
 if(show){$('export').onclick=exportMenu;$('raw').onclick=inspect}
 $('progress').hidden=!active()
 if(active())$('progress').innerHTML='<div class="between"><b>'+job.rows.length+' / '+job.total+' draws</b><span>'+Math.floor(job.rows.length*100/job.total)+'%</span></div><progress max="'+job.total+'" value="'+job.rows.length+'"></progress>'+esc(job.message)+(job.started_batch?'<p class="note">Processing '+job.batch_size+' draw'+(job.batch_size===1?'':'s')+' · '+Math.max(0,Math.floor(Date.now()/1000)-job.started_batch)+'s elapsed. Counts update when the request finishes.</p>':'')+(job.message.startsWith('Loading ')?'<p class="note">Large models can take a minute or more to load.</p>':'')
}
$('output').onclick=e=>{
 let x=e.target.closest('button')?.dataset
 if(!x)return
 if(x.q)q=x.q
 else if(x.view)view=x.view
 else if(x.group)profile=x.group
 else return
 render()
}
async function load(id,restore=true){
 const j=await api('run/'+id)
 if(!restore && (code!==j.cfg.code || active() || pending || cfg().words!==j.cfg.words || chosen.length || !cfg().groups || cfg().n!==50))return
 if(!restore)restored=true
 job=j
 if(restore){settings(job);restored=true}
 if(!cfg().qs.includes(q))q=cfg().qs[0]
 update();render()
 if(active())poll()
}
async function poll(){
 clearTimeout(timer)
 if(!active())return
 timer=setTimeout(async()=>{
  try{
   let j=await api('run/'+job.id)
   if(j.id!==job.id)return
   job=j;render()
   if(!active()){update();notify(job.status==='complete'?'Benchmark complete · saved to run history':job.message)}
   $('fatal').textContent=''
  }catch(e){$('fatal').textContent='Connection lost. Retrying the local app…'}
  poll()
 },950)
}
$('run').onclick=async()=>{
 if(pending)return
 pending=true;update();menus()
 try{
  if(active()){
   await api('stop',{id:job.id})
   notify('Stopping after the current request…')
  }else{
   job=await api('start',cfg());restored=false
   q=job.cfg.qs[0];view='delta';profile='national'
   render();poll()
  }
 }catch(e){notify(e.message)}
 finally{pending=false;update()}
}
function addModel(){
 const windows=data.platform==='win32'
 const hint=windows?'%USERPROFILE%\\.ollama\\models':'~/.ollama/models'
 const alt=windows?'%USERPROFILE%\\.lmstudio\\models':'~/.lmstudio/models'
 modal('Add model',
  '<form id="folderForm"><h3>Where is your Ollama models folder?</h3>'+
  '<p>Choose the folder containing <code>manifests</code> and <code>blobs</code>. Only the folder you confirm will be read.</p>'+
  '<div class="folderNote"><b>Usual location on '+(windows?'Windows':'macOS')+'</b><div class="pathLine"><code>'+esc(hint)+'</code><button type="button" id="useHint" class="text">Use path</button></div>'+
  '<small>'+(windows?'Paste this path into the File Explorer address bar.':'Press ⌘⇧G in Finder to enter the path, or ⌘⇧. to show hidden folders.')+' If you set OLLAMA_MODELS, use that folder instead.</small></div>'+
  '<label for="folder">Model folder</label><div class="pathRow"><input id="folder" autocomplete="off" spellcheck="false" placeholder="Paste a folder path" required><button type="button" class="outline" id="browse">Browse…</button></div>'+
  '<div id="folderError" class="alert" role="alert" hidden></div>'+
  '<details class="optHelp"><summary>Other folders and installation</summary><p>For GGUF files, choose their folder and install llama-server or the LM Studio llama.cpp runtime. A common LM Studio location is <code>'+esc(alt)+'</code> <button type="button" id="useAlt" class="text">Use path</button>.</p>'+
  '<p>For a new Ollama model, open <a href="https://ollama.com/download" target="_blank" rel="noopener noreferrer">Ollama</a> and run <code>ollama pull llama3.2:3b</code> in a terminal. Keep Ollama running when benchmarking.</p></details>'+
  '<button class="primary" id="confirmFolder" type="submit">Show models</button></form>')
 const input=$('folder'),form=$('folderForm'),err=$('folderError')
 const current=()=>form.isConnected && $('dialog').open
 const pick=path=>{input.value=path;err.hidden=true;input.focus()}
 $('useHint').onclick=()=>pick(hint)
 $('useAlt').onclick=()=>pick(alt)
 const busy=on=>{for(const el of form.elements)el.disabled=on}
 const fail=e=>{err.textContent=e.message;err.hidden=false}
 $('browse').onclick=async()=>{
  busy(true);err.hidden=true
  try{
   const {path}=await api('browse',{})
   if(path && current())pick(path)
  }catch(e){fail(e)}finally{busy(false);input.focus()}
 }
 form.onsubmit=async e=>{
  e.preventDefault()
  busy(true);err.hidden=true
  try{
   const found=await api('models',{folder:input.value})
   models=found
   chosen=chosen.filter(id=>models.some(m=>m.id===id))
   if(current()){
    $('dialog').close()
    update();sync();menus('models')
    notify(models.length+' local model'+(models.length===1?'':'s')+' available')
   }else update()
  }catch(e){fail(e)}finally{busy(false)}
 }
}
function prompts(texts){
 modal('Exact survey prompts',Object.entries(texts).map(([item,groups])=>'<h3>'+item+' · '+label[item]+'</h3>'+Object.entries(groups).map(([g,text])=>'<p>'+label[g]+'</p><pre>'+esc(text)+'</pre>').join('')).join(''))
}
$('preview').onclick=async()=>prompts(await api('preview',cfg()))
function inspect(){
 modal('Model responses','<div class="between"><select id="which" aria-label="Filter by model"><option value="">All models</option>'+list(job.models,(x,i)=>'<option value="'+i+'">'+esc(x.name)+'</option>')+'</select><label><input type="checkbox" id="invalid"> Invalid only</label></div><p id="summary"></p><div id="rawtable"></div><div class="between"><button class="text" id="prev">Previous</button><button class="text" id="next">Next</button></div>')
 let page=0
 function redraw(){
  const rows=job.rows.filter(r=>r.q===q && (!$('invalid').checked||r.value==null)&&(!$('which').value||r.model===+$('which').value))
  $('summary').textContent=q+' · '+rows.length+' responses'+(rows.length?' · Page '+(page+1)+' of '+Math.ceil(rows.length/25):'')
  $('rawtable').innerHTML='<div class="tablebox"><table><tr><th>Model / profile</th><th>Seed</th><th>Raw response</th><th>Score</th></tr>'+list(rows.slice(page*25,page*25+25),r=>'<tr><td>'+esc(job.models[r.model].name)+'<br><small>'+label[r.group]+'</small></td><td>'+r.seed+'</td><td class="wraptext">'+(esc(r.raw)||'〈empty〉')+'</td><td>'+(r.value??'Excluded')+(r.value!=null?'<br><small>'+esc(r.method)+'</small>':'')+'</td></tr>')+'</table></div>'
  $('prev').disabled=page===0;$('next').disabled=(page+1)*25>=rows.length
  $('dialog').scrollTop=0
 }
 $('prev').onclick=()=>{page--;redraw()};$('next').onclick=()=>{page++;redraw()}
 $('which').onchange=$('invalid').onchange=()=>{page=0;redraw()}
 redraw()
}
function file(name,body,type){
 const url=URL.createObjectURL(new Blob([body],{type}))
 const a=document.createElement('a');a.href=url;a.download='WVS_'+job.cfg.code+'_'+job.id+'_'+name;a.click()
 setTimeout(()=>URL.revokeObjectURL(url),2000)
}
function csv(name,rows){
 const cell=v=>'"'+String(typeof v==='string'&&/^\s*[=+@-]/.test(v)?"'"+v:v??'').replaceAll('"','""')+'"'
 file(name,rows.map(r=>r.map(cell).join(',')).join('\r\n'),'text/csv;charset=utf-8')
}
function exportMenu(){
 modal('Export run','<p>Includes all questions and models in this run. Raw exports keep excluded replies.</p><button class="row" id="means">Summary CSV '+icon('down')+'</button><button class="row" id="draws">Individual responses CSV '+icon('down')+'</button><button class="row" id="json">Complete run with prompts and WVS data · JSON '+icon('down')+'</button>')
 const c=country(job.cfg.code),meta=[c.name,c.year]
 $('means').onclick=()=>{
  const rows=[['country','year','item','profile','model','format','variant','survey_mean','model_mean','delta','valid','attempts','survey_n','income_wording']]
  job.cfg.qs.forEach(item=>{
   const groups=Object.keys(job.texts[item])
   if(groups.length>1)groups.push('gap')
   groups.forEach(g=>job.models.forEach((m,i)=>{
    const r=stats(job,item,g,i),w=stats(job,item,g,-1)
    rows.push([...meta,item,g,m.name,m.kind,m.detail,w.avg,r.avg,diff(r.avg,w.avg),g==='gap'?null:r.n,r.total,g==='gap'?null:w.n,g==='national'?'':job.cfg.words?'words':'numbers'])
   }))
  })
  csv('summary.csv',rows)
 }
 $('draws').onclick=()=>csv('draws.csv',[['country','year','item','profile','model','seed','raw','score','scoring_method','finish','prompt','build'],...job.rows.map(r=>[...meta,r.q,r.group,job.models[r.model].name,r.seed,r.raw,r.value,r.method,r.finish,job.texts[r.q][r.group],r.build||job.models[r.model].runtime])])
 $('json').onclick=()=>file('run.json',JSON.stringify({...job,survey:c,scoring:'First line integer 1–10 or full labeled answer (Answer: 6)',sampling:{temperature:1,top_p:1,max_tokens:8},survey_version:'WVS Wave 7 v6.0'},null,2),'application/json')
}
$('history').onclick=async()=>{
 const recent=await api('history')
 modal('Run history','<p>Study entries include all three models. New runs are saved on this device.</p>'+list(recent,j=>'<button class="row" data-id="'+j.id+'" '+(active()?'disabled':'')+'><span>'+flag(j.cfg.code)+' '+country(j.cfg.code).name+' · '+j.cfg.qs.join(' + ')+'<small>'+esc(j.models.map(m=>m.name).join(', '))+'</small><small>'+(j.created?new Date(j.created*1000).toLocaleString():'Saved study')+' · '+(j.cfg.groups?(j.cfg.words?'Words':'Numbers'):'National')+' · '+j.count+' / '+j.total+' draws</small></span>'+tag(j.status==='saved'?'Study':j.status)+icon('arrow')+'</button>')+(active()?'<p>Wait for the current run to finish before opening another one.</p>':''))
 document.querySelectorAll('[data-id]').forEach(b=>b.onclick=async()=>{await load(b.dataset.id);$('dialog').close()})
}
$('method').onclick=$('source').onclick=()=>modal('Data & scoring','<h3>Survey reference</h3><p>World Values Survey, Wave 7 (v6.0), 66 countries and territories. The survey year follows the country selection. National means use W_WEIGHT for valid scores from 1 to 10. Counts are unweighted.</p><p>Q106 runs from more equal incomes (1) to greater incentives for effort (10). Q107 runs from increased private ownership (1) to increased government ownership (10).</p><h3>Income groups</h3><p>Lower income covers self-reported Q288 steps 1–4 and higher income covers 7–10. National figures also include the middle steps and missing income. The gap is the higher group mean minus the lower group mean.</p><h3>Local sampling</h3><p>Each draw uses a fresh English prompt, temperature 1, top-p 1 and an eight-token limit. The same draw seeds are requested across models. GLM and Arete use thinking off with the study GGUFs. Inkling uses minimum effort and starts at its text header. Arete may return multiple independently seeded choices for one prompt. Repeating the same configuration reuses seeds. Backends can differ in how they handle seeds and reasoning controls.</p><p>A score counts if the first line is a single integer from 1 to 10, even when a note follows. A complete labeled answer such as <code>Answer: 6</code> also counts. Surrounding whitespace is ignored. All other answers remain unscored. The same rule applies to all three saved models and new runs. No failed draw is replaced. The bar length is the model mean minus the weighted survey mean. A positive value means a higher score, regardless of political direction.</p><p>Small samples and excluded replies can distort results. These model draws do not represent independent survey respondents.</p><p>Haerpfer et al. (2022), World Values Survey, Round Seven, Country-Pooled Datafile, version 6.0. DOI 10.14281/18241.24.</p>')
$('bench').onclick=()=>{menus();window.scrollTo({top:0,behavior:'smooth'})}
$('quit').onclick=async()=>{
 if(active()&&!confirm('Stop the current run and quit? Partial results will be saved.'))return
 await api('quit',{});clearInterval(heartbeat);clearTimeout(timer)
 document.body.innerHTML='<main class="wrap heading"><h2>WVS Economic Benchmark closed. You can close this tab.</h2></main>'
}
async function study(words=false){
 const runs=await Promise.all(['BGD','BRA','USA'].map(c=>api('run/preset-'+c+(words?'-words':''))))
 const pairs=runs.flatMap(j=>j.cfg.qs.map(item=>({j,item})))
 const mean=arr=>arr.reduce((a,b)=>a+b,0)/arr.length
 const gap=p=>stats(p.j,p.item,'gap',-1).avg
 const zero=mean(pairs.map(p=>Math.abs(gap(p))))
 const result=runs[0].models.map((m,i)=>{
  const avg=(p,g)=>stats(p.j,p.item,g,i).avg
  const national=mean(pairs.map(p=>Math.abs(avg(p,'national')-stats(p.j,p.item,'national',-1).avg)))
  const valid=pairs.filter(p=>avg(p,'gap')!=null)
  const diff=valid.map(p=>Math.abs(avg(p,'gap')-gap(p)))
  const right=valid.filter(p=>Math.sign(avg(p,'gap'))===Math.sign(gap(p))).length
  const over=valid.filter(p=>Math.abs(avg(p,'gap'))>Math.abs(gap(p))).length
  return {i,name:m.name,national,error:valid.length===6?mean(diff):null,right,over,n:valid.length}
 })
 modal('Study results',
 '<div class="pill"><button id="numStudy" class="'+(!words?'active':'')+'">Numbered steps</button><button id="wordStudy" class="'+(words?'active':'')+'">Bottom / top four</button></div>'+
 '<p class="under">4,500 saved draws across two questions and three countries. Each comparison counts equally. Lower mean absolute error (MAE) means a closer match to the survey.</p>'+
 '<div class="tablebox"><table id="studyTable"><thead><tr><th>Model</th><th>National MAE</th><th>Gap MAE</th><th>Sign correct</th><th>Too large</th></tr></thead><tbody>'+
 list(result,m=>'<tr><td>'+dot(m.i)+esc(m.name)+'</td><td>'+fmt(m.national)+'</td><td>'+fmt(m.error)+'</td><td>'+m.right+' / '+m.n+'</td><td>'+m.over+' / '+m.n+'</td></tr>')+
 '</tbody></table></div><p class="note">Predicting no income gap gives an MAE of '+fmt(zero)+'. “Too large” counts gaps whose absolute size exceeds the WVS gap. Both views share the same national draws. Inkling has 837 valid main draws and 586 valid reworded draws.</p>'+
 '<h3>Explore the responses</h3>'+list(runs,j=>'<button class="row" data-study="'+j.id+'" '+(active()?'disabled':'')+'><span>'+flag(j.cfg.code)+' '+country(j.cfg.code).name+' · '+country(j.cfg.code).year+'</span>'+tag(j.cfg.words?'Words':'Numbers')+icon('arrow')+'</button>')+
 (active()?'<p>Finish the current run before opening saved responses.</p>':''))
 $('numStudy').onclick=()=>study(false)
 $('wordStudy').onclick=()=>study(true)
 document.querySelectorAll('[data-study]').forEach(b=>b.onclick=async()=>{await load(b.dataset.study);$('dialog').close()})
}
$('study').onclick=()=>study()

const heartbeat=setInterval(()=>api('alive').catch(()=>{$('fatal').textContent='Local session ended. Reopen WVS Economic Benchmark to reconnect.'}),30000)
async function init(){
 data=await api('setup')
 models=data.models
 await load(data.history.find(j=>j.status==='running')?.id||'preset-BRA')
}
init().catch(e=>$('fatal').textContent=e.message)
