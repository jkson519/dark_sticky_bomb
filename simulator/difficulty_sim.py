# 싱글 난이도 배율 산출 (원작 배치는 그대로 두고 적 체력·공격에 배율을 곱함)
# 사용: python -I difficulty_sim.py [set.arc를 풀어 둔 폴더]
# 목표
#   일반 부대: 플레이어 부대 1개(지휘관 + 용병 4)가 그 화의 적 부대 1개(지휘관 + 용병 4)와 싸울 때
#             플레이어 지휘관이 쓰러질 확률 1% 이하, 잃는 용병 평균 1명 이하가 되는 가장 큰 배율
#             (8단 이상은 맞는 용병이 없어 지휘관만 봄)
#   보스: 플레이어 부대 1개가 보스와 싸워 이길 확률(지휘관이 살아서)이 75%가 되는 배율
#   싱글에 쓰는 값은 원작보다 어렵게 하지 않도록 1.0을 넘지 않게 자름
import sys, random, importlib.util
sys.stdout.reconfigure(encoding='utf-8')
spec = importlib.util.spec_from_file_location('gs', __file__.replace('difficulty_sim.py', 'group_sim.py'))
gs = importlib.util.module_from_spec(spec); spec.loader.exec_module(gs)
squad, player, monster, fight, a = gs.squad, gs.player, gs.monster, gs.fight, gs.a

TRIALS = 120
MERC = {1: 200, 2: 203, 3: 207, 4: 221, 5: 223, 6: 225, 7: 227, 8: 227, 9: 227, 10: 227}
CLASS = {1: 100, 2: 105, 3: 115, 4: 125, 5: 135, 6: 145, 7: 155, 8: 164, 9: 167, 10: 170}
# 화: (단, 대표 적 지휘관, 대표 적 용병(없으면 None), 보스(없으면 None))  ※ 2-11 탭 기준, 단은 추정
SCEN = {
    1: (1, 301, 401, 701), 2: (1, 306, 406, 702), 3: (2, 308, 408, 703), 4: (2, 314, 414, 704), 5: (2, 315, 415, 705),
    6: (3, 321, 421, 706), 7: (3, 321, 421, 707), 8: (3, 324, 424, 708), 9: (3, 327, 427, 709), 10: (4, 330, 430, 710),
    11: (4, 332, 432, 711), 12: (4, 330, 430, 712), 13: (5, 338, 438, 713), 14: (5, 342, 442, None), 15: (5, 343, 443, 399),
    16: (6, 349, 449, 716), 17: (6, 332, 432, None), 18: (7, 349, 449, 718), 19: (7, 362, 462, 719), 20: (7, 335, 435, 720),
    21: (8, 358, 458, 729), 22: (8, 358, 458, 730), 23: (8, 358, 458, 731), 24: (8, 358, 458, 732), 25: (8, 358, 458, 733),
    26: (9, 502, 602, 746), 27: (9, 505, 605, None), 28: (9, 508, 608, 748), 29: (9, 511, 611, 749), 30: (9, 514, 614, 750),
    31: (9, 517, 617, 751), 32: (9, 520, 620, 752), 33: (10, 762, None, 767),
}

def scaled(mid, m):
    u = monster(mid)
    u.mhp = u.hp = max(1, int(u.hp * m)); u.atk = max(1, u.atk * m)
    return u

def p_squad(dan):
    # 플레이어 능력치: 시작값~한계치 사이 60%. 9·10단은 레벨이 100개(포인트 합 5,750)라 한계치까지 키운 상태로 봄
    r = 1.0 if dan >= 9 else 0.6
    return lambda: squad(player(CLASS[dan], dan, r), lambda: monster(MERC[dan]), 4, True)

def duel(mk_p, mk_e, trials=TRIALS, max_tick=4000):
    """싱글 규칙: 플레이어 지휘관(P[0])이 쓰러지면 바로 패배. (이긴 비율, 지휘관이 쓰러진 비율, 잃은 용병 평균)"""
    dmg = gs.dmg
    win = cdead = 0; lost = 0
    for _ in range(trials):
        P, E = mk_p(), mk_e()
        for u in P + E: u.hp = u.mhp; u.timer = random.randint(0, u.t_at)
        t = 0
        while t < max_tick and P[0].hp > 0 and any(u.hp > 0 for u in E):
            t += 1
            for u in P + E:
                if u.hp <= 0: continue
                u.timer -= 1
                if u.timer > 0: continue
                foes = [v for v in (E if u in P else P) if v.hp > 0]
                if not foes: break
                tg = random.choice(foes); tg.hp -= dmg(u, tg)
                if tg.hp > 0 and gs.COUNTER > 0: u.hp -= int(dmg(tg, u, counter=True) * gs.COUNTER)
                u.timer = u.t_at
        cd = P[0].hp <= 0
        cdead += cd; win += (not cd) and not any(u.hp > 0 for u in E)
        lost += sum(1 for u in P[1:] if u.hp <= 0)
    return win / trials, cdead / trials, lost / trials

def group_ok(dan, c, s, m):
    w, cd, l = duel(p_squad(dan), lambda: squad(scaled(c, m), (lambda: scaled(s, m)) if s else None, 4 if s else 0, False))
    # 8단 이상은 맞는 용병이 없어(용병은 7단까지) 용병 손실은 보지 않고 지휘관만 봄
    return cd <= 0.01 and (l <= 1.0 or dan >= 8), w, l

def boss_win(dan, b, m):
    w, cd, l = duel(p_squad(dan), lambda: squad(scaled(b, m), None, 0, False))
    return w

def search(pred, lo=0.05, hi=1.5, it=7):
    # pred(m)가 참인 가장 큰 m (m이 커질수록 어려워짐)
    if pred(hi): return hi
    if not pred(lo): return lo
    for _ in range(it):
        mid = (lo + hi) / 2
        if pred(mid): lo = mid
        else: hi = mid
    return lo

if __name__ == '__main__':
    random.seed(7)
    print('화 | 단 | 일반 부대 배율 | 보스 배율 (1.0 = 원작 그대로, 1.5 = 상한)')
    for n, (dan, c, s, b) in SCEN.items():
        mg = search(lambda m: group_ok(dan, c, s, m)[0])
        mb = search(lambda m: boss_win(dan, b, m) >= 0.75) if b else None
        print(f'{n:>2}화 | {dan:>2}단 | {mg:5.2f} ({a(c,"이름")}) | ' + (f'{mb:5.2f} ({a(b,"이름")})' if b else '-'), flush=True)
