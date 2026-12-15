const fs=require('node:fs'),path=require('node:path'),C=require('./guide-core.js');
const D=JSON.parse(fs.readFileSync(path.join(__dirname,'data/guides.json'),'utf8'));
const state={schema_version:2,settings:{name:'',workflow:'chat',experience:'beginner',context:''},progress:{}};
fs.mkdirSync(path.join(__dirname,'full-guides'),{recursive:true});
let count=0;
for(const g of [...D.games,...Object.values(D.variants||{})]){const dir=path.join(__dirname,'prompts',g.slug);fs.mkdirSync(dir,{recursive:true});
 for(let i=0;i<g.steps.length;i++){fs.writeFileSync(path.join(dir,String(i+1).padStart(2,'0')+'-'+g.steps[i].id+'.txt'),C.prompt(g,i,state),'utf8');count++;}
 fs.writeFileSync(path.join(__dirname,'full-guides',g.slug+'.md'),C.exportGuide(g,state),'utf8');
}
console.log('Exported '+count+' stage prompts and '+(D.games.length+Object.keys(D.variants||{}).length)+' complete guides.');
