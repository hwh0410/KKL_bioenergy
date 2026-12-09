import assert from 'node:assert/strict';
import {LANDMARK,radiusAt} from './entrance-landmark.mjs';
assert.equal(LANDMARK.height,15);
assert.equal(radiusAt(5),2.1);
assert.equal(radiusAt(12),.88);
assert(LANDMARK.z+9.5<LANDMARK.frontRoadEdgeZ);
assert(LANDMARK.z-1.2>LANDMARK.southServiceMaxZ);
console.log('Entrance concept dimensions and south-road envelope checks passed');
