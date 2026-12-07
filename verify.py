"""Reproduce the two-run proof in a new, disposable on-disk database."""
import csv, hashlib, json, sqlite3, subprocess, sys, tempfile
from pathlib import Path
from collections import Counter

def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
SOURCE='fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6'
METRICS="count(*), coalesce(sum(delay>0),0), coalesce(sum(max(delay,0)),0), round(100.0*avg(delay>0),4), round(avg(CASE WHEN delay>0 THEN delay END),4)"
def snapshot(db):
    with sqlite3.connect(db) as c:
        sql=lambda s:c.execute(s).fetchall()
        checks=sql('SELECT id,placed,shipped,actual,planned,mode,status,delivery,region,market,lines FROM orders ORDER BY id')
        return dict(all_orders=len(checks),line_count=sum(r[-1] for r in checks),
            order_rows_sha256=hashlib.sha256(json.dumps(checks,ensure_ascii=False).encode()).hexdigest(),
            exceptions=sql('SELECT count(*) FROM exceptions')[0][0],
            status_cross_tab=sql('SELECT status,delivery,count(*) FROM orders GROUP BY 1,2 ORDER BY 1,2'),
            eligible=sql(f'SELECT {METRICS} FROM dispatch')[0],
            by_mode=sql(f'SELECT mode,{METRICS} FROM dispatch GROUP BY 1 ORDER BY 1'),
            by_region=sql(f'SELECT region,{METRICS} FROM dispatch GROUP BY 1 ORDER BY 1'),
            monthly_coverage=sql("SELECT substr(placed,1,7),count(*),sum(lines),group_concat(distinct market) FROM orders GROUP BY 1 ORDER BY 1"))

def independent(path):
    orders={}
    items=set()
    rows=0
    with open(path,encoding='cp1252',newline='') as f:
        for r in csv.DictReader(f):
            rows+=1
            items.add(r['Order Item Id'])
            orders.setdefault(r['Order Id'],(
                int(r['Days for shipping (real)'])-int(r['Days for shipment (scheduled)']),
                *(r[k].strip() for k in ('Order Status','Delivery Status','Shipping Mode','Order Region'))))
    assert len(items)==rows
    eligible=[r for r in orders.values() if r[1] not in {'CANCELED','SUSPECTED_FRAUD'} and r[2]!='Shipping canceled']
    sums=lambda seq:(len(seq),sum(r[0]>0 for r in seq),sum(max(0,r[0]) for r in seq))
    return dict(counts=(rows,len(orders),*sums(eligible)),
        by_mode={k:sums([r for r in eligible if r[3]==k]) for k in {r[3] for r in eligible}},
        by_region={k:sums([r for r in eligible if r[4]==k]) for k in {r[4] for r in eligible}})

def main(path):
    actual_hash=sha(path)
    if actual_hash!=SOURCE:
        raise SystemExit('Not the expected original DataCo v5 CSV')
    with tempfile.TemporaryDirectory() as t:
        db=Path(t)/'portfolio.sqlite'
        cmd=[sys.executable,str(Path(__file__).with_name('load.py')),path,str(db)]
        assert not db.exists()
        outputs=[]
        captures=[]
        for _ in range(2):
            outputs.append(subprocess.check_output(cmd,text=True).strip())
            captures.append(snapshot(db))
    a,b=captures
    assert a==b and outputs[0]==outputs[1]
    direct=independent(path)
    assert direct['counts']==(a['line_count'],a['all_orders'],*a['eligible'][:3])==(180519,65752,62897,36048,58330)
    for k in ('by_mode','by_region'):
        assert direct[k]=={row[0]:row[1:4] for row in a[k]}
    print(json.dumps(dict(source_sha256=actual_hash,run_1_stdout=outputs[0],run_2_stdout=outputs[1],
        replay_verified=True,independent_csv_verified=True,metrics=a),indent=2,ensure_ascii=False))
if __name__=='__main__':
    main(sys.argv[1])
