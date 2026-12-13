"""Freeze the four overlapping start years using official annual returns."""
from pathlib import Path
import csv, io, json, sys
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
UK="https://assets.publishing.service.gov.uk/media/68108ef4b0d43971b07f5c84/foi-statistics-annual-2024-published-data.csv"
YEARS=range(2021,2025)
def build(raw,source):
    rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    out={'ca':[], 'uk':[]}
    for y in YEARS:
        year=f'{y}-{str(y+1)[-2:]}'
        d=source["years"][year]["ati"]
        for key,label,url,pairs in [
           ('ca',year,d['source'],[(r[0],r[1]) for r in d["rows"]]),
           ('uk',str(y),UK,[(r["Government body"],int(r["Total requests received"])) for r in rows if r["Quarter"]==str(y)])]:
            if len(pairs)<30 or len(set(n for n,_ in pairs))!=len(pairs) or not all(n and type(v)==int and v>=0 for n,v in pairs):
                raise ValueError('Check agency names and missing values')
            out[key].append(dict(label=label,source=url,rows=dict(sorted(pairs,key=lambda p:-p[1]))))
    return out
if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urlopen(UK,timeout=40).read()
    out=build(raw,json.loads((ROOT/"data.json").read_text()))
    (ROOT/'study.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')

