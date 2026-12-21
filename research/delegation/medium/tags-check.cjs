const load=require('module').createRequire(process.cwd()+'/package.json')
const {JSDOM,VirtualConsole}=load('jsdom')
const {buildSync}=load('esbuild')
const code=buildSync({stdin:{contents:`
import React from 'react'
import ReactDOM from 'react-dom'
import {Simulate} from 'react-dom/test-utils'
import {Provider} from 'react-redux'
import Editor from './src/components/Editor'
import {store} from './src/store'
import agent from './src/agent'
window.r={React,ReactDOM,Simulate,Provider,Editor,store,agent}
`,loader:'jsx',resolveDir:process.cwd()},loader:{'.js':'jsx'},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text
async function test(edit){
 const dom=new JSDOM('<div id="root"></div>',{url:'http://example.org/',runScripts:'outside-only',virtualConsole:new VirtualConsole()})
 const w=dom.window
 w.global=w
 w.eval(code)
 const {React,ReactDOM,Simulate,Provider,Editor,store,agent}=w.r
 let submitted
 agent.Articles.get=()=>Promise.resolve({article:{slug:'legacy',title:'title',body:'body',description:'desc',tagList:[' Tea ','tea','', 'JAVA']}})
 for(const method of ['create','update'])agent.Articles[method]=article=>{submitted={method,article};return new w.Promise(()=>{})}
 ReactDOM.render(React.createElement(Provider,{store},React.createElement(Editor,{match:{params:edit?{slug:'legacy'}:{}}})),w.document.querySelector('#root'))
 await new Promise(r=>setTimeout(r,15))
 const query=s=>w.document.querySelector(s)
 const tags=()=>[...w.document.querySelectorAll('.tag-list .tag-pill')].map(t=>t.textContent.trim())
 const start=tags()
 const add=s=>{
   const el=query('input[placeholder="Enter tags"]')
   Simulate.change(el,{target:{value:s}})
   Simulate.keyUp(el,{key:'Enter',keyCode:13})
 }
 for(const s of [' Tea ','TEA','   ',' C++ ','java','JAVA'])add(s)
 const added=tags(),cleared=query('input[placeholder="Enter tags"]').value===''
 query('.tag-list i').click()
 const removed=tags()
 add(' TEA ')
 query('button').click()
 dom.window.close()
 return {start,added,removed,cleared,submitted}
}
Promise.all([test(false),test(true)]).then(x=>console.log(JSON.stringify(x))).catch(e=>{console.error(e);process.exitCode=1})
