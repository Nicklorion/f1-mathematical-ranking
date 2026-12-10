# Teammate-network rating (Bradley-Terry with ridge prior), Elo-scaled.
# Each same-team comparison says: P(A ahead of B) = 1 / (1 + 10^(-(R_A - R_B)/400)).
# Evidence per teammate pairing per season: qualifying head-to-heads (weight 1 each),
# race finishes where both were classified (weight 1 each), and the season-end
# championship order (weight 3). The prior (ridge) pulls drivers with little data
# toward the average (1500). Ratings are career-long: one number per driver.
import json, sys, numpy as np
src, out = sys.argv[1], sys.argv[2]
rows = json.load(open(src, encoding='utf-8'))['rows']
W_Q, W_R, W_S, LAMBDA = 1.0, 1.0, 3.0, 3.0
names = sorted({r['driver_a'] for r in rows} | {r['driver_b'] for r in rows})
ix = {n: i for i, n in enumerate(names)}; N = len(names)
A, B, WA, WB = [], [], [], []          # weighted wins of a over b, b over a
for r in rows:
    wa = W_Q * r['quali_a'] + W_R * r['race_a']; wb = W_Q * r['quali_b'] + W_R * r['race_b']
    if r['higher'] == r['driver_a']: wa += W_S
    elif r['higher'] == r['driver_b']: wb += W_S
    if wa + wb == 0: continue
    A.append(ix[r['driver_a']]); B.append(ix[r['driver_b']]); WA.append(wa); WB.append(wb)
A, B, WA, WB = map(np.array, (A, B, WA, WB)); T = WA + WB
s = np.zeros(N)
for it in range(100):                 # Newton's method on the penalised log-likelihood
    p = 1 / (1 + np.exp(-(s[A] - s[B])))
    g = np.zeros(N); np.add.at(g, A, WA - T * p); np.add.at(g, B, -(WA - T * p)); g -= 2 * LAMBDA * s
    h = T * p * (1 - p)
    H = np.zeros((N, N)); np.add.at(H, (A, A), h); np.add.at(H, (B, B), h); np.add.at(H, (A, B), -h); np.add.at(H, (B, A), -h)
    H += 2 * LAMBDA * np.eye(N)
    step = np.linalg.solve(H, g); s += step
    if np.abs(step).max() < 1e-9: break
se = np.sqrt(np.diag(np.linalg.inv(H)))
K = 400 / np.log(10)
# connectivity of the teammate network
par = list(range(N))
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for a, b in zip(A, B): par[f(a)] = f(b)
from collections import Counter
comp = Counter(f(i) for i in range(N)); main = comp.most_common(1)[0][0]
stat = {n: dict(c=0, mates=set(), y0=9999, y1=0) for n in names}
for r in rows:
    for me, ot, k in ((r['driver_a'], r['driver_b'], r['quali_a'] + r['quali_b'] + r['race_a'] + r['race_b'] + 1),
                      (r['driver_b'], r['driver_a'], r['quali_a'] + r['quali_b'] + r['race_a'] + r['race_b'] + 1)):
        st = stat[me]; st['c'] += k; st['mates'].add(ot); st['y0'] = min(st['y0'], r['year']); st['y1'] = max(st['y1'], r['year'])
res = []
for n in names:
    i = ix[n]; st = stat[n]
    res.append(dict(driver=n, rating=int(round(1500 + K * s[i])), uncertainty=int(round(K * se[i])),
        comparisons=st['c'], teammates=len(st['mates']),
        seasons=str(st['y0']) if st['y0'] == st['y1'] else f"{st['y0']}–{st['y1']}",
        connected=bool(f(i) == main)))
res.sort(key=lambda d: -d['rating'])
for k, d in enumerate(res): d['rank'] = k + 1
code = open(__file__, encoding='utf-8').read()
json.dump(dict(rows=res, meta=[dict(label='model.py', value=code, type='code', lang='python'),
    dict(label='Input', value='teammate_pairs.json (same dashboard)'),
    dict(label='Scale', value='Elo-style: 1500 = average F1 driver; +100 means ~64% chance to finish ahead of the other in the same car.')]),
    open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print('iters', it, 'drivers', N, 'components', len(comp), 'main size', comp[main])
for d in res[:25]: print(d['rank'], d['driver'], d['rating'], '±', d['uncertainty'], d['comparisons'], d['seasons'])
print('...'); [print(d['rank'], d['driver'], d['rating'], d['uncertainty']) for d in res if d['driver'] in ('Max Verstappen','Lewis Hamilton','Fernando Alonso','Kimi Antonelli','Lando Norris','Oscar Piastri','Charles Leclerc','Michael Schumacher','Ayrton Senna','Alain Prost','Sebastian Vettel','George Russell','Jim Clark','Juan Manuel Fangio','Nico Rosberg','Lance Stroll')]
