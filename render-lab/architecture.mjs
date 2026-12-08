// Visual enhancement of authored architectural components only.
export function architecturalKind(name, layer, equipment=false){
 if(equipment)return null;
 const n=String(name).toLowerCase().trim();
 if(n.startsWith('kkl_eq|'))return null;
 if(/(?:window|glazing|glass|窗戶|玻璃)/.test(n))return 'glass';
 if(/(?:louver|ventilation|vent grille|百葉|通風口)/.test(n))return 'louver';
 if(/(?:door|shutter|loading gate|門扇|捲門)/.test(n))return 'door';
 if(/(?:roofblue|roof|屋頂)/.test(n))return 'roof';
 if(/(?:frameblue|structural steel)/.test(n))return 'frame';
 if(/(?:cladding|facade|façade|exterior wall|外牆)/.test(n))return 'wall';
 if(/(?:production buildings|visitor buildings|history building)/.test(n))return 'masonry';
 if(layer==='roof'&&/\bseam\b/.test(n))return 'roofSeam';
 if(layer==='frame'&&/\bsteel\b/.test(n))return 'frame';
 return null
}
export function enhanceArchitecture({THREE,meshes,bounds,nodeMap,groups,model}){
 const audit={roof:0,roofSeam:0,wall:0,masonry:0,glass:0,louver:0,door:0,frame:0,meshCount:0,geometryChanged:false};
 const roots=new Map();for(const k of ['roof','walls','frame'])for(const i of groups[k]||[]){const o=nodeMap.get(i);if(o)roots.set(o,k)}
 const cache=new Map();
 const palette={
 roof:{metal:.20,rough:.64,tint:'#8c9fa6',mix:.10},
 roofSeam:{metal:.28,rough:.66,tint:'#889ca4',mix:.40},
 wall:{metal:.12,rough:.72,tint:'#e1e4e0',mix:.13},
 masonry:{metal:0,rough:.86,tint:null,mix:0},
 glass:{metal:.18,rough:.26,tint:'#7b9ba8',mix:.18},
 louver:{metal:.22,rough:.63,tint:'#4b6068',mix:.12},
 door:{metal:.30,rough:.58,tint:'#899da3',mix:.12},
 frame:{metal:.38,rough:.53,tint:'#647a84',mix:.10}
 };
 for(const o of meshes){
  if(!o.isMesh||o.userData.equipmentId||!bounds.has(o))continue;
  let layer=null;for(let p=o;p&&p!==model;p=p.parent){if(roots.has(p)){layer=roots.get(p);break}}
  const ms=Array.isArray(o.material)?o.material:[o.material];let changed=false;
  const out=ms.map(m=>{
   if(!m?.isMeshStandardMaterial)return m;
   // Only material names or explicit civil layer membership identify surfaces.
   const k=architecturalKind(m.name,layer,false);if(!k)return m;
   const key=m.uuid+'|'+k;let q=cache.get(key);
   if(!q){const p=palette[k];q=m.clone();q.name=m.name;q.metalness=p.metal;q.roughness=p.rough;if(p.tint&&!q.map)q.color.lerp(new THREE.Color(p.tint),p.mix);
    // Keep original transparency, emissive values, maps, face settings and shadows.
    q.needsUpdate=true;cache.set(key,q)}
   audit[k]++;changed=true;return q
  });
  if(changed){o.material=Array.isArray(o.material)?out:out[0];audit.meshCount++}
 }
 return audit
}
