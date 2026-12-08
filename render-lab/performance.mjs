// Deterministic quality tiers. Heuristics, not a GPU benchmark.
export function qualityProfile({dpr=1,maxTexture=4096,coarse=false,cores=4,viewportPixels=800000}={}){
 const limited=coarse||maxTexture<4096||cores<=4;
 const stillDpr=Math.min(dpr,limited?1:1.6,Math.sqrt(2400000/Math.max(1,viewportPixels)));
 const motionDpr=Math.min(stillDpr,limited?.75:1,Math.sqrt(1000000/Math.max(1,viewportPixels)));
 return {stillDpr,motionDpr,ao:!limited,aoDpr:Math.min(1,Math.sqrt(850000/Math.max(1,viewportPixels))),shadowSize:Math.min(maxTexture,limited?2048:4096),idleMs:180,pickIntervalMs:limited?80:45,tier:limited?'balanced':'quality'};
}
export class RenderStats{
 constructor(){this.frames=[];this.picks=[];this.visibleMeshes=0}
 recordFrame(ms,mode,calls,triangles){this.frames.push({ms,mode,calls,triangles});if(this.frames.length>120)this.frames.shift()}
 recordPick(ms,candidates,total){this.picks.push({ms,candidates,total});if(this.picks.length>120)this.picks.shift()}
 summary(){const avg=(a,k)=>a.length?a.reduce((s,v)=>s+v[k],0)/a.length:null;const p95=(a,k)=>a.length?[...a].sort((x,y)=>x[k]-y[k])[Math.ceil(a.length*.95)-1][k]:null;return {frameSamples:this.frames.length,cpuSubmitMeanMs:avg(this.frames,'ms'),cpuSubmitP95Ms:p95(this.frames,'ms'),basicFrames:this.frames.filter(f=>f.mode==='basic').length,aoFrames:this.frames.filter(f=>f.mode==='ao').length,lastPassDrawCalls:this.frames.at(-1)?.calls??null,lastPassTriangles:this.frames.at(-1)?.triangles??null,pickSamples:this.picks.length,pickMeanMs:avg(this.picks,'ms'),pickCandidatesMean:avg(this.picks,'candidates'),visibleMeshes:this.visibleMeshes}}
}
