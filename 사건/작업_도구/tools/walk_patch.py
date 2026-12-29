"""걸을 때 미끄러지는 느낌 줄이기: 보폭을 다리 벌린 폭에 가깝게, 조금 천천히, 멈추면 바로 선다, 다리가 모일 때 1픽셀 들썩"""
import sys; J = sys.argv[1] + '/js/'
def sub(f, pairs):
    s = open(J + f).read()
    for a, b in pairs: assert s.count(a) == 1, (f, a, s.count(a)); s = s.replace(a, b)
    open(J + f, 'w').write(s)
sub('walk.js', [
    ("export const SPEED = 88;        // 최고 속도 (칸/초)", "export const SPEED = 76;        // 최고 속도 (칸/초). 더 빠르면 발놀림이 못 따라가서 미끄러져 보인다"),
    ("const ACCEL = 740;              // 출발: 0.12초 만에 최고 속도", "const ACCEL = 1100;             // 출발: 0.07초 만에 최고 속도"),
    ("const BRAKE = 980;              // 멈춤: 0.09초, 4칸쯤 더 나간다", "const BRAKE = 2400;             // 멈춤: 0.03초, 1칸 남짓 더 나간다"),
    ("const TURN = 1500; ", "const TURN = 2400; ")])
sub('world.js', [
    ("wait: 12 }, speed: 30 };", "wait: 12 }, speed: 26 };"),
    ("const STRIDE = 9.6;              // 형사는 이만큼 갈 때마다 그림을 바꾼다", "const STRIDE = 6.2;              // 형사는 이만큼 갈 때마다 그림을 바꾼다. 다리 벌린 폭(6칸)에 가까울수록 발이 덜 미끄러진다"),
    ("const BOSS_STRIDE = 5;", "const BOSS_STRIDE = 4;"),
    ("    if (this.patrol) this.stepPatrol(dt);\n", "    me.up = me.walking && !me.col;               // 다리가 모일 때 1칸 올라갔다가 디딜 때 내려온다. 몸무게가 실려 보인다\n    if (this.patrol) this.stepPatrol(dt);\n")])
