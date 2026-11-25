"""Refresh official data for ten types and an alias-aware real-game catalog."""
from datetime import datetime,timezone
import json
from pathlib import Path
import urllib.request
import urllib.error
import time
from catalog_config import CATALOG, DISPLAY_PER_TYPE

ROOT=Path(__file__).resolve().parent
TYPES={'pets','base','rpg','round','survival','fishing','farming','tower','shooter','obby'}
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'BuildMate-Educational-Prototype/0.3'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=35) as response:return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code!=429 or attempt==3:raise
            wait=min(30,max(10,int(exc.headers.get('Retry-After','20'))))
            exc.close();time.sleep(wait)

def main():
    out=ROOT/'data';out.mkdir(exist_ok=True)
    assets=ROOT/'assets';assets.mkdir(exist_ok=True)
    cache_path=out/'universe_id_cache.json'
    cache=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    for filename,key in [('popular_snapshot.json','catalog'),('candidate_discovery.json','candidates')]:
        if (out/filename).exists():
            for r in json.loads((out/filename).read_text(encoding='utf-8')).get(key,[]):cache[str(r['place_id'])]=r['universe_id']
    def resolve(config):
        url=f'https://apis.roblox.com/universes/v1/places/{config["place_id"]}/universe'
        try:
            key=str(config['place_id'])
            if key not in cache:
                time.sleep(1.25)
                cache[key]=get(url)['universeId']
                cache_path.write_text(json.dumps(cache,indent=2),encoding='utf-8')
            return {**config,'universe_id':cache[key],'resolve_url':url}
        except Exception as exc:return {'error':str(exc),'config':config}
    resolved=[resolve(config) for config in CATALOG]
    errors=[r for r in resolved if 'error' in r];resolved=[r for r in resolved if 'error' not in r]
    details={'data':[],'source_urls':[]};icons={'data':[],'source_urls':[]};detail_sources={};icon_sources={}
    for start in range(0,len(resolved),25):
        batch=resolved[start:start+25];ids=','.join(str(r['universe_id']) for r in batch)
        details_url='https://games.roblox.com/v1/games?universeIds='+ids
        icons_url='https://thumbnails.roblox.com/v1/games/icons?universeIds='+ids+'&size=512x512&format=Png&isCircular=false'
        details['data'].extend(get(details_url)['data']);details['source_urls'].append(details_url)
        icons['data'].extend(get(icons_url)['data']);icons['source_urls'].append(icons_url)
        for r in batch:detail_sources[r['universe_id']]=details_url;icon_sources[r['universe_id']]=icons_url
    by_id={r['id']:r for r in details['data'] if r.get('id')};by_icon={r['targetId']:r for r in icons['data']}
    observed=datetime.now(timezone.utc).isoformat();catalog=[]
    for r in resolved:
        d=by_id.get(r['universe_id'])
        if not d:
            errors.append({'place_id':r['place_id'],'error':'Official metadata unavailable/restricted'});continue
        if not isinstance(d.get('playing'),int):raise RuntimeError('Missing player count')
        catalog.append({**r,'name':d['name'],'playing':d['playing'],'visits':d['visits'],
            'creator':d.get('creator',{}).get('name'),'game_url':f'https://www.roblox.com/games/{r["place_id"]}',
            'observed_utc':observed,'details_url':detail_sources[r['universe_id']]})
    candidates=catalog
    (out/'candidate_discovery.json').write_text(json.dumps({'observed_utc':observed,'candidates':candidates,'errors':errors},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    selected=[]
    for slug in sorted(TYPES):
        eligible=sorted((r for r in candidates if r['guide_slug']==slug and r['playing']>0),key=lambda r:(-r['playing'],r['place_id']))
        if len(eligible)<DISPLAY_PER_TYPE:raise RuntimeError('Fewer than five verified active candidates: '+slug+'; previous snapshot preserved')
        selected.extend({**r,'type_rank':i+1} for i,r in enumerate(eligible[:DISPLAY_PER_TYPE]))
    catalog=selected
    representatives=[];image_blobs={}
    for slug in sorted(TYPES):
        r=max((c for c in catalog if c['guide_slug']==slug),key=lambda c:c['playing'])
        icon=by_icon.get(r['universe_id'],{})
        if icon.get('state')!='Completed' or not icon.get('imageUrl'):raise RuntimeError('Official icon unavailable: '+slug)
        with urllib.request.urlopen(icon['imageUrl'],timeout=35) as response:blob=response.read()
        if not blob.startswith(b'\x89PNG'):raise RuntimeError('Expected PNG artwork')
        image_blobs[slug]=blob
        representatives.append({**r,'slug':slug,'image_url':icon['imageUrl'],'image_path':'assets/'+slug+'.png','thumbnail_api_url':icon_sources[r['universe_id']]})
    for r in catalog:
        if r.get('variant')=='breakables':
            icon=by_icon.get(r['universe_id'],{})
            if icon.get('state')!='Completed':raise RuntimeError('Variant artwork unavailable')
            with urllib.request.urlopen(icon['imageUrl'],timeout=35) as response:blob=response.read()
            if not blob.startswith(b'\x89PNG'):raise RuntimeError('Expected variant PNG')
            image_blobs['petcollect']=blob
            r['image_path']='assets/petcollect.png';r['image_url']=icon['imageUrl'];r['thumbnail_api_url']=icon_sources[r['universe_id']]
    snapshot={'schema_version':2,'observed_utc':observed,
        'selection':'공식 공개 데이터로 확인한 작품 중 제작 흐름이 다른 10유형을 편집 선정. 유형별 대표 이미지는 등록작 중 관측 접속자가 가장 많은 작품. 전체 장르별 공식 순위가 아님.',
        'limitations':'접속자 수는 단일 시점 관측. 모든 등록작이 현재 상위 인기작이라는 뜻은 아니며 개별 수치를 표시. 성장률·리텐션·매출은 미측정.',
        'per_type_count':DISPLAY_PER_TYPE,'candidate_count':len(candidates),
        'chart_reference':'https://www.roblox.com/charts','games':representatives,'catalog':catalog,
        'source':'Roblox official public games, universes and thumbnails APIs','omitted':errors}
    for slug,blob in image_blobs.items():(assets/(slug+'.png')).write_bytes(blob)
    audit={'observed_utc':observed,'source':details['source_urls'],'candidate_count':len(candidates),'candidates':candidates,'selected_place_ids':[r['place_id'] for r in catalog],'omitted':errors}
    for name,value in [('popular_snapshot.json',snapshot),('raw_game_details.json',details),('raw_thumbnails.json',icons),('candidate_selection_audit.json',audit)]:
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'observed_utc':observed,'catalog_count':len(catalog),'omitted':errors,
        'catalog':[{k:r[k] for k in ('guide_slug','name','creator','playing','place_id')} for r in catalog],
        'candidates':[{k:r[k] for k in ('guide_slug','name','creator','playing','place_id')} for r in candidates]},ensure_ascii=True,indent=2))

if __name__=='__main__':main()
