const assert=require('node:assert/strict')
const fs=require('node:fs')
const vm=require('node:vm')
let events={}
class El {
  hidden=false; paused=true; attrs={}; style={};classes=new Set()
  dataset={pause:'Pause',play:'Play',src:'test'}
  classList={toggle:(n,on)=>on?this.classes.add(n):this.classes.delete(n),add:n=>this.classes.add(n)}
  getAttribute(n){return this.attrs[n]}
  setAttribute(n,v){this.attrs[n]=v}
  hasAttribute(n){return this[n]!=null}
  play(){this.paused=false;this.onplay();return Promise.resolve()}
  pause(){this.paused=true;this.onpause()}
  focus(){this.focused=true}
}
const list=n=>Array.from({length:n},()=>new El())
const els={}, $=s=>els[s]??=new El()
const groups={'.reel button':list(4),'.stage video':list(4),'.caption a':list(4),'.plot':list(3),'.study':list(4),'[data-filter]':list(3),'.language a':list(2)}
for(const q of ['.stage video','.caption a']) groups[q].slice(1).forEach(x=>x.hidden=true)
groups['.study'].forEach((x,i)=>x.dataset.method=i<2?'SPH':'DEM')
groups['[data-filter]'].forEach((x,i)=>x.dataset.filter=['','SPH','DEM'][i])
$('#metric').selectedIndex=0
const ctx={window:{addEventListener(){}},location:{hash:'#results'},document:{documentElement:new El(),querySelector:$,querySelectorAll:s=>groups[s],addEventListener:(n,fn)=>events[n]=fn},matchMedia:()=>({matches:true}),navigator:{},IntersectionObserver:class {constructor(fn){this.cb=fn}observe(){this.cb([{isIntersecting:true}])}}}
vm.runInNewContext(fs.readFileSync('web/static/site.js','utf-8'),ctx)
assert(groups['.stage video'].every(v=>v.paused))
$('#play').onclick()
assert(!groups['.stage video'][0].paused)
for(let i=0;i<4;i++){
 $('#next').onclick()
 assert.equal(groups['.stage video'].filter(v=>!v.paused).length,1)
 assert.equal(groups['.caption a'].filter(v=>!v.hidden).length,1)
}
$('#play').onclick();$('#prev').onclick()
assert(groups['.stage video'].every(v=>v.paused))
assert.equal($('#count').textContent,'04')
groups['.reel button'][1].onclick()
assert.equal($('#count').textContent,'02')
assert.equal(groups['.reel button'][1].attrs['aria-pressed'],'true')
assert(!groups['.stage video'][1].hidden && !groups['.caption a'][1].hidden)
$('#metric').selectedIndex=2;$('#metric').onchange()
assert.deepEqual(groups['.plot'].map(x=>x.hidden),[true,true,false])
groups['[data-filter]'][2].onclick()
assert.deepEqual(groups['.study'].map(x=>x.hidden),[true,true,false,false])
$('#menu').onclick()
assert($('#nav a').focused)
assert(groups['.language a'].every(x=>x.hash==='#results'))
console.log('OK · reduced motion, play/pause, wrap both ways, language anchors, chart switching, filtering, menu focus')

async function testEmailCopy() {
  const button=$('#copy-email'), address=$('.email-options .address')
  address.textContent='test@example.org'
  Object.assign(button.dataset,{success:'Copied',failure:'Select manually'})
  let copied,selected
  ctx.navigator.clipboard={writeText:async value=>{copied=value}}
  await button.onclick()
  assert.equal(copied,address.textContent)
  assert.equal($('.email-options [role=status]').textContent,'Copied')
  ctx.navigator.clipboard.writeText=async()=>{throw Error('Permission denied')}
  ctx.window.getSelection=()=>({selectAllChildren:el=>{selected=el}})
  await button.onclick()
  assert.equal(selected,address)
  assert.equal($('.email-options [role=status]').textContent,'Select manually')
  console.log('OK · copy address and manual selection fallback')
}
testEmailCopy().catch(error=>{console.error(error);process.exitCode=1})
