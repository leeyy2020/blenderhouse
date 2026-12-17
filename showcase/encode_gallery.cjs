/* Local web previews for the gallery. Source PNGs and their alpha channels stay in references/. */
const fs = require('node:fs');
const path = require('node:path');
const sharp = require('sharp');
const root=path.join(__dirname,'..');
const dest=path.join(__dirname,'media','gallery');
fs.mkdirSync(dest,{recursive:true});
const index=fs.readFileSync(path.join(root,'catalog','data.js'),'utf8');
const items=JSON.parse(index.slice(index.indexOf('=')+1).trim().replace(/;$/,'')).items.filter(it=>it.role==='主件');
if(items.length!==74)throw Error('Check catalog before exporting.');
async function encode(source,name,edge,quality) {
 const input=path.join(root,source),output=path.join(dest,name+'.webp');
 if(fs.existsSync(output)&&fs.statSync(output).mtimeMs>=fs.statSync(input).mtimeMs)return;
 await sharp(input).resize(edge,edge,{fit:'inside',withoutEnlargement:true}).webp({quality,alphaQuality:98,effort:4}).toFile(output)
}
async function run(){
 let n=0;
 async function job(){
  while(n<items.length){
   const {id}=items[n++];
   const record=JSON.parse(fs.readFileSync(path.join(root,'references',id,'generated','prompt.json'),'utf8'));
   await encode(record.file,id+'-thumb',416,87);
   await encode(record.file,id,1024,90);
   for(let i=0;i<record.paths.length;i++)await encode(record.paths[i],id+'-ref'+i,620,89);
  }
 }
 await Promise.all(Array.from({length:5},job));
 console.log('Gallery items',items.length,'preview files',fs.readdirSync(dest).length);
}
run().catch(e=>{console.error(e);process.exitCode=1});
