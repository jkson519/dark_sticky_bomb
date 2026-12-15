# 물리 피해 공식 후보 비교 (원작 공식 아님, 설계용)
# 사용: python -I formula_compare.py [set.arc를 풀어 둔 폴더]
import sys, random, importlib.util
sys.stdout.reconfigure(encoding='utf-8')
here = __file__.replace('formula_compare.py', '')
def load(name):
    spec = importlib.util.spec_from_file_location(name, here + name + '.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
ds = load('difficulty_sim')
gs = ds.gs
SS, hit = gs.SS, gs.hit_chance

def make(kind, p=1.0, m=0.1, c=1.5):
    if kind == 'ratio': f = lambda A, D: A * A / (A + c * D)
    elif kind == 'power': f = lambda A, D: A * (A / (A + D)) ** p
    elif kind == 'sub': f = lambda A, D: max(A - D, A * m)
    else: raise ValueError
    # 1화 파이터 → 와일드독 기본 피해가 지금 공식과 같도록 배율 s를 맞춤 (초반 느낌 유지)
    P, E = gs.player(100, 1), gs.monster(301)
    ref = P.atk * P.atk / (P.atk + 1.5 * E.df)
    s = ref / f(P.atk, E.df)
    return lambda A, D: s * f(A, D), s

CANDS = [('지금: A²÷(A+1.5D)', 'ratio', {}), ('거듭제곱 p=2', 'power', {'p': 2}), ('거듭제곱 p=3', 'power', {'p': 3}),
         ('빼기, 최소 10%', 'sub', {'m': 0.10}), ('빼기, 최소 5%', 'sub', {'m': 0.05})]

def hits(att, dfn, f):
    sa, _ = SS.get((dfn.kind, att.kind), (0, 0)); A = att.atk * (1 + sa / 100)
    b = f(A, dfn.df) * (1 + min(0.5, att.crit / 4 / 100) * 0.5) * hit(att.hit, dfn.eva)
    return dfn.hp / b

ONE = [(100, 1, 301, '1화 와일드독'), (100, 1, 701, '1화 키스라★'), (115, 3, 321, '7화 켄파'), (125, 4, 332, '11화 캘리만드라'), (125, 4, 711, '11화 카론★'),
       (155, 7, 362, '19화 카이거'), (155, 7, 720, '20화 메피스토★'), (164, 8, 729, '21화 서큐버스★'), (164, 8, 733, '25화 네르갈★'),
       (167, 9, 502, '26화 스콜피온1'), (167, 9, 752, '32화 제이드★'), (170, 10, 767, '33화 야누스★')]
REP = [1, 7, 11, 19, 20, 21, 26, 29, 32]

IT, IIX = gs.g['IT'], gs.g['IIX']
def best(slot, lv, col):
    v = [int(r[IIX[col]]) for r in IT.values() if r[IIX['장착위']] == str(slot) and int(r[IIX['장착렙']] or 0) == lv and int(r[IIX[col]] or 0) > 0]
    return max(v) if v else 0
def maxed9():
    u = gs.player(167, 9, 1.0); w, arm = gs.g['gear'](9)
    u.atk += best(2, 570, '공격') - w; u.df += sum(best(s, 570, '방어') for s in (3, 4, 5, 8)) - arm
    return u

if __name__ == '__main__':
    random.seed(11)
    ds.TRIALS = 80
    for lab, kind, kw in CANDS:
        f, s = make(kind, **kw)
        gs.BASE[0] = f
        print(f'===== {lab} (배율 s={s:.2f})', flush=True)
        print('  1:1 (내가 몇 대 / 적이 몇 대): ' + ' | '.join(f'{l} {hits(gs.player(p, d), gs.monster(m), f):.1f}/{hits(gs.monster(m), gs.player(p, d), f):.1f}' for p, d, m, l in ONE), flush=True)
        for tag, mk in [('보통 9단', lambda: gs.player(167, 9)), ('최대 9단', maxed9)]:
            w, cd, l = ds.duel(lambda: gs.squad(mk(), lambda: gs.monster(227), 4, True), lambda: gs.squad(gs.monster(502), lambda: gs.monster(602), 4, False), trials=200)
            print(f'  26화 적 부대 1개 vs {tag}+용병4: 이길 확률 {w*100:.0f}%, 지휘관 쓰러짐 {cd*100:.0f}%', flush=True)
        out = []
        for n in REP:
            dan, c, sm, b = ds.SCEN[n]
            mg = ds.search(lambda m: ds.group_ok(dan, c, sm, m)[0], it=6)
            mb = ds.search(lambda m: ds.boss_win(dan, b, m) >= 0.75, it=6) if b else None
            out.append(f'{n}화 {mg:.2f}/' + (f'{mb:.2f}' if mb is not None else '-'))
        print('  싱글 배율(일반/보스): ' + ' | '.join(out), flush=True)
