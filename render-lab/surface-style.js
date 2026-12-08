// V2.6.1–2.6.2 visual-only, deterministic, low-contrast procedural surfaces.
export function enhanceSurfaces({THREE,renderer,meshes,bounds,sourceMaterials}){
 const audit={terrain:0,asphalt:0,concrete:0,steel:0,membrane:0,seam:0,roof:0,cladding:0,uvMeshes:0,skippedExistingMaps:0};
 const textures=new Map(),clones=new Map(),touched=new Set();
 function originalName(m){const name=m?.name||'';if(name.startsWith('KKL_EQ|')){const index=Number(name.split('|').at(-1));return sourceMaterials[index]?.name||name}return name}
 function noise(x,y,n,seed){let v=Math.imul((x%n+n)%n+seed,374761393)^Math.imul((y%n+n)%n+seed,668265263);v=Math.imul(v^(v>>>13),1274126177);return ((v^(v>>>16))>>>0)/4294967295}
 function smoothNoise(x,y,n,seed){let ix=Math.floor(x),iy=Math.floor(y),u=x-ix,v=y-iy;u=u*u*(3-2*u);v=v*v*(3-2*v);const a=noise(ix,iy,n,seed),b=noise(ix+1,iy,n,seed),c=noise(ix,iy+1,n,seed),d=noise(ix+1,iy+1,n,seed);return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v}
 function texture(kind){if(textures.has(kind))return textures.get(kind);const n=256,a=new Uint8Array(n*n*4),strength={terrain:.12,asphalt:.065,concrete:.045}[kind];for(let y=0;y<n;y++)for(let x=0;x<n;x++){const f=.55*smoothNoise(x/n*7,y/n*7,7,41)+.30*smoothNoise(x/n*19,y/n*19,19,97)+.15*smoothNoise(x/n*63,y/n*63,63,157);const v=Math.round(255*(1-strength*(1-f)));const i=(y*n+x)*4;a[i]=v;a[i+1]=v;a[i+2]=v;a[i+3]=255}
 const t=new THREE.DataTexture(a,n,n,THREE.RGBAFormat);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());t.needsUpdate=true;textures.set(kind,t);return t}
 function styleMaterial(m,kind){const key=m.uuid+'|'+kind;if(clones.has(key))return clones.get(key);const q=m.clone();q.name=m.name;
 if(kind==='terrain'||kind==='asphalt'||kind==='concrete'){q.map=texture(kind);q.metalness=0;q.roughness=kind==='asphalt'?.94:.88;if(kind==='terrain')q.color.lerp(new THREE.Color('#82966d'),.24);if(kind==='asphalt')q.color.lerp(new THREE.Color('#777d80'),.22)}
 if(kind==='steel'){q.metalness=.64;q.roughness=.34;q.color.lerp(new THREE.Color('#c7cdd0'),.10)}
 if(kind==='seam'){q.metalness=.48;q.roughness=.46;q.color.lerp(new THREE.Color('#b9c3c5'),.32)}
 if(kind==='membrane'){q.metalness=0;q.roughness=.78;q.color.lerp(new THREE.Color('#eeeDE4'),.12)}
 if(kind==='roof'){q.metalness=.28;q.roughness=.55}
 if(kind==='cladding'){q.metalness=.18;q.roughness=.62}
 q.needsUpdate=true;clones.set(key,q);return q}
 const pos=new THREE.Vector3();
 for(const o of meshes){if(!o.isMesh||o.isSkinnedMesh||o.isInstancedMesh)continue;const box=bounds.get(o);if(!box)continue;const d=box.getSize(new THREE.Vector3()),flat=d.x>=3&&d.z>=3&&d.y<=.45;
 const ms=Array.isArray(o.material)?o.material:[o.material];let needsUV=false;
 const out=ms.map(m=>{if(!m?.isMeshStandardMaterial)return m;const name=originalName(m).toLowerCase(),key=name.trim().split(/\s+/).at(-1);let k=null;
 if(flat&&(/ground|terrain|grass|landscape\s*\|\s*green/.test(name)||/site ground/.test(o.name.toLowerCase())))k='terrain';
 else if(flat&&/asphalt|road\s*\|/.test(name))k='asphalt';
 else if(flat&&key==='concrete')k='concrete';
 else if(key==='steel')k='steel';else if(key==='seam')k='seam';else if(key==='membrane'||key==='membrane_seam')k='membrane';else if(key==='roofblue')k='roof';else if(key==='cladding')k='cladding';
 if(!k)return m;if(['terrain','asphalt','concrete'].includes(k)){if(m.map||ms.some(x=>x?.map||x?.normalMap||x?.roughnessMap||x?.metalnessMap||x?.aoMap||x?.emissiveMap)){audit.skippedExistingMaps++;return m}needsUV=true}
 audit[k]++;return styleMaterial(m,k)});
 if(needsUV){const g=o.geometry.clone(),p=g.attributes.position,uv=new Float32Array(p.count*2);for(let i=0;i<p.count;i++){pos.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld);uv[i*2]=pos.x/23;uv[i*2+1]=pos.z/23}g.setAttribute('uv',new THREE.BufferAttribute(uv,2));o.geometry=g;audit.uvMeshes++}
 if(out.some((m,i)=>m!==ms[i]))o.material=Array.isArray(o.material)?out:out[0];
 }
 return audit
}
