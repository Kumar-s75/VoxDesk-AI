const $=id=>document.getElementById(id)
let key='', slug='', sid='', list=[]
async function api(path,method='GET',body){
  $('error').textContent=''
  const res=await fetch('/api/'+path,{method,headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(body)})
  if(!res.ok) throw Error(res.status===401?'Enter your admin key.':JSON.stringify((await res.json()).detail))
  return res.json()
}
window.onunhandledrejection=e=>$('error').textContent=e.reason.message
