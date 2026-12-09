// Concept landmark based on supplied entrance photographs and C04 road bounds.
export const LANDMARK=Object.freeze({id:'KKL-L01',x:144,z:135.7,scale:2,yawDegrees:30,height:30,bottleSpacing:48,bodyRadius:4.2,frontRoadEdgeZ:146.522,southServiceMaxZ:134.063});
export function landmarkEnvelope(){const a=LANDMARK.yawDegrees*Math.PI/180,c=Math.cos(a),s=Math.sin(a),pts=[[-14.6,-6.3],[-14.6,9.5],[14.6,-6.3],[14.6,9.5]].map(([x,z])=>[LANDMARK.x+LANDMARK.scale*(c*x+s*z),LANDMARK.z+LANDMARK.scale*(-s*x+c*z)]);const minZ=Math.min(...pts.map(p=>p[1])),maxZ=Math.max(...pts.map(p=>p[1]));return {minX:Math.min(...pts.map(p=>p[0])),maxX:Math.max(...pts.map(p=>p[0])),minZ,maxZ,frontageBoundsOverlap:maxZ>LANDMARK.frontRoadEdgeZ,serviceBoundsOverlap:minZ<LANDMARK.southServiceMaxZ,method:'conservative rotated envelope, not triangle collision'}}
export const profile=[[0,2.0],[.45,2.1],[6.7,2.1],[7.4,2.03],[8.15,1.75],[8.85,1.22],[9.6,.88],[13.4,.88],[13.4,0]];
export function radiusAt(y){for(let i=1;i<profile.length;i++){const [h,r]=profile[i], [p,q]=profile[i-1];if(y<=h&&h>p)return q+(r-q)*(y-p)/(h-p)}return .88}
export function createEntranceLandmark(THREE,renderer){
 const group=new THREE.Group();group.name='KKL-L01 Entrance landmark (illustrative)';group.position.set(LANDMARK.x,-.24,LANDMARK.z);group.scale.setScalar(LANDMARK.scale);group.rotation.y=LANDMARK.yawDegrees*Math.PI/180;
 const pickMeshes=[];
 function mat(color,metalness=0,roughness=.7){return new THREE.MeshStandardMaterial({color,metalness,roughness})}
 const silver=mat('#b6c0c3',.55,.43),gold=mat('#c9a348',.65,.44),stone=mat('#292e32',.12,.56),base=mat('#b6a78d',0,.9),grass=mat('#658448',0,.93),hedge=mat('#435f32',0,.94),water=mat('#526c42',.18,.23);
 function add(geo,material,x,y,z,name,rot=0,pick=true){const o=new THREE.Mesh(geo,material);o.position.set(x,y,z);o.rotation.y=rot;o.name=name;o.castShadow=true;o.receiveShadow=false;o.userData.equipmentId=LANDMARK.id;group.add(o);if(pick)pickMeshes.push(o);return o}
 function box(w,h,d,m,x,y,z,n,rot=0){return add(new THREE.BoxGeometry(w,h,d),m,x,y,z,n,rot)}
 function cyl(r,h,m,x,y,z,n,r2=r){return add(new THREE.CylinderGeometry(r2,r,h,64),m,x,y,z,n)}
 // Narrow entrance island lies between the south service lane and frontage road.
 box(28,.28,10.7,grass,0,.02,4.15,'Landscape island');
 const ribs=[];for(let y=0;y<13.4;y+=.16){const r=radiusAt(y);ribs.push(new THREE.Vector2(r,y),new THREE.Vector2(r+.035,y+.035),new THREE.Vector2(radiusAt(Math.min(13.39,y+.09)),Math.min(13.39,y+.09)))}
 ribs.push(new THREE.Vector2(.88,13.4),new THREE.Vector2(0,13.4));
 const bottleGeo=new THREE.LatheGeometry(ribs,64);
 const capPoints=[];for(let y=0;y<1.6;y+=.13)capPoints.push(new THREE.Vector2(.91,y),new THREE.Vector2(.94,y+.035),new THREE.Vector2(.91,Math.min(1.6,y+.09)));capPoints.push(new THREE.Vector2(.91,1.6),new THREE.Vector2(0,1.6));
 const capGeo=new THREE.LatheGeometry(capPoints,48);
 function canvasTexture(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());return t}
 const greenPaths='M5,27 L6,28 L16,28 L26,30 L35,33 L51,42 L67,33 L76,30 L96,28 L93,21 L80,22 L63,27 L51,33 L30,24 L9,21 Z M13,16 L29,19 L50,30 L73,19 L88,17 L83,11 L63,15 L51,21 L36,14 L19,11 Z M24,7 L36,10 L50,18 L52,18 L66,10 L77,8 L69,3 L56,0 L40,1 L30,4 Z';
 const redPath='M1,37 L0,57 L2,65 L7,75 L18,87 L35,96 L46,98 L46,89 L31,85 L16,72 L9,56 L9,44 L23,44 L33,47 L50,58 L62,50 L75,45 L92,43 L93,54 L85,73 L74,83 L56,89 L56,98 L70,95 L85,86 L94,76 L100,64 L102,44 L99,32 L83,32 L66,37 L51,45 L36,37 L18,32 L3,32 Z';
 function logo(ctx,x,y,size,plant=false){ctx.save();ctx.translate(x,y);ctx.scale(size/103,size/99);ctx.fillStyle=plant?'#799b48':'#009944';ctx.fill(new Path2D(greenPaths));ctx.fillStyle=plant?'#783c47':'#e71928';ctx.fill(new Path2D(redPath));ctx.restore()}
 const bottleLabel=canvasTexture(512,512,(c,w,h)=>{c.fillStyle='#ddbc5e';c.textAlign='center';c.font='bold 94px "Noto Serif TC","Microsoft JhengHei",serif';c.fillText('金門',w/2,190);c.fillText('高粱酒',w/2,300);c.strokeStyle='#d7b75c';c.lineWidth=9;c.strokeRect(32,35,448,410);c.lineWidth=5;for(const x of [48,464]){c.beginPath();c.moveTo(x,80);c.bezierCurveTo(x+(x<256?70:-70),150,x+(x<256?70:-70),350,x,410);c.stroke()}});
 const labelMat=new THREE.MeshStandardMaterial({map:bottleLabel,transparent:true,alphaTest:.25,metalness:.25,roughness:.65,depthWrite:true,side:THREE.DoubleSide});
 for(const x of [-12,12]){
  cyl(2.6,.48,base,x,.24,0,'Bottle plinth');add(bottleGeo,silver,x,.48,0,'Silver ribbed bottle');add(capGeo,gold,x,13.88,0,'Gold bottle cap');
  const g=new THREE.CylinderGeometry(2.16,2.16,4.8,32,1,true,-.98,1.96);const decal=add(g,labelMat,x,4.25,0,'Gold bottle lettering');decal.castShadow=false;
 }
 // Black sign wall with gold lettering and traced logo from the user-provided mark.
 box(19.6,2.2,.5,stone,0,1.1,.1,'Black entrance wall');
 const signTex=canvasTexture(2048,256,(c,w,h)=>{c.fillStyle='#e2c36e';c.textAlign='center';c.font='bold 84px Arial';c.fillText('KINMEN',475,95);c.font='bold 62px Arial';c.fillText('KAOLIANG LIQUOR INC.',475,174);c.font='bold 72px "Microsoft JhengHei",sans-serif';c.fillText('金門酒廠',1575,94);c.font='bold 58px "Microsoft JhengHei",sans-serif';c.fillText('實業股份有限公司',1575,178);logo(c,965,66,118)});
 const sign=add(new THREE.PlaneGeometry(19.3,2.0),new THREE.MeshStandardMaterial({map:signTex,transparent:true,alphaTest:.2,metalness:.25,roughness:.62}),0,1.1,.365,'Gold bilingual sign and logo');sign.castShadow=false;
 // Raised circular logo flowerbed, facing the road. No invented photo texture.
 const garden=cyl(4.4,.48,base,0,.24,5.4,'Circular garden rim');garden.scale.z=.78;
 const planting=cyl(4.05,.08,grass,0,.51,5.4,'Garden planting');planting.scale.z=.78;
 const flowerTex=canvasTexture(512,512,(c,w,h)=>{c.fillStyle='#ece5cd';c.beginPath();c.arc(256,256,234,0,Math.PI*2);c.fill();logo(c,42,45,428,true)});
 const flower=add(new THREE.PlaneGeometry(7.6,5.9),new THREE.MeshStandardMaterial({map:flowerTex,transparent:true,alphaTest:.3,roughness:1}),0,.565,5.4,'Logo flowerbed');flower.rotation.x=-Math.PI/2;flower.castShadow=false;
 const pool=cyl(3.4,.34,base,5.5,.17,-4.4,'Rear pool rim');pool.scale.z=.55;const surface=cyl(3.05,.045,water,5.5,.355,-4.4,'Rear pool water');surface.scale.z=.51;
 const bushGeo=new THREE.SphereGeometry(1,12,8);for(const x of [-13.4,-10,-7,-4,4,7,10,13.4]){const o=add(bushGeo,hedge,x,.42,2.0,'Low trimmed hedge');o.scale.set(1.2,.5,.65)}
 // Keep engineering equipment count separate; landmark is a selectable display overlay.
 return {group,pickMeshes,audit:{id:LANDMARK.id,anchor:[LANDMARK.x,-.24,LANDMARK.z],bottleHeightM:LANDMARK.height,bottleCount:2,bottleCenterSpacingM:LANDMARK.bottleSpacing,scale:LANDMARK.scale,yawDegrees:LANDMARK.yawDegrees,roadEnvelope:landmarkEnvelope(),placement:'C04 south/east road bounds, concept estimate',logo:'simplified trace of supplied logo',originalGLBChanged:false,roadClearanceVerified:false}}
}

// Match both members of each named original tree, then test the union of their
// horizontal bounds against the rotated landmark's individual component footprints.
// Conservative crown disk: a tree is removed as a pair, never just its canopy.
export function overlappingTreeKeys(trees,components){
 const keys=[];
 for(const [key,tree] of trees){
  const {x,z,radius}=tree;
  if(components.some(c=>{
   const dx=x-c.x,dz=z-c.z,cos=Math.cos(c.yaw),sin=Math.sin(c.yaw);
   const u=cos*dx-sin*dz,v=sin*dx+cos*dz;
   const a=Math.max(0,Math.abs(u)-c.halfX),b=Math.max(0,Math.abs(v)-c.halfZ);
   return a*a+b*b<=radius*radius
  }))keys.push(key);
 }
 return keys;
}
export function removeEntranceOverlappingTrees({THREE,meshes,bounds,entrance}){
 const pairs=new Map();
 for(const o of meshes){
  if(o.userData.equipmentId)continue;
  const match=o.name.match(/^(Context[ _]+)?Tree[ _]+(trunk|canopy|crown)[ _|]*(\d+)(?:\.\d+)?$/i);
  if(!match)continue;
  const box=bounds.get(o);if(!box)continue;
  const key=(match[1]?'context':'site')+':'+Number(match[3]);
  if(!pairs.has(key))pairs.set(key,{nodes:[],box:new THREE.Box3()});
  const t=pairs.get(key);t.nodes.push(o);t.box.union(box);
 }
 const trees=new Map();
 for(const [key,t] of pairs){
  const c=t.box.getCenter(new THREE.Vector3()),d=t.box.getSize(new THREE.Vector3());
  trees.set(key,{x:c.x,z:c.z,radius:Math.hypot(d.x,d.z)/2})
 }
 const yaw=LANDMARK.yawDegrees*Math.PI/180,components=[];
 // Use component-local AABBs, transformed into oriented horizontal rectangles.
 // Labels are excluded; the island, bottles, wall, garden, water and hedge count.
 for(const o of entrance.pickMeshes){
  if(!o.geometry||/lettering|bilingual sign|Logo flowerbed/i.test(o.name))continue;
  if(!o.geometry.boundingBox)o.geometry.computeBoundingBox();
  o.updateMatrix();
  const box=o.geometry.boundingBox.clone().applyMatrix4(o.matrix),c=box.getCenter(new THREE.Vector3()),d=box.getSize(new THREE.Vector3());
  const w=entrance.group.localToWorld(c.clone());
  components.push({x:w.x,z:w.z,halfX:d.x*LANDMARK.scale/2,halfZ:d.z*LANDMARK.scale/2,yaw})
 }
 const removedKeys=overlappingTreeKeys(trees,components),removed=new Set();
 for(const key of removedKeys)for(const o of pairs.get(key).nodes){o.visible=false;o.castShadow=false;removed.add(o)}
 return {removed,audit:{method:'tree paired trunk/canopy bounds versus oriented component envelopes',candidateTrees:pairs.size,removedTrees:removedKeys.length,removedKeys,removedMeshes:[...removed].map(o=>o.name),exactTriangleCollision:false}}
}
