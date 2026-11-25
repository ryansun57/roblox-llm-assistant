const {test}=require('node:test');
const assert=require('node:assert/strict');
const {clean}=require('./response-text.js');
test('old repeated prose is hidden instead of re-rendering the loop',()=>{
 assert.equal(clean('유료 사용자에게는 게임의 재미를 증가시키는 데 도움이 됩니다.\n'.repeat(4)),'');
});
test('normal prose and JSON answer extraction remain available',()=>{
 assert.equal(clean('펫을 장착하고 몬스터를 선택하세요.'),'펫을 장착하고 몬스터를 선택하세요.');
 assert.equal(clean(JSON.stringify({answer:'실제 답변'})),'실제 답변');
});
test('repeated code syntax is not treated as repeated prose',()=>{
 const code='```lua\n'+('local a = 1\n'.repeat(8))+'```';assert.equal(clean(code),code);
});
