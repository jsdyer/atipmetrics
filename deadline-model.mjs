// Treasury Board's first worksheet. Request totals are counts, not percentages.
// Use the same paired fields to decide eligibility in every part of the desk.
export const DEFAULT_OFFICE = 'Immigration Refugees and Citizenship Canada';
export const LENSES = ['all', 'others', 'only'];

export function eligibleTiming(row) {
  const closed = row[3], timely = row[6];
  return Number.isSafeInteger(closed) && closed > 0 &&
    Number.isSafeInteger(timely) && timely >= 0 && timely <= closed;
}

export function deadlineTotals(rows) {
  let closed = 0, onTime = 0, included = 0, missing = 0;
  for (const row of rows) {
    if (eligibleTiming(row)) {
      closed += row[3];
      onTime += row[6];
      included++;
    } else if (row[3] !== 0 || (row[6] != null && row[6] !== 0)) missing++;
  }
  return {
    closed, onTime, included, missing, rows: rows.length,
    rate: closed ? onTime / closed : null,
    folders: closed ? Math.round(100 * onTime / closed) : null
  };
}

// Only consecutive years. Published institution names can change, so never
// stitch together differently named rows or imply an absent office closed zero.
export function deadlinePair(data, act, year, name) {
  const earlier = (Number(year.slice(0, 4)) - 1) + '-' + year.slice(2, 4);
  return [earlier, year].map(period => {
    const snapshot = data.years[period]?.[act];
    const rows = snapshot?.rows ?? [];
    const only = deadlineTotals(rows.filter(row => row[0] === name));
    const all = deadlineTotals(rows);
    return {
      period, source: snapshot?.source, sourceName:snapshot?.sourceNames?.[name], all, only,
      others: deadlineTotals(rows.filter(row => row[0] !== name)),
      share: only.rows && !only.missing && all.closed ? only.closed / all.closed : null,
    };
  });
}

export function changeInPoints(pair, lens) {
  const [a, b] = pair.map(period => period[lens].rate);
  if (a == null || b == null) return null;
  return (b - a) * 100;
}
