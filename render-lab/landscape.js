import {crownClusters,chooseTreeLOD} from './stable-lod.mjs?v=267';
// Only replace individually identifiable tree crowns, never terrain or equipment.
export function enhanceTrees({THREE,model,meshes,bounds}){
 const audit={candidates:0,replaced:0,skipped:0,near:0,far:0,instances:0,positionsPreserved:true,sourceNames:[],clustersPerTree:7,stableSilhouette:true};
 const entries=[],size=new THREE.Vector3(),center=new THREE.Vector3();
 for(const o of meshes){
   if(o.userData.equipmentId||o.isSkinnedMesh||o.isInstancedMesh)continue;
   const box=bounds.get(o);if(!box)continue;box.getSize(size);box.getCenter(center);
   const mats=Array.isArray(o.material)?o.material:[o.material];
   const names=[o.name,...mats.map(m=>m?.name||'')].join(' ');
   const parentName=o.parent?.name||'';
   // Material/mesh naming plus bounded crown-like shape. Exclude trunk and combined whole trees.
   const explicit=/(crown|canopy|foliage|leaf|leaves|樹冠|樹葉)/i.test(names);
   const treeNamed=/(tree|樹木|植栽)/i.test(names+' '+parentName);
   const green=mats.length===1&&mats[0]?.color&&mats[0].color.g>mats[0].color.r*1.15&&mats[0].color.g>mats[0].color.b*1.12;
   if(!(explicit||(treeNamed&&green))||/(trunk|bark|樹幹)/i.test(names))continue;
   audit.candidates++;
   if(size.x<.35||size.z<.35||size.y<.3||Math.max(size.x,size.y,size.z)>12||size.y>Math.min(size.x,size.z)*1.65||Math.max(size.x,size.z)>Math.min(size.x,size.z)*2.1){audit.skipped++;continue}
   entries.push({o,center:center.clone(),size:size.clone()});audit.sourceNames.push(o.name);
 }
 if(!entries.length)return {audit,update:()=>false};
 const root=new THREE.Group();root.name='V2.6.7 illustrative tree crowns';
 // World-space bounds are preserved: near crown clusters occupy the source ellipsoid.
 // Use deterministic variations, no unverified species or new tree positions.
 const nearGeo=new THREE.IcosahedronGeometry(1,2),farGeo=new THREE.IcosahedronGeometry(1,1);
 function soften(g){const p=g.attributes.position,n=new Float32Array(p.count*3),v=new THREE.Vector3();for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).normalize();n.set([v.x,v.y,v.z],i*3)}g.setAttribute('normal',new THREE.BufferAttribute(n,3))}
 soften(nearGeo);soften(farGeo);
 const mat=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.94,metalness:0});
 const near=new THREE.InstancedMesh(nearGeo,mat,entries.length*7),far=new THREE.InstancedMesh(farGeo,mat,entries.length*7);
 for(const m of [near,far]){m.castShadow=true;m.receiveShadow=false;m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);m.frustumCulled=false;root.add(m)}
 const dummy=new THREE.Object3D(),color=new THREE.Color(),p=new THREE.Vector3(),worldToLocal=new THREE.Matrix4().copy(model.matrixWorld).invert();
 const temp=new THREE.Matrix4();
 const offsets=crownClusters;let previousFlags=[];
 function matrix(mesh,index,e,offset,scale,seed){
   dummy.position.copy(e.center).add(p.set(offset[0]*e.size.x*.5,offset[1]*e.size.y*.5,offset[2]*e.size.z*.5));
   dummy.scale.copy(e.size).multiplyScalar(scale*.5);dummy.rotation.set(0,0,0);dummy.updateMatrix();temp.multiplyMatrices(worldToLocal,dummy.matrix);mesh.setMatrixAt(index,temp);
   color.setHSL(.275+(seed%7)*.004,.26+(seed%5)*.018,.33+(seed%9)*.014);mesh.setColorAt(index,color)
 }
 let last='';
 function update(camera,moving=false){
   const flags=entries.map((e,i)=>chooseTreeLOD(camera.position.distanceTo(e.center),previousFlags[i]));previousFlags=flags;
   const key=flags.map(x=>x?'1':'0').join('');if(key===last)return false;last=key;
   let ni=0,fi=0,nc=0;
   entries.forEach((e,i)=>{if(flags[i]){nc++;offsets.forEach((o,j)=>matrix(near,ni++,e,o,j===0?.69:.60,i*17+j*13))}else offsets.forEach((o,j)=>matrix(far,fi++,e,o,j===0?.69:.60,i*17+j*13))});
   near.count=ni;far.count=fi;for(const m of [near,far]){m.instanceMatrix.needsUpdate=true;if(m.instanceColor)m.instanceColor.needsUpdate=true}
   audit.near=nc;audit.far=fi;audit.instances=ni+fi;audit.estimatedTriangles=ni*nearGeo.attributes.position.count/3+fi*farGeo.attributes.position.count/3;return true
 }
 // Build before hiding originals. Root inherits model transform; matrices are in model space.
 near.count=0;far.count=0;model.add(root);
 for(const e of entries)e.o.visible=false;
 audit.replaced=entries.length;
 return {audit,update}
}
