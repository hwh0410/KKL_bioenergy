import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const $=id=>document.getElementById(id),view=$('view'),status=$('status'),tip=$('tip');
const rootURL='../data/biogas-study-v2.4.0/';
const initialLayers=new Set(['roof','walls','frame','gaspipe','feedpipe','digestpipe','liquidpipe','recyclepipe','hotpipe','returnpipe','coolpipe','coolreturn','odorpipe','treatedpipe','flowarrows','pipehardware','liquidhardware','thermalhardware','odorhardware','fittingdetail','sharedrack','offset_supports','chp_nozzles']);
const scene=new THREE.Scene();scene.background=new THREE.Color('#dceaf5');
let renderer,controls,model,camera,sun,raf=0,locked=null,hover=null,down=null,lastPointer=null,dirty=true,shadowOn=true;
const ray=new THREE.Raycaster(),mouse=new THREE.Vector2(),eq=new Map(),eqMeshes=new Map(),nodeMap=new Map(),materialsOriginal=new Map();
let groups={},allBounds,center,span,composer=null,aoPass=null,hoverFrame=0,aoFailed=false;
function redraw(){dirty=true;if(!raf)raf=requestAnimationFrame(frame)}
function frame(){raf=0;if(!renderer)return;controls?.update();if(!dirty)return;dirty=false;
 if(composer&&!down&&!aoFailed){try{composer.render();return}catch(e){console.warn('AO fallback',e);aoFailed=true;composer.dispose();composer=null;status.textContent='3D 已載入｜基本日照陰影（AO 已停用）'}}
 renderer.setRenderTarget(null);renderer.render(scene,camera)
}
function visible(o){for(let p=o;p;p=p.parent)if(!p.visible)return false;return true}
function label(e){return e.id+'｜'+e.name+'｜'+e.zone+' 區｜'+e.size_m.map(v=>Number(v.toFixed(2))).join(' × ')+' m｜'+e.ports+' 個概念介面'+(e.operation?'｜'+e.operation:'')}
function setHighlight(id){for(const [m,c] of materialsOriginal)m.emissive.copy(c);materialsOriginal.clear();if(id){for(const mesh of eqMeshes.get(id)||[]){for(const m of Array.isArray(mesh.material)?mesh.material:[mesh.material]){if(!m?.emissive||materialsOriginal.has(m))continue;materialsOriginal.set(m,m.emissive.clone());m.emissive.setRGB(.025,.13,.15)}}}redraw()}
function showTip(id,x,y){const e=eq.get(id);if(!e){tip.hidden=true;return}tip.replaceChildren();const title=document.createElement('strong');title.textContent=e.id+'｜'+e.name;tip.append(title,document.createTextNode(e.zone+' 區｜'+e.size_m.join(' × ')+' m'),document.createElement('br'),document.createTextNode(e.ports+' 個概念介面'+(e.operation?'｜'+e.operation:'')),document.createElement('br'),document.createTextNode(locked?'已鎖定｜點空白或 Esc 解除':'點擊鎖定'));tip.hidden=false;const r=view.getBoundingClientRect();tip.style.left=Math.max(5,Math.min(x-r.left+12,r.width-tip.offsetWidth-5))+'px';tip.style.top=Math.max(5,Math.min(y-r.top+12,r.height-tip.offsetHeight-5))+'px'}
function clear(){locked=null;hover=null;tip.hidden=true;setHighlight(null);$('selection').textContent='滑鼠移至設備查看資訊，點擊鎖定。';}
function pick(x,y){if(!model)return null;const r=renderer.domElement.getBoundingClientRect();mouse.set((x-r.left)/r.width*2-1,-(y-r.top)/r.height*2+1);ray.setFromCamera(mouse,camera);const hits=ray.intersectObject(model,true);for(const hit of hits){if(!visible(hit.object))continue;let id=hit.object.userData.equipmentId;return eq.has(id)?id:null}return null}
function fit(top=false){if(!allBounds)return;controls.target.copy(center);camera.position.copy(center).add(new THREE.Vector3(top?0:span*.85,top?span*1.65:span*.82,top?.01:span*1.05));camera.near=Math.max(.05,span/10000);camera.far=span*12;camera.updateProjectionMatrix();controls.update();redraw()}
function focus(id){const e=eq.get(id);if(!e)return;locked=id;hover=id;setHighlight(id);$('selection').textContent=label(e);tip.hidden=true;const target=new THREE.Vector3(...e.target);const d=Math.max(...e.size_m)*2.8;controls.target.copy(target);camera.position.copy(target).add(new THREE.Vector3(d*.8,d*.55,d));controls.update();redraw()}
function setLayers(){for(const [k,indices] of Object.entries(groups)){const on=initialLayers.has(k);for(const i of indices){const node=nodeMap.get(i);if(node)node.visible=on}const l=document.createElement('label'),c=document.createElement('input');c.type='checkbox';c.checked=on;c.onchange=()=>{clear();for(const i of indices){const node=nodeMap.get(i);if(node)node.visible=c.checked}renderer.shadowMap.needsUpdate=true;redraw()};const names={roof:'屋頂',walls:'外牆',frame:'鋼構',gaspipe:'沼氣管線',feedpipe:'進料管線',digestpipe:'消化物管線',hotpipe:'熱水供應',returnpipe:'熱水回流',coolpipe:'冷卻水供應',coolreturn:'冷卻水回流',qaflags:'校核標記'};l.append(c,document.createTextNode(names[k]||k));$('layers').append(l)}}
async function start(){
 if(!('DecompressionStream'in window))throw Error('瀏覽器不支援 gzip 解壓縮');
 renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.98;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;view.prepend(renderer.domElement);
 camera=new THREE.PerspectiveCamera(42,1,.1,5000);camera.position.set(300,250,300);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;controls.addEventListener('change',redraw);
 const resize=()=>{const w=view.clientWidth,h=view.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();if(composer)composer.setSize(w,h);redraw()};new ResizeObserver(resize).observe(view);resize();
 const pmrem=new THREE.PMREMGenerator(renderer);
 // Procedural floating-point equirectangular sky, no network/HDR parser dependency.
 try{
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
 }catch(e){console.warn('Outdoor reflection fallback',e);const room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;room.dispose()}
 scene.environmentIntensity=.72;pmrem.dispose();
 scene.add(new THREE.HemisphereLight('#d9edff','#bcb09a',.65));sun=new THREE.DirectionalLight('#fff0d2',3.4);sun.castShadow=true;scene.add(sun,sun.target);
 status.textContent='下載工程模型與設備資料…';
 const [mr,dr]=await Promise.all([fetch(rootURL+'model.glb.gz'),fetch(rootURL+'visual-data.json')]);if(!mr.ok||!dr.ok)throw Error('模型或資料下載失敗 HTTP '+mr.status+'/'+dr.status);
 const data=await dr.json();for(const e of data.equipment)eq.set(e.id,e);
 $('metrics').textContent=data.equipment.length+' 件設備｜'+data.qa.connected+'/'+data.qa.requested+' 概念接點｜'+Number(data.qa.process_length_m).toLocaleString()+' m 製程管線';
 const buf=await new Response(mr.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();status.textContent='解析 GLB 模型…';
 const gltf=await new GLTFLoader().parseAsync(buf,'');model=gltf.scene;scene.add(model);groups=gltf.parser.json.extras?.civil_layers||{};
 // GLTFLoader associations preserve original glTF node indices, including nested meshes.
 model.traverse(o=>{const a=gltf.parser.associations.get(o);if(a?.nodes!==undefined)nodeMap.set(a.nodes,o);if(o.isMesh){o.castShadow=true;o.receiveShadow=true;const mats=Array.isArray(o.material)?o.material:[o.material];const named=mats.find(m=>m?.name?.startsWith('KKL_EQ|'));let id=named?.name.split('|')[1];if(!id){for(let p=o;p;p=p.parent){if(eq.has(p.userData?.id)){id=p.userData.id;break}}}if(eq.has(id)){o.userData.equipmentId=id;if(!eqMeshes.has(id))eqMeshes.set(id,[]);eqMeshes.get(id).push(o)}}});
 // Restrict shadow frustum to planned plant rather than the entire existing site.
 const [ox,oz]=data.origin_world_xz;const plantCenter=new THREE.Vector3(ox+70,7,oz+50);
 sun.target.position.copy(plantCenter);sun.position.copy(plantCenter).add(new THREE.Vector3(100,165,80));
 const sc=sun.shadow.camera;sc.left=-115;sc.right=115;sc.top=115;sc.bottom=-115;sc.near=1;sc.far=430;sc.updateProjectionMatrix();
 const cap=renderer.capabilities.maxTextureSize;const size=Math.min(cap,devicePixelRatio>1.8?2048:4096);sun.shadow.mapSize.set(size,size);sun.shadow.bias=-.000035;sun.shadow.normalBias=.045;sun.shadow.radius=2;
 setLayers();allBounds=new THREE.Box3().setFromObject(model);center=plantCenter;span=140;
 fit();renderer.shadowMap.needsUpdate=true;redraw();
 const select=$('equipment');function fill(){select.replaceChildren();const q=$('search').value.trim().toLowerCase();for(const e of eq.values()){if(!(e.id+' '+e.name).toLowerCase().includes(q))continue;const opt=document.createElement('option');opt.value=e.id;opt.textContent=e.id+' '+e.name;select.append(opt)}}fill();$('search').oninput=fill;$('focus').onclick=()=>focus(select.value);
 $('fit').onclick=()=>fit();$('top').onclick=()=>fit(true);$('sun').onclick=()=>{shadowOn=!shadowOn;sun.castShadow=shadowOn;renderer.shadowMap.enabled=shadowOn;$('sun').classList.toggle('active',shadowOn);renderer.shadowMap.needsUpdate=true;redraw()};
 const canvas=renderer.domElement;canvas.addEventListener('pointerdown',e=>{down={x:e.clientX,y:e.clientY,button:e.button};if(!locked){tip.hidden=true;hover=null;setHighlight(null)}redraw()});canvas.addEventListener('pointermove',e=>{if(down||locked||e.buttons||e.pointerType==='touch')return;lastPointer={x:e.clientX,y:e.clientY};if(hoverFrame)return;hoverFrame=requestAnimationFrame(()=>{hoverFrame=0;const p=lastPointer;if(!p||locked||down)return;const id=pick(p.x,p.y);if(id!==hover){hover=id;setHighlight(id)}showTip(id,p.x,p.y);canvas.style.cursor=id?'pointer':'grab'})});
 canvas.addEventListener('pointerleave',()=>{lastPointer=null;if(!locked){hover=null;tip.hidden=true;setHighlight(null)}});canvas.addEventListener('pointercancel',()=>{down=null;lastPointer=null;if(!locked)clear();redraw()});
 canvas.addEventListener('pointerup',e=>{const p=down;down=null;redraw();if(!p||p.button!==0||Math.hypot(e.clientX-p.x,e.clientY-p.y)>5)return;const id=pick(e.clientX,e.clientY);if(!id){clear();return}locked=id;hover=id;setHighlight(id);$('selection').textContent=label(eq.get(id));showTip(id,e.clientX,e.clientY)});
 window.addEventListener('keydown',e=>{if(e.key==='Escape')clear()});canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();status.textContent='GPU 渲染內容遺失，請重新載入或返回正式平台。'});
 status.textContent='3D 已載入｜暖陽與戶外反射｜拖曳旋轉、滾輪縮放';
 // Optional AO is loaded only after the base viewer works; failure cannot block initial display.
 if(renderer.capabilities.maxTextureSize>=4096 && !matchMedia('(pointer:coarse)').matches){
   try{
     const [{EffectComposer},{RenderPass},{SSAOPass},{OutputPass}]=await Promise.all([
       import('three/addons/postprocessing/EffectComposer.js'),import('three/addons/postprocessing/RenderPass.js'),
       import('three/addons/postprocessing/SSAOPass.js'),import('three/addons/postprocessing/OutputPass.js')]);
     const w=view.clientWidth,h=view.clientHeight;
     composer=new EffectComposer(renderer);composer.setPixelRatio(1);composer.setSize(w,h);
     composer.addPass(new RenderPass(scene,camera));
     aoPass=new SSAOPass(scene,camera,w,h,16);aoPass.kernelRadius=6;aoPass.minDistance=.001;aoPass.maxDistance=.06;
     composer.addPass(aoPass);composer.addPass(new OutputPass());
     status.textContent='3D 已載入｜暖陽、戶外反射與環境遮蔽 AO';redraw();
   }catch(e){console.warn('AO unavailable',e);if(composer)composer.dispose();composer=null;aoFailed=true;redraw()}
 }

 console.info('KKL rendering lab',{equipment:eq.size,pickable:eqMeshes.size,layerNodes:nodeMap.size,shadowResolution:size});
}
start().catch(e=>{console.error(e);status.textContent='3D 載入失敗：'+e.message+'。可返回正式平台。'});
