import assert from 'node:assert/strict';
import {oldGardenKind,GARDEN,lawnHalfWidth} from './welcome-garden.mjs';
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
