"""Search for formal verification of NC programs in OpenAlex (28 December 2026).

Writes formal_verification_search.csv: expression, total hits, and the first 25 results of each expression.
"""
import json,urllib.request,urllib.parse,csv,time
Q=["formal verification G-code","formal verification NC program machining","formal verification CNC part program","theorem proving toolpath","model checking CNC program","temporal logic machining process plan verification","proof of correctness NC program geometry","certified toolpath generation","SMT solver G-code verification","hybrid systems verification machining toolpath","formal semantics G-code","supervisory control machining process plan synthesis","verified NC simulation swept volume correctness guarantee","G-code static analysis program verification","collision-free proof CNC toolpath formal"]
rows=[];seen={}
for q in Q:
    u="https://api.openalex.org/works?per_page=25&filter="+urllib.parse.quote("title_and_abstract.search:"+q+",from_publication_date:2004-01-01",safe=":,")
    for t in range(4):
        try: r=json.load(urllib.request.urlopen(u,timeout=40));break
        except Exception as e: print(e);time.sleep(3)
    print(f"## {q}: {r['meta']['count']}")
    for w in r['results']:
        k=w['id']
        new=k not in seen; seen[k]=1
        rows.append([q,r['meta']['count'],w.get('publication_year'),w.get('doi') or '',w.get('title') or '',w.get('type'),int(new)])
        if new: print(w.get('publication_year'),(w.get('title') or '')[:120],'|',(w.get('doi') or '')[16:])
csv.writer(open('formal_verification_search.csv','w',newline='')).writerows([['expression','total_hits','year','doi','title','type','first_seen']]+rows)
print(len(rows),len(seen))
