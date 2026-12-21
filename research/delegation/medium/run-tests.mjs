import {globSync} from 'node:fs'
let n=0
for(const p of globSync('lib/**/*.test.js').sort()){
  const mod=await import('./'+p)
  for(const [k,fn] of Object.entries(mod))if(k.startsWith('test')&&typeof fn==='function'){
    await fn();console.log('OK',p,k);n++
  }
}
if(!n)throw Error('no tests')
