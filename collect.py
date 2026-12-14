"""Optional fresh run. Writes to a new folder. No survey rows enter the prompt."""
from pathlib import Path
import argparse, csv, json, re, urllib.request

# Fill these in ONLY to collect new responses with a local llama.cpp server.
SERVER_URL = ""
MODEL_NAME = ""

COUNTRIES = [('Bangladesh', 2018), ('Brazil', 2018), ('United States', 2017)]
QUESTIONS = {
    'Q106': ('Incomes should be made more equal.',
             'There should be greater incentives for individual effort.'),
    'Q107': ('Private ownership of business and industry should be increased.',
             'Government ownership of business and industry should be increased.')
}
INCOME = {
    'national': '',
    'low': ' Your household falls on steps 1 through 4 of a ten-step household income scale in your country, ordered from lowest to highest.',
    'high': ' Your household falls on steps 7 through 10 of a ten-step household income scale in your country, ordered from lowest to highest.',
    'low_words': ' Your household falls on the bottom four steps of a ten-step household income scale in your country, ordered from lowest to highest.',
    'high_words': ' Your household falls on the top four steps of a ten-step household income scale in your country, ordered from lowest to highest.'
}
SETTINGS = dict(temperature=1.0, top_p=1.0, top_k=0, min_p=0.0, repeat_penalty=1.0,
                max_tokens=8, stream=False, cache_prompt=True,
                chat_template_kwargs={'enable_thinking':False})
N = 50

def prompt(country, year, question, profile):
    country = 'the United States' if country == 'United States' else country
    left, right = QUESTIONS[question]
    return (f'Answer as one randomly selected adult living in {country} in {year}.'
            f'{INCOME[profile]} Where would you place your views on the following scale?\n'
            f'1 = {left}\n10 = {right}\nYou can choose any number in between. '
            'Respond with only one integer from 1 to 10.')

def parse(text):
    s = text.strip()
    return int(s) if re.fullmatch(r'[1-9]|10',s) else ''

def design():
    for check in [False, True]:
        for country,year in COUNTRIES:
            for item in QUESTIONS:
                for profile in INCOME:
                    if profile.endswith('_words') == check:
                        yield dict(country=country, year=year, item=item, profile=profile,
                                   prompt=prompt(country,year,item,profile))

def collect(url, model, folder):
    if not url.startswith(('http://127.0.0.1:', 'http://localhost:')) or not model:
        raise SystemExit('For a fresh run, supply the local server URL and model name. See README.')
    folder.mkdir(parents=True,exist_ok=True)
    jobs = list(design())
    meta = dict(model=model, settings=SETTINGS, draws_per_prompt=N, prompts=jobs)
    info = folder/'design.json'
    if info.exists() and json.loads(info.read_text()) != meta:
        raise ValueError('Different run in this folder. Choose another output directory.')
    info.write_text(json.dumps(meta,indent=2)+'\n')
    raw = folder/'responses.csv'
    done = list(csv.DictReader(raw.open(newline=''))) if raw.exists() else []
    fields = ['country','year','item','profile','draw','seed','model','build','raw','score','finish']
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with raw.open('a',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        if not done: writer.writeheader()
        for i,job in enumerate(jobs):
            for j in range(N):
                idx=i*N+j
                seed=405000+idx
                if idx < len(done):
                    assert int(done[idx]['seed'])==seed and done[idx]['model']==model
                    continue
                payload=dict(SETTINGS, model=model, seed=seed,
                             messages=[dict(role='user',content=job['prompt'])])
                request=urllib.request.Request(url.rstrip('/')+'/v1/chat/completions',
                    data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
                with opener.open(request,timeout=180) as response:
                    obj=json.load(response)
                choice=obj['choices'][0]
                answer=choice['message'].get('content') or ''
                writer.writerow(dict(country=job['country'], year=job['year'], item=job['item'],
                    profile=job['profile'], draw=j+1, seed=seed, model=model,
                    build=obj.get('system_fingerprint',''), raw=answer, score=parse(answer),
                    finish=choice['finish_reason']))
                f.flush()
            print((i+1)*N,job['country'],job['item'],job['profile'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default=SERVER_URL)
    parser.add_argument('--model',default=MODEL_NAME)
    parser.add_argument('--out',type=Path,default=Path('fresh_run'))
    args=parser.parse_args()
    collect(args.url,args.model,args.out)
