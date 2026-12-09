// Photo-informed landscape reconstruction anchored to the actual C04 geometry.
// Original GLB is preserved. The previous pools/channel are replaced only in the viewer.
export const GARDEN=Object.freeze({id:'KKL-L02',welcomeRadius:36.4637,springRadius:11.0079,channelWidth:2.4,bridgeCount:3});
// Lawn runs between the two existing circular plaza envelopes. Taper at both ends.
export function lawnHalfWidth(u,L,wr,sr){if(u<wr*.67||u>L-sr*.65)return 0;return Math.min(19,Math.max(0,(u-wr*.67)*2.3),Math.max(0,(L-sr*.65-u)*2.3))}
export function oldGardenKind(name){
 const n=String(name).replace(/_/g,' ');
 if(/Welcome plaza.*outer circular rim/i.test(n))return 'welcome';
 if(/Welcome fountain basin|Central fountain curb|Central fountain island|Fountain bowl/i.test(n))return 'welcomePart';
 if(/寶月新泉.*rim/i.test(n))return 'spring';
 if(/寶月新泉.*spring pool/i.test(n))return 'springPart';
 if(/Water channel bed/i.test(n))return 'channelBed';
 if(/Continuous water/i.test(n))return 'channel';
 if(/Kinmen Kaoliang logo plaque position/i.test(n))return 'plaque';
 return null
}
// Project actual top triangles into XZ. Weld shared vertices by coordinates,
// find boundary edges, and determine outward normal from the adjacent triangle.
export function waterBoundary(triangles){
 const edges=new Map(),key=p=>p.map(v=>Math.round(v*10000)).join(',');
 for(const t of triangles){
  const [a,b,c]=t,area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(Math.abs(area)<1e-8)continue;
  for(let i=0;i<3;i++){const a=t[i],b=t[(i+1)%3],c=t[(i+2)%3],ka=key(a),kb=key(b),k=ka<kb?ka+'|'+kb:kb+'|'+ka;if(edges.has(k)){edges.get(k).count++;continue}
   const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz);if(length<1e-6)continue;
   let nx=-dz/length,nz=dx/length;if((c[0]-a[0])*nx+(c[1]-a[1])*nz>0){nx=-nx;nz=-nz}
   edges.set(k,{a,b,nx,nz,length,count:1});
  }
 }
 return [...edges.values()].filter(e=>e.count===1);
}
export function distanceToWater(p,triangles){
 let best=Infinity;
 for(const t of triangles){
  const signs=t.map((a,i)=>{const b=t[(i+1)%3];return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])});
  const area=(t[1][0]-t[0][0])*(t[2][1]-t[0][1])-(t[1][1]-t[0][1])*(t[2][0]-t[0][0]);if(Math.abs(area)<1e-8)continue;
  if(signs.every(v=>v>=-1e-8)||signs.every(v=>v<=1e-8))return 0;
  for(let i=0;i<3;i++){const a=t[i],b=t[(i+1)%3],dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz;if(l<1e-12)continue;const u=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/l));best=Math.min(best,Math.hypot(p[0]-a[0]-u*dx,p[1]-a[1]-u*dz))}
 }
 return best
}
export function bankPebbleCenters(triangles,axis,step=.37){
 const edges=waterBoundary(triangles),centers=[],minGap=.035,radius=.25;
 // Use every real lateral edge, excluding terminal cross sections. Reject
 // any candidate whose bounding sphere would intersect ANY water triangle.
 for(const e of edges){
  if(Math.abs(e.nx*axis[0]+e.nz*axis[1])>.94)continue;
  const n=Math.max(1,Math.ceil(e.length/step));
  for(let i=0;i<n;i++)for(let row=0;row<2;row++){
   const t=(i+.5)/n,offset=radius+minGap+row*.37;
   const p=[e.a[0]+(e.b[0]-e.a[0])*t+e.nx*offset,e.a[1]+(e.b[1]-e.a[1])*t+e.nz*offset];
   if(distanceToWater(p,triangles)<radius+minGap-1e-6)continue;
   if(centers.some(c=>c.row===row&&Math.hypot(c.x-p[0],c.z-p[1])<step*.58))continue;
   centers.push({x:p[0],z:p[1],row,radius});
  }
 }
 return {centers,edgeCount:edges.length,minimumClearanceM:minGap}
}

export function createWelcomeGarden(THREE,model,renderer){
 const old=[],found={};model.updateMatrixWorld(true);
 model.traverse(o=>{if(!o.isMesh)return;const k=oldGardenKind(o.name);if(k){old.push(o);if(!found[k])found[k]=o}});
 if(!found.welcome||!found.spring||!found.channel||!found.channelBed)throw Error('Expected C04 welcome landscape geometry missing; keeping originals');
 const box=o=>new THREE.Box3().setFromObject(o);
 const wb=box(found.welcome),sb=box(found.spring),w=wb.getCenter(new THREE.Vector3()),f=sb.getCenter(new THREE.Vector3());
 const wr=(wb.max.x-wb.min.x)/2,sr=(sb.max.x-sb.min.x)/2,dx=f.x-w.x,dz=f.z-w.z,L=Math.hypot(dx,dz);
 if(L<40||wr<10||sr<4)throw Error('Unexpected welcome garden source dimensions');
 const group=new THREE.Group();group.name='KKL-L02 Welcome garden photo interpretation';
 // Original world XZ positions are preserved; all overlay geometry is authored in world coordinates.
 const meshes=[],pickMeshes=[],removedTrees=new Set();
 const mat=(color,metalness=0,roughness=.8)=>new THREE.MeshStandardMaterial({color,metalness,roughness});
 const stone=mat('#a7a49a'),dark=mat('#434b4c',.08,.71),water=mat('#174e45',.28,.19),springWater=mat('#24564f',.28,.22),wood=mat('#80705d',0,.88),grass=mat('#718e50'),hedge=mat('#43682d'),metal=mat('#a9b1b3',.55,.35),black=mat('#273338',.18,.65),cream=mat('#c8c3b6'),rock=mat('#867e70',0,.95);
 function add(g,m,x,y,z,n){const o=new THREE.Mesh(g,m);o.name=n;o.position.set(x,y,z);o.userData.equipmentId=GARDEN.id;o.castShadow=true;o.receiveShadow=false;group.add(o);meshes.push(o);pickMeshes.push(o);return o}
 function cylinder(r,h,x,y,z,m,n,rTop=r){return add(new THREE.CylinderGeometry(rTop,r,h,96),m,x,y,z,n)}
 function rect(a,h,d,x,y,z,m,n,yaw=0){const o=add(new THREE.BoxGeometry(a,h,d),m,x,y,z,n);o.rotation.y=yaw;return o}
 function ring(outer,inner,height,x,y,z,m,n){
  const pts=[new THREE.Vector2(inner,0),new THREE.Vector2(outer,0),new THREE.Vector2(outer,height),new THREE.Vector2(inner,height),new THREE.Vector2(inner,0)];
  return add(new THREE.LatheGeometry(pts,96),m,x,y,z,n)
 }
 // Keep the original wide circular plaza envelope; create distinct concentric steps.
 const poolR=wr*.66,centerR=wr*.35;
 for(let i=0;i<5;i++){const r=wr-i*wr*.065;cylinder(r,.16,w.x,.08+i*.16,w.z,stone,'Welcome concentric step '+(i+1))}
 cylinder(poolR,.075,w.x,.86,w.z,water,'Welcome reflecting pool');
 ring(poolR+.65,poolR,.72,w.x,.8,w.z,dark,'Welcome dark stone basin wall');
 cylinder(centerR,2.05,w.x,1.94,w.z,rock,'Welcome central stone sculpture',centerR*.88);
 // Sloped logo face, a geometric interpretation of the supplied KKL emblem.
 const c=document.createElement('canvas');c.width=512;c.height=512;const ctx=c.getContext('2d');
 ctx.fillStyle='#817a6c';ctx.fillRect(0,0,512,512);
 let seed=193;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 for(let i=0;i<18000;i++){const g=95+Math.floor(rand()*75);ctx.fillStyle='rgba('+g+','+(g-7)+','+(g-15)+',.45)';ctx.fillRect(rand()*512,rand()*512,2+rand()*6,2+rand()*5)}
 ctx.lineJoin='round';ctx.lineCap='round';ctx.strokeStyle='#d7d2c2';ctx.lineWidth=12;
 for(let j=0;j<3;j++){ctx.beginPath();ctx.moveTo(65+j*19,115+j*48);ctx.lineTo(256,165+j*48);ctx.lineTo(447-j*19,115+j*48);ctx.stroke()}
 ctx.strokeStyle='#b35c56';ctx.lineWidth=31;ctx.beginPath();ctx.moveTo(52,260);ctx.lineTo(256,308);ctx.lineTo(460,260);ctx.bezierCurveTo(448,383,350,435,268,452);ctx.moveTo(244,452);ctx.bezierCurveTo(162,435,64,383,52,260);ctx.stroke();
 const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
 const emblem=add(new THREE.CircleGeometry(centerR*.86,96),new THREE.MeshStandardMaterial({map:tex,roughness:.93}),w.x,3.01,w.z,'Welcome KKL stone logo');emblem.rotation.x=-Math.PI/2;emblem.castShadow=false;
 // Rear spring: retain original center and radius, add dome/stone rim.
 cylinder(sr,.16,f.x,.08,f.z,stone,'Baoyue spring base');
 cylinder(sr*.81,.06,f.x,.23,f.z,springWater,'Baoyue spring reflecting water');
 ring(sr,sr*.83,.54,f.x,.16,f.z,dark,'Baoyue spring stone rim');
 const dome=add(new THREE.SphereGeometry(sr*.53,48,24,0,Math.PI*2,0,Math.PI/2),stone,f.x,.26,f.z,'Baoyue stone dome');dome.scale.y=.62;
 // Retain exact original S ribbon vertices and connectivity. Extract top-surface
 // lateral edge pairs using the existing mesh's horizontal vertices grouped by
 // source strip cross sections. If extraction fails use original water unchanged.
 const src=found.channel,geo=src.geometry,pa=geo.attributes.position;
 const raw=[];let ymax=-Infinity;for(let i=0;i<pa.count;i++){const p=new THREE.Vector3().fromBufferAttribute(pa,i).applyMatrix4(src.matrixWorld);raw.push(p);ymax=Math.max(ymax,p.y)}
 // Deduplicate top vertices; bin by progress along original pool axis.
 const tx=dx/L,tz=dz/L,nx=tz,nz=-tx,stations=new Map();
 for(const p of raw){if(p.y<ymax-.025)continue;const u=(p.x-w.x)*tx+(p.z-w.z)*tz,v=(p.x-w.x)*nx+(p.z-w.z)*nz,key=Math.round(u/.9);if(!stations.has(key))stations.set(key,[]);stations.get(key).push({u,v})}
 const path=[];for(const key of [...stations.keys()].sort((a,b)=>a-b)){const a=stations.get(key),umin=Math.min(...a.map(q=>q.u)),umax=Math.max(...a.map(q=>q.u)),vmin=Math.min(...a.map(q=>q.v)),vmax=Math.max(...a.map(q=>q.v));path.push(new THREE.Vector3(w.x+tx*(umin+umax)/2+nx*(vmin+vmax)/2,0,w.z+tz*(umin+umax)/2+nz*(vmin+vmax)/2))}
 // Keep the source water and bed as the shape reference, not a fabricated sinusoid.
 // Clone and elevate source strips to sit above original ground; no terrain cut is claimed.
 for(const [source,m,name,offset] of [[found.channelBed,cream,'Original S-channel stone bed refined',.035],[found.channel,water,'Original S-channel water refined',.08]]){
  const g=source.geometry.clone();g.applyMatrix4(source.matrixWorld);g.translate(0,offset,0);const o=add(g,m,0,0,0,name);o.castShadow=false;
 }
 // A continuous grass surface covers the middle visitor corridor, not the pools.
 // Keep grass below the original raised channel and the bridge decks.
 const lawnStart=wr*.67,lawnEnd=L-sr*.65,verts=[],uvs=[],indices=[],segments=100;
 for(let i=0;i<=segments;i++){const u=lawnStart+(lawnEnd-lawnStart)*i/segments,h=lawnHalfWidth(u,L,wr,sr);
  for(const v of [-h,h]){const x=w.x+tx*u+nx*v,z=w.z+tz*u+nz*v;verts.push(x,.105,z);uvs.push(x/11,z/11)}
  if(i<segments){const a=i*2;indices.push(a,a+2,a+1,a+1,a+2,a+3)}
 }
 const lawnGeo=new THREE.BufferGeometry();lawnGeo.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));lawnGeo.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));lawnGeo.setIndex(indices);lawnGeo.computeVertexNormals();
 // Low contrast seamless mottling, with mipmaps to avoid distant aliasing.
 const pixels=new Uint8Array(128*128*4);
 for(let j=0;j<128;j++)for(let i=0;i<128;i++){const p=(j*128+i)*4,v=.94+.025*Math.sin(i*Math.PI/16)*Math.cos(j*Math.PI/16)+.035*rand();pixels[p]=Math.round(255*v);pixels[p+1]=Math.round(255*v);pixels[p+2]=Math.round(255*v);pixels[p+3]=255}
 const lawnTex=new THREE.DataTexture(pixels,128,128);lawnTex.wrapS=lawnTex.wrapT=THREE.RepeatWrapping;lawnTex.colorSpace=THREE.SRGBColorSpace;lawnTex.magFilter=THREE.LinearFilter;lawnTex.minFilter=THREE.LinearMipmapLinearFilter;lawnTex.generateMipmaps=true;lawnTex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());lawnTex.needsUpdate=true;
 grass.map=lawnTex;grass.side=THREE.DoubleSide;grass.roughness=.96;
 const lawn=add(lawnGeo,grass,0,0,0,'Continuous S-channel lawn');lawn.castShadow=false;lawn.receiveShadow=true;
 // Add short cobble rows at each inferred lateral edge of the original channel.
 let bridgeCount=0,pebbles=0,bankAudit=null;
 if(path.length>=8){
  const curve=new THREE.CatmullRomCurve3(path);const len=curve.getLength(),N=Math.max(40,Math.ceil(len/.36));
  // Use actual indexed/nonindexed water top triangles, not approximate spline width.
  const triangles=[],idx=geo.index,count=idx?idx.count:pa.count;
  for(let i=0;i+2<count;i+=3){const t=[0,1,2].map(j=>raw[idx?idx.getX(i+j):i+j]);if(t.every(p=>p.y>=ymax-.025))triangles.push(t.map(p=>[p.x,p.z]))}
  const banks=bankPebbleCenters(triangles,[tx,tz]);bankAudit={waterTopTriangles:triangles.length,boundaryEdges:banks.edgeCount,minimumClearanceM:banks.minimumClearanceM,method:'actual projected water triangles; bounding-sphere clearance'};
  const pebGeo=new THREE.IcosahedronGeometry(1,1),pebMat=mat('#ffffff',0,.94),im=new THREE.InstancedMesh(pebGeo,pebMat,Math.max(1,banks.centers.length)),dummy=new THREE.Object3D(),color=new THREE.Color();
  for(const p of banks.centers){const sy=.12+rand()*.07;dummy.position.set(p.x,.105+sy*.85,p.z);dummy.scale.set(.17+rand()*.08,sy,.17+rand()*.08);dummy.rotation.set(0,rand()*6.28,0);dummy.updateMatrix();im.setMatrixAt(pebbles,dummy.matrix);color.setHSL(.09+rand()*.05,.08+rand()*.18,.44+rand()*.25);im.setColorAt(pebbles++,color)}
  im.count=pebbles;im.name='Channel cobblestone revetment';im.castShadow=true;im.receiveShadow=false;group.add(im);
  // Bridges cross tangent at three locations; wooden planks and supports.
  for(const t of [.23,.5,.77]){const p=curve.getPointAt(t),d=curve.getTangentAt(t),yaw=Math.atan2(d.x,d.z),normal=new THREE.Vector3(d.z,0,-d.x);const along=new THREE.Vector3(d.x,0,d.z);
   for(let j=0;j<22;j++){const q=p.clone().addScaledVector(normal,(j-10.5)*.24);rect(.23,.18,2.25,q.x,.59,q.z,wood,'Timber bridge plank',yaw)}
   for(const k of [-1,1]){const q=p.clone().addScaledVector(along,k*.82);rect(5.3,.24,.16,q.x,.38,q.z,wood,'Bridge beam',yaw)}
   bridgeCount++;
  }
 }
 // Flagpoles surrounding the main ring, paired side paths, planters and short lights.
 const axis=u=>({x:w.x+tx*u,z:w.z+tz*u});
 for(const side of [-1,1]){
  for(const u of [8,21,34]){const p=axis(u),x=p.x+nx*side*poolR*.88,z=p.z+nz*side*poolR*.88;cylinder(.14,11,x,6.3,z,metal,'Welcome flagpole',.1)}
  const pathStart=wr*.94,pathEnd=L-sr*.85,pathLen=pathEnd-pathStart,p=axis((pathStart+pathEnd)/2),yaw=Math.atan2(tx,tz);
  // Plazas are placed just outside the channel corridor but inside the old visitor zone.
  for(let u=pathStart+1;u<pathEnd-1;u+=1.55){const q=axis(u);rect(.95,.09,.95,q.x+nx*side*13.5,.16,q.z+nz*side*13.5,cream,'Individual lawn stepping stone',yaw)}
  for(let u=pathStart+2;u<pathEnd-1;u+=8){const q=axis(u),x=q.x+nx*side*16,z=q.z+nz*side*16;rect(2.6,.66,2.6,x,.33,z,stone,'Visitor planter');rect(2.25,.32,2.25,x,.82,z,hedge,'Trimmed planter hedge');const lx=q.x+nx*side*10.8,lz=q.z+nz*side*10.8;cylinder(.10,1.05,lx,.525,lz,black,'Bollard light');cylinder(.12,.18,lx,1.09,lz,cream,'Bollard diffuser')}
 }
 // Remove only original paired trees physically encroaching on the reconstructed
 // pools, paths or channel. Preserve the surrounding landscape.
 const pairs=new Map();
 model.traverse(o=>{if(!o.isMesh||o.userData.equipmentId)return;const m=o.name.match(/^(Context[ _]+)?Tree[ _]+(trunk|canopy|crown)[ _|]*(\d+)(?:\.\d+)?$/i);if(!m)return;const k=(m[1]?'context':'site')+Number(m[3]);if(!pairs.has(k))pairs.set(k,[]);pairs.get(k).push(o)});
 for(const nodes of pairs.values()){const b=new THREE.Box3();for(const o of nodes)b.union(box(o));const p=b.getCenter(new THREE.Vector3()),r=Math.max(b.max.x-b.min.x,b.max.z-b.min.z)/2;
 const u=(p.x-w.x)*tx+(p.z-w.z)*tz,v=(p.x-w.x)*nx+(p.z-w.z)*nz;
 if(Math.hypot(p.x-w.x,p.z-w.z)<poolR+r||Math.hypot(p.x-f.x,p.z-f.z)<sr+r||(u>wr&&u<L-sr&&Math.abs(Math.abs(v)-13.5)<r+1.05)||path.some(q=>Math.hypot(q.x-p.x,q.z-p.z)<r+1.7))for(const o of nodes){o.visible=false;o.castShadow=false;removedTrees.add(o)}
 }
 // Atomic replacement only after successful construction; toggling restores old water geometry.
 const oldStates=old.map(o=>({o,visible:o.visible,cast:o.castShadow}));
 function setVisible(on){group.visible=on;for(const q of oldStates){q.o.visible=on?false:q.visible;q.o.castShadow=on?false:q.cast}}
 setVisible(true);
 return {group,pickMeshes,removedTrees,setVisible,audit:{welcome:[w.x,w.z],spring:[f.x,f.z],center:[(w.x+f.x)/2,(w.z+f.z)/2],centerDistanceM:L,welcomeOuterDiameterM:wr*2,springOuterDiameterM:sr*2,sourceChannelPreserved:true,sourceChannelStations:path.length,bridgeCount,pebbles,bankAudit,lawn:{widthM:38,startM:lawnStart,endM:lawnEnd,heightM:.105,steppingStones:true},originalNodesReplaced:old.map(o=>o.name),removedTreeMeshes:[...removedTrees].map(o=>o.name),geometryStatus:'photo-based indicative landscape, no surveyed dimensions',originalGLBChanged:false}}
}
