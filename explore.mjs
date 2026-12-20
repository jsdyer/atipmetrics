// Keep both workspaces on one page and retain the original controls.
export const $ = id => document.getElementById(id);
export const num = x => x.toLocaleString('en-CA');
export const pct = (n,total) => total ? (100*n/total).toFixed(1)+'%' : '—';
export function el(tag,content,cls){
  const n=document.createElement(tag);
  if(cls)n.className=cls;
  if(content!=null)n.textContent=content;
  return n;
}
export function link(label,url){
  const a=el('a',label);
  a.href=url;
  return a;
}
export function action(label,run,cls){
  const b=el('button',label,cls); b.type='button'; b.onclick=run; return b;
}
export function saveCsv(name,rows){
  const text=rows.map(row=>row.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n');
  const u=URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8;'}));
  const a=link('Save',u); a.download=name+'.csv'; a.click();
  setTimeout(()=>URL.revokeObjectURL(u),2000);
}
let shown=false, initialized=false, localHash=location.hash;
const options=new URLSearchParams(location.search);
let selection=new URLSearchParams(options);
export function state(fields){
  selection=new URLSearchParams({view:'international',...fields});
  const url='?'+selection;
  $('study-link').href=url;
  $('study-share').href=url;
  if(shown)history.replaceState(null,'',url);
}
async function turn(open){
  if(open&&!shown) localHash=location.hash;
  shown=open;
  $('study').hidden=!open;
  $('local-panel').hidden=open;
  $('study-tabs').querySelector('[aria-current]')?.removeAttribute('aria-current');
  $(open?'study-link':'local-link').setAttribute('aria-current','page');
  if(!open){
    history.replaceState(null,'',location.pathname+localHash);
    dispatchEvent(new Event('resize'));
    return;
  }
  if(initialized){history.replaceState(null,'','?'+selection);return}
  initialized=true;
  try{
    const [response,app]=await Promise.all([fetch('./study.json'),import('./study.mjs?v=folders')]);
    if(!response.ok)throw Error('Missing edition');
    app.start(await response.json(),options);
  }catch(err){
    initialized=false;console.error(err);
    $('study').replaceChildren(el('p','The historical records could not open. Select the tab to retry.'));
  }
}
for(const [id,open] of [['study-link',true],['local-link',false]]){
  $(id).onclick=e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    e.preventDefault();turn(open);
  };
}
if(options.get('view')==='international')turn(true);

