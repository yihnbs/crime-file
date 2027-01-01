"""「기억을 잃은 목격자」의 네 사람(최도윤·오세라·강만수·박말례)이 직접 친 말에 답하는 한 턴. 형사는 따로 있다 (detective.py 의 Talk).

상장 전야의 용의자와 같은 되풀이와 도구(suspect.py)를 쓴다. 다른 것:
- 들려줄 수 있는 얘기(화제의 대사, 아직 아무에게도 안 한 얘기)는 미리 안 주고 search_memory 로 찾아야 나온다
- reveals 에는 사실의 id 말고 들려준 화제의 이름도 적는다 (Turn.also). 단서와 증언은 그걸 보고 Witness._answer 가 준다
- 보여 준 증거는 flags.showed 에 있고, 증거의 글은 주인공의 수첩에서 온 것이라 '나'를 '한여름'으로 바꿔 읽는다
"""
from .lang import tr
from .npc_agent import NpcAgent, named
from .suspect import LOOKS, TOOLS, Suspect

TALES = 4      # 한 번 찾을 때 나오는 들려줄 얘기의 수


class Friend(Suspect):
    shown, tongue = "showed", False      # 이름표(sunja)가 상장 전야 사람과 같아도 말투는 다르다

    def rules(self) -> str:
        p = self.agent.player
        return tr("npc.witness.agent", me=p.me, me_ga=p.me_ga, looks=LOOKS)

    def reads(self, clue: dict) -> str:
        return named(clue["text"], self.agent.player.me, self.agent.player.me_ga)

    def search_memory(self, query: str) -> str:
        rows = self.agent.memory.near(query, self.t.get("tales") or [], lambda r: r["about"], TALES)
        got = {kind: "\n".join("- " + (f"({r['id']}) {r['text']}" if r["id"] else self._tag("t", r["text"])) for r in rows if r["kind"] == kind) for kind in ("w.knows", "w.deep")}
        self.ids |= {r["id"]: "근거" for r in rows if r["id"]}
        return "\n\n".join([super().search_memory(query), *(tr(k, list=v) for k, v in got.items() if v)])

    def _reply(self, off_topic: bool = False, **say) -> tuple[str, bool]:
        return super()._reply(**say)      # 엉뚱한 말도 그 사람답게 받는다. 정해 둔 말로 안 돌린다

    def check(self, line: str, reveals: list[str]) -> list[str]:
        return [k for k in super().check(line, reveals) if k != "others"]      # 남의 비밀은 AI 에게 준 적이 없다. 그 낱말이 단추, 창밖, 케이크라 걸면 헛걸린다


class FriendAgent(NpcAgent):
    tools = [t | {"description": t["description"].replace("the detective", "your visitor").replace("this detective", "this visitor")} for t in TOOLS]
