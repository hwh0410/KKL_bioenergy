import assert from 'node:assert/strict';
import {oldGardenKind,GARDEN,lawnHalfWidth,waterBoundary,distanceToWater,bankPebbleCenters} from './welcome-garden.mjs';
assert.equal(oldGardenKind('Welcome plaza | outer circular rim'),'welcome');
assert.equal(oldGardenKind('寶月新泉 | rim'),'spring');
assert.equal(oldGardenKind('Water channel bed | 迎賓水池至寶月新泉'),'channelBed');
assert.equal(oldGardenKind('Continuous water | 迎賓水池至寶月新泉'),'channel');
assert.equal(oldGardenKind('Visitor landscape ring 1'),null);
assert.equal(oldGardenKind('Road surface | South internal road'),null);
assert.equal(GARDEN.bridgeCount,3);
console.log('Welcome garden source-name guards passed');

assert.equal(lawnHalfWidth(0,93,36,11),0);
assert.equal(lawnHalfWidth(50,93,36,11),19);
assert.equal(lawnHalfWidth(93,93,36,11),0);
console.log('Lawn corridor limits passed');

const triangles=[[[0,0],[4,0],[4,8]],[[0,0],[4,8],[0,8]]];
assert.equal(waterBoundary(triangles).length,4);
assert.equal(distanceToWater([2,4],triangles),0);
assert.equal(distanceToWater([-1,4],triangles),1);
const banks=bankPebbleCenters(triangles,[0,1]);assert(banks.centers.length>0);
for(const c of banks.centers){assert(distanceToWater([c.x,c.z],triangles)>=c.radius+.035-1e-6);assert(c.x<0||c.x>4)}
// Irregular tapered water boundary, with shared diagonal and sloping banks.
const tapered=[[[0,0],[4,0],[6,6]],[[0,0],[6,6],[-1,6]]];
for(const c of bankPebbleCenters(tapered,[0,1]).centers)assert(distanceToWater([c.x,c.z],tapered)>=c.radius+.035-1e-6);
console.log('Actual water triangle boundary and pebble clearance tests passed');
