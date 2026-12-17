/* Build the single-file presentation's local GLB previews.
   Preserve all meshes, vertex/index buffers, materials and node transforms.
   Downsample embedded textures only. The reference library remains unchanged. */
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto'),sharp=require('sharp');
const root=path.resolve(__dirname,'..'),dest=path.join(__dirname,'media','meshes');
fs.mkdirSync(dest,{recursive:true});
const list=fs.readFileSync(path.join(root,'catalog/viewer/library.js'),'utf8');
const models=JSON.parse(list.slice(list.indexOf('=')+1).trim().replace(/;$/,''));
const word=n=>{const bytes=Buffer.alloc(4);bytes.writeUInt32LE(n);return bytes};
const pad=(b,n=0)=>Buffer.concat([b,Buffer.alloc((4-b.length%4)%4,n)]);
const chunk=(code,body)=>Buffer.concat([word(body.length),word(code),body]);
const sum=b=>crypto.createHash('sha256').update(b).digest('hex');
async function preview(file){
 if(file.readUInt32LE(0)!==0x46546c67||file.readUInt32LE(4)!==2)throw Error('Invalid GLB');
 const end=20+file.readUInt32LE(12);
 const gltf=JSON.parse(file.subarray(20,end).toString('utf8'));
 if(!gltf.images?.length)return file;
 const bin=file.subarray(end+8),parts=[];
 const pics=new Map(gltf.images.map(im=>[im.bufferView,im]));
 let offset=0;
 for(const [i,bv] of gltf.bufferViews.entries()){
  if(bv.buffer!==0)throw Error('Unexpected external buffer');
  const start=bv.byteOffset||0;
  let raw=bin.subarray(start,start+bv.byteLength);
  const im=pics.get(i);
  if(im){
   const alpha=gltf.materials.some(m=>m.alphaMode&&m.alphaMode!=='OPAQUE');
   const encoder=sharp(raw).resize(1024,1024,{fit:'inside',withoutEnlargement:true});
   if(alpha){
    raw=await encoder.png({compressionLevel:8,palette:true,quality:96}).toBuffer();
    im.mimeType='image/png'
   }else{
    raw=await encoder.removeAlpha().jpeg({quality:87,chromaSubsampling:'4:4:4'}).toBuffer();
    im.mimeType='image/jpeg'
   }
  }
  bv.byteOffset=offset;bv.byteLength=raw.length;const block=pad(raw);
  offset+=block.length;parts.push(block)
 }
 gltf.buffers[0].byteLength=offset;
 const meta=chunk(0x4e4f534a,pad(Buffer.from(JSON.stringify(gltf)),32));
 const body=chunk(0x004e4942,Buffer.concat(parts));
 return Buffer.concat([word(0x46546c67),word(2),word(12+meta.length+body.length),meta,body])
}
async function build(){
 let total=0;
 for(const m of models){
  const original=fs.readFileSync(path.join(root,m.folder,m.model));
  if(sum(original)!==m.sha256)throw Error('Source mismatch '+m.id);
  const packed=await preview(original);
  const gz=zlib.gzipSync(packed,{level:6});
  fs.writeFileSync(path.join(dest,m.id+'.glb.gz'),gz);
  total+=gz.length;
  console.log(m.id,original.length,packed.length,gz.length)
 }
 console.log('Total compressed bytes',total)
}
build().catch(err=>{console.error(err);process.exitCode=1});
