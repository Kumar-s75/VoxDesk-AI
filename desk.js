const $=id=>document.getElementById(id)
let key='', slug='', sid='', list=[]
async function api(path,method='GET',body){
  $('error').textContent=''
  const res=await fetch('/api/'+path,{method,headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(body)})
  if(!res.ok) throw Error(res.status===401?'Enter your admin key.':JSON.stringify((await res.json()).detail))
  return res.json()
}
window.onunhandledrejection=e=>$('error').textContent=e.reason.message
function add(parent,text,role='',tag='div'){
  const el=document.createElement(tag)
  el.textContent=text
  el.className=role
  parent.append(el)
  return el
}
async function inspect(id){
  const data=await api(slug+'/calls/'+id)
  const box=document.querySelector('article')
  box.replaceChildren()
  add(box,data.recap||'No requests')
  for(const line of data.history)add(box,line.body,line.role)
  $('detail').showModal()
}
async function refresh(){
  const current=slug
  const d=await api(slug+'/overview')
  if(current!==slug)return
  $('stats').textContent=d.responses+' replies · '+d.bookings+' bookings'
  $('latency').textContent='Reply generation only · median '+(d.p50_ms??'—')+' ms · p95 '+(d.p95_ms??'—')+' ms'
  $('slots').replaceChildren()
  for(const s of d.slots)add($('slots'),s.slot)
  $('calls').replaceChildren()
  for(const c of d.calls)add($('calls'),c.direction+' · '+new Date(c.started*1000).toLocaleString(),'','button').onclick=()=>inspect(c.id)
}
async function end(){
  if(sid)await api(slug+'/demo/'+sid,'DELETE')
  sid=''
  window.speechSynthesis?.cancel()
  $('chat').replaceChildren()
  add($('chat'),'Try “book an appointment”, then “book first” and “yes”.')
}
$('end').onclick=async()=>{await end();await refresh()}
async function select(){
  await end()
  const b=list.find(x=>x.slug===$('biz').value)
  if(!b)return
  slug=b.slug
  $('name').textContent=b.name
  $('title').value=b.name
  for(const f of ['phone','slug','facts'])$(f).value=b[f]||''
  await refresh()
}
$('biz').onchange=select
async function load(target){
  list=await api('businesses')
  $('biz').replaceChildren()
  for(const b of list)add($('biz'),b.name,'','option').value=b.slug
  if(target)$('biz').value=target
  await select()
}
$('login').onclick=()=>{key=prompt('Admin token')||'';return load()}
$('settings').onsubmit=async e=>{
  e.preventDefault()
  const b=await api('businesses','PUT',{slug:$('slug').value,name:$('title').value,facts:$('facts').value,phone:$('phone').value||null})
  await load(b.slug)
}
let busy=false
$('ask').onsubmit=async e=>{
  e.preventDefault()
  const text=$('message').value.trim()
  if(!text||busy||!slug)return
  busy=true
  for(const id of ['biz','end','mic','login'])$(id).disabled=true
  try{
    if(!sid)sid=(await api(slug+'/demo','POST')).id
    add($('chat'),text,'user')
    $('message').value=''
    const d=await api(slug+'/demo/'+sid,'POST',{text})
    add($('chat'),d.reply)
    $('chat').scrollTop=$('chat').scrollHeight
    if($('speak').checked) speechSynthesis.speak(new SpeechSynthesisUtterance(d.reply))
    await refresh()
  }finally{
    busy=false
    for(const id of ['biz','end','mic','login'])$(id).disabled=false
  }
}
$('mic').onclick=()=>{
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition
  if(!Recognition){$('error').textContent='Speech input unavailable. Type a message instead.';return}
  window.speechSynthesis?.cancel()
  const r=new Recognition()
  r.lang='en-IN'
  r.onerror=e=>$('error').textContent=e.error
  r.onresult=e=>{$('message').value=e.results[0][0].transcript;$('ask').requestSubmit()}
  r.start()
}
load()
