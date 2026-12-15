import sys, random, importlib.util
sys.stdout.reconfigure(encoding='utf-8')
spec = importlib.util.spec_from_file_location('gs', __file__.replace('scen_sim.py', 'group_sim.py'))
gs = importlib.util.module_from_spec(spec); spec.loader.exec_module(gs)
squad, player, monster, fight, a, dmg = gs.squad, gs.player, gs.monster, gs.fight, gs.a, gs.dmg
MERC = {1: 200, 2: 203, 3: 207, 4: 221, 5: 223, 6: 225, 7: 227, 8: 227, 9: 227}
random.seed(2)
print('== 부대 1:1 (대표 용병)')
for lab, pid, dan, c, m in [('1화', 100, 1, 301, 401), ('7화', 115, 3, 321, 421), ('11화', 125, 4, 332, 432), ('19화', 155, 7, 362, 462), ('26화', 167, 9, 502, 602)]:
    w, t, l = fight(lambda: squad(player(pid, dan), lambda: monster(MERC[dan]), 4, True), lambda: squad(monster(c), lambda: monster(m), 4, False), trials=600)
    print(f'  {lab} {a(pid,"이름")}+{a(MERC[dan],"이름")}×4 vs {a(c,"이름")}+{a(m,"이름")}×4  이길 확률 {w*100:5.1f}% | {t:5.1f}초 | 잃은 아군 {l:3.1f}/5')
print('== 보스 혼자: 같은 단계 부대가 몇 개 있어야 80% 이상 이기나')
for lab, pid, dan, b in [('1화 키스라', 100, 1, 701), ('11화 카론', 125, 4, 711), ('20화 메피스토', 155, 7, 720), ('21화 서큐버스', 164, 8, 729), ('25화 네르갈', 164, 8, 733), ('32화 제이드', 167, 9, 752)]:
    for n in range(1, 9):
        mk = lambda n=n: sum([squad(player(pid, dan), lambda: monster(MERC[dan]), 4, True) for _ in range(n)], [])
        w, t, l = fight(mk, lambda: squad(monster(b), None, 0, False), trials=300)
        if w >= 0.8 or n == 8:
            print(f'  {lab:<10} 부대 {n}개 → 이길 확률 {w*100:5.1f}% | {t:5.1f}초 | 잃은 아군 {l:3.1f}/{5*n}'); break
print('== 한 화를 부대 1개로 차례로 상대 (회복 없음, 지휘관이 쓰러지면 패배)')
SCEN = {'1화': (100, 1, [(301, 401)]*4 + [(302, 402)]*2 + [(303, 403)]*2 + [(304, 404)]*2, 701),
        '7화': (115, 3, [(320, 420)]*2 + [(321, 421)]*6 + [(323, 423)]*4, 707),
        '11화': (125, 4, [(332, 432)]*10 + [(333, 433)]*4, 711)}
for lab, (pid, dan, groups, boss) in SCEN.items():
    res = []
    for _ in range(200):
        P = squad(player(pid, dan), lambda: monster(MERC[dan]), 4, True)
        for u in P: u.hp = u.mhp
        cleared = 0
        for c, m in groups + [(boss, None)]:
            E = squad(monster(c), (lambda m=m: monster(m)) if m else None, 4 if m else 0, False)
            for u in E: u.hp = u.mhp; u.timer = random.randint(0, u.t_at)
            for u in P: u.timer = random.randint(0, u.t_at)
            t = 0
            while P[0].hp > 0 and any(u.hp > 0 for u in E) and t < 3000:
                t += 1
                for u in P + E:
                    if u.hp <= 0: continue
                    u.timer -= 1
                    if u.timer > 0: continue
                    foes = [v for v in (E if u in P else P) if v.hp > 0]
                    if not foes: break
                    tg = random.choice(foes); tg.hp -= dmg(u, tg)
                    if tg.hp > 0: u.hp -= int(dmg(tg, u, counter=True) * 0.5)
                    u.timer = u.t_at
            if P[0].hp <= 0: break
            cleared += 1
        res.append(cleared)
    res.sort()
    print(f'  {lab}: 적 부대 {len(groups)}개 + 보스. 이긴 부대 수 중앙값 {res[len(res)//2]}개, 끝까지 깬 비율 {sum(1 for r in res if r == len(groups)+1)/len(res)*100:.0f}%')
