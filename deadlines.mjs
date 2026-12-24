import { DEFAULT_OFFICE, LENSES, deadlinePair, changeInPoints } from './deadline-model.mjs';

const get = id => document.getElementById(id);
const fiscal = year => year.replace('-', '–');
const number = n => n.toLocaleString('en-CA');
const rate = fraction => fraction == null ? '—' : (100 * fraction).toFixed(1) + '%';
const label = office => office === DEFAULT_OFFICE ? 'IRCC' : office;
const lawTitle = {ati:'Access to Information Act', privacy:'Privacy Act'};
function item(tag, text, css) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (css) node.className = css;
  return node;
}

function valueText(value) {
  if (!value.rows) return 'No listing';
  if (value.rate == null) return value.missing ? 'Missing count' : 'No closures';
  return number(value.onTime) + ' of ' + number(value.closed);
}

function chart(period, lens) {
  const data = period[lens];
  const group = item('section', null, 'dl-year');
  group.append(item('h3', fiscal(period.period)), item('strong', rate(data.rate)));
  const grid = item('div', null, 'dl-files');
  grid.setAttribute('aria-hidden','true');
  if (data.folders == null) {
    grid.classList.add('dl-none');
    grid.textContent = '—';
  } else {
    for (let i=0; i<100; i++) grid.append(item('i', null, i < data.folders ? 'met' : 'late'));
  }
  group.append(grid, item('span', period.source ? valueText(data) : 'No workbook'));
  return group;
}

function direction(points) {
  if (!points) return 'held steady';
  const amount = Math.abs(points);
  return (points > 0 ? 'rose' : 'fell') + ' by ' +
    (amount < 0.05 ? 'less than 0.1' : amount.toFixed(1)) + ' percentage ' +
    (amount.toFixed(1) === '1.0' ? 'point' : 'points');
}

function explain(pair, lens, office) {
  if (!pair[0].source) return 'Choose a later year to compare two workbooks.';
  if (lens !== 'all' && pair.some(p=>!p.only.rows)) {
    return 'This name is missing from one or both years. We can’t compare this office across the two reports.';
  }
  const points = changeInPoints(pair, lens);
  if (points == null) return 'We need eligible closures in both years to compare rates.';
  const text = 'The on-time share ' + direction(points) + '.';
  const overall = changeInPoints(pair,'all'), others = changeInPoints(pair,'others');
  if (overall * others < 0 && pair.every(p => p.share != null)) {
    if (lens === 'all') return text + ' Try leaving out ' + label(office) + '. The direction flips.';
    if (lens === 'others') return text + ' With ' + label(office) + ' included, it ' + direction(overall) + '.';
  }
  return text;
}

function volumeRow(period) {
  const row = item('div',null,'dl-volume-year');
  const bar = item('span',null,'dl-volume-bar');
  bar.setAttribute('aria-hidden','true');
  const fill = item('b');
  fill.style.width = (100 * period.share) + '%';
  bar.append(fill);
  row.append(item('span',fiscal(period.period)),bar,item('strong',rate(period.share)));
  return row;
}

function drawVolume(pair, office) {
  get('dl-share-label').textContent = label(office) + '’s share of all closures';
  get('dl-volume').replaceChildren(...pair.filter(p=>p.share != null).map(volumeRow));
  get('dl-why').textContent = pair.some(p=>p.source && p.share == null)
    ? 'A missing listing or count leaves a gap. The reports use exact names, which may change.'
    : 'Every file counts equally, so busy offices have more influence on the overall rate.';
}

export function deadlinePanel({data, initial, law, year, render, syncHash, trace}) {
  const office = get('dl-office'), act = get('dl-act'), period = get('dl-period');
  const allOffices = [...new Set(Object.values(data.years).flatMap(acts =>
    Object.values(acts).flatMap(report=>report.rows.map(row=>row[0]))))].sort((a,b)=>a.localeCompare(b,'en-CA'));
  const defaultName = allOffices.includes(DEFAULT_OFFICE) ? DEFAULT_OFFICE : allOffices[0];
  office.replaceChildren(...allOffices.map(n=>new Option(n===DEFAULT_OFFICE ? 'IRCC (immigration)' : n,n)));
  office.value = allOffices.includes(initial.get('office')) ? initial.get('office') : defaultName;
  let lens = LENSES.includes(initial.get('lens')) ? initial.get('lens') : 'all';
  let snapshotKey;
  for (const option of year.options) {
    const [prior] = deadlinePair(data,law.value,option.value,office.value);
    const text = prior.source ? fiscal(prior.period)+' to '+fiscal(option.value) : fiscal(option.value)+' only';
    period.add(new Option(text, option.value));
  }
  const controls = get('dl-modes').querySelectorAll('button');
  function save(params, focused=false) {
    if (focused || lens !== 'all') params.set('lens',lens);
    if (office.value !== defaultName) params.set('office',office.value);
    if (focused) params.set('focus','deadlines');
  }
  function draw() {
    const key = JSON.stringify([law.value, year.value, office.value, lens]);
    if (key === snapshotKey) return;
    snapshotKey = key;
    act.value = law.value;
    period.value = year.value;
    const name = office.value;
    get('dl-reset').hidden = name === defaultName;
    const pair = deadlinePair(data,act.value,period.value,name);
    const title = {all:'All reporting institutions', only:label(name)+' alone', others:'All except '+label(name)};
    for (const button of controls) {
      button.setAttribute('aria-pressed', String(button.dataset.lens === lens));
      button.setAttribute('aria-label', button.textContent + ' · ' + title[button.dataset.lens]);
    }
    get('dl-label').textContent = 'Closed on time · ' + title[lens];
    get('dl-result').textContent = explain(pair,lens,name);
    drawVolume(pair,name);
    get('dl-charts').replaceChildren(...pair.map(row=>chart(row,lens)));
    get('dl-sources').replaceChildren(...pair.filter(p=>p.source).map(p=>{
      const anchor=item('a',fiscal(p.period)+' workbook (XLSX)');
      anchor.href=p.source;
      return anchor;
    }));
    get('dl-coverage').replaceChildren(...pair.filter(p=>p.source).map(p=>{
      const part = p[lens];
      return item('li', fiscal(p.period)+' · '+number(part.included)+' of '+number(part.rows)+
        ' listed institutions included. '+number(part.rows-part.included-part.missing)+
        ' with no closures. '+number(part.missing)+' with unavailable or inconsistent counts.'+
        (p.sourceName ? ' The workbook lists “'+p.sourceName+'”.' : ''));
    }));
    get('dl-read').textContent=lawTitle[act.value]+' · Treasury Board of Canada Secretariat · Source checked '+data.built+
      (name===DEFAULT_OFFICE ? '. IRCC is Immigration, Refugees and Citizenship Canada.' : '');
    const share=new URLSearchParams({law:act.value,year:period.value});
    save(share,true);
    get('dl-share').href='./#'+share;
    get('dl-link-status').textContent='';
    const show = get('dl-trace');
    const row = pair.slice().reverse().find(p=>p.only.rows);
    show.disabled = !row;
    show.onclick=()=>row && trace(name,row.period);
    get('deadlines').hidden=false;
  }
  controls.forEach(button=>button.onclick=()=>{
    lens=button.dataset.lens;
    draw();
    syncHash();
  });
  office.onchange=()=>{
    if (lens==='all') lens='others';
    draw();
    syncHash();
  };
  act.onchange=()=>{law.value=act.value;render();};
  period.onchange=()=>{year.value=period.value;render();};
  get('dl-share').onclick=event=>{
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.replaceState(null,'',get('dl-share').href);
    get('dl-link-status').textContent='You can now copy this comparison’s URL from the address bar.';
  };
  get('dl-reset').onclick=()=>{
    office.value=defaultName;
    lens='all';
    draw();
    syncHash();
  };
  return {draw,save};
}
