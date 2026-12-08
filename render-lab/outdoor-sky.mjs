// Separate visible sky from HDR lighting to avoid a clipped sun hotspot in the background.
export function skySettings(natural=true){return natural?{environment:.82,exposure:1.02,skyLight:'#deefff',groundLight:'#c2b6a1',hemisphere:.78,sunColor:'#fff2dc',sunIntensity:3.05}:{environment:.72,exposure:.98,skyLight:'#d9edff',groundLight:'#bcb09a',hemisphere:.65,sunColor:'#fff0d2',sunIntensity:3.4}}
const clamp=x=>Math.max(0,Math.min(1,x));
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
export function skySample(dy,dot,hdr=false){
 const horizon=[.65,.77,.85],zenith=[.25,.47,.76],ground=[.30,.33,.29];
 const t=smooth(Math.max(0,dy)),g=smooth(-dy*3);
 const glow=Math.pow(Math.max(0,dot),18)*(hdr?.60:.13)+Math.pow(Math.max(0,dot),360)*(hdr?7.0:0);
 return horizon.map((v,i)=>Math.max(0,((v+(zenith[i]-v)*t)*(1-g)+ground[i]*g)+glow*[1,.91,.78][i]));
}
export function createOutdoorSky(THREE,sun){
 function build(w,h,hdr){
  const a=hdr?new Float32Array(w*h*4):new Uint8Array(w*h*4);
  for(let y=0;y<h;y++){const theta=Math.PI*(y+.5)/h,dy=Math.cos(theta),st=Math.sin(theta);
   for(let x=0;x<w;x++){const phi=2*Math.PI*(x+.5)/w,dx=-Math.cos(phi)*st,dz=Math.sin(phi)*st,dot=dx*sun.x+dy*sun.y+dz*sun.z,c=skySample(dy,dot,hdr),i=(y*w+x)*4;
    for(let j=0;j<3;j++)a[i+j]=hdr?c[j]:Math.round(255*clamp(c[j]));a[i+3]=hdr?1:255;
   }
  }
  const t=new THREE.DataTexture(a,w,h,THREE.RGBAFormat,hdr?THREE.FloatType:THREE.UnsignedByteType);
  t.mapping=THREE.EquirectangularReflectionMapping;t.colorSpace=THREE.LinearSRGBColorSpace;t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearFilter;t.needsUpdate=true;return t;
 }
 return {background:build(512,256,false),environment:build(256,128,true)};
}
