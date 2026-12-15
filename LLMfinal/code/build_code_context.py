"""Retrieve bounded snippets from the actual shipped Luau source files.

Deterministic stage/symbol lookup, not an embedding search or weight training.
"""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent/'game-kit/egg-rescue'
def _function(name):
    source=(ROOT/'Core.luau').read_text(encoding='utf-8')
    found=re.search(r'^function Core\.'+re.escape(name)+r'\(',source,re.M)
    if not found:return ''
    tail=source[found.start():]
    next_function=re.search(r'\nfunction Core\.',tail)
    return (tail[:next_function.start()] if next_function else tail.split('\nreturn Core')[0]).strip()
def code_context(stage,question):
    symbols={2:['pickup'],4:['hatch','cancel'],5:['upgrade','cost']}.get(stage,[])
    if stage==6:symbols=['collect','accrue'] if re.search(r'수입|은행|회수|코인|보상',question) else ['unique','incomeRate']
    if re.search(r'부화',question) and re.search(r'죽|사망|리셋',question):symbols=['hatch','cancel']
    elif re.search(r'죽|사망|리셋',question):symbols=['cancel']
    snippets=[]
    for symbol in symbols:
        snippets.append({'path':'ServerScriptService/EggRescue/Core (ModuleScript)','symbol':'Core.'+symbol,'code':_function(symbol)})
    if stage==2:
        source=(ROOT/'Server.server.luau').read_text(encoding='utf-8')
        a=source.index('for i, egg in world.eggs do')
        b=source.index('world.upgrade.Triggered',a)
        snippets.append({'path':'ServerScriptService/EggRescue/Server (Script)','symbol':'egg ownership and Triggered validation','code':source[a:b].strip()})
    if stage==3 and not snippets:
        source=(ROOT/'Server.server.luau').read_text(encoding='utf-8')
        a=source.index('        if s.phase == "carrying" and root then')
        b=source.index('        elseif s.phase == "hatching" then',a)
        snippets.append({'path':'ServerScriptService/EggRescue/Server (Script)','symbol':'Heartbeat carry/chase branch','code':source[a:b].strip()[:1250]})
    return snippets[:2]
