"""Repeatable local data checks. Print aggregate results only for uploads."""
import sys, sqlite3, datetime, re, math
from pathlib import Path
sys.path.insert(0,'backend')
from app.main import app
from app.core.database_manager import db_manager
from fastapi.testclient import TestClient
out=['# Finale database audit','Five bundled synthetic samples and one existing CSV import. Read-only inspection. Duplicate counts compare entire rows. Ranges cover numeric storage.']
api=TestClient(app)
plans={
'college_records':['students','courses','faculty','departments','attendance','average attendance_percentage in attendance','maximum marks in enrollments'],
'ecommerce_store':['products','customers','orders','categories','order_items','average price in products','maximum price in products'],
'healthcare':['patients','doctors','appointments','departments','billings','average age in patients'],
'hospital_records':['patients','doctors','treatments','billing','sum of cost in treatments'],
'banking_finance':['accounts','transactions','branches','loans','sum of balance in accounts','sum of amount in transactions']}
for db,d in db_manager.databases.items():
    if not d.get('file_path'):continue
    c=sqlite3.connect(Path(d['file_path']).resolve().as_uri()+'?mode=ro',uri=True)
    out+=['','## '+d['name'],'',f"Integrity {c.execute('pragma integrity_check').fetchone()[0]}, FK violations {len(c.execute('pragma foreign_key_check').fetchall())}.",'']
    tables={}
    rows_by_table={}
    for t, in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
        name='"'+t.replace('"','""')+'"'
        schema=c.execute('pragma table_info('+name+')').fetchall()
        rows=c.execute('select * from '+name).fetchall()
        rows_by_table[t.lower()]=rows
        cols=tables[t.lower()]={}
        fields=[]
        for i,k,typ,_,_,pk in schema:
            values=cols[k.lower()]=[r[i] for r in rows if r[i] not in (None,'')]
            info=k+' '+typ+(' PK' if pk else '')
            if len(values)!=len(rows):info+=f' missing {len(rows)-len(values)}'
            if values and all(isinstance(v,(float,int)) for v in values):
                info+=f' [{min(values)}, {max(values)}]'
            if k.endswith('_date'):
                for v in values:
                    try:datetime.date.fromisoformat(v)
                    except ValueError:info+=' invalid date'
            fields.append(info)
        fk=[f'{r[3]} → {r[2]}.{r[4]}' for r in c.execute('pragma foreign_key_list('+name+')')]
        out+= [f'- **{t}** · {len(rows)} rows · {len(rows)-len(set(rows))} duplicates · '+', '.join(fields+fk)]
    if db=='college_records':
        print(c.execute('select name,attendance_percentage from students join attendance using(student_id) order by attendance_percentage desc').fetchall())
        print(c.execute('select grade,min(marks),max(marks) from enrollments group by grade').fetchall())
        print('ratio',c.execute('select count(*) from attendance where abs(100.0*attended_classes/total_classes-attendance_percentage)>0.01').fetchone())
    if db=='ecommerce_store':print('orders',c.execute('select status,count(*),sum(total_amount) from orders group by status').fetchall(),c.execute('select order_id from orders join order_items using(order_id) group by order_id having abs(total_amount-sum(quantity*unit_price))>.001').fetchall())
    if db=='hospital_records':print('billing',c.execute('select count(*) from billing join treatments using(treatment_id) where total_amount!=insurance_covered+patient_payable or total_amount!=cost').fetchone())
    plan=plans.get(db)
    if not plan:
        t=next(iter(tables))
        plan=[t]+[f'{op} student_strength in {t}' for op in ['sum of','minimum','maximum','average']]
    out+=['','| Question | Python expected | Actual | Verdict / claims | Outcome | SQL and answer |','|---|---:|---:|---|---|---|']
    if db=='college_records':plan=['Who has the highest attendance?']+plan
    for item in plan:
        if item.endswith('?'):
            q=item
            a=tables['attendance']
            s=tables['students']
            expected=max(a['attendance_percentage'])
            winner=s['name'][s['student_id'].index(a['student_id'][a['attendance_percentage'].index(expected)])]
        elif item in tables:
            q='Count '+item+'?'
            expected=len(rows_by_table[item])
        else:
            q=item.replace(' in ',' from ')+'?'
            op,col,_,t=item.replace('sum of','sum').split()
            v=tables[t][col]
            expected={'average':sum(v)/len(v),'sum':sum(v),'maximum':max(v),'minimum':min(v)}[op]
        r=api.post('/api/query',json=dict(database_id=db,question=q,provider='offline')).json()
        row=(r.get('rows') or [{}])[0]
        got=row.get('attendance_percentage') if item.endswith('?') else next(iter(row.values()),None)
        ver=r.get('verification',{})
        good=isinstance(got,(int,float)) and math.isclose(got,expected) and (not item.endswith('?') or winner in row.values())
        answer=r.get('natural_answer','')
        status=ver.get('status','missing')

        grade='PASS' if good and status=='VERIFIED' and answer else 'INCONCLUSIVE' if good or not row else 'FAIL'
        line=f"| {q} | {expected} | {got} | {status} / {len(ver.get('claims_breakdown',[]))} | {grade} | `{r.get('generated_sql','')}` {answer} |"
        out.append(line.replace('\n',' '))
        print(q,got,status,grade)
out+=['','## Hallucination Lab','','| Scenario | Incorrect candidate detected | Supplied reference accepted |','|---|---|---|']
for sc in api.get('/api/hallucination/benchmarks').json()['scenarios']:
    def check(k):
        return api.post('/api/hallucination/test-candidate',json=dict(database_id=sc['database_id'],question=sc['question'],candidate_answer=sc[k])).json()
    row=f"| {sc['id']} | {check('hallucinated_answer').get('hallucination_detected')} | {check('ground_truth_answer').get('is_grounded')} |"
    print(row)
    out.append(row)
report=Path('docs/final-database-audit.md')
if report.exists():
    _,marker,notes=report.read_text(encoding='utf8').partition('## Audit notes')
    if marker: out.extend(['',marker+notes.rstrip()])
report.write_text('\n'.join(out)+'\n',encoding='utf8')

