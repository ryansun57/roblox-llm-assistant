(function(root){'use strict';
function clean(text){text=String(text||'').trim();for(let n=0;n<3;n++){let value;try{value=JSON.parse(text.replace(/^```(?:json)?\s*\n([\s\S]*?)\n```$/,'$1'));}catch{break;}if(typeof value==='string'){text=value;continue;}if(value&&typeof value==='object'&&!Array.isArray(value)){const field=['answer','response','content','text'].find(k=>typeof value[k]==='string');value=field?value[field]:value.message?.content??value.choices?.[0]?.message?.content;if(typeof value==='string'){text=value.trim();continue;}}return '';}
if(['observed_facts','design_hypotheses_not_measured','reference_type','minimal_reference','[참고 자료 JSON]','[이전 대화 맥락:'].some(s=>text.includes(s)))return '';
if(!text.includes('```')){const counts=new Map();for(const line of text.split(/[\n.!?。]+/)){const key=line.replace(/[\s\p{P}\p{S}\d_]+/gu,'').toLowerCase();if(key.length>=14){const count=(counts.get(key)||0)+1;if(count>=3)return '';counts.set(key,count);}}}return text;}
if(typeof module==='object'&&module.exports)module.exports={clean};else root.AnswerText={clean};
})(typeof window==='undefined'?this:window);
