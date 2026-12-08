// CC0 Poly Haven sky-only panoramas. Served locally from the Pages artifact.
export const skyModes={clear:{asset:'sunflowers_puresky',label:'晴朗藍天',sunColor:'#fff5e5',sunIntensity:3.05},morning:{asset:'hilly_terrain_01_puresky',label:'暖陽晨景',sunColor:'#ffe4c1',sunIntensity:2.65}};
// RGBELoader supplies top-down rows and flipY=true. Match Three r170 equirectUv:
// u=atan(z,x)/(2*pi)+0.5, v=asin(y)/pi+0.5.
export function directionAt(x,y,w,h){
 const phi=2*Math.PI*((x+.5)/w-.5),latitude=Math.PI*(.5-(y+.5)/h),c=Math.cos(latitude);
 return [Math.cos(phi)*c,Math.sin(latitude),Math.sin(phi)*c]
}
export function analyzeHDR(data,w,h){
 let peak=0,px=0,py=0;const samples=[];
 const luminance=i=>.2126*data[i]+.7152*data[i+1]+.0722*data[i+2];
 for(let y=0;y<h/2;y++)for(let x=0;x<w;x++){const v=luminance((y*w+x)*4);if(!Number.isFinite(v))continue;if(v>peak){peak=v;px=x;py=y}if(x%8===0&&y%8===0&&v>0)samples.push(v)}
 samples.sort((a,b)=>a-b);const median=samples[Math.floor(samples.length*.5)]||0;
 if(!(median>0&&peak>median*6))throw Error('HDRI 太陽亮點辨識失敗');
 // Average peak neighborhood in world space, avoiding azimuth seam discontinuity.
 const v=[0,0,0];let total=0;
 for(let dy=-3;dy<=3;dy++)for(let dx=-3;dx<=3;dx++){const y=py+dy,x=(px+dx+w)%w;if(y<0||y>=h/2)continue;const q=luminance((y*w+x)*4);if(q<peak*.30)continue;const d=directionAt(x,y,w,h);for(let j=0;j<3;j++)v[j]+=d[j]*q;total+=q}
 if(!total)throw Error('HDRI 無有效太陽方向');
 const n=Math.hypot(...v);return {direction:v.map(q=>q/n),median,peak}
}
export async function loadPhotographicSky({THREE,renderer,mode,high}){
 const asset=skyModes[mode]?.asset;if(!asset)throw Error('未知天空');
 const {RGBELoader}=await import('three/addons/loaders/RGBELoader.js');
 const base='./sky-assets/'+asset;
 let low=null,bg=null,pmrem=null,target=null;
 try{
  low=await new RGBELoader().setDataType(THREE.FloatType).loadAsync(base+'_1k.hdr');
  const {data,width:w,height:h}=low.image,info=analyzeHDR(data,w,h);
  bg=await new RGBELoader().setDataType(THREE.HalfFloatType).loadAsync(base+(high?'_4k.hdr':'_2k.hdr'));
  bg.mapping=THREE.EquirectangularReflectionMapping;
  // Normalize the HDR environment and limit the solar hotspot: explicit directional light supplies direct sun.
  const gain=.62/info.median;for(let i=0;i<data.length;i+=4){const lum=.2126*data[i]+.7152*data[i+1]+.0722*data[i+2];const k=gain*Math.min(1,8/Math.max(.000001,lum*gain));for(let j=0;j<3;j++)data[i+j]*=k}
  low.mapping=THREE.EquirectangularReflectionMapping;low.needsUpdate=true;
  pmrem=new THREE.PMREMGenerator(renderer);target=pmrem.fromEquirectangular(low);
  const result={background:bg,environment:target.texture,backgroundIntensity:Math.min(100,Math.max(.0001,.65/info.median)),direction:new THREE.Vector3(...info.direction),width:bg.image.width,dispose(){bg.dispose();target.dispose()}};
  low.dispose();pmrem.dispose();return result
 }catch(e){low?.dispose();bg?.dispose();target?.dispose();pmrem?.dispose();throw e}
}
