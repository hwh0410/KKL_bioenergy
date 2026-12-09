import assert from 'node:assert/strict';
import {LANDMARK,radiusAt,landmarkEnvelope,overlappingTreeKeys} from './entrance-landmark.mjs';
assert.equal(LANDMARK.height,30);
assert.equal(LANDMARK.scale,2);
assert.equal(LANDMARK.yawDegrees,30);
assert.equal(LANDMARK.bottleSpacing,48);
assert.equal(radiusAt(5),2.1);
assert.equal(radiusAt(12),.88);
const e=landmarkEnvelope();assert(e.maxX>e.minX&&e.maxZ>e.minZ);
assert(e.frontageBoundsOverlap&&e.serviceBoundsOverlap);
console.log('Entrance transform verified; conservative road envelope flags require placement review',e);

const trees=new Map([['inside',{x:0,z:0,radius:1}],['touch',{x:3.5,z:0,radius:1}],['outside',{x:10,z:0,radius:1}]]);
assert.deepEqual(overlappingTreeKeys(trees,[{x:0,z:0,halfX:3,halfZ:2,yaw:0}]),['inside','touch']);
assert.deepEqual(overlappingTreeKeys(new Map([['rotated',{x:0,z:4,radius:.1}]]),[{x:0,z:0,halfX:5,halfZ:1,yaw:Math.PI/2}]),['rotated']);
console.log('Entrance vegetation overlap tests passed');
