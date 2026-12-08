import assert from 'node:assert/strict';
import {qualityProfile,RenderStats} from './performance.mjs';
const high=qualityProfile({dpr:2,maxTexture:8192,cores:12,viewportPixels:1000000});
assert.equal(high.shadowSize,4096);assert.equal(high.ao,true);assert.ok(high.motionDpr<high.stillDpr);assert.ok(high.aoDpr<=1);assert.ok(high.stillDpr**2*1000000<=2400000.01);
const low=qualityProfile({dpr:3,maxTexture:2048,coarse:true,cores:4,viewportPixels:2000000});
assert.equal(low.ao,false);assert.equal(low.shadowSize,2048);assert.ok(low.motionDpr<=low.stillDpr);
const s=new RenderStats();for(let i=0;i<130;i++){s.recordFrame(i,'basic',10,100);s.recordPick(i,3,100)}const a=s.summary();assert.equal(a.frameSamples,120);assert.equal(a.pickSamples,120);assert.equal(a.pickCandidatesMean,3);assert.equal(a.cpuSubmitMeanMs,69.5);assert.equal(a.basicFrames,120);
console.log('V2.5.4 performance policy tests passed');
