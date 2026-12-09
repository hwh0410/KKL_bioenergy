import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {qualityProfile,RenderStats} from './performance.mjs';
import {enhanceSurfaces} from './surface-style.js?v=262';
import {enhanceTrees} from './landscape.js?v=267';
import {layerVisibility} from './stable-lod.mjs?v=267';
import {enhanceArchitecture} from './architecture.mjs?v=264';
import {createOutdoorSky,skySettings} from './outdoor-sky.mjs?v=265';
import {loadPhotographicSky,skyModes} from './photo-sky.mjs?v=268';
import {createEntranceLandmark,LANDMARK,removeEntranceOverlappingTrees} from './entrance-landmark.mjs?v=269b';
import {createWelcomeGarden,GARDEN} from './welcome-garden.mjs?v=270b';
import {captureDimensions,fitDistance} from './presentation.mjs?v=266';
const $=id=>document.getElementById(id),view=$('view'),status=$('status'),tip=$('tip');
const rootURL='../data/biogas-study-v2.4.0/';
const renderOptions=new URLSearchParams(location.search),geometryAudit={flatReceivers:0,meshCount:0,missingNormals:0,nearCoplanarCandidates:[],roofReceiversDisabled:0,groundCastersDisabled:0,roofMeshNames:[],groundMeshNames:[]};
const initialLayers=new Set(['roof','walls','frame','gaspipe','feedpipe','digestpipe','liquidpipe','recyclepipe','hotpipe','returnpipe','coolpipe','coolreturn','odorpipe','treatedpipe','flowarrows','pipehardware','liquidhardware','thermalhardware','odorhardware','fittingdetail','sharedrack','offset_supports','chp_nozzles']);
const scene=new THREE.Scene();scene.background=new THREE.Color('#dceaf5');
let renderer,controls,model,camera,sun,raf=0,locked=null,hover=null,down=null,lastPointer=null,dirty=true,shadowOn=renderOptions.get('shadow')!=='off';
const ray=new THREE.Raycaster(),mouse=new THREE.Vector2(),eq=new Map(),eqMeshes=new Map(),nodeMap=new Map(),materialsOriginal=new Map();
let groups={},allBounds,center,span,composer=null,aoPass=null,hoverFrame=0,aoFailed=false;
let csm=null,shadowMode='full-site',shadowCoverage=null,csmCameraKey='',csmOriginalChunks=null,csmMaterials=new Set(),shadowFar=500;
const sunVector=new THREE.Vector3(100,165,80).normalize(),proceduralSun=sunVector.clone();
let landscape=null,entrance=null,welcomeGarden=null,exporting=false,lastCapture=null;
let currentView='plant';
let engineeringData=null,originalGlb=null,layerChecks=new Map(),presetButtons=new Map(),labelButtons=new Map();
let profile,interaction=false,idleTimer=0,activeRatio=0,rayMeshes=[],visibleRayMeshes=[],contextLost=false,hoverTimer=0,lastPickAt=0;
const stats=new RenderStats(),worldRayBox=new THREE.Box3();const meshBounds=new Map();
function redraw(){dirty=true;if(!raf&&!document.hidden&&!contextLost)raf=requestAnimationFrame(frame)}
function setRatio(r){if(!renderer||r===activeRatio)return;activeRatio=r;renderer.setPixelRatio(r);renderer.setSize(view.clientWidth,view.clientHeight,false)}
function motion(){if(!profile||!model)return;interaction=true;setRatio(profile.motionDpr);clearTimeout(idleTimer);idleTimer=setTimeout(()=>{if(down){motion();return}interaction=false;setRatio(profile.stillDpr);redraw()},profile.idleMs);redraw()}
function tuneShadow(light){
 const sc=light.shadow.camera,texel=Math.max(sc.right-sc.left,sc.top-sc.bottom)/light.shadow.mapSize.x;
 const depth=Math.max(1,sc.far-sc.near);
 light.shadow.bias=-Math.min(.006,Math.max(.0007,texel*4/depth));
 light.shadow.normalBias=Math.min(.5,Math.max(.12,texel*2));
 light.shadow.radius=2;
 if(renderOptions.get('bias')==='high'){light.shadow.bias=-.004;light.shadow.normalBias=.45}
}
function fitWholeSiteShadow(){
 const box=allBounds,mid=box.getCenter(new THREE.Vector3()),extent=box.getSize(new THREE.Vector3()),radius=extent.length()/2;
 // Project all eight bounding corners into the light camera's orthogonal basis.
 const forward=sunVector.clone().negate(),right=new THREE.Vector3().crossVectors(forward,new THREE.Vector3(0,1,0)).normalize(),up=new THREE.Vector3().crossVectors(right,forward).normalize();
 const distance=radius+Math.max(30,radius*.2);sun.target.position.copy(mid);sun.position.copy(mid).addScaledVector(sunVector,distance);
 let xmin=Infinity,xmax=-Infinity,ymin=Infinity,ymax=-Infinity,zmin=Infinity,zmax=-Infinity;
 for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z]){
   const p=new THREE.Vector3(x,y,z).sub(mid),u=p.dot(right),v=p.dot(up),d=distance+p.dot(forward);
   xmin=Math.min(xmin,u);xmax=Math.max(xmax,u);ymin=Math.min(ymin,v);ymax=Math.max(ymax,v);zmin=Math.min(zmin,d);zmax=Math.max(zmax,d)
 }
 const pad=Math.max(8,radius*.04),sc=sun.shadow.camera;sc.left=xmin-pad;sc.right=xmax+pad;sc.bottom=ymin-pad;sc.top=ymax+pad;sc.near=Math.max(.1,zmin-pad);sc.far=zmax+pad;sc.updateProjectionMatrix();
 shadowCoverage={modelSizeM:extent.toArray(),singleMapWidthM:sc.right-sc.left,singleMapHeightM:sc.top-sc.bottom,depthM:sc.far-sc.near,allEightCornersCovered:true};
 renderer.shadowMap.needsUpdate=true;
}
function disableCSM(){
 if(csm){for(const l of csm.lights)l.shadow.dispose();csm.remove();csm.dispose();csm=null}
 if(csmOriginalChunks){Object.assign(THREE.ShaderChunk,csmOriginalChunks);csmOriginalChunks=null}
 for(const m of csmMaterials)m.needsUpdate=true;csmMaterials.clear();
 if(!sun.parent)scene.add(sun,sun.target);sun.castShadow=shadowOn;renderer.shadowMap.enabled=shadowOn;renderer.shadowMap.needsUpdate=true;shadowMode='full-site';csmCameraKey='';
}
function updateCSM(){
 if(!csm)return;
 camera.updateMatrixWorld(true);
 const key=[...camera.matrixWorld.elements,...camera.projectionMatrix.elements].join(',');
 if(key!==csmCameraKey){csmCameraKey=key;
 const proj=camera.projectionMatrix.elements.join(',');
 if(csm._kklProjection!==proj){csm._kklProjection=proj;csm.updateFrustums();for(const l of csm.lights)tuneShadow(l)}
 csm.update();renderer.shadowMap.needsUpdate=true}
}
async function enableCSM(){
 if(csm||!shadowOn||!profile.ao||renderOptions.get('shadow')!=='csm')return;
 try{
  const {CSM}=await import('three/addons/csm/CSM.js');if(!shadowOn||contextLost)return;
  csmOriginalChunks={lights_fragment_begin:THREE.ShaderChunk.lights_fragment_begin,lights_pars_begin:THREE.ShaderChunk.lights_pars_begin};
  // All cascades represent one sun. Remove the original direct light to avoid double lighting.
  csm=new CSM({camera,parent:scene,cascades:3,maxFar:shadowFar,mode:'practical',shadowMapSize:2048,shadowBias:-.000035,lightDirection:sunVector.clone().negate(),lightIntensity:sun.intensity,lightNear:1,lightFar:shadowFar*3,lightMargin:shadowFar});
  csm.fade=true;
  for(const l of csm.lights){l.color.copy(sun.color);tuneShadow(l)}
  model.traverse(o=>{if(!o.isMesh)return;for(const m of Array.isArray(o.material)?o.material:[o.material]){if(!m||csmMaterials.has(m))continue;csmMaterials.add(m);csm.setupMaterial(m);m.needsUpdate=true}});
  scene.remove(sun,sun.target);sun.shadow.dispose();csm.updateFrustums();csmCameraKey='';updateCSM();shadowMode='csm-3';renderer.shadowMap.needsUpdate=true;redraw()
 }catch(e){console.warn('CSM fallback',e);disableCSM();redraw()}
}
function frame(){raf=0;if(!renderer||contextLost||document.hidden||!dirty)return;dirty=false;
 const t=performance.now();let mode='basic';
 try{
  if(landscape?.update(camera,interaction))renderer.shadowMap.needsUpdate=true;
  updateCSM();
  if(composer&&!interaction&&!down&&!aoFailed){try{composer.render();mode='ao'}catch(e){console.warn('AO fallback',e);aoFailed=true;for(const p of composer.passes)p.dispose?.();composer.dispose();composer=null;status.textContent='3D 已載入｜基本日照陰影（AO 已停用）';renderer.setRenderTarget(null);renderer.render(scene,camera)}}
  else{renderer.setRenderTarget(null);renderer.render(scene,camera)}
  updateLabelPositions();stats.recordFrame(performance.now()-t,mode,renderer.info.render.calls,renderer.info.render.triangles);
 }catch(e){if(csm){console.warn('CSM render fallback',e);disableCSM();redraw();return}console.error('Render failure',e);status.textContent='3D 渲染失敗：'+e.message+'。請重新載入或使用備援檢視器。'}
}
function refreshPickList(){visibleRayMeshes=rayMeshes.filter(visible);stats.visibleMeshes=visibleRayMeshes.length}
function syncLayerVisibility(){const enabled=new Set([...layerChecks].filter(([,c])=>c.checked).map(([k])=>k));for(const [i,on] of layerVisibility(groups,enabled)){const node=nodeMap.get(i);if(node)node.visible=on}refreshPickList();renderer.shadowMap.needsUpdate=true;redraw()}
function cancelHover(){lastPointer=null;if(hoverFrame){cancelAnimationFrame(hoverFrame);hoverFrame=0}if(hoverTimer){clearTimeout(hoverTimer);hoverTimer=0}}
function scheduleHover(){if(hoverFrame||hoverTimer||!lastPointer||interaction||down||locked)return;
 const delay=Math.max(0,profile.pickIntervalMs-(performance.now()-lastPickAt));
 if(delay>1){hoverTimer=setTimeout(()=>{hoverTimer=0;scheduleHover()},delay);return}
 hoverFrame=requestAnimationFrame(()=>{hoverFrame=0;const p=lastPointer;if(!p||locked||down||interaction)return;lastPickAt=performance.now();const id=pick(p.x,p.y);if(id!==hover){hover=id;setHighlight(id)}showTip(id,p.x,p.y);renderer.domElement.style.cursor=id?'pointer':'grab'})
}
function visible(o){for(let p=o;p;p=p.parent)if(!p.visible)return false;return true}
function label(e){if(e?.id===GARDEN.id)return '迎賓水池—S 型水道—寶月新泉｜照片導向景觀重建（概念）';if(e?.id===LANDMARK.id)return '金寧廠入口雙酒瓶地標｜桃園路 × 盤果路｜瓶高約 30 m（概念估計）';return e.id+'｜'+e.name+'｜'+e.zone+' 區｜'+e.size_m.map(v=>Number(v.toFixed(2))).join(' × ')+' m｜'+e.ports+' 個概念介面'+(e.operation?'｜'+e.operation:'')}
function setHighlight(id){for(const [m,c] of materialsOriginal)m.emissive.copy(c);materialsOriginal.clear();if(id){for(const mesh of eqMeshes.get(id)||[]){for(const m of Array.isArray(mesh.material)?mesh.material:[mesh.material]){if(!m?.emissive||materialsOriginal.has(m))continue;materialsOriginal.set(m,m.emissive.clone());m.emissive.setRGB(.025,.13,.15)}}}redraw()}
function showTip(id,x,y){const e=eq.get(id);if(!e){tip.hidden=true;return}tip.replaceChildren();const title=document.createElement('strong');title.textContent=e.id+'｜'+e.name;if(id===GARDEN.id)tip.append(title,document.createTextNode('圓池、卵石水道、木棧橋、旗桿及植栽'),document.createElement('br'),document.createTextNode('原模型位置保留；細節尺寸為概念值'));else if(id===LANDMARK.id)tip.append(title,document.createTextNode('桃園路 × 盤果路｜雙酒瓶、主牆與景觀花圃'),document.createElement('br'),document.createTextNode('視覺調整高度 30 m；位置待現地核對'));else tip.append(title,document.createTextNode(e.zone+' 區｜'+e.size_m.join(' × ')+' m'),document.createElement('br'),document.createTextNode(e.ports+' 個概念介面'+(e.operation?'｜'+e.operation:'')),document.createElement('br'),document.createTextNode(locked?'已鎖定｜點空白或 Esc 解除':'點擊鎖定'));tip.hidden=false;const r=view.getBoundingClientRect();tip.style.left=Math.max(5,Math.min(x-r.left+12,r.width-tip.offsetWidth-5))+'px';tip.style.top=Math.max(5,Math.min(y-r.top+12,r.height-tip.offsetHeight-5))+'px'}
function clear(){locked=null;hover=null;tip.hidden=true;setHighlight(null);$('selection').textContent='滑鼠移至設備查看資訊，點擊鎖定。';}
function pick(x,y){if(!model)return null;const r=renderer.domElement.getBoundingClientRect();mouse.set((x-r.left)/r.width*2-1,-(y-r.top)/r.height*2+1);ray.setFromCamera(mouse,camera);const t=performance.now(),candidates=[];for(const mesh of visibleRayMeshes){const box=meshBounds.get(mesh);if(!box||ray.ray.intersectsBox(box))candidates.push(mesh)}
 const hits=ray.intersectObjects(candidates,false);stats.recordPick(performance.now()-t,candidates.length,visibleRayMeshes.length);for(const hit of hits){let id=hit.object.userData.equipmentId;return eq.has(id)?id:null}return null}
function fit(top=false){if(!allBounds)return;currentView=top?'top':'plant';controls.target.copy(center);camera.position.copy(center).add(new THREE.Vector3(top?0:span*.85,top?span*1.65:span*.82,top?.01:span*1.05));camera.near=1;camera.far=shadowFar;camera.updateProjectionMatrix();controls.update();redraw()}
function focus(id){if(id===GARDEN.id){showView('garden');return}if(id===LANDMARK.id){showView('entrance');return}const e=eq.get(id);if(!e)return;currentView='equipment';locked=id;hover=id;setHighlight(id);$('selection').textContent=label(e);tip.hidden=true;const target=new THREE.Vector3(...e.target);const d=Math.max(...e.size_m)*2.8;controls.target.copy(target);camera.position.copy(target).add(new THREE.Vector3(d*.8,d*.55,d));controls.update();redraw()}
function showView(mode){
 if(!allBounds||!model)return;
 if(mode==='plant'||mode==='top'){fit(mode==='top');return}
 if(mode==='equipment'){const id=locked||$('equipment').value;if(eq.has(id))focus(id);return}
 currentView=mode;
 if(mode==='site'){
  const target=allBounds.getCenter(new THREE.Vector3()),radius=allBounds.getSize(new THREE.Vector3()).length()/2;
  const direction=new THREE.Vector3(.85,.95,1.05).normalize();
  const d=fitDistance(radius,camera.fov,camera.aspect);
  controls.maxDistance=Math.max(controls.maxDistance,d*1.2);
  controls.target.copy(target);camera.position.copy(target).addScaledVector(direction,d);
  camera.far=Math.max(shadowFar,d+radius*2);camera.near=1;
 }else if(mode==='entrance'&&entrance){
  entrance.group.visible=true;$('entranceLayer').checked=true;refreshPickList();renderer.shadowMap.needsUpdate=true;const angle=LANDMARK.yawDegrees*Math.PI/180,offset=new THREE.Vector3(15,7.5,43).multiplyScalar(LANDMARK.scale).applyAxisAngle(new THREE.Vector3(0,1,0),angle);controls.target.set(LANDMARK.x,5.5*LANDMARK.scale,LANDMARK.z);camera.position.set(LANDMARK.x+offset.x,offset.y,LANDMARK.z+offset.z);camera.near=.2;camera.far=shadowFar;clear();$('selection').textContent=label(eq.get(LANDMARK.id));
 }else if((mode==='garden'||mode==='garden-eye')&&welcomeGarden){
  welcomeGarden.setVisible(true);$('gardenLayer').checked=true;refreshPickList();renderer.shadowMap.needsUpdate=true;const a=welcomeGarden.audit;controls.target.set(a.center[0],mode==='garden'?1:2,a.center[1]);if(mode==='garden'){camera.position.set(a.center[0]-88,112,a.center[1]-116)}else{camera.position.set(a.center[0]-9,2.2,a.welcome[1]-48)}camera.near=.2;camera.far=shadowFar;clear();$('selection').textContent=label(eq.get(GARDEN.id));
 }else if(mode==='ground'){
  // Conceptual viewing station on the western internal access road; not a verified pedestrian path.
  const [x,z]=engineeringData.origin_world_xz;
  camera.position.set(x+35,1.7,z+15);controls.target.set(x+35,2.7,z+45);camera.near=.15;camera.far=shadowFar;
 }else return;
 camera.updateProjectionMatrix();controls.update();redraw()
}
async function exportImage(){
 if(exporting||!model||contextLost)return;
 exporting=true;const button=$('capture'),oldText=button.textContent;button.disabled=true;button.textContent='輸出中…';
 const oldStatus=status.textContent;
 try{
  const canvas=renderer.domElement,gl=renderer.getContext(),vp=gl.getParameter(gl.MAX_VIEWPORT_DIMS);
  const max=Math.min(renderer.capabilities.maxTextureSize,gl.getParameter(gl.MAX_RENDERBUFFER_SIZE),vp[0],vp[1]);
  const {width,height}=captureDimensions(view.clientWidth,view.clientHeight,Number($('captureSize').value),max);
  const previous=renderer.getSize(new THREE.Vector2()),ratio=renderer.getPixelRatio(),previousAspect=camera.aspect;
  let blobPromise;
  try{
   // Preserve current composition and layer selection. Export scene only, not DOM labels or panels.
   renderer.setPixelRatio(1);renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();
   if(landscape?.update(camera,false))renderer.shadowMap.needsUpdate=true;
   updateCSM();renderer.setRenderTarget(null);renderer.render(scene,camera);
   blobPromise=new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(Error('PNG 編碼失敗')),'image/png'));
  }finally{
   renderer.setPixelRatio(ratio);renderer.setSize(previous.x,previous.y,false);camera.aspect=previousAspect;camera.updateProjectionMatrix();csmCameraKey='';redraw()
  }
  const blob=await blobPromise,u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;
  a.download='KKL_V2.7.0b_'+currentView+'_'+width+'x'+height+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(u),10000);
  lastCapture={width,height,bytes:blob.size,view:currentView,mode:'native-render'};status.textContent='V2.7.0b｜PNG 已產生 '+width+' × '+height+' px';
 }catch(e){console.warn('Capture failed',e);status.textContent='PNG 輸出失敗：'+e.message}
 finally{exporting=false;button.disabled=false;button.textContent=oldText}
}
function applyPreset(name){
 const presets={展示:new Set(['roof','walls','frame']),製程:initialLayers,校核:new Set(Object.keys(groups).filter(k=>!k.startsWith('ug_')&&k!=='roof'&&k!=='walls'&&k!=='flowarrows')),全部:new Set(Object.keys(groups))};
 const wanted=presets[name];if(!wanted)return;clear();
 // A node shared by layers is visible only if every assigned layer is enabled.
 const hidden=new Set();for(const [k,ids] of Object.entries(groups)){const on=wanted.has(k);if(layerChecks.has(k))layerChecks.get(k).checked=on;for(const i of ids)if(!on)hidden.add(i)}
 for(const ids of Object.values(groups))for(const i of ids){const o=nodeMap.get(i);if(o)o.visible=!hidden.has(i)}
 for(const [k,b] of presetButtons)b.classList.toggle('active',k===name);
 refreshPickList();renderer.shadowMap.needsUpdate=true;redraw()
}
function updateLabelPositions(){
 if(!engineeringData||!camera)return;const mode=$('labelMode').value;const p=new THREE.Vector3();camera.updateMatrixWorld();
 for(const e of eq.values()){
   const show=mode==='all'||(mode==='major'&&(e.major||e.id===locked))||(mode==='selected'&&e.id===locked);
   let b=labelButtons.get(e.id);if(!show){if(b)b.hidden=true;continue}
   if(!b){b=document.createElement('button');b.textContent=e.id+' '+e.name;b.onclick=()=>focus(e.id);$('labels').append(b);labelButtons.set(e.id,b)}
   p.fromArray(e.position).project(camera);b.hidden=p.z<-1||p.z>1||Math.abs(p.x)>1||Math.abs(p.y)>1||!(eqMeshes.get(e.id)||[]).some(visible);
   if(!b.hidden){b.style.left=(p.x*.5+.5)*view.clientWidth+'px';b.style.top=(-p.y*.5+.5)*view.clientHeight+'px'}
 }
}
function setLayers(){for(const [k,indices] of Object.entries(groups)){const on=initialLayers.has(k);for(const i of indices){const node=nodeMap.get(i);if(node)node.visible=on}const l=document.createElement('label'),c=document.createElement('input');c.type='checkbox';c.checked=on;layerChecks.set(k,c);c.onchange=()=>{for(const b of presetButtons.values())b.classList.remove('active');clear();syncLayerVisibility()};const names={roof:'屋頂',walls:'外牆',frame:'鋼構',gaspipe:'沼氣管線',feedpipe:'進料管線',digestpipe:'消化物管線',hotpipe:'熱水供應',returnpipe:'熱水回流',coolpipe:'冷卻水供應',coolreturn:'冷卻水回流',qaflags:'校核標記'};l.append(c,document.createTextNode(names[k]||k));$('layers').append(l)}}
async function start(){
 if(!('DecompressionStream'in window))throw Error('瀏覽器不支援 gzip 解壓縮');
 renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'high-performance'});profile=qualityProfile({dpr:devicePixelRatio,maxTexture:renderer.capabilities.maxTextureSize,coarse:matchMedia('(pointer:coarse)').matches,cores:navigator.hardwareConcurrency||4,viewportPixels:view.clientWidth*view.clientHeight});activeRatio=profile.stillDpr;renderer.setPixelRatio(activeRatio);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.98;renderer.shadowMap.enabled=shadowOn;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.debug.onShaderError=(gl,program,vs,fs)=>{console.error('Shader error',gl.getProgramInfoLog(program),gl.getShaderInfoLog(vs),gl.getShaderInfoLog(fs));if(csm)throw Error('CSM shader compilation failed')};renderer.shadowMap.autoUpdate=false;view.prepend(renderer.domElement);
 camera=new THREE.PerspectiveCamera(42,1,.1,5000);camera.position.set(300,250,300);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;controls.addEventListener('change',()=>{if(model)motion();else redraw()});
 const resize=()=>{const w=view.clientWidth,h=view.clientHeight;if(w<1||h<1)return;profile=qualityProfile({dpr:devicePixelRatio,maxTexture:renderer.capabilities.maxTextureSize,coarse:matchMedia('(pointer:coarse)').matches,cores:navigator.hardwareConcurrency||4,viewportPixels:w*h});activeRatio=interaction?profile.motionDpr:profile.stillDpr;renderer.setPixelRatio(activeRatio);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();if(composer){composer.setPixelRatio(profile.aoDpr);composer.setSize(w,h)}csmCameraKey='';redraw()};new ResizeObserver(resize).observe(view);resize();
 const naturalSky=renderOptions.get('sky')!=='original',skyConfig=skySettings(naturalSky);
 let skyAudit={mode:naturalSky?'natural':'original',background:'solid',reflection:'procedural',fog:false};
 const pmrem=new THREE.PMREMGenerator(renderer);
 // Procedural floating-point equirectangular sky, no network/HDR parser dependency.
 try{
   if(naturalSky){
     const {background,environment}=createOutdoorSky(THREE,sunVector);
     try{scene.environment=pmrem.fromEquirectangular(environment).texture;scene.background=background;skyAudit.background='directional-gradient'}catch(e){background.dispose();throw e}finally{environment.dispose()}
   }else{
   const w=256,h=128,arr=new Float32Array(w*h*4),sunDir=new THREE.Vector3(100,165,80).normalize();
   for(let y=0;y<h;y++){const theta=Math.PI*(y+.5)/h;for(let x=0;x<w;x++){
     const phi=2*Math.PI*(x+.5)/w,dx=-Math.cos(phi)*Math.sin(theta),dy=Math.cos(theta),dz=Math.sin(phi)*Math.sin(theta);
     const t=Math.max(0,dy),dot=Math.max(0,dx*sunDir.x+dy*sunDir.y+dz*sunDir.z);
     const sky=dy>=0?[.42+.08*t,.51+.13*t,.64+.22*t]:[.23,.21,.18];
     const glow=.85*Math.pow(dot,20)+8*Math.pow(dot,420),i=(y*w+x)*4;
     arr[i]=sky[0]+glow;arr[i+1]=sky[1]+glow*.91;arr[i+2]=sky[2]+glow*.76;arr[i+3]=1;
   }}
   const tex=new THREE.DataTexture(arr,w,h,THREE.RGBAFormat,THREE.FloatType);tex.mapping=THREE.EquirectangularReflectionMapping;tex.needsUpdate=true;
   scene.environment=pmrem.fromEquirectangular(tex).texture;tex.dispose();
   }
 }catch(e){console.warn('Outdoor reflection fallback',e);const room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;room.dispose();skyAudit.reflection='room-fallback';scene.background=new THREE.Color('#dceaf5')}
 scene.environmentIntensity=skyConfig.environment;renderer.toneMappingExposure=skyConfig.exposure;pmrem.dispose();
 const hemisphere=new THREE.HemisphereLight(skyConfig.skyLight,skyConfig.groundLight,skyConfig.hemisphere);scene.add(hemisphere);sun=new THREE.DirectionalLight(skyConfig.sunColor,skyConfig.sunIntensity);sun.castShadow=shadowOn;scene.add(sun,sun.target);$('sun').classList.toggle('active',shadowOn);
 status.textContent='下載工程模型與設備資料…';
 const [mr,dr]=await Promise.all([fetch(rootURL+'model.glb.gz'),fetch(rootURL+'visual-data.json')]);if(!mr.ok||!dr.ok)throw Error('模型或資料下載失敗 HTTP '+mr.status+'/'+dr.status);
 const data=await dr.json();engineeringData=data;for(const e of data.equipment)eq.set(e.id,e);
 $('metrics').textContent=data.equipment.length+' 件設備｜'+data.qa.connected+'/'+data.qa.requested+' 概念接點｜'+Number(data.qa.process_length_m).toLocaleString()+' m 製程管線｜'+data.issues.length+' 筆校核警示';
 const buf=await new Response(mr.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();originalGlb=buf;status.textContent='解析 GLB 模型…';
 const gltf=await new GLTFLoader().parseAsync(buf,'');model=gltf.scene;scene.add(model);groups=gltf.parser.json.extras?.civil_layers||{};
 // GLTFLoader associations preserve original glTF node indices, including nested meshes.
 model.traverse(o=>{const a=gltf.parser.associations.get(o);if(a?.nodes!==undefined)nodeMap.set(a.nodes,o);if(o.isMesh){if(o.userData.equipmentId!==LANDMARK.id){o.castShadow=true;o.receiveShadow=true;}const mats=Array.isArray(o.material)?o.material:[o.material];const named=mats.find(m=>m?.name?.startsWith('KKL_EQ|'));let id=named?.name.split('|')[1];if(!id){for(let p=o;p;p=p.parent){if(eq.has(p.userData?.id)){id=p.userData.id;break}}}if(eq.has(id)){o.userData.equipmentId=id;if(!eqMeshes.has(id))eqMeshes.set(id,[]);eqMeshes.get(id).push(o)}}});
 // Cover every model vertex including existing site and hidden engineering layers.
 entrance=createEntranceLandmark(THREE,renderer);model.add(entrance.group);eq.set(LANDMARK.id,{id:LANDMARK.id,name:'金寧廠入口雙酒瓶地標',position:[LANDMARK.x,18,LANDMARK.z],target:[LANDMARK.x,11,LANDMARK.z],size_m:[56,30,30],major:false});eqMeshes.set(LANDMARK.id,entrance.pickMeshes);
 model.updateMatrixWorld(true);
 try{
  welcomeGarden=createWelcomeGarden(THREE,model,renderer);
  if(welcomeGarden){model.add(welcomeGarden.group);const a=welcomeGarden.audit;eq.set(GARDEN.id,{id:GARDEN.id,name:'迎賓水池與 S 型水道',position:[a.center[0],4,a.center[1]],target:[a.center[0],2,a.center[1]],size_m:[73,12,140],major:false});eqMeshes.set(GARDEN.id,welcomeGarden.pickMeshes)}
 }catch(e){console.warn('Welcome garden enhancement skipped',e)}
 model.updateMatrixWorld(true);allBounds=new THREE.Box3().setFromObject(model);
 const wholeSize=allBounds.getSize(new THREE.Vector3()),wholeDiagonal=wholeSize.length();
 // Aerial perspective only at distant site scale; never obscure the process view.
 if(naturalSky&&renderOptions.get('fog')!=='off'){const near=Math.max(350,wholeDiagonal*.85),far=Math.max(near+400,wholeDiagonal*3.2);scene.fog=new THREE.Fog('#c9dce7',near,far);skyAudit.fog={nearM:near,farM:far};}
 const [ox,oz]=data.origin_world_xz;const plantCenter=new THREE.Vector3(ox+70,7,oz+50);
 shadowFar=Math.max(500,wholeDiagonal*4);camera.far=shadowFar;camera.updateProjectionMatrix();controls.maxDistance=wholeDiagonal*2;fitWholeSiteShadow();
 const size=profile.shadowSize;sun.shadow.mapSize.set(size,size);tuneShadow(sun);
 model.updateMatrixWorld(true);model.traverse(o=>{if(!o.isMesh)return;rayMeshes.push(o);if(o.isSkinnedMesh||o.isInstancedMesh)return;const g=o.geometry;if(!g.boundingBox)g.computeBoundingBox();if(g.boundingBox)meshBounds.set(o,worldRayBox.copy(g.boundingBox).applyMatrix4(o.matrixWorld).clone())});
 // Treat broad, thin horizontal ground/slab surfaces as receivers, not casters.
 // Audit overlapping horizontal bounds without deleting or moving engineering geometry.
 const flats=[];
 const roofRoots=new Set((groups.roof||[]).map(i=>nodeMap.get(i)).filter(Boolean));
 const isRoofLayer=o=>{for(let p=o;p;p=p.parent)if(roofRoots.has(p))return true;return false};
 const cleanSurfaces=renderOptions.get('surfaces')!=='original';
 for(const o of rayMeshes){
  geometryAudit.meshCount++;if([LANDMARK.id,GARDEN.id].includes(o.userData.equipmentId))continue;if(!o.geometry.attributes.normal)geometryAudit.missingNormals++;
  const box=meshBounds.get(o);if(!box)continue;const d=box.getSize(new THREE.Vector3());
  if(d.x>=3&&d.z>=3&&d.y<=.15){o.castShadow=false;geometryAudit.flatReceivers++;flats.push({name:o.name||o.uuid,box})}
  const mats=Array.isArray(o.material)?o.material:[o.material];
  const names=[o.name,...mats.map(m=>m?.name||'')];for(let p=o.parent;p&&p!==model;p=p.parent)names.push(p.name);
  const key=names.join(' ').toLowerCase();
  const ground=/(?:ground|terrain|grass|landscape \| green|site base|site slab|road surface)/i.test(key)||(d.x>=15&&d.z>=15&&d.y<=.35&&box.max.y<=1);
  const roof=isRoofLayer(o)||/(?:roofblue|roof|屋頂)/i.test(key)&&!o.userData.equipmentId;
  if(cleanSurfaces&&ground){o.castShadow=false;geometryAudit.groundCastersDisabled++;geometryAudit.groundMeshNames.push(o.name)}
  // Architectural roofs keep casting real shadows onto ground/walls, but no self-receiving.
  // Existing buildings may be single solid meshes; leave their side shadows intact unless roof-specific.
  if(cleanSurfaces&&roof){o.receiveShadow=false;o.castShadow=true;geometryAudit.roofReceiversDisabled++;geometryAudit.roofMeshNames.push(o.name)}
  // Closed surfaces cast from their back faces, suppressing front-face depth self-intersection.
  // Preserve double-sided thin surfaces and their authored shadow behavior.
  for(const m of Array.isArray(o.material)?o.material:[o.material])if(m&&m.side===THREE.FrontSide)m.shadowSide=THREE.BackSide;
 }
 for(let i=0;i<flats.length;i++)for(let j=i+1;j<flats.length;j++){
  const a=flats[i],b=flats[j],x=Math.min(a.box.max.x,b.box.max.x)-Math.max(a.box.min.x,b.box.min.x),z=Math.min(a.box.max.z,b.box.max.z)-Math.max(a.box.min.z,b.box.min.z);
  if(x>.1&&z>.1&&Math.abs(a.box.max.y-b.box.max.y)<.015)geometryAudit.nearCoplanarCandidates.push({a:a.name,b:b.name,overlapBoundsM2:+(x*z).toFixed(3),topDeltaM:+Math.abs(a.box.max.y-b.box.max.y).toFixed(5)})
 }
 // Visual-only material pass; original GLB buffer remains the download source.
 const styleAudit=renderOptions.get('materials')==='original'?{disabled:true}:enhanceSurfaces({THREE,renderer,meshes:rayMeshes.filter(o=>![LANDMARK.id,GARDEN.id].includes(o.userData.equipmentId)),bounds:meshBounds,sourceMaterials:gltf.parser.json.materials||[]});
 const architectureAudit=renderOptions.get('architecture')==='original'?{disabled:true}:enhanceArchitecture({THREE,meshes:rayMeshes.filter(o=>![LANDMARK.id,GARDEN.id].includes(o.userData.equipmentId)),bounds:meshBounds,nodeMap,groups,model});
 const entranceTreeCleanup=removeEntranceOverlappingTrees({THREE,meshes:rayMeshes,bounds:meshBounds,entrance});
 entrance.audit.treeCleanup=entranceTreeCleanup.audit;
 if(renderOptions.get('trees')!=='original'){try{landscape=enhanceTrees({THREE,model,meshes:rayMeshes.filter(o=>!entranceTreeCleanup.removed.has(o)&&!welcomeGarden?.removedTrees.has(o)),bounds:meshBounds});}catch(e){console.warn('Landscape enhancement skipped',e)}}
 $('gardenLayer').disabled=!welcomeGarden;$('gardenFocus').disabled=!welcomeGarden;
 $('gardenLayer').onchange=e=>{welcomeGarden?.setVisible(e.target.checked);clear();refreshPickList();renderer.shadowMap.needsUpdate=true;redraw()};$('gardenFocus').onclick=()=>showView('garden');
 $('entranceLayer').onchange=e=>{entrance.group.visible=e.target.checked;clear();refreshPickList();renderer.shadowMap.needsUpdate=true;redraw()};$('entranceFocus').onclick=()=>showView('entrance');
 setLayers();for(const name of ['展示','製程','校核','全部']){const b=document.createElement('button');b.textContent=name;b.onclick=()=>applyPreset(name);$('presets').append(b);presetButtons.set(name,b)}applyPreset('製程');refreshPickList();allBounds=new THREE.Box3().setFromObject(model);center=plantCenter;span=140;
 fit();renderer.shadowMap.needsUpdate=true;redraw();
 $('viewPreset').onchange=e=>{showView(e.target.value);e.target.value=''};$('capture').onclick=exportImage;$('capture').disabled=false;$('viewPreset').disabled=false;
 const select=$('equipment');function fill(){select.replaceChildren();const q=$('search').value.trim().toLowerCase();for(const e of eq.values()){if(!(e.id+' '+e.name).toLowerCase().includes(q))continue;const opt=document.createElement('option');opt.value=e.id;opt.textContent=e.id+' '+e.name;select.append(opt)}}fill();$('search').oninput=fill;$('focus').onclick=()=>focus(select.value);
 $('fit').onclick=()=>fit();$('top').onclick=()=>fit(true);$('zoomIn').onclick=()=>{camera.position.sub(controls.target).multiplyScalar(.8).add(controls.target);controls.update();motion()};$('zoomOut').onclick=()=>{camera.position.sub(controls.target).multiplyScalar(1.25).add(controls.target);controls.update();motion()};$('download').onclick=()=>{const u=URL.createObjectURL(new Blob([originalGlb],{type:'model/gltf-binary'}));const a=document.createElement('a');a.href=u;a.download='KKL_bioenergy_v2.4.1.glb';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};$('labelMode').onchange=redraw;const issueNames={maintenance_reserve_encroachment:'維修預留侵入',road_clearance_reservation:'道路預留淨空',wall_penetration_pending:'穿牆待設計',support_spacing_candidate:'支撐間距',unresolved_port:'待確認介面'};for(const q of data.issues.slice().sort((a,b)=>Number(b.priority==='high')-Number(a.priority==='high'))){const opt=document.createElement('option');opt.value=q.id;opt.textContent=q.id+' '+(issueNames[q.kind]||q.kind)+' '+(q.network||'');$('issues').append(opt)}$('issueFocus').onclick=()=>{const q=data.issues.find(x=>x.id===$('issues').value);if(!q||!q.point)return;applyPreset('校核');const [x,z]=data.origin_world_xz,p=new THREE.Vector3(q.point[0]+x,q.point[1],q.point[2]+z);controls.target.copy(p);camera.position.copy(p).add(new THREE.Vector3(12,10,15));controls.update();$('selection').textContent=q.id+'｜'+(issueNames[q.kind]||q.kind)+'｜'+(q.network||'')+'｜'+(q.equipment||q.port_id||'概念篩選警示');redraw()};$('sun').onclick=()=>{shadowOn=!shadowOn;if(!shadowOn)disableCSM();sun.castShadow=shadowOn;renderer.shadowMap.enabled=shadowOn;$('sun').classList.toggle('active',shadowOn);renderer.shadowMap.needsUpdate=true;redraw();if(shadowOn)enableCSM()};
 const canvas=renderer.domElement;canvas.addEventListener('pointerdown',e=>{down={x:e.clientX,y:e.clientY,button:e.button};cancelHover();if(!locked){tip.hidden=true;hover=null;setHighlight(null)}motion()});canvas.addEventListener('pointermove',e=>{if(down||locked||e.buttons||e.pointerType==='touch'||interaction)return;lastPointer={x:e.clientX,y:e.clientY};scheduleHover()});
 canvas.addEventListener('pointerleave',()=>{cancelHover();if(!locked){hover=null;tip.hidden=true;setHighlight(null)}});canvas.addEventListener('pointercancel',()=>{down=null;cancelHover();if(!locked)clear();motion()});window.addEventListener('pointerup',()=>{if(down){down=null;motion()}});window.addEventListener('blur',()=>{down=null;cancelHover();if(!locked)clear();motion()});
 canvas.addEventListener('pointerup',e=>{const p=down;down=null;motion();if(!p||p.button!==0||Math.hypot(e.clientX-p.x,e.clientY-p.y)>5)return;const id=pick(e.clientX,e.clientY);if(!id){clear();return}locked=id;hover=id;setHighlight(id);$('selection').textContent=label(eq.get(id));showTip(id,e.clientX,e.clientY)});
 window.addEventListener('keydown',e=>{if(e.key==='Escape')clear()});canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();contextLost=true;cancelHover();clearTimeout(idleTimer);if(raf)cancelAnimationFrame(raf);raf=0;status.textContent='GPU 渲染內容遺失，請重新載入或使用備援檢視器。'});document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelHover();clearTimeout(idleTimer);if(raf)cancelAnimationFrame(raf);raf=0;down=null}else if(!contextLost){interaction=false;setRatio(profile.stillDpr);redraw()}});
 status.textContent='V2.7.0b｜程序化天空・展示視角・PNG 輸出';
 const fallback={background:scene.background,environment:scene.environment,backgroundIntensity:scene.backgroundIntensity,environmentIntensity:scene.environmentIntensity};
 let skyRequest=0,activePhoto=null;
 const skySelect=$('skyMode');
 async function setSky(mode){
  const token=++skyRequest;skySelect.value=mode;
  if(mode==='simple'){
   if(csm)disableCSM();
   scene.background=fallback.background;scene.environment=fallback.environment;scene.backgroundIntensity=fallback.backgroundIntensity;scene.environmentIntensity=fallback.environmentIntensity;
   sunVector.copy(proceduralSun);sun.color.set(skyConfig.sunColor);sun.intensity=skyConfig.sunIntensity;
   if(activePhoto){activePhoto.dispose();activePhoto=null}
   Object.assign(skyAudit,{mode:'simple',background:'procedural',reflection:'procedural',asset:null,sunDirection:sunVector.toArray(),loading:false});
   fitWholeSiteShadow();tuneShadow(sun);renderer.shadowMap.needsUpdate=true;status.textContent='V2.7.0b｜簡潔天空・全廠日照';redraw();enableCSM();return
  }
  if(!skyModes[mode])return;
  skyAudit.loading=true;status.textContent='V2.7.0b｜載入真實天空中…';
  try{
   const photo=await loadPhotographicSky({THREE,renderer,mode,high:profile.tier==='quality'});
   if(token!==skyRequest||contextLost){photo.dispose();return}
   if(csm)disableCSM();
   const previous=activePhoto;
   scene.background=photo.background;scene.environment=photo.environment;scene.backgroundIntensity=photo.backgroundIntensity;scene.environmentIntensity=.82;
   sunVector.copy(photo.direction);sun.color.set(skyModes[mode].sunColor);sun.intensity=skyModes[mode].sunIntensity;
   activePhoto=photo;if(previous)previous.dispose();
   Object.assign(skyAudit,{mode,background:'photographic HDRI',reflection:'HDRI PMREM',asset:skyModes[mode].asset,sunDirection:sunVector.toArray(),backgroundWidth:photo.width,loading:false});
   fitWholeSiteShadow();tuneShadow(sun);renderer.shadowMap.needsUpdate=true;
   status.textContent='V2.7.0b｜'+skyModes[mode].label+'・全廠日照';redraw();enableCSM()
  }catch(e){if(token!==skyRequest)return;console.warn('Photographic sky fallback',e);await setSky('simple');status.textContent='V2.7.0b｜HDRI 載入失敗，已使用簡潔天空';skyAudit.error=String(e.message||e)}
 }
 skySelect.disabled=false;skySelect.onchange=()=>setSky(skySelect.value);
 const requestedSky=renderOptions.get('sky');
 const initialSky=requestedSky==='original'||requestedSky==='simple'?'simple':requestedSky==='morning'?'morning':'clear';
 skySelect.value=initialSky;requestAnimationFrame(()=>setSky(initialSky));
 // Optional AO is loaded only after the base viewer works; failure cannot block initial display.
 if(profile.ao&&renderOptions.get('ao')==='on'){
   try{
     const [{EffectComposer},{RenderPass},{SSAOPass},{OutputPass},{SMAAPass}]=await Promise.all([
       import('three/addons/postprocessing/EffectComposer.js'),import('three/addons/postprocessing/RenderPass.js'),
       import('three/addons/postprocessing/SSAOPass.js'),import('three/addons/postprocessing/OutputPass.js'),import('three/addons/postprocessing/SMAAPass.js')]);
     const w=view.clientWidth,h=view.clientHeight;
     composer=new EffectComposer(renderer);composer.setPixelRatio(profile.aoDpr);composer.setSize(w,h);
     composer.addPass(new RenderPass(scene,camera));
     aoPass=new SSAOPass(scene,camera,Math.round(w*profile.aoDpr),Math.round(h*profile.aoDpr),16);aoPass.kernelRadius=3;aoPass.minDistance=.003;aoPass.maxDistance=.025;
     composer.addPass(aoPass);composer.addPass(new OutputPass());composer.addPass(new SMAAPass());
     status.textContent='V2.7.0b｜自然天空・AO 測試模式';redraw();
   }catch(e){console.warn('AO unavailable',e);if(composer)composer.dispose();composer=null;aoFailed=true;redraw()}
 }

 window.kklRenderDiagnostics=()=>({...stats.summary(),version:'2.7.0b',landmarkAudit:entrance?.audit,gardenAudit:welcomeGarden?.audit,currentView,lastCapture,skyAudit,skyConfig,architectureAudit,landscapeAudit:landscape?.audit||{disabled:true},styleAudit,shadowMode,shadowCoverage,geometryAudit,shadowBias:sun.shadow.bias,normalBiasM:sun.shadow.normalBias,cascadeCount:csm?.cascades||0,cascadeMapSize:csm?.shadowMapSize||0,shadowFar,profile:{...profile},equipment:engineeringData.equipment.length,pickable:eqMeshes.size-1-(welcomeGarden?1:0),layerNodes:nodeMap.size,shadowResolution:size,aoEnabled:!!composer&&!aoFailed,interaction,rendererMemory:{...renderer.info.memory}});
 console.info('KKL rendering lab',window.kklRenderDiagnostics());
 // Allow initial full-site single-map rendering before optional cascade shader setup.
 requestAnimationFrame(()=>requestAnimationFrame(()=>enableCSM()));
}
start().catch(e=>{console.error(e);status.textContent='3D 載入失敗：'+e.message+'。可使用備援檢視器。'});
