"""Build a single-game UI while preserving the previous multi-game release."""
import json
from pathlib import Path
from interpreter import ROOT,DB
from curriculum_egg import align

def main():
    source=ROOT/'data/reference_game.json'
    if source.exists():
        base=json.loads(source.read_text(encoding='utf-8'))
    else:
        original=json.loads((ROOT.parent/'roblox-build-guide/data/guides.json').read_text(encoding='utf-8'))
        base={'game':next(g for g in original['games'] if g['slug']=='base'),'reference':next(g for g in original['catalog'] if g['place_id']==DB['reference_place_id']),'docs':original['docs']}
        source.write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    game=align(base['game']);reference=base['reference']
    data={'game':game,'reference':reference,'rules_count':len(DB['rules']),'docs':base['docs'],'db_version':DB['version']}
    template=(ROOT/'web.html').read_text(encoding='utf-8')
    template=template.replace('/*__DATA__*/','const DATA='+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+';')
    template=template.replace('/*__CORE__*/',(ROOT/'vendor/guide-core.js').read_text(encoding='utf-8'))
    (ROOT/'index.html').write_text(template,encoding='utf-8')
    print(json.dumps({'games':1,'rules':len(DB['rules']),'guide_steps':len(game['steps']),'bytes':len(template.encode())}))

if __name__=='__main__':main()
