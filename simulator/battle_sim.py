# 다크세이버 전투 공식 설계용 시뮬레이터 (원작 공식 아님, 새로 정한 공식)
# 사용: python -I battle_sim.py [set.arc를 풀어 둔 폴더]
#       폴더를 주지 않으면 프로젝트의 data/client/set 을 읽음 (group_sim.py·scen_sim.py도 같음)
import sys, os, json, random, statistics as st
sys.stdout.reconfigure(encoding='utf-8')
BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), '..', 'data', 'client', 'set')

def rd(f): return open(f'{BASE}/{f}', 'rb').read().decode('cp949', 'replace').splitlines()

# ---------- 표 읽기 ----------
def load_tab(f):
    L = rd(f); h = L[0].lstrip(';').split('\t'); ix = {k: i for i, k in enumerate(h)}
    rows = {}
    for l in L[1:]:
        t = [x.strip() for x in l.split('\t')]
        if t and t[0].lstrip('-').isdigit(): rows[int(t[0])] = t
    return ix, rows
AIX, AB = load_tab('ability.atr')
IIX, IT = load_tab('itemtbl.atr')
def a(id_, k):
    v = AB[id_][AIX[k]]
    try: return int(v)
    except: return v
# 상성: 줄 = 맞는 병종, 칸 = 때리는 병종, 값 = (때리는 쪽 공격 %, 때리는 쪽 방어 %)
SS = {}
for l in rd('sangsung.atr')[1:]:
    t = l.split(';')[0].split('\t')
    t = [x.strip() for x in t if x.strip() != '']
    if not t or not t[0].isdigit(): continue
    d = int(t[0])
    for c, pair in enumerate(t[1:12]):
        p = pair.split()
        SS[(d, c)] = (int(p[0]), int(p[1]))
# 속성 상성: 줄 = 속성(1~7), 칸 = 맞는 병종(0~9), 10 = 특병종1
MA = {}
for l in rd('magicatr.atr')[1:]:
    t = l.split(';')[0].split()
    if t and t[0].isdigit(): MA[int(t[0])] = [int(x) for x in t[1:12]]
# 마법표
MG = {}
for l in rd('MAGICTBL.atr')[1:]:
    t = l.split()
    if t and t[0].isdigit():
        MG[int(t[0])] = dict(name=t[1], attr=int(t[2]), mp=int(t[5]), team=int(t[7]), EA=int(t[9]), EB=int(t[10]), EC=int(t[11]), TICK=int(t[12]))

# ---------- 장비 단계 평균 ----------
TIER_LV = {1: 0, 2: 6, 3: 16, 4: 31, 5: 51, 6: 76, 7: 106, 8: 500, 9: 570}
def item_avg(slot, lv, col):
    v = [int(r[IIX[col]]) for r in IT.values() if r[IIX['장착위']] == str(slot) and int(r[IIX['장착렙']] or 0) == lv and int(r[IIX[col]] or 0) > 0]
    return st.median(v) if v else 0
def gear(dan):
    lv = TIER_LV[min(dan, 9)]
    w = item_avg(2, lv, '공격') if dan > 1 else 40          # 1단은 대거(40)
    arm = sum(item_avg(s, lv, '방어') for s in (3, 4, 5, 8)) if dan > 1 else 15
    return w, arm

# ---------- 유닛 ----------
class U:
    def __init__(s, name, hp, mp, atk, df, mat, mdf, hit, eva, crit, mhit, meva, kind, tick_mv, tick_at, tick_rs, tick_mg, spec=0, lead=(0, 0, 0)):
        s.name, s.hp, s.mhp, s.mp = name, hp, hp, mp
        s.atk, s.df, s.mat, s.mdf = atk, df, mat, mdf
        s.hit, s.eva, s.crit, s.mhit, s.meva = hit, eva, crit, mhit, meva
        s.kind, s.spec = kind, spec
        s.t_mv, s.t_at, s.t_rs, s.t_mg = tick_mv, tick_at, tick_rs, tick_mg
        s.lead = lead   # 지범, 지공, 지방

def monster(id_):
    return U(a(id_, '이름'), a(id_, '체력수'), max(0, a(id_, '마력수')), a(id_, '공력수'), a(id_, '방력수'), max(0, a(id_, '마공수')), max(0, a(id_, '마방수')),
             a(id_, '명중률'), a(id_, '회피율'), a(id_, '크릭율'), max(0, a(id_, '마명율')), a(id_, '마회율'), a(id_, '병종'),
             a(id_, '이틱감'), a(id_, '공틱감'), a(id_, '휴틱감'), a(id_, '마틱감'), a(id_, '특병종'), (a(id_, '지범'), a(id_, '지공'), a(id_, '지방')))

# 단계별 지팡이·로드류 장비 마법공 중앙값 (아이템 표 장착렙 0·6·16·31·51·76·106·500·570)
STAFF = {1: 40, 2: 24, 3: 30, 4: 35, 5: 39, 6: 45, 7: 48, 8: 80, 9: 160, 10: 160}

def player(id_, dan, r=0.6):
    w, arm = gear(dan)
    mid = lambda k: int(a(id_, k + '수') + r * (a(id_, k + '한') - a(id_, k + '수')))
    hp = a(id_, '체력수') if a(id_, '체력한') == a(id_, '체력수') else mid('체력')
    staff = STAFF[min(dan, 10)] if a(id_, '병종') in (6, 7, 8, 9) else 0   # 승려·신관·마법사·사교는 마법 장비
    return U(a(id_, '이름'), hp, mid('마력'), mid('공력') + w, mid('방력') + arm, mid('마공') + staff, mid('마방'),
             a(id_, '명중률'), a(id_, '회피율'), a(id_, '크릭율'), a(id_, '마명율'), a(id_, '마회율'), a(id_, '병종'),
             a(id_, '이틱감'), a(id_, '공틱감'), a(id_, '휴틱감'), a(id_, '마틱감'), 0, (a(id_, '지범'), a(id_, '지공'), a(id_, '지방')))

# ---------- 공식 (조절값) ----------
K = dict(rand=0.10, crit_div=4, crit_mul=1.5, magic_k=20, skill_div=6, def_k=0.8, min_frac=0.15, counter=0.5, tick_sec=0.5)   # 최종 조절값 (2026-12-14, 물리 피해 = max(A − 0.8·D, 0.15·A))

def hit_chance(acc, eva):
    return max(0.05, min(1.0, acc / (acc + eva))) if acc + eva > 0 else 1.0

def phys(att, dfn, terrain_a=0, terrain_d=0, aura_a=0, aura_d=0, counter=False):
    """물리 공격 기대 피해와 명중률. 상성: SS[(맞는 쪽, 때리는 쪽)] = (때리는 쪽 공%, 때리는 쪽 방%)"""
    sa, _ = SS.get((dfn.kind, att.kind), (0, 0))
    _, sd = SS.get((att.kind, dfn.kind), (0, 0))   # 맞는 쪽이 반대로 때릴 때의 방어 보정은 반격에서 씀
    A = att.atk * (1 + (sa + terrain_a + aura_a) / 100)
    D = dfn.df * (1 + (terrain_d + aura_d) / 100)
    base = max(A - K['def_k'] * D, K['min_frac'] * A)
    pc = hit_chance(att.hit, dfn.eva)
    crit = 0 if counter else min(0.5, att.crit / K['crit_div'] / 100)
    exp = base * (1 + crit * (K['crit_mul'] - 1))
    return max(1, base), pc, exp * pc

def magic(caster, target, mid):
    m = MG[mid]
    col = 10 if target.spec == 1 else target.kind
    elem = MA.get(m['attr'], [100] * 11)[col] / 100 if m['attr'] in MA else 1.0
    M, R = caster.mat, target.mdf
    dmg = M * (m['EA'] / K['magic_k']) * (M / (M + R)) * elem
    pc = hit_chance(caster.mhit, target.meva)
    tick = m['TICK'] * caster.t_mg / 100
    return max(1, dmg), pc, dmg * pc, tick, m['mp']

def duel(p, e, label):
    d1, h1, x1 = phys(p, e)
    d2, h2, x2 = phys(e, p)
    n1 = e.hp / x1; n2 = p.hp / x2
    print(f"{label:<34} 나→적 {d1:7.0f} (명중 {h1*100:3.0f}%) 적 체력 {e.hp:6d} → {n1:5.1f}대 | 적→나 {d2:7.0f} (명중 {h2*100:3.0f}%) 내 체력 {p.hp:6d} → {n2:5.1f}대 | 틱 {p.t_at}/{e.t_at}")
    return n1, n2

if __name__ == '__main__':
    print('== 같은 단계 1:1 (지형·지휘 보정 없음, 기대값)')
    cases = [
        (100, 1, 301, '1화 파이터 vs 와일드독'), (100, 1, 401, '1화 파이터 vs 들개(용병)'), (100, 1, 701, '1화 파이터 vs 키스라(보스)'),
        (105, 2, 314, '4화 글라디에이터 vs 겐타'), (115, 3, 321, '7화 히어로 vs 켄파'), (115, 3, 421, '7화 히어로 vs 가도(용병)'),
        (125, 4, 332, '11화 킹 vs 캘리만드라'), (125, 4, 711, '11화 킹 vs 카론(보스)'), (135, 5, 340, '14화 카이저 vs 미아스'),
        (145, 6, 349, '16화 엠퍼러 vs 너흐트'), (155, 7, 362, '19화 그레이트엠퍼러 vs 카이거'), (155, 7, 720, '20화 그레이트엠퍼러 vs 메피스토'),
        (164, 8, 729, '21화 배틀마스터 vs 서큐버스'), (164, 8, 733, '25화 배틀마스터 vs 네르갈'),
        (167, 9, 502, '26화 그랑스워드 vs 스콜피온1'), (167, 9, 602, '26화 그랑스워드 vs 스콜피온1(용병)'), (167, 9, 752, '32화 그랑스워드 vs 제이드'),
        (170, 10, 767, '33화 그랜드소드 vs 야누스'),
    ]
    for pid, dan, mid, lab in cases:
        duel(player(pid, dan), monster(mid), lab)
    print()
    print('== 마법 (파이어볼 계열, 기대값)')
    for pid, dan, mid, mgc, lab in [(103, 1, 301, 101, '1화 매지션 파이어볼1 vs 와일드독'), (132, 4, 332, 104, '11화 메이지 파이어볼4 vs 캘리만드라'),
                                     (166, 8, 729, 4101, '21화 매직마스터 파이어볼7 vs 서큐버스'), (169, 9, 502, 4104, '26화 그랑메이지 파이어볼10 vs 스콜피온1')]:
        p, e = player(pid, dan), monster(mid)
        if mgc not in MG: continue
        d, h, x, tk, mp = magic(p, e, mgc)
        dp, hp_, xp = phys(p, e)
        print(f"{lab:<40} 마법 {d:6.0f} (명중 {h*100:3.0f}%, {tk:4.1f}틱, MP {mp}) | 같은 캐릭터 일반 공격 {dp:6.0f} ({p.t_at}틱) | 적 체력 {e.hp}")
