"""기억 찾기(VectorDB)만 따로 잰다. AI 를 안 부른다. 돈이 안 든다.

  python evals/find_memory.py
  질문마다 답이 든 기억(needs)이 몇 번째로 나오나 본다. 마을 아홉 명의 기억으로 한다.
  1. 뜻(벡터)과 글자 겹침을 섞는 비율  2. 몇 개까지 꺼낼지  3. 서랍에 기억이 많아지면  4. 점수가 낮은 기억을 버려도 되나
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from app.lang import BASE  # noqa: E402
from app.memory import FastEmbedder, cosine, grams  # noqa: E402

OLD = [("suncheol", "장기알 없어진 건 뭘로 대신해요?", "단추를 대신"), ("suncheol", "밤에 별도 보세요? 몇 개까지 세요?", "서른 개쯤"), ("gapsu", "허리는 왜 다치셨어요?", "허리를 작년에"), ("gapsu", "무서운 건 없어요?", "벌은 무섭다"),
       ("malsuk", "서운할 때는 뭐 하세요?", "서운하면 콩"), ("malsuk", "안경은 어디 두세요?", "안경을 이마에"), ("tak", "작년에 없어진 게 뭐예요?", "닭이 한 마리"), ("tak", "화분에는 뭐 키워요?", "화분의 파에|파출소 화분|파 화분"),
       ("eunchan", "버스에서 노래는 몇 곡 불러요?", "노래가 두 곡"), ("eunchan", "운전석 옆에는 뭐가 있어요?", "운전석 옆에"), ("jeongsik", "안테나는 누가 자꾸 망가뜨려요?", "까치가"), ("jeongsik", "의자 다리는 몇 번이나 갈았어요?", "세 번 갈았다"),
       ("chunho", "좋아하는 음식이 뭐예요?", "좋아하는 음식은"), ("chunho", "마을 방송은 무슨 얘기를 해요?", "마을 방송은"), ("hyesuk", "칭찬 들으면 어떻게 하세요?", "칭찬을 들으면"), ("hyesuk", "비 오는 날 빨래는 어떻게 해요?", "방마다 줄을"),
       ("boksun", "비 오는 건 어떻게 아세요?", "무릎이 먼저"), ("boksun", "남은 밥은 어떻게 하세요?", "남은 밥은")]


def main():
    people = {n: [r["text"] for r in p["rows"]] for n, p in json.loads((HERE.parent / "content/village/memories.json").read_text(encoding="utf-8"))["people"].items()}
    cases = [(f, c) for f in ("three_ways.json", "three_ways_new.json") for c in json.loads((HERE / f).read_text(encoding="utf-8"))["cases"] if c["npc"] in people]
    asked = [(n, q, k) for n, q, k in OLD] + [(c["npc"], c["text"], c["needs"]) for _, c in cases if "needs" in c]
    traps = [(c["npc"], c["text"]) for _, c in cases if "trap" in c]
    all_ = [(n, t) for n, rows in people.items() for t in rows]
    embed = FastEmbedder()
    vec = dict(zip([t for _, t in all_], embed.embed([t for _, t in all_])))
    qs = [q for _, q, _ in asked] + [q for _, q in traps]
    qvec = dict(zip(qs, embed.embed(qs)))

    def score(q: str, t: str, w: float) -> float:
        want = grams(q, BASE)
        return w * cosine(qvec[q], vec[t]) + (1 - w) * len(want & grams(t, BASE)) / max(1, len(want))

    def place(n: str, q: str, need: str, w: float, pool: list[str]) -> int:
        order = sorted(pool, key=lambda t: -score(q, t, w))
        return next(i for i, t in enumerate(order, 1) if re.search(need, t) and t in people[n])

    def line(name: str, got: list[int]) -> None:
        print(f"{name:<22}" + "  ".join(f"{k}위 안 {sum(g <= k for g in got)}/{len(got)}" for k in (1, 3, 6, 8)) + f"  평균 {sum(1 / g for g in got) / len(got):.2f}")

    everyone = [t for _, t in all_]
    print(f"질문 {len(asked)}개, 함정 {len(traps)}개, 기억 {len(all_)}개 (한 사람 {min(map(len, people.values()))}~{max(map(len, people.values()))}개). '평균'은 1/순위의 평균이라 1에 가까울수록 좋다\n\n[1, 2] 제 서랍에서 찾기. 뜻의 비율을 바꿔 가며")
    for w in (0, .2, .4, .5, .6, .7, .8, 1):
        line(f"뜻 {w:.1f} 글자 {1 - w:.1f}" + (" (게임)" if w == .6 else ""), [place(n, q, k, w, people[n]) for n, q, k in asked])
    print("\n[3] 아홉 명의 기억을 한 서랍에 다 섞으면")
    for w in (0, .6, 1):
        line(f"뜻 {w:.1f} 글자 {1 - w:.1f}", [place(n, q, k, w, everyone) for n, q, k in asked])
    print("\n[4] 점수로 버리기. 맞는 기억의 점수와, 함정 질문에서 가장 높은 점수")
    good = sorted(max(score(q, t, .6) for t in people[n] if re.search(k, t)) for n, q, k in asked)
    bad = sorted(max(score(q, t, .6) for t in people[n]) for n, q in traps)
    print("맞는 기억", [round(x, 2) for x in good], "\n함정", [round(x, 2) for x in bad])
    for cut in (.2, .25, .3, .35, .4):
        print(f"{cut} 아래를 버리면: 맞는 기억을 잃음 {sum(x < cut for x in good)}/{len(good)}, 함정에서 아무것도 안 나옴 {sum(x < cut for x in bad)}/{len(bad)}")


if __name__ == "__main__":
    main()
