import assert from 'node:assert/strict'
import {mkdtempSync,readFileSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
const src=process.cwd()+'/lib/'
const api=await import(src+'node.js')
const browser=await import(src+'browser.js')
let fails=0
async function test(name,fn){try{await fn();console.log('PASS',name)}catch(e){console.log('FAIL',name,e.message.slice(0,120));fails++}}
await test('browser',()=>assert(!('DataFile' in browser||'DataFileSync' in browser)))
for(const suffix of ['','Sync']){
 const D=api['DataFile'+suffix],J=api['JSONFile'+suffix]
 const file=join(mkdtempSync(join(tmpdir(),'lf-')),'data')
 let r=0,w=0
 const codec={parse:s=>{r++;return s.split('|')},stringify:v=>{w++;return v.join('|')}}
 await test('missing'+suffix,async()=>{assert.equal(await new D(file,codec).read(),null);assert.equal(r,0)})
 await test('empty'+suffix,async()=>{writeFileSync(file,'');assert.deepEqual(await new D(file,codec).read(),['']);assert.equal(r,1)})
 await test('codec'+suffix,async()=>{r=w=0;const d=new D(file,codec);const x=d.write(['雪','0']);assert.equal(typeof x?.then,suffix?'undefined':'function');await x;assert.equal(readFileSync(file,'utf8'),'雪|0');const y=d.read();assert.equal(typeof y?.then,suffix?'undefined':'function');assert.deepEqual(await y,['雪','0']);assert.deepEqual([r,w],[1,1])})
 await test('errors'+suffix,async()=>{writeFileSync(file,'old');const err=Error('codec');const bad=()=>{throw err};const d=new D(file,{parse:bad,stringify:bad});for(const f of [()=>d.read(),()=>d.write(false)])await assert.rejects(async()=>f(),e=>e===err);assert.equal(readFileSync(file,'utf8'),'old')})
 await test('json'+suffix,async()=>{const j=new J(file);writeFileSync(file,'{');await assert.rejects(async()=>j.read(),SyntaxError);await j.write({a:false});assert.equal(readFileSync(file,'utf8'),JSON.stringify({a:false},null,2));assert.deepEqual(await j.read(),{a:false})})
}
process.exitCode=fails?1:0
