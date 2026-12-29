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
const count=fs.readFileSync('web/public-cases.txt','utf8').trim().split(/\r?\n/).length
const groups={'.reel button':list(count),'.stage video':list(count),'.caption a':list(count),'.plot':list(3),'.study':list(4),'[data-filter]':list(3),'.language a':list(2)}
for(const q of ['.stage video','.caption a']) groups[q].slice(1).forEach(x=>x.hidden=true)
groups['.study'].forEach((x,i)=>x.dataset.method=i<2?'SPH':'DEM')
groups['[data-filter]'].forEach((x,i)=>x.dataset.filter=['','SPH','DEM'][i])
$('#metric').selectedIndex=0
const ctx={window:{addEventListener(){}},location:{hash:'#results'},document:{documentElement:new El(),querySelector:$,querySelectorAll:s=>groups[s],addEventListener:(n,fn)=>events[n]=fn},matchMedia:()=>({matches:true}),navigator:{},IntersectionObserver:class {constructor(fn){this.cb=fn}observe(){this.cb([{isIntersecting:true}])}}}
vm.runInNewContext(fs.readFileSync('web/static/site.js','utf-8'),ctx)
assert(groups['.stage video'].every(v=>v.paused))
$('#play').onclick()
assert(!groups['.stage video'][0].paused)
const clips = groups['.stage video']
assert.doesNotMatch(fs.readFileSync('web/templates/home.html','utf8'), /\sloop(?=[\s=>])/)
clips.forEach((clip,i)=>{
 clip.currentTime=5
 clip.pause()
 clip.onended()
 const next=(i+1)%clips.length
 assert.equal(clips.findIndex(v=>!v.paused),next)
 assert.equal($('#count').textContent,String(next+1).padStart(2,'0'))
 assert.equal(groups['.reel button'][next].attrs['aria-pressed'],'true')
 assert.equal(groups['.caption a'].findIndex(a=>!a.hidden),next)
 clip.onended() // Ignore delayed events from a hidden clip.
 assert.equal(clips.findIndex(v=>!v.paused),next)
})
assert.equal(clips[0].currentTime,0)
console.log('OK · auto-advance and wrap after',count,'clips')
for(let i=0;i<count;i++){
 $('#next').onclick()
 assert.equal(groups['.stage video'].filter(v=>!v.paused).length,1)
 assert.equal(groups['.caption a'].filter(v=>!v.hidden).length,1)
}
$('#play').onclick();$('#prev').onclick()
assert(groups['.stage video'].every(v=>v.paused))
clips[count-1].onended()
assert.equal($('#count').textContent,String(count).padStart(2,'0'))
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

// Exercise a direct chapter URL before metadata arrives and an in-page seek.
const film = $('#video')
const markers = list(3)
markers.forEach((a,i) => {
  a.dataset.second=String(i*12)
  a.href='?t='+a.dataset.second
  a.removeAttribute=n=>delete a.attrs[n]
})
groups['.chapters a']=markers
const handlers={}
Object.assign(film,{readyState:0,duration:40,load(){},scrollIntoView(){},
  addEventListener(n,fn){handlers[n]=fn},onplay(){}})
const locationMock={search:'?t=12'}
vm.runInNewContext(fs.readFileSync('web/static/site.js','utf8'),{
  ...ctx,location:locationMock,URLSearchParams,
  history:{pushState(a,b,url){locationMock.search=url}},
  window:Object.assign(ctx.window,{addEventListener(n,fn){handlers[n]=fn}})
})
film.readyState=1
film.onloadedmetadata()
assert.equal(film.currentTime,12)
markers[2].onclick({preventDefault(){}})
handlers.timeupdate()
assert.equal(film.currentTime,24)
assert.equal(film.paused,false)
assert.equal(markers[2].attrs['aria-current'],'time')
locationMock.search='?t=99'
handlers.popstate()
assert.equal(film.currentTime,0)
console.log('OK · chapter URLs, seek, playback and invalid offsets')
testEmailCopy().catch(error=>{console.error(error);process.exitCode=1})
