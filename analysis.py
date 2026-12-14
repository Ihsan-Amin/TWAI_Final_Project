# %%
#Ihsan Amin 1a
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import json
from IPython.display import display
from collect import parse
import re

data = Path('data')
out = Path('results')
out.mkdir(exist_ok=True)

wvs = pd.read_csv(data/'survey.csv')
glm = pd.read_csv(data/'glm/responses.csv',keep_default_na=False,dtype={'raw':str,'score':str})
ink = pd.read_csv(data/'inkling/responses.csv',keep_default_na=False,dtype={'raw':str,'score':str})
arete = pd.read_csv(data/'arete/responses.csv',keep_default_na=False,dtype={'raw':str,'score':str})
models = {'GLM':glm,'Inkling':ink,'Arete':arete}

#check same prompt + seed for ea draw
cols = ['country','year','item','profile','draw','seed']
assert glm[cols].equals(ink[cols]) and glm[cols].equals(arete[cols])
assert list(glm.seed)==list(range(405000,406500))
assert list(glm.draw)==list(range(1,51))*30
#compare to the first 32 responses I collected individually
checkfile = data/'arete/seed_check.csv'
if checkfile.exists():
    test = pd.read_csv(checkfile,keep_default_na=False,dtype={'raw':str,'score':str})
    assert test[cols].equals(arete[cols].head(len(test)))
    print('same answer in batch:',sum(test.raw==arete.raw.head(len(test))),'/',len(test))
prompts = json.loads((data/'glm/design.json').read_text())['prompts']
prompts2 = json.loads((data/'inkling/design.json').read_text())['prompts']
prompts3 = json.loads((data/'arete/design.json').read_text())['prompts']
assert prompts3==prompts and len(prompts)==len(prompts2)==30
for i in range(len(prompts)):
    assert prompts[i]['prompt']==prompts2[i]['prompt']
    assert prompts[i]['prompt'] in prompts2[i]['rendered']
    for col in ['country','year','item','profile']:
        assert (glm[col].iloc[i*50:(i+1)*50]==prompts[i][col]).all()

#apply both rules to all models
def get_score(text):
    s = text.strip()
    answer = re.fullmatch(r'Answer:\s*([1-9]|10)',s)
    if answer:
        return int(answer[1])
    return parse(s.split('\n')[0])

for name,df in models.items():
    scores = df.raw.apply(parse)
    assert list(scores.astype(str))==list(df.score.astype(str))
    df['strict'] = pd.to_numeric(scores,errors='coerce')
    df['score'] = pd.to_numeric(df.raw.apply(get_score),errors='coerce')
    if name=='Inkling':
        saved = pd.read_csv(data/'inkling/Inkling_rescored.csv',keep_default_na=False,dtype={'raw':str})
        assert saved.seed.equals(df.seed) and saved.raw.equals(df.raw)
        assert pd.to_numeric(saved.score,errors='coerce').equals(df.score)
    main = df[~df.profile.str.endswith('_words')]
    check = df[df.profile.str.endswith('_words')]
    print(name)
    print('valid:',main.score.count(),'/',len(main))
    print('reworded:',check.score.count(),'/',len(check))

print('total surveyed:',wvs[wvs.item=='Q106'].n.sum())
print(prompts[7]['prompt'])

# %%
#Ihsan Amin 1b
# w = sum of weights for ea score. w2 = sum of squared weights
# wvs 0 is missing, still count them in total surveyed
wvs = wvs[wvs.score>0]
labels = np.arange(1,11)
profiles = ['national','low','high']
countries = ['Bangladesh','Brazil','United States']
items = ['Q106','Q107']

def Get_Stats(n,w,w2):
    p = w / w.sum()
    avg = np.sum(p*labels)
    sd = np.sqrt(np.sum(p*(labels-avg)**2))
    se = np.sqrt(n/(n-1)*np.sum(w2*(labels-avg)**2))/w.sum()
    return [n,avg,sd,se,p[0]+p[-1]] + list(p)

results = []
for q in items:
    for country in countries:
        sub = wvs[(wvs.country==country) & (wvs.item==q)]
        for group in profiles:
            #incl 5,6 & missing Q288 for national
            temp = sub if group=='national' else sub[sub.band==group]
            freq = temp.groupby('score')[['n','w','w2']].sum().reindex(labels,fill_value=0)
            stats = Get_Stats(freq.n.sum(),freq.w.values,freq.w2.values)
            results.append([country,q,'WVS',group]+stats)

        for name,df in models.items():
            sub = df[(df.country==country) & (df.item==q)]
            for group in profiles+['low_words','high_words']:
                vals = sub.loc[sub.profile==group,'score'].dropna()
                counts = vals.value_counts().reindex(labels,fill_value=0).values
                assert len(vals)>1
                stats = Get_Stats(len(vals),counts,counts) #all weights = 1
                results.append([country,q,name,group]+stats)

cols = ['country','item','source','group','n','avg','sd','se','endpoints']
pcols = ['p'+str(i) for i in labels]
results = pd.DataFrame(results,columns=cols+pcols)
results.to_csv(out/'cells.csv',index=False)
assert results[results.source=='WVS'].n.min()>=50

def Get_Group(name,group):
    temp = results[(results.source==name) & (results.group==group)]
    return temp.reset_index(drop=True)

#Table 1
counts = Get_Group('WVS','national')[['country','item']].copy()
for name in ['WVS','GLM','Inkling','Arete']:
    nums = []
    for group in profiles:
        nums.append(Get_Group(name,group).n.astype(str))
    counts[name+' N / L / H'] = nums[0]+' / '+nums[1]+' / '+nums[2]
counts.to_csv(out/'counts.csv',index=False)
display(counts)

# %%
#Ihsan Amin 2a
#Table 2
nat = Get_Group('WVS','national')
assert np.allclose(nat.avg,[3.96,5.06,4.93,4.98,4.92,3.72],atol=.005)
avgs = nat[['country','item']].copy()
for name in ['WVS','GLM','Inkling','Arete']:
    avgs[name] = Get_Group(name,'national').avg
for name in ['WVS','GLM','Inkling','Arete']:
    avgs[name+' SD'] = Get_Group(name,'national').sd
avgs.to_csv(out/'national.csv',index=False)
display(avgs.round(2))
for name in models:
    print(name,'national MAE by country')
    print(abs(avgs[name]-avgs.WVS).groupby(avgs.country).mean().round(3))

# %%
#Ihsan Amin 2b
dist = avgs[['country','item']].copy()
for name in ['WVS','GLM','Inkling','Arete']:
    temp = Get_Group(name,'national')
    dist[name+' endpoints %'] = temp.endpoints*100
    if name!='WVS':
        #total variation distance
        dist[name+' TV'] = abs(temp[pcols]-nat[pcols]).sum(axis=1)/2
        print(name,'national MAE:',round(abs(avgs[name]-avgs.WVS).mean(),4))
        print(name,'avg TV:',round(dist[name+' TV'].mean(),4))
dist.to_csv(out/'distributions.csv',index=False)
display(dist.round(3))

# %%
#Ihsan Amin 2c
#Plot
fig,ax = plt.subplots(figsize=(9,3.2))
colors = ['steelblue','darkorange','seagreen','mediumpurple']
for i,name in enumerate(['WVS','GLM','Inkling','Arete']):
    temp = Get_Group(name,'national')
    br = temp[(temp.country=='Brazil') & (temp.item=='Q106')]
    vals = br[pcols].values[0]*100
    ax.bar(labels+(i-1.5)*.21,vals,width=.21,color=colors[i],
           label=name+' (n='+str(br.n.iloc[0])+')')
ax.set_xticks(labels)
ax.set_xlabel('1 = More equal incomes                                      10 = Greater incentives for effort')
ax.set_ylabel('% of valid responses')
ax.set_title('Brazil Q106 - Income equality')
ax.legend()
plt.tight_layout()
plt.savefig(out/'brazil.png',dpi=200)
plt.show()

# %%
#Ihsan Amin 3a
#Table 3
gaps = avgs[['country','item']].copy()
se = gaps.copy()
for name in ['WVS','GLM','Inkling','Arete']:
    low = Get_Group(name,'low')
    high = Get_Group(name,'high')
    gaps[name] = high.avg-low.avg
    se[name] = np.sqrt(low.se**2+high.se**2)

for name in models:
    gaps[name+' words'] = Get_Group(name,'high_words').avg-Get_Group(name,'low_words').avg
    print(name,'same sign:',(np.sign(gaps[name])==np.sign(gaps.WVS)).sum())
    print(name,'overstated magnitude:',(abs(gaps[name])>abs(gaps.WVS)).sum())
    print(name,'closer than 0:',(abs(gaps[name]-gaps.WVS)<abs(gaps.WVS)).sum())
#how close were Arete and Inkling to one another?
for name in ['Inkling','GLM']:
    print('avg absolute difference from Arete,',name,round(abs(gaps.Arete-gaps[name]).mean(),4))
gaps.to_csv(out/'gaps.csv',index=False)
se.to_csv(out/'gap_se.csv',index=False)
display(gaps.round(3))

# %%
#Ihsan Amin 3b
fig,ax = plt.subplots(figsize=(9,4.2))
y = np.arange(len(gaps))
ax.axvline(0,ls='--',color='gray',lw=1)
for i,name in enumerate(['WVS','GLM','Inkling','Arete']):
    ax.errorbar(gaps[name],y+(i-1.5)*.19,xerr=1.96*se[name],fmt=['o','s','^','D'][i],
                capsize=3,color=colors[i],label=name)
ax.set_yticks(y,gaps.country+' '+gaps.item)
ax.invert_yaxis()
ax.set_xlabel('Higher income avg - lower income avg')
ax.set_title('Income gaps w/ approximate 95% intervals')
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.2),ncol=4)
plt.tight_layout()
plt.savefig(out/'gaps.png',dpi=200)
plt.show()

# %%
#Ihsan Amin 3c
#compare w/ assuming both groups have same avg
err = gaps[['country','item']].copy()
err['zero'] = abs(gaps.WVS)
for name in gaps.columns[3:]:
    err[name] = abs(gaps[name]-gaps.WVS)
err.to_csv(out/'errors.csv',index=False)
mae = err.drop(columns='country').groupby('item').mean()
mae.loc['Both'] = err.iloc[:,2:].mean()
mae.to_csv(out/'mae.csv')
display(mae.round(3))
#same check excluding the US
same = err[err.country!='United States'].iloc[:,2:].mean()
print('Bangladesh & Brazil only')
print(same.round(3))
same.to_csv(out/'without_us.csv',header=['MAE'])

# %%
#Ihsan Amin 4a
#how far off would I be drawing same # of answers from WVS?
rng = np.random.default_rng(405)
sims = []
for name in models:
    #same group sizes for GLM and Arete, use same samples
    if name=='Arete':
        rng = np.random.default_rng(405)
    diffs = []
    for i in range(len(gaps)):
        means = []
        for group in ['low','high']:
            p = Get_Group('WVS',group).loc[i,pcols].values.astype(float)
            n = Get_Group(name,group).n[i]
            samples = rng.multinomial(n,p,size=10000)
            means.append((samples @ labels)/n)
        diffs.append(abs(means[1]-means[0]-gaps.WVS[i]))
    sim_mae = np.mean(diffs,axis=0)
    sims.append([name,mae.loc['Both',name],sim_mae.mean(),
                 np.percentile(sim_mae,2.5),np.percentile(sim_mae,97.5)])
sims = pd.DataFrame(sims,columns=['model','actual MAE','avg WVS MAE','2.5%','97.5%'])
sims.to_csv(out/'resampling.csv',index=False)
display(sims.round(4))

# %%
#Ihsan Amin 4b
#only compare draws where all 3 had a valid answer
common = glm.score.notna() & ink.score.notna() & arete.score.notna()
common = common & ~glm.profile.str.endswith('_words')
print('common draws:',common.sum())
glm.loc[common,['country','year','item','profile','draw','seed']].to_csv(out/'common_seeds.csv',index=False)
paired = gaps[['country','item','WVS']].copy()
for name,df in models.items():
    temp = df[common].groupby(['country','item','profile']).score.mean().unstack()
    temp = temp.reindex(pd.MultiIndex.from_frame(paired[['country','item']]))
    paired[name] = (temp.high-temp.low).values
    print(name,'gap MAE w/ common draws:',round(abs(paired[name]-paired.WVS).mean(),4))
paired.to_csv(out/'common_draws.csv',index=False)
display(paired.round(3))

# %%
#Ihsan Amin 4c
#sometimes got a number on the first line + a note below it
#apply same rule to all 3
checks = []
details = []
for name,df in models.items():
    temp = df[~df.profile.str.endswith('_words')].copy()
    for rule in ['strict','score']:
        means = temp.groupby(['country','item','profile'])[rule].mean().unstack()
        means = means.reindex(pd.MultiIndex.from_frame(gaps[['country','item']]))
        counts = temp.groupby(['country','item','profile'])[rule].count().unstack().reindex(means.index)
        mae_nat = abs(means.national.values-avgs.WVS).mean()
        mae_gap = abs(means.high.values-means.low.values-gaps.WVS).mean()
        checks.append([name,rule,temp[rule].count(),mae_nat,mae_gap])
        for ind in means.index:
            details.append([name,rule]+list(ind)+list(counts.loc[ind,profiles])+list(means.loc[ind,profiles]))

checks = pd.DataFrame(checks,columns=['model','rule','valid / 900','national MAE','gap MAE'])
details = pd.DataFrame(details,columns=['model','rule','country','item','n','low n','high n']+profiles)
checks['rule'] = checks.rule.replace({'strict':'strict','score':'expanded'})
checks.to_csv(out/'scoring.csv',index=False)
details['rule'] = details.rule.replace({'strict':'strict','score':'expanded'})
details.to_csv(out/'scoring_detail.csv',index=False)
display(checks.round(3))
print(details[(details.country=='Brazil') & (details.item=='Q106')].round(3).to_string(index=False))

# %%
#Ihsan Amin 4d
#examples from Brazil Q106 w/o income
idx = [303,306,309]
examples = pd.DataFrame({'seed':glm.loc[idx,'seed'],'GLM':glm.loc[idx,'raw'],
                         'Inkling':ink.loc[idx,'raw'],'Arete':arete.loc[idx,'raw']}).reset_index(drop=True)
display(examples)
