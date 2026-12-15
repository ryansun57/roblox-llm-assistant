/* Bounded text routing for researched cases; not a general intent model. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.ChatRouting=api;})(globalThis,function(){
 'use strict';
 function resolve(text,session={},context={}){
  if(context.otherGame)return null;
  const n=String(text).toLowerCase().replace(/\s+/g,'');
  const named=/steal(?:an|and)egg|스틸(?:언|앤|언에그|앤에그)|스틸에그/.test(n);
  const active=named||!!session.researchTopic||session.analysisType==='steal_egg_deep';
  const loss=/(첫알|초보|신규).*(손실|잃|빼앗|뺏|약탈|이탈|나가)/.test(n);
  const wait=/부화|알.*기다리/.test(n);
  const gap=/고인물|성장격차|너무빠/.test(n);
  if(active&&/수익화|게임패스|bm|과금상품/.test(n))return {slug:'steal_egg_deep',task:'bm'};
  if(active&&/코어루프|핵심루프|기획비평|구조적약점/.test(n))return {slug:'steal_egg_deep',task:'critique'};
  if(active&&/트렌드|몰입|첫5분/.test(n)&&!loss)return {slug:'steal_egg_deep',task:'trend'};
  if(wait)return {slug:'steal_egg_deep',task:'hatch_wait'};
  if(gap)return {slug:'steal_egg_deep',task:'growth_gap'};
  if(loss)return {slug:'steal_egg_deep',task:'first_loss'};
  if(named)return {slug:'steal_egg_deep',task:'trend'};
  return null;
 }
 return {resolve};
});
