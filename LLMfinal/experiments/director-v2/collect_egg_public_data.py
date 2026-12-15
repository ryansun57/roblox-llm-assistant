"""Reproducible public-data collection; no login, private endpoints or writes to Roblox."""
import argparse,json,urllib.parse,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE='https://apis.roblox.com/developer-products/v2/universes/10563114921/developerproducts'

def fetch(url):
    with urllib.request.urlopen(url,timeout=20) as response:data=json.load(response)
    return {'url':url,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'http_status':200,'data':data}

def main():
    p=argparse.ArgumentParser();p.add_argument('--run-name',required=True);args=p.parse_args()
    if not args.run_name.replace('-','').replace('_','').isalnum():raise ValueError('Use a plain run name')
    out=ROOT/'research'/args.run_name
    if out.exists():raise RuntimeError('Existing research is preserved; use a new run name')
    out.mkdir(parents=True)
    cursor=None;seen=set();products=[]
    for page in range(1,7):
        url=BASE+'?'+urllib.parse.urlencode({'limit':100,**({'cursor':cursor} if cursor else {})})
        v=fetch(url);(out/f'products-page{page}.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        rows=v['data']['developerProducts']
        if any(row['UniverseId']!=10563114921 for row in rows):raise RuntimeError('Wrong game identity')
        products.extend(rows);cursor=v['data'].get('nextPageCursor')
        if not cursor:break
        if cursor in seen:raise RuntimeError('Repeated cursor')
        seen.add(cursor)
    if cursor:raise RuntimeError('Page cap reached; collection incomplete')
    if len(set(x['ProductId'] for x in products))!=len(products):raise RuntimeError('Duplicate products')
    for name,url in {'badges':'https://badges.roblox.com/v1/universes/10563114921/badges?limit=100&sortOrder=Asc',
                     'passes':'https://apis.roblox.com/game-passes/v1/universes/10563114921/game-passes?passView=Full&pageSize=100',
                     'game-details':'https://games.roblox.com/v1/games?universeIds=10563114921'}.items():
        value=fetch(url);(out/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'summary.json').write_text(json.dumps({'status':'public_collection_complete','products':len(products),'pages':page,'no_training':True,'site_data_automatically_replaced':False},indent=2)+'\n',encoding='utf-8')
    print(f'Collected {len(products)} public product records; original evidence preserved. No automatic site adoption.')

if __name__=='__main__':main()
