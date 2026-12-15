const test=require('node:test'),assert=require('node:assert/strict'),R=require('./chat-routing.js');
test('typed demo starts without selecting a game or case button',()=>{
 assert.deepEqual(R.resolve('Steal An Egg 같은 게임을 혼자 1주 안에 만들고 싶어. 첫 알을 잃은 초보자가 나가버리면 어떻게 할까?'),{slug:'steal_egg_deep',task:'first_loss'});
});
test('research topics switch without storing personal production conditions',()=>{
 const state={researchTopic:'first_loss'};
 assert.equal(R.resolve('부화 중 할 일이 없어',state).task,'hatch_wait');
 assert.equal(R.resolve('고인물이 너무 빨라',state).task,'growth_gap');
 assert.equal(R.resolve('수익화를 제안해 줘',state).task,'bm');
 assert.equal(R.resolve('코어 루프를 비평해 줘',state).task,'critique');
 assert.equal(R.resolve('혼자 하루 만에 만들려면?',state),null);
});
test('other games and unrelated first messages retain ordinary chat',()=>{
 assert.equal(R.resolve('피쉬잇의 첫 5분',{focusState:{}},{otherGame:true}),null);
 assert.equal(R.resolve('펫 전투 게임 만들고 싶어'),null);
 assert.equal(R.resolve('오늘 뭐할까?'),null);
});
