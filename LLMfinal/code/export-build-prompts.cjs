// Export the exact same prompts shown by the build workbench.
const fs=require('node:fs'),path=require('node:path');
global.BUILD_PROJECT=JSON.parse(fs.readFileSync(path.join(__dirname,'data/build_project.json'),'utf8'));
const {prompt,workPacket,qualityPacket}=require('./build-workbench.js');
const dir=path.join(__dirname,'game-kit/egg-rescue/prompts');fs.mkdirSync(dir,{recursive:true});
for(let stage=1;stage<=6;stage++){
 fs.writeFileSync(path.join(dir,`stage-${stage}.txt`),'\ufeff'+prompt(stage), 'utf8');
 fs.writeFileSync(path.join(dir,`stage-${stage}-with-Luau.txt`),'\ufeff'+workPacket(stage),'utf8');
}
console.log('Exported 6 stage prompts and 6 packets with actual Luau');
for(let i=0;i<BUILD_PROJECT.quality.steps.length;i++)fs.writeFileSync(path.join(dir,`quality-${i+1}-${BUILD_PROJECT.quality.steps[i].id}.txt`),'\ufeff'+qualityPacket(i),'utf8');
console.log('Exported 8 quality-development packets');
