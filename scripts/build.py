import csv, json, itertools, collections, sys
D=sys.argv[1]; OUT=sys.argv[2]
rd=lambda n: list(csv.DictReader(open(f'{D}/f1db-{n}.csv',encoding='utf-8')))
drv={d['id']:d['name'] for d in rd('drivers')}
con={c['id']:c['name'] for c in rd('constructors')}
ent={e['id']:e['name'] for e in rd('entrants')}
st={(s['year'],s['driverId']):s for s in rd('seasons-driver-standings')}
ed=[e for e in rd('seasons-entrants-drivers') if e['testDriver']!='true' and e['rounds'] not in ('','0')]
nteams=collections.Counter((e['year'],e['driverId']) for e in ed)
groups=collections.defaultdict(list)
for e in ed: groups[(e['year'],e['entrantId'],e['constructorId'])].append(e)
def info(y,d):
    s=st.get((y,d)); 
    if not s: return None,0.0
    p=s['positionNumber']; return (int(p) if p else None), float(s['points'] or 0)
# race-level head-to-heads: map (year,round,driver,constructor) -> entrant
entmap={}
for e in ed:
    for rnd in e['rounds'].split(';'):
        entmap[(e['year'],rnd,e['driverId'],e['constructorId'])]=e['entrantId']
rr=collections.defaultdict(list)
for x in rd('races-race-results'):
    en=entmap.get((x['year'],x['round'],x['driverId'],x['constructorId']))
    if en is None or x['sharedCar']=='true': continue
    rr[(x['year'],x['round'],en,x['constructorId'])].append(x)
h2h=collections.defaultdict(lambda:[0,0,0,0])  # (year,entrant,con,a,b) -> [quali a, quali b, race a, race b]
for (y,rnd,en,c),xs in rr.items():
    seen={}
    for x in xs: seen.setdefault(x['driverId'],x)
    for a,b in itertools.combinations(sorted(seen),2):
        xa,xb=seen[a],seen[b]; k=h2h[(y,en,c,a,b)]
        qa,qb=xa['qualificationPositionNumber'],xb['qualificationPositionNumber']
        if qa and qb: k[0 if int(qa)<int(qb) else 1]+=1
        pa,pb=xa['positionNumber'],xb['positionNumber']
        if pa and pb: k[2 if int(pa)<int(pb) else 3]+=1
pairs=[]
for (y,en,c),es in groups.items():
    ds=sorted({e['driverId'] for e in es})
    rounds={e['driverId']:len(e['rounds'].split(';')) for e in es}
    for a,b in itertools.combinations(ds,2):
        pa,qa=info(y,a); pb,qb=info(y,b)
        if pa is None and pb is None: continue
        # winner by final championship position; unclassified loses to classified
        ka=pa if pa else 999; kb=pb if pb else 999
        w = a if ka<kb else b if kb<ka else None
        pairs.append(dict(y=int(y),team=con.get(c,c),entrant=ent.get(en,en),a=a,b=b,pa=pa,pb=pb,qa=qa,qb=qb,ra=rounds[a],rb=rounds[b],
            h=h2h.get((y,en,c,a,b),[0,0,0,0]),w=w,sw=int(nteams[(y,a)]>1 or nteams[(y,b)]>1)))
pairs.sort(key=lambda p:(-p['y'],p['team']))
# career summaries
S=collections.defaultdict(lambda:dict(n=0,w=0,l=0,t=0,gap=0.0,share=[],mates=collections.Counter(),yrs=set()))
for p in pairs:
    for me,ot,pm,po,qm,qo in ((p['a'],p['b'],p['pa'],p['pb'],p['qa'],p['qb']),(p['b'],p['a'],p['pb'],p['pa'],p['qb'],p['qa'])):
        s=S[me]; s['n']+=1; s['yrs'].add(p['y']); s['mates'][ot]+=1
        if p['w']==me: s['w']+=1
        elif p['w']==ot: s['l']+=1
        else: s['t']+=1
        s['gap']+=qm-qo
        if qm+qo>0: s['share'].append(qm/(qm+qo))
drivers=[]
for d,s in S.items():
    drivers.append(dict(id=d,name=drv.get(d,d),n=s['n'],w=s['w'],l=s['l'],t=s['t'],
        pct=round(100*s['w']/s['n'],1),gap=round(s['gap']/s['n'],2),
        share=round(100*sum(s['share'])/len(s['share']),1) if s['share'] else None,
        first=min(s['yrs']),last=max(s['yrs']),mates=len(s['mates'])))
drivers.sort(key=lambda x:(-x['n'],-x['pct']))
pw=[]
for p in pairs:
    pw.append(dict(year=p['y'],team=p['team'],entrant=p['entrant'],
      driver_a=drv[p['a']],pos_a=p['pa'],pts_a=p['qa'],driver_b=drv[p['b']],pos_b=p['pb'],pts_b=p['qb'],
      higher=drv[p['w']] if p['w'] else 'Tie',pts_gap=round(abs(p['qa']-p['qb']),2),
      rounds_a=p['ra'],rounds_b=p['rb'],quali_a=p['h'][0],quali_b=p['h'][1],race_a=p['h'][2],race_b=p['h'][3],mid_season_switch=bool(p['sw'])))
names=collections.Counter(drv[d] for d in S)
dup=[n for n,c in names.items() if c>1]; print('dup names',dup)
for i,r in enumerate(pw): r['id']=f"{r['year']}-{i}"
code=open(__file__,encoding='utf-8').read()
json.dump(dict(rows=pw,meta=[dict(label='build.py',value=code,type='code',lang='python'),
  dict(label='Input',value='F1DB CSV release (github.com/f1db/f1db): seasons-entrants-drivers, seasons-driver-standings, drivers, constructors, entrants; 1950-2026'),
  dict(label='Teammates',value='Drivers entered by the same entrant with the same constructor in a season (test drivers and 0-round entries excluded). Every pair in a 3+ driver team counts.'),
  dict(label='Race head-to-heads',value='quali_a/b: races where each out-qualified the other; race_a/b: races where both were classified and each finished ahead. Same team, same race.'),
  dict(label='Higher',value='Better final World Championship position; an unclassified driver loses to a classified one.')]),open(OUT,'w',encoding='utf-8'),ensure_ascii=False)
print(len(pairs),'pairings',len(drivers),'drivers')
top=[x for x in drivers if x['n']>=8]; top.sort(key=lambda x:-x['pct'])
for x in top[:15]: print(x)

