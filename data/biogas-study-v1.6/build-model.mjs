// Rebuild the V1.6 uncompressed GLB from original V1.5 GLB and layout.json, with Node.js >=18.
// Usage: node build-model.mjs old.glb.gz layout.json model.glb.gz
import fs from 'node:fs';
import zlib from 'node:zlib';
function utf8decode(a){let s="";for(let i=0;i<a.length;){let c=a[i++];if(c<128)s+=String.fromCharCode(c);else if(c<224)s+=String.fromCharCode(((c&31)<<6)|(a[i++]&63));else if(c<240)s+=String.fromCharCode(((c&15)<<12)|((a[i++]&63)<<6)|(a[i++]&63));else s+=String.fromCodePoint(((c&7)<<18)|((a[i++]&63)<<12)|((a[i++]&63)<<6)|(a[i++]&63))}return s}
function utf8encode(s){let a=[];for(const c of s){let n=c.codePointAt(0);if(n<128)a.push(n);else if(n<2048)a.push(192|(n>>6),128|(n&63));else if(n<65536)a.push(224|(n>>12),128|((n>>6)&63),128|(n&63));else a.push(240|(n>>18),128|((n>>12)&63),128|((n>>6)&63),128|(n&63))}return Uint8Array.from(a)}
function parseGLB(a){let v=new DataView(a.buffer,a.byteOffset,a.byteLength),n=v.getUint32(12,true);if(v.getUint32(0,true)!==0x46546c67||v.getUint32(8,true)!==a.length||v.getUint32(16,true)!==0x4e4f534a)throw Error("invalid GLB");let j=JSON.parse(utf8decode(a.subarray(20,20+n)).trim());let bn=v.getUint32(20+n,true);if(v.getUint32(24+n,true)!==0x004e4942)throw Error("missing BIN");return {j,bin:a.slice(28+n,28+n+bn)}}
function makeGLB(j,bin){let js=utf8encode(JSON.stringify(j)),jlen=(js.length+3)&~3,blen=(bin.length+3)&~3,ans=new Uint8Array(28+jlen+blen),v=new DataView(ans.buffer);v.setUint32(0,0x46546c67,true);v.setUint32(4,2,true);v.setUint32(8,ans.length,true);v.setUint32(12,jlen,true);v.setUint32(16,0x4e4f534a,true);ans.fill(32,20,20+jlen);ans.set(js,20);v.setUint32(20+jlen,blen,true);v.setUint32(24+jlen,0x004e4942,true);ans.set(bin,28+jlen);return ans}
function buildModel(base,layout){
 const {j,bin}=base;const oldCount=656;
 if(j.nodes[oldCount].name!=="Biogas candidate envelope | 140m x 100m")throw Error("unexpected base node order");
 j.nodes=j.nodes.slice(0,oldCount);j.scenes.forEach(s=>s.nodes=s.nodes.filter(n=>n<oldCount));
 if(j.nodes.some(n=>n.children?.some(c=>c>=oldCount)))throw Error("base child refers to removed overlay");
 let parts=[bin],length=bin.length;const geom={},meshMap={},matMap={};
 function tri(a,b,c,pos,norm){let u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],m=Math.hypot(...n);if(m<1e-10)return;n=n.map(x=>x/m);for(const x of [a,b,c]){pos.push(...x);norm.push(...n)}}
 function geometry(shape){
  if(geom[shape])return geom[shape];
  let pos=[],norm=[],T=(a,b,c)=>tri(a,b,c,pos,norm);
  if(shape==="box"){const v=[[-.5,-.5,-.5],[.5,-.5,-.5],[.5,.5,-.5],[-.5,.5,-.5],[-.5,-.5,.5],[.5,-.5,.5],[.5,.5,.5],[-.5,.5,.5]];for(const [a,b,c,d] of [[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[3,7,6,2],[0,1,5,4]]){T(v[a],v[b],v[c]);T(v[a],v[c],v[d])}}
  else {let rings=[];const N=48;
   if(shape==="cylinder")rings=[[-.5,.5],[.5,.5]];
   else {for(let k=0;k<=24;k++){let theta=-Math.PI/4+(3*Math.PI/4)*k/24;rings.push([(Math.sin(theta)+Math.SQRT1_2)/(1+Math.SQRT1_2)-.5,.5*Math.cos(theta)])}}
   const point=(r,i)=>[rings[r][1]*Math.cos(2*Math.PI*i/N),rings[r][0],rings[r][1]*Math.sin(2*Math.PI*i/N)];
   for(let r=0;r<rings.length-1;r++)for(let i=0;i<N;i++){let a=point(r,i),b=point(r+1,i),c=point(r+1,i+1),d=point(r,i+1);T(a,b,c);T(a,c,d)}
   for(let i=0;i<N;i++){T([0,-.5,0],point(0,i),point(0,i+1));T([0,.5,0],point(rings.length-1,i+1),point(rings.length-1,i))}
  }
  function accessor(nums,isPos){const a=new Float32Array(nums),bytes=new Uint8Array(a.buffer);let off=length;parts.push(bytes);length+=bytes.length;const vi=j.bufferViews.push({buffer:0,byteOffset:off,byteLength:bytes.length,target:34962})-1;let ac={bufferView:vi,componentType:5126,count:nums.length/3,type:"VEC3"};if(isPos){ac.min=[Infinity,Infinity,Infinity];ac.max=[-Infinity,-Infinity,-Infinity];for(let i=0;i<a.length;i++){let d=i%3;ac.min[d]=Math.min(ac.min[d],a[i]);ac.max[d]=Math.max(ac.max[d],a[i])}}return j.accessors.push(ac)-1}
  return geom[shape]={POSITION:accessor(pos,true),NORMAL:accessor(norm,false)};
 }
 function material(hex){if(matMap[hex]!==undefined)return matMap[hex];let rgb=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4));return matMap[hex]=j.materials.push({name:"V1.6 "+hex,pbrMetallicRoughness:{baseColorFactor:[...rgb,1],metallicFactor:.05,roughnessFactor:.85},doubleSided:true})-1}
 function mesh(shape,color){let key=shape+color;if(meshMap[key]!==undefined)return meshMap[key];return meshMap[key]=j.meshes.push({name:"V1.6 "+key,primitives:[{attributes:geometry(shape),material:material(color),mode:4}]})-1}
 const [ox,oz]=layout.coordinate_system.origin_world_xz;
 function node(name,shape,r,y,h,color,extras){let n={name,mesh:mesh(shape,color),translation:[ox+r.x+r.w/2,y+h/2,oz+r.z+r.d/2],scale:[r.w,h,r.d],extras};let idx=j.nodes.push(n)-1;j.scenes[j.scene||0].nodes.push(idx);return idx}
 node("V1.6 | Candidate 140x100m","box",layout.envelope,-.17,.05,"#e1e7da",{kind:"candidate"});
 for(const z of layout.zones)node("V1.6 zone | "+z.id+" "+z.name,"box",z,-.10,.05,z.color,{kind:"zone",id:z.id});
 for(const r of [...layout.roads,layout.external_access])node("V1.6 road | "+r.id,"box",r,-.04,.06,"#9aabae",{kind:"road",id:r.id});
 for(const p of layout.placements){node("V1.6 reserve | "+p.id,"box",p.reserve,-.03,.05,"#d0d7d0",{kind:"reserve",id:p.id,allowance_height_m:p.reserve.height_allowance_m});node("V1.6 equipment | "+p.id+" "+p.name,p.shape,p.body,.05,p.body.h,p.color,{kind:"body",id:p.id,tag:p.tag,zone:p.zone,operation:p.operation||null})}
 let newbin=new Uint8Array(length),off=0;for(const p of parts){newbin.set(p,off);off+=p.length}j.buffers[0].byteLength=newbin.length;
 j.asset.generator="KKL V1.6 engineering concept layout; original C04 meshes retained";
 return {j,bin:newbin}
}
const [input,layoutPath,output]=process.argv.slice(2);
const base=parseGLB(new Uint8Array(zlib.gunzipSync(fs.readFileSync(input))));
const layout=JSON.parse(fs.readFileSync(layoutPath,'utf8'));
const result=buildModel(base,layout);
fs.writeFileSync(output,zlib.gzipSync(makeGLB(result.j,result.bin),{level:9}));
