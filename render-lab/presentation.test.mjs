import assert from 'node:assert/strict';
import {captureDimensions,fitDistance} from './presentation.mjs';
assert.deepEqual(captureDimensions(1600,900,3840),{width:3840,height:2160});
assert.deepEqual(captureDimensions(1600,900,3840,2048),{width:2048,height:1152});
const square=captureDimensions(1000,1000,3840);assert(square.width*square.height<=8500000);
assert.throws(()=>captureDimensions(0,900));
assert(fitDistance(100,42,.5)>fitDistance(100,42,1.5));
assert(fitDistance(100,42,1.5)>100);
console.log('Presentation geometry and capture sizing tests passed');
