# 부대 대 부대 몬테카를로 (지휘관 + 용병). 이동은 생략하고 모두 사거리 안이라고 가정.
import sys, random
sys.stdout.reconfigure(encoding='utf-8')
src = open(__file__.replace('group_sim.py', 'battle_sim.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0]
g = {}; exec(src, g)
monster, player, SS, hit_chance, a, AB = g['monster'], g['player'], g['SS'], g['hit_chance'], g['a'], g['AB']

C = 1.5          # (예전 공식 A²÷(A+C·D)의 방어 가중치, 비교용으로만 남김)
DEF_K = 0.8      # 빼는 방어 비율 (2026-12-14 확정 공식)
MIN_FRAC = 0.15  # 최소 피해 = 공격의 15%
CRIT_DIV, CRIT_MUL = 4, 1.5
RAND = 0.10
COUNTER = 0.5    # 반격 배율 (0이면 반격 없음)
TICK_SEC = 0.5

def base_damage(A, D):
    """물리 기본 피해 = max(A − 0.8·D, 0.15·A). 공식을 바꿔 시험할 때는 BASE[0]을 바꿔 끼움"""
    return max(A - DEF_K * D, MIN_FRAC * A)

def dmg(att, dfn, counter=False):
    sa, _ = SS.get((dfn.kind, att.kind), (0, 0))
    A = att.atk * (1 + (sa + att.aura_a) / 100)
    sd = 0
    if counter:  # 반격을 받는 쪽(원래 때린 쪽)의 방어 보정 = 상성표 둘째 값
        _, sd = SS.get((att.kind, dfn.kind), (0, 0))
    D = dfn.df * (1 + (dfn.aura_d + sd) / 100)
    if random.random() > hit_chance(att.hit, dfn.eva): return 0
    d = BASE[0](A, D) * random.uniform(1 - RAND, 1 + RAND)
    if not counter and random.random() < min(0.5, att.crit / CRIT_DIV / 100): d *= CRIT_MUL
    return max(1, int(d))

BASE = [base_damage]   # 바꿔 끼우기용 (BASE[0] = 새 함수)

def squad(cmd, merc, n, is_player):
    units = [cmd] + [merc() for _ in range(n)]
    for i, u in enumerate(units):
        u.aura_a = u.aura_d = 0
        if i > 0 and cmd.lead[0] > 0:   # 지휘 범위 안이라고 가정
            u.aura_a, u.aura_d = cmd.lead[1], cmd.lead[2]
        u.side = is_player
    return units

def fight(mk_p, mk_e, trials=2000, max_tick=4000):
    wins = 0; times = []; lost = []
    for _ in range(trials):
        P, E = mk_p(), mk_e()
        allu = P + E
        for u in allu:
            u.hp = u.mhp; u.timer = random.randint(0, u.t_at)
        t = 0
        while t < max_tick and any(u.hp > 0 for u in P) and any(u.hp > 0 for u in E):
            t += 1
            for u in allu:
                if u.hp <= 0: continue
                u.timer -= 1
                if u.timer > 0: continue
                foes = [v for v in (E if u in P else P) if v.hp > 0]
                if not foes: break
                tgt = random.choice(foes)
                tgt.hp -= dmg(u, tgt)
                if tgt.hp > 0 and COUNTER > 0:
                    u.hp -= int(dmg(tgt, u, counter=True) * COUNTER)
                u.timer = u.t_at
        win = any(u.hp > 0 for u in P) and not any(u.hp > 0 for u in E)
        wins += win; times.append(t * TICK_SEC); lost.append(sum(1 for u in P if u.hp <= 0))
    times.sort()
    return wins / trials, times[len(times) // 2], sum(lost) / trials

def best_merc(maxid):
    ids = [i for i in AB if 200 <= i <= maxid]
    return max(ids, key=lambda i: a(i, '체력수'))

if __name__ == '__main__':
    random.seed(1)
    hi = best_merc(294)
    tests = [
        ('1화 파이터+솔져D×4 vs 와일드독+들개×4', lambda: squad(player(100, 1), lambda: monster(200), 4, True), lambda: squad(monster(301), lambda: monster(401), 4, False)),
        ('1화 파이터+솔져D×4 vs 키스라(보스 혼자)', lambda: squad(player(100, 1), lambda: monster(200), 4, True), lambda: squad(monster(701), None, 0, False)),
        ('7화 히어로+인펀트리A×4 vs 켄파+가도×4', lambda: squad(player(115, 3), lambda: monster(207), 4, True), lambda: squad(monster(321), lambda: monster(421), 4, False)),
        ('11화 킹+리전A×4 vs 캘리만드라+해골×4', lambda: squad(player(125, 4), lambda: monster(211), 4, True), lambda: squad(monster(332), lambda: monster(432), 4, False)),
        ('11화 킹+리전A×4 vs 카론(보스 혼자)', lambda: squad(player(125, 4), lambda: monster(211), 4, True), lambda: squad(monster(711), None, 0, False)),
        ('19화 그레이트엠퍼러+바바리안B×4 vs 카이거+카이거×4', lambda: squad(player(155, 7), lambda: monster(214), 4, True), lambda: squad(monster(362), lambda: monster(462), 4, False)),
        ('20화 그레이트엠퍼러+바바리안B×4 vs 메피스토 혼자', lambda: squad(player(155, 7), lambda: monster(214), 4, True), lambda: squad(monster(720), None, 0, False)),
        (f'21화 배틀마스터+{a(hi,"이름")}×4 vs 서큐버스 혼자', lambda: squad(player(164, 8), lambda: monster(hi), 4, True), lambda: squad(monster(729), None, 0, False)),
        (f'26화 그랑스워드+{a(hi,"이름")}×4 vs 스콜피온1+용병×4', lambda: squad(player(167, 9), lambda: monster(hi), 4, True), lambda: squad(monster(502), lambda: monster(602), 4, False)),
        (f'32화 그랑스워드+{a(hi,"이름")}×4 vs 제이드 혼자', lambda: squad(player(167, 9), lambda: monster(hi), 4, True), lambda: squad(monster(752), None, 0, False)),
    ]
    print(f'가장 강한 플레이어 용병: {hi} {a(hi,"이름")} HP {a(hi,"체력수")} 공 {a(hi,"공력수")} 방 {a(hi,"방력수")}')
    for lab, mp, me in tests:
        w, t, l = fight(mp, me, trials=1000)
        print(f'{lab:<48} 이길 확률 {w*100:5.1f}% | 걸린 시간(중앙값) {t:6.1f}초 | 잃은 아군 평균 {l:3.1f}명/5')
