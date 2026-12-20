import {$,num,pct,el,action,link,state,saveCsv} from './explore.mjs?v=folders';

const defaults={ca:'Immigration Refugees and Citizenship Canada',uk:'National Archives'};
export function start(data,params){
  $('study').innerHTML=`
  <div class="sheet">
    <div class="eyebrow">Canada and the UK · Four reporting years from 2021</div>
    <h2>How much does one office change the picture?</h2>
    <p>Choose a pair of offices and a year. The bars show how many requests each office received and how many went elsewhere.</p>
    <div class="tools presets" role="group" aria-label="Compare offices"><button id="leaders">IRCC and the National Archives</button><button id="justice">Justice departments</button><button id="defence">Defence departments</button></div>
    <div class="tools" id="periods" role="group" aria-label="Select a reporting year"></div>
    <p class="note">Canada runs April to March. The UK uses January to December. Each pair overlaps by nine months. Compare trends within each country.</p>
  </div>
  <div class="two" id="countries"></div>
  <div class="sheet">
    <h3>Where did the change come from?</h3>
    <div id="split-story" aria-live="polite"></div>
    <p>Try the National Archives. Compare the 2022 and 2024 UK totals, then follow the pale part of each bar to see what happened elsewhere.</p>
    <div class="tools"><a id="study-share">Link to this comparison</a><button id="csv-world">Save both histories as CSV</button></div>
    <details open><summary>What each return counts</summary>
    <p>Canada includes formal Access to Information Act requests reported by federal institutions. Privacy Act requests are separate. The UK figures include environmental information requests and cover bodies in the Cabinet Office series. Local governments are outside this view. Agencies and their responsibilities can change across years.</p>
    <p>The four bars in each panel use its own scale. A missing organization is left unmeasured. Counts tell us about workload and coverage, not service quality, population or legal compliance.</p>
    <p>Adapted from <a href="https://open.canada.ca/data/en/dataset/236294e1-bc74-486f-ab97-422227bc8832">Treasury Board of Canada</a> under the <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a> and the <a href="https://www.gov.uk/government/statistics/freedom-of-information-statistics-annual-2024/freedom-of-information-statistics-annual-2024-bulletin">UK Cabinet Office 2024 annual returns</a>, © Crown copyright under <a href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/">OGL v3.0</a>. The annual count uses only full-year rows.</p></details>
  </div>`;
  let index=data.ca.findIndex(x=>x.label.startsWith(params.get('period')||'2024'));
  if(index<0)index=data.ca.length-1;
  const keys=['ca','uk'],labels={ca:'Canada',uk:'United Kingdom'},csv={};
  for(const [i,d] of data.ca.entries())$('periods').append(action(d.label+' / '+data.uk[i].label,()=>{index=i;render()}));
  for(const k of keys){
    const card=el('div',null,'sheet');
    card.innerHTML=`<h3><span aria-hidden="true">${k.toUpperCase()}</span>${labels[k]}</h3>
    <div class="big" id="share-${k}"></div>
    <label>Reporting body<select id="office-${k}"></select></label>
    <p id="year-${k}" class="note"></p><p class="breakdown" id="total-${k}"></p>
    <div class="note key"><span class="slice-key">Selected</span><span>All other bodies</span></div>
    <div id="annual-${k}"></div><p class="note" id="rest-${k}"></p>
    <details><summary>Rankings for this year</summary><div id="rank-${k}" class="rank-office"></div></details>
    <div class="tools" id="source-${k}"></div>`;
    $('countries').append(card);
    const control=$('office-'+k);
    for(const name of [...new Set(data[k].flatMap(d=>Object.keys(d.rows)))].sort())control.add(new Option(name,name));
    control.value=params.get(k)||'';
    if(!control.value)control.value=defaults[k];
    control.onchange=render;
  }
  function delta(n){return n===0?'no change':(n>0?'up ':'down ')+num(Math.abs(n))}
  const presets = new Map();
  function render(){
    for (const [id, pair] of presets) {
      const selected=keys.every((key,i)=>$('office-'+key).value===pair[i]);
      $(id).setAttribute('aria-pressed',String(selected));
    }
    const fields={period:data.uk[index].label};
    [...$('periods').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(index===i)));
    $('split-story').replaceChildren();
    for(const k of keys){
      const name=$('office-'+k).value;
      fields[k]=name;
      const list=data[k].map(d=>{
        const total=Object.values(d.rows).reduce((a,b)=>a+b,0), n=d.rows[name];
        return {...d,n,total,other:n==null?null:total-n};
      });
      const d=list[index], max=Math.max(...list.map(r=>r.total));
      $('year-'+k).textContent=d.label+' · '+Object.keys(d.rows).length+' bodies in the return';
      $('share-'+k).textContent=d.n==null?'No row':pct(d.n,d.total);
      $('total-'+k).textContent=d.n==null?'No separate count under that name.':num(d.n)+' of '+num(d.total)+' requests went to '+name+'.';
      $('rest-'+k).textContent=d.n==null?'A missing row is not a zero.':'Without this office in '+d.label+' · '+num(d.other)+' requests.';
      const annual=$('annual-'+k);annual.replaceChildren();
      list.forEach((r,i)=>{
        const button=action('',()=>{
          index=i;render();
          annual.children[i].focus({preventScroll:true});
        },'office-bar');
        button.setAttribute('aria-pressed',String(i===index));
        const caption=el('span',r.label+' · '+num(r.total));
        const track=el('span',null,'track');track.style.width=(100*r.total/max)+'%';
        if(r.n!=null){
          const part=el('i');part.style.width=(100*r.n/r.total)+'%';track.append(part);
        }else track.classList.add('gap');
        button.append(caption,track,el('small',r.n==null?'No separate count':num(r.n)+' + '+num(r.other)+' others'));
        annual.append(button);
      });
      const rank=$('rank-'+k);rank.replaceChildren();
      Object.entries(d.rows).sort((a,b)=>b[1]-a[1]).forEach(([agency,v],i)=>{
        rank.append(action((i+1)+'. '+agency+' · '+num(v),()=>{$('office-'+k).value=agency;render();$('office-'+k).focus()}));
      });
      $('source-'+k).replaceChildren(link(k==='ca'?'Canadian workbook ↗':'UK annual data ↗',d.source));
      if(k==='ca'&&d.n!=null)$('source-'+k).append(link('Explore institution','./#'+new URLSearchParams({law:'ati',year:d.label,institution:name})));
      const first=index?list[0]:list[index], last=index?d:list.at(-1);
      const line=el('p');
      line.append(el('strong',labels[k]+' · '+first.label+' to '+last.label+' '),
        'Total '+delta(last.total-first.total)+'. '+(first.n==null||last.n==null?'Separate counts are unavailable at one or both ends.':name+' '+delta(last.n-first.n)+'. Other bodies combined '+delta(last.other-first.other)+'.'));
      $('split-story').append(line);
      csv[k]=list.map(r=>[labels[k],r.label,name,r.n,r.other,r.total,r.source]);
    }
    state(fields);
  }
  for(const [id,ca,uk] of [['leaders',defaults.ca,defaults.uk],['justice','Justice','Ministry of Justice'],['defence','National Defence','Ministry of Defence']]){
    const pick=(k,s)=>[...$('office-'+k).options].find(o=>o.value===s||o.value.startsWith(s+' ')||o.value.includes('of '+s+' '))?.value;
    const pair=[pick('ca',ca),pick('uk',uk)];
    if(pair.some(x=>!x))$(id).hidden=true;
    else presets.set(id,pair);
    $(id).onclick=()=>{keys.forEach((k,i)=>$('office-'+k).value=pair[i]);render()};
  }
  $('csv-world').onclick=()=>saveCsv('foi-workload',[['Coverage','Reporting period','Body','Selected','All others','Received','Source'],...csv.ca,...csv.uk]);
  render();
}
