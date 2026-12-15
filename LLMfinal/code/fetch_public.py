"""Fetch a dated snapshot and official artwork from unauthenticated Roblox APIs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json
from pathlib import Path
import urllib.request
import uuid

ROOT=Path(__file__).resolve().parent
GAMES=[('pets',920587237),('base',107778070777162),('rpg',2753915549),('round',142823291),('survival',79546208627805)]

def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'BuildMate-Educational-Prototype/0.2'})
    with urllib.request.urlopen(req,timeout=35) as response:return json.load(response)

def main():
    out=ROOT/'data';out.mkdir(exist_ok=True)
    assets=ROOT/'assets';assets.mkdir(exist_ok=True)
    sources=[]
    def resolve(entry):
        slug,place=entry
        url=f'https://apis.roblox.com/universes/v1/places/{place}/universe'
        universe=get(url)['universeId']
        return {'slug':slug,'place_id':place,'universe_id':universe,'resolve_url':url}
    with ThreadPoolExecutor(max_workers=4) as pool:resolved=list(pool.map(resolve,GAMES))
    ids=','.join(str(r['universe_id']) for r in resolved)
    details_url='https://games.roblox.com/v1/games?universeIds='+ids
    details=get(details_url)
    by_id={r['id']:r for r in details['data']}
    icons_url='https://thumbnails.roblox.com/v1/games/icons?universeIds='+ids+'&size=512x512&format=Png&isCircular=false'
    icons=get(icons_url)
    by_icon={r['targetId']:r for r in icons['data']}
    observed=datetime.now(timezone.utc).isoformat()
    rows=[]
    for r in resolved:
        d=by_id[r['universe_id']];icon=by_icon[r['universe_id']]
        if icon.get('state')!='Completed' or not icon.get('imageUrl'):raise RuntimeError('Official icon unavailable: '+r['slug'])
        image_url=icon['imageUrl']
        with urllib.request.urlopen(image_url,timeout=35) as response:blob=response.read()
        if not blob.startswith(b'\x89PNG'):raise RuntimeError('Expected PNG artwork')
        (assets/(r['slug']+'.png')).write_bytes(blob)
        rows.append({**r,'name':d['name'],'playing':d['playing'],'visits':d['visits'],
            'description':d.get('description',''),'creator':d.get('creator',{}).get('name'),
            'game_url':f'https://www.roblox.com/games/{r["place_id"]}',
            'image_url':image_url,'image_path':'assets/'+r['slug']+'.png',
            'observed_utc':observed,'details_url':details_url,'thumbnail_api_url':icons_url})
    snapshot={'schema_version':1,'observed_utc':observed,
        'selection':'Roblox 인기 차트에서 확인한 대표작 중 서로 다른 제작 흐름을 설명할 5유형을 편집 선정. 전체 장르별 공식 순위가 아님.',
        'limitations':'동시접속자 단일 시점 관측. 성장률·리텐션·매출·인기의 원인을 증명하지 않음.',
        'chart_reference':'https://www.roblox.com/charts','games':rows,
        'source':'Roblox official public games, universes and thumbnails APIs'}
    (out/'popular_snapshot.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'raw_game_details.json').write_text(json.dumps(details,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'raw_thumbnails.json').write_text(json.dumps(icons,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'observed_utc':observed,'games':[{k:r[k] for k in ('slug','name','playing','universe_id')} for r in rows]},ensure_ascii=True,indent=2))

if __name__=='__main__':
    from fetch_catalog import main as refresh_catalog
    refresh_catalog()
