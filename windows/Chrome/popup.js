'use strict';
const el = id => document.getElementById(id);
const plain=el('plain'), auth=el('auth'), msg=el('msg');
let url, domain;
async function init(){
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
  url=new URL(tab.url);
  if(!['https:','http:'].includes(url.protocol)) throw Error();
  el('site').textContent=url.hostname;
  plain.disabled=false;
  domain=['instagram.com','youtube.com'].find(d=>url.hostname===d || url.hostname.endsWith('.'+d));
  if(domain && url.protocol==='https:'){
    auth.hidden=false;
    el('hint').textContent='Вторая кнопка передаст локальному загрузчику cookies только этого сайта. Сначала попробуй без входа.';
  }
}
async function send(signed){
  if(plain.disabled) return;
  auth.disabled=plain.disabled=true;
  const data={url:url.href};
  try{
    if(signed){
      const request={permissions:['cookies'],origins:['https://*.'+domain+'/*']};
      if(!await chrome.permissions.request(request)){
        msg.textContent='Нет разрешения. Можно скачать без входа.';
        return;
      }
      const list=await chrome.cookies.getAll({url:url.href});
      data.cookies=list.filter(c=>!c.partitionKey).map(({domain,path,secure,expirationDate,name,value})=>
        ({domain,path,secure,expirationDate,name,value}));
      if(!data.cookies.length) data.notice='Сессия не найдена. Пробую без входа.';
    }
    const reply=await chrome.runtime.sendNativeMessage('local.videolink.chrome',data);
    if(!reply?.ok) throw Error();
    msg.textContent='Загрузка передана в окно VideoLink.';
  } catch(e) {
    msg.textContent='Не удалось запустить загрузку. Проверь ConnectChrome.cmd и разрешения расширения. Можно вставить ссылку в Start.cmd.';
  } finally {auth.disabled=plain.disabled=false;}
}
plain.onclick=()=>send(false);
auth.onclick=()=>send(true);
init().catch(()=>el('site').textContent='Открой страницу с видео.');
