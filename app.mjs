import { deadlinePanel } from './deadlines.mjs';
import { deadlineTotals } from './deadline-model.mjs';
import { showResearch } from './research.mjs';

const get = (id) => document.getElementById(id);
const law = get('law');
const year = get('year');
const search = get('search');
const sort = get('sort');
const scope = get('scope');
const numbers = new Intl.NumberFormat('en-CA');
const percentages = new Intl.NumberFormat('en-CA', { style: 'percent', maximumFractionDigits: 1 });
const names = { ati: 'Access to Information', privacy: 'Privacy' };
const state = { data: null, selected: '', limit: 30 };
const initial = new URLSearchParams(location.hash.slice(1));
let deadlines;

function cell(tag, value) {
  const element = document.createElement(tag);
  if (value instanceof Node) element.append(value);
  else element.textContent = value;
  return element;
}

function row(values) {
  const element = document.createElement('tr');
  element.append(...values.map(value => cell('td', value)));
  return element;
}

function count(value) {
  return value === null ? '—' : numbers.format(value);
}

function rate(onTime, closed) {
  return onTime !== null && closed > 0 ? onTime / closed : null;
}

function fmtRate(onTime, closed) {
  const value = rate(onTime, closed);
  return value === null ? '—' : percentages.format(value);
}

function values(record) {
  return [count(record[1]), count(record[3]), fmtRate(record[6], record[3]), count(record[4]), count(record[5])];
}

function syncHash() {
  const params = new URLSearchParams({ law: law.value, year: year.value });
  if (search.value.trim()) params.set('q', search.value.trim());
  if (state.selected) params.set('institution', state.selected);
  if (sort.value !== 'received') params.set('sort', sort.value);
  if (scope.value !== 'all') params.set('scope', scope.value);
  if (get('trace').value) params.set('trace',get('trace').value);
  if (initial.get('check') === '1' && get('trace').value === initial.get('trace')) params.set('check','1');
  if (get('view').value !== 'flow') params.set('view',get('view').value);
  deadlines?.save(params);
  history.replaceState(null, '', '#' + params.toString());
}

function profile(focus = false) {
  const panel = get('profile');
  panel.hidden = !state.selected;
  if (panel.hidden) return;
  get('institution').textContent = state.selected;
  const entries = [];
  for (const y of Object.keys(state.data.years).sort().reverse()) {
    for (const l of Object.keys(names)) {
      const record = state.data.years[y][l].rows.find(r => r[0] === state.selected);
      if (record) {
        const check = cell('button','Totals');
        check.type = 'button';
        check.className = 'link';
        check.setAttribute('aria-label','Check '+y+' '+names[l]+' totals');
        check.onclick = () => {
          law.value = l;
          year.value = y;
          // The profile can stay open after its institution has been filtered out.
          if (!matches().some(r => r[0] === state.selected)) {
            search.value = '';
            scope.value = 'all';
          }
          render();
          focusCheck(state.selected);
        };
        entries.push(row([y, names[l], check, ...values(record)]));
      }
    }
  }
  get('history').replaceChildren(...entries);
  get('request-search').href = '../atip/#' + new URLSearchParams({ q: state.selected }).toString();
  showResearch(state.selected, year.value);
  if (focus) {
    panel.focus({ preventScroll: true });
    panel.scrollIntoView({ block: 'nearest' });
  }
}

function matches() {
  const terms = search.value.toLocaleLowerCase().trim().split(/\s+/);
  const snapshot = state.data.years[year.value][law.value];
  const position = state.data.keys.indexOf(sort.value) + 1;
  const metric = position ? r => r[position] : r => rate(r[6], r[3]);
  const records = snapshot.rows.filter(r => {
    const name = r[0].toLocaleLowerCase();
    const ircc = name.replaceAll(',', '') === 'immigration refugees and citizenship canada';
    const source = snapshot.sourceNames?.[r[0]]?.toLocaleLowerCase() ?? '';
    return (scope.value === 'all' || !ircc) && terms.every(term => name.includes(term) || source.includes(term));
  });
  return records.sort((a, b) => (metric(b) ?? -1) - (metric(a) ?? -1) || a[0].localeCompare(b[0]));
}

function bar(label, value, max, text, alternate=false) {
  const line=cell('div','');
  line.className='plot-row';
  const track=cell('div',''), fill=cell('div','');
  track.className='track';
  track.setAttribute('aria-hidden','true');
  fill.className=alternate?'fill alternate':'fill';
  fill.style.width=(Number.isFinite(value) && max>0 ? 100*value/max : 0)+'%';
  track.append(fill);
  line.append(label,cell('strong',text),track);
  return line;
}

// Fiscal years must be consecutive. Do not infer a previous close from a
// differently named institution, another Act or the last available row.
function previousReturn(years, fiscal, act) {
  const start = Number(fiscal.slice(0,4));
  const period = (start - 1) + '-' + fiscal.slice(2,4);
  const report = years[period]?.[act];
  const closes = new Map(report?.rows.map(r => [r[0], r[4]]));
  return {period, source:report?.source, closes};
}

function reconcile([name, received, opening, closed, reported], previous) {
  const prior = previous.closes.get(name) ?? null;
  const calculated = [opening, received, closed].every(Number.isInteger) ? opening + received - closed : null;
  const difference = Number.isInteger(reported) && calculated !== null ? reported - calculated : null;
  const transition = Number.isInteger(opening) && Number.isInteger(prior) ? opening - prior : null;
  return {prior, calculated, difference, transition};
}

const signed = value => value > 0 ? '+' + count(value) : count(value);

function focusCheck(name) {
  get('trace').value = name;
  drawTrend();
  syncHash();
  get('balance').focus({preventScroll:true});
  get('balance').scrollIntoView({block:'start'});
}

function drawReview(rows) {
  const previous = previousReturn(state.data.years, year.value, law.value);
  const differences = rows.map(r => ({name:r[0], ...reconcile(r, previous)}))
    .filter(r => r.difference || r.transition)
    .sort((a,b) => Number(!!b.difference) - Number(!!a.difference) || a.name.localeCompare(b.name));
  get('review').hidden = !differences.length;
  const summary = [];
  for (const [key,label] of [['difference','year-end'],['transition','opening']]) {
    const n = differences.filter(r => r[key]).length;
    if (n) summary.push(n+' '+label+' '+(n === 1 ? 'difference' : 'differences'));
  }
  get('review-count').textContent = 'Review '+summary.join(' and ');
  get('review-list').replaceChildren(...differences.map(({name,difference,transition}) => {
    const label = [];
    if (difference) label.push('year-end '+signed(difference));
    if (transition) label.push('opening '+signed(transition));
    const button = cell('button',name+' · '+label.join(' · '));
    button.type = 'button';
    button.className = 'link';
    button.onclick = () => { get('review').open = false; focusCheck(name); };
    return button;
  }));
}

function drawCheck(record) {
  get('balance').hidden = !record;
  if (!record) return;
  const [name,received,opening,closed,reported] = record;
  const previous = previousReturn(state.data.years, year.value, law.value);
  const {prior,calculated,difference,transition} = reconcile(record, previous);
  get('balance-context').textContent = name+' · '+names[law.value]+' Act · '+year.value;
  get('equation').textContent = calculated === null ? 'A count is missing.' :
    count(opening)+' + '+count(received)+' − '+count(closed)+' = '+count(calculated);
  const outcome = difference === null ? 'There is too little data to compare.' :
    difference === 0 ? 'This matches the calculation.' :
    'Difference from calculation '+signed(difference)+'. Charts use the reported count.';
  get('reported').replaceChildren(cell('strong','Reported carryover '+count(reported)+'. '),outcome);
  get('prior-close').textContent = prior === null ?
    'No closing count for '+previous.period+' under this name and Act.' :
    previous.period+' ended with '+count(prior)+' open requests. '+
    (transition === null ? 'This year’s opening count is unavailable.' :
      transition === 0 ? 'This year opened with the same count.' :
      'This year opened with '+count(opening)+' ('+signed(transition)+').');
  const links = get('balance-links');
  const source = cell('a',year.value+' XLSX');
  source.href = state.data.years[year.value][law.value].source;
  links.replaceChildren(source);
  if (previous.source && prior !== null) {
    const last = cell('a',previous.period+' XLSX');
    last.href = previous.source;
    links.append(last);
  }
  const share = cell('a','Link to this check');
  share.href = '#' + new URLSearchParams({law:law.value,year:year.value,trace:name,check:'1'});
  share.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.replaceState(null, '', share.href);
    get('balance').scrollIntoView();
  };
  links.append(share);
}

function drawRanking(rows) {
  const trace=get('trace'), previous=trace.value || initial.get('trace') || initial.get('institution');
  get('visuals').hidden=!rows.length;
  trace.replaceChildren(...rows.map(r=>r[0]).sort((a,b)=>a.localeCompare(b)).map(n=>new Option(n,n)));
  if(!rows.length) return;
  trace.value=rows.some(r=>r[0]===previous) ? previous : rows[0][0];
  const position=state.data.keys.indexOf(sort.value)+1;
  const value=r=>position ? r[position] : rate(r[6],r[3]);
  const ranked=rows.filter(r=>Number.isFinite(value(r))).slice(0,8);
  const max=position ? value(ranked[0] || []) : 1;
  get('rank-title').textContent=sort.selectedOptions[0].text+' · '+year.value;
  get('ranking').replaceChildren(...ranked.map(r=>{
    const button=cell('button',r[0]);
    button.type='button'; button.className='link';
    button.onclick=()=>{
      trace.value=r[0];
      drawTrend(); syncHash();
      trace.focus({preventScroll:true}); trace.scrollIntoView({block:'nearest'});
    };
    return bar(button,value(r),max,position ? count(value(r)) : fmtRate(r[6],r[3])+' of '+count(r[3])+' closed');
  }));
  get('ranking').append(cell('p',ranked.length ? 'Showing up to eight institutions with reported values. Change Order by above to rank another measure.' : 'No values available for this measure.'));
  drawReview(rows);
  drawTrend();
}

function drawTrend() {
  const name=get('trace').value, view=get('view').value;
  const timeline=Object.entries(state.data.years).sort(([a],[b])=>a.localeCompare(b)).map(([y,acts])=>{
    const snapshot=acts[law.value];
    return {y,source:snapshot.source,r:snapshot.rows.find(r=>r[0]===name)};
  });
  const columns=view==='flow' ? [['Received',1],['Closed',3]] : [['Carried over',4],['Overdue',5]];
  const max=Math.max(0,...timeline.flatMap(({r})=>columns.map(([,i])=>r?.[i]??0)));
  const chosen=timeline.find(t=>t.y===year.value)?.r;
  drawCheck(chosen);
  let reading='No report for this year.';
  if(chosen) {
    reading=names[law.value]+' Act · '+year.value+'. ';
    if(view==='flow') {
      const [received,closed]=[chosen[1],chosen[3]];
      reading+=Number.isFinite(received)&&Number.isFinite(closed)
        ? (received===closed ? 'The institution received and closed equal numbers of requests.' :
          'The institution '+(received>closed?'received ':'closed ')+count(Math.abs(received-closed))+' more requests than it '+(received>closed?'closed.':'received.'))
        : 'The comparison is unavailable.';
    } else if(view==='backlog') {
      reading+=count(chosen[5])+' overdue among '+count(chosen[4])+' open requests at year-end.';
    } else {
      reading+=count(chosen[6])+' of '+count(chosen[3])+' closures met the legislated timeline.';
    }
  }
  get('reading').textContent=reading;
  get('interpretation').textContent={
    flow:'Closures can include older requests. A difference between arrivals and closures alone cannot tell you how long a request took.',
    backlog:'Overdue files are already included in the carried-over total.',
    timing:'Legal extensions count toward the deadline. The scale runs to 100%. Check the number closed, especially for small institutions.'
  }[view];
  get('trend').replaceChildren(...timeline.map(({y,r,source})=>{
    const group=cell('div',''), link=cell('a',y);
    link.href=source; link.title='Treasury Board workbook for '+y;
    group.className='year-block'+(y===year.value?' selected-year':'');
    group.append(link);
    if(!r) group.append(cell('p','No report under this name.'));
    else if(view==='timing') group.append(bar(cell('span',count(r[6])+' of '+count(r[3])+' closed'),rate(r[6],r[3]),1,fmtRate(r[6],r[3])));
    else columns.forEach(([label,i],index)=>group.append(bar(cell('span',label),r[i],max,count(r[i]),index===1)));
    return group;
  }));
  for(const button of get('ranking').querySelectorAll('button')) button.setAttribute('aria-pressed',String(button.textContent===name));
}

get('jump-check').onclick = () => focusCheck(get('trace').value);
get('jump-table').onclick=e=>{
  e.preventDefault();
  get('results').scrollIntoView();
  get('export').focus({preventScroll:true});
};
for(const id of ['trace','view']) get(id).onchange=()=>{drawTrend();syncHash();};
get('open-profile').onclick=()=>{
  state.selected=get('trace').value;
  profile(true); syncHash();
};
for(const example of ['backlog','volume']) get(example+'-example').onclick=()=>{
  const backlog=example==='backlog';
  search.value='';
  sort.value=backlog?'overdue':'received';
  scope.value=backlog?'exclude-ircc':'all';
  get('view').value=backlog?'backlog':'flow';
  state.limit=30; render();
  get('trace').value=matches()[0]?.[0] || '';
  drawTrend(); syncHash();
};

function render() {
  if (!state.data) return;
  deadlines?.draw();
  const snapshot = state.data.years[year.value][law.value];
  const rows = matches();
  get('clear').hidden = !search.value && scope.value === 'all' && sort.value === 'received';
  const sum = i => rows.some(r => r[i] !== null) ? rows.reduce((total, r) => total + (r[i] ?? 0), 0) : null;
  const { onTime, closed } = deadlineTotals(rows);
  get('overview').replaceChildren(...[
    ['Received', count(sum(1))], ['Closed', count(sum(3))],
    ['Carried over', count(sum(4))], ['Within timeline', fmtRate(onTime, closed)]
  ].map(([label, value]) => {
    const card = cell('div', '');
    card.className = 'card';
    card.append(cell('span', label), cell('strong', rows.length ? value : '—'));
    return card;
  }));
  get('rows').replaceChildren(...rows.slice(0, state.limit).map(record => {
    const button = cell('button', record[0]);
    button.className = 'link';
    button.type = 'button';
    button.addEventListener('click', () => {
      state.selected = record[0];
      profile(true);
      syncHash();
    });
    return row([button, ...values(record)]);
  }));
  drawRanking(rows);
  get('more').hidden = rows.length <= state.limit;
  get('more').textContent = `Show more institutions (${count(Math.min(rows.length, state.limit))} of ${count(rows.length)} shown)`;
  get('export').disabled = !rows.length;
  get('source').href = snapshot.source;
  get('results').hidden = false;
  get('status').textContent = rows.length
    ? `${names[law.value]} Act · ${year.value} · totals for ${count(rows.length)} ${rows.length === 1 ? "institution" : "institutions"} · source checked ${state.data.built}`
    : 'No institutions match. Try a shorter name or change the fiscal year.';
  syncHash();
  if (state.selected) showResearch(state.selected, year.value);
}

function csvField(value) {
  if (Number.isInteger(value)) return String(value);
  const text = String(value ?? '');
  return '"' + (/^[=+\-@\t\r]/.test(text) ? "'" : '') + text.replaceAll('"', '""') + '"';
}

get('export').addEventListener('click', () => {
  const headers = ['Fiscal year', 'Law', 'Institution', 'Received', 'Previously outstanding', 'Closed', 'Carried over', 'Overdue', 'Closed within legislated timeline',
    'Calculated carryover', 'Reported minus calculated', 'Previous year reported carryover', 'Opening minus previous carryover',
    'Institution in workbook'];
  const sourceNames = state.data.years[year.value][law.value].sourceNames;
  const previous = previousReturn(state.data.years, year.value, law.value);
  const records = matches().map(record => {
    const {calculated,difference,prior,transition} = reconcile(record,previous);
    return [year.value, names[law.value], ...record, calculated, difference, prior, transition, sourceNames?.[record[0]] ?? record[0]];
  });
  const file = new Blob([[headers, ...records].map(r => r.map(csvField).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(file);
  const link = cell('a', '');
  link.href = url;
  link.download = `atip-metrics-${law.value}-${year.value}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

get('clear').onclick=()=>{
  search.value = '';
  scope.value = 'all';
  sort.value = 'received';
  state.limit = 30;
  search.focus();
  render();
};

get('more').addEventListener('click', () => {
  state.limit += 50;
  render();
});
get('law').form.addEventListener('submit', event => event.preventDefault());
for (const input of [law, year, search, sort, scope]) {
  input.addEventListener(input === search ? 'input' : 'change', () => {
    state.limit = 30;
    render();
  });
}

try {
  const response = await fetch('./data.json');
  if (!response.ok) throw new Error('Data unavailable');
  state.data = await response.json();
  const years = Object.keys(state.data.years).sort().reverse();
  if (!years.length) throw new Error('Data empty');
  year.replaceChildren(...years.map(y => new Option(y, y)));
  year.disabled = false;
  if (years.includes(initial.get('year'))) year.value = initial.get('year');
  if (Object.hasOwn(names, initial.get('law'))) law.value = initial.get('law');
  if ([...sort.options].some(option => option.value === initial.get('sort'))) sort.value = initial.get('sort');
  if (initial.get('scope') === 'exclude-ircc') scope.value = 'exclude-ircc';
  search.value = initial.get('q') ?? '';
  const institution = initial.get('institution');
  if (['flow','backlog','timing'].includes(initial.get('view'))) get('view').value=initial.get('view');
  deadlines = deadlinePanel({
    data: state.data, law, year, initial, render, syncHash,
    trace(name, period) {
      year.value = period;
      scope.value = 'all';
      search.value = '';
      sort.value = 'closed';
      state.limit = 30;
      state.selected = '';
      get('profile').hidden = true;
      get('view').value = 'timing';
      render();
      get('trace').value = name;
      drawTrend();
      syncHash();
      get('trace').focus({preventScroll:true});
      get('trace').scrollIntoView({block:'start'});
    }
  });
  render();
  if (initial.get('focus') === 'deadlines' && !get('local-panel').hidden) {
    requestAnimationFrame(() => get('deadlines').scrollIntoView());
  }
  if (institution && Object.values(state.data.years).some(data => Object.values(data).some(s => s.rows.some(r => r[0] === institution)))) {
    state.selected = institution;
    profile();
    syncHash();
  }
  if (initial.get('check') === '1' && get('trace').value === initial.get('trace')) {
    requestAnimationFrame(() => get('balance').scrollIntoView());
  }
} catch (error) {
  get('status').textContent = 'The data snapshot is unavailable. The source workbooks are listed below.';
  console.error(error);
}
