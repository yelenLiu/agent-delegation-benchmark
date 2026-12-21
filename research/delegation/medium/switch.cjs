// Exploratory only. Reuse the original Editor harness and simulate React Router prop changes.
const fs=require('node:fs')
const harness=fs.readFileSync(__dirname+'/tags-check.cjs','utf8').split('async function test')[0]
const check=async (JSDOM,VirtualConsole,code)=>{
 const dom=new JSDOM('<div id="root"></div>',{url:'http://example.org/',runScripts:'outside-only',virtualConsole:new VirtualConsole()})
 const w=dom.window
 w.global=w;w.eval(code)
 const {React,ReactDOM,Provider,Editor,store,agent}=w.r
 const requested=[]
 let sent
 agent.Articles.get=slug=>{
    requested.push(slug)
    return w.Promise.resolve({article:{slug,title:slug,description:'example',body:'body',tagList:[slug]}})
 }
 for(const m of ['create','update'])agent.Articles[m]=a=>{sent=[m,a.slug,a.tagList];return new w.Promise(()=>{})}
 for(const slug of ['one','two']){
    ReactDOM.render(React.createElement(Provider,{store},React.createElement(Editor,{match:{params:{slug}}})),w.document.querySelector('#root'))
    await new Promise(r=>setTimeout(r,20))
 }
 w.document.querySelector('button').click()
 console.log(JSON.stringify({requested,sent}))
 dom.window.close()
}
new Function('require','check',harness+'\ncheck(JSDOM,VirtualConsole,code)')(require,check)
