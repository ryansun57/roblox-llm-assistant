/* User-declared build context. Does not inspect or control Roblox Studio. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.BuildConversation=api;})(globalThis,function(){
 'use strict';
 function context(raw,question=''){
  const saved=raw&&typeof raw==='object'?raw:{};
  const match=String(question).match(/(?:^|\s|지금|현재)([1-6])\s*단계/);
  const stage=match?Number(match[1]):Number.isInteger(saved.stage)&&saved.stage>=1&&saved.stage<=6?saved.stage:1;
  const record=saved.records?.[stage]||{};
  return {stage,error:typeof record.error==='string'?record.error.slice(0,4000):'',checks:Array.isArray(record.checks)?[...new Set(record.checks.filter(i=>Number.isInteger(i)&&i>=0&&i<3))]:[]};
 }
 function route(question,mode){
  return mode==='build'||/egg\s*rescue|에그\s*레스큐|숲\s*괴수에게서\s*알\s*구하기/i.test(question);
 }
 return {context,route};
});
