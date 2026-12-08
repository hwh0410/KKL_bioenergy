import assert from 'node:assert/strict';
import {skySample,skySettings} from './outdoor-sky.mjs';
for(const y of [-1,-.01,0,.01,.5,1])for(const d of [-1,0,.5,1])for(const hdr of [false,true])assert(skySample(y,d,hdr).every(v=>Number.isFinite(v)&&v>=0));
assert(skySample(1,0)[2]>skySample(1,0)[0]);
assert(skySample(.5,1,true)[0]>1);
assert(skySample(.5,1,false)[0]<1);
assert(Math.abs(skySample(-.0001,0)[0]-skySample(.0001,0)[0])<.001);
assert.equal(skySettings(false).sunIntensity,3.4);
console.log('Outdoor sky sample tests passed');
