import assert from 'node:assert/strict';
import {directionAt,analyzeHDR} from './photo-sky.mjs';
const w=32,h=16,a=new Float32Array(w*h*4).fill(1);
const x=24,y=3,i=(y*w+x)*4;a[i]=a[i+1]=a[i+2]=100;
const got=analyzeHDR(a,w,h),expected=directionAt(x,y,w,h);
assert(got.direction.every((v,j)=>Math.abs(v-expected[j])<1e-9));
assert(got.direction[1]>0);assert(got.direction[2]>0);
assert.equal(got.median,1);assert.throws(()=>analyzeHDR(new Float32Array(w*h*4).fill(1),w,h));
console.log('HDRI solar direction and luminance tests passed');
