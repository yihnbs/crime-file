"""AI 를 껐을 때, 직접 친 말이 정해 둔 증언과 정말 맞는지 본다.

화제 이름이나 낱말 하나가 걸렸다고 그 화제의 증언을 내면 엉뚱한 답이 된다
("평소 퇴근은 언제 하세요?" → "전화벨 소리? …물소리가 커서."). 그래서 용의자는 화제가 아니라 사실과 거짓말마다
어떤 물음에 하는 말인지(hear, 언어 파일에 있는 정규식)를 따로 본다. 맞는 것이 없으면 부르는 쪽이 그 사람답게 되묻는다.
hear 가 없는 것은 화제의 say 로 본다. 고른 화제와 AI 가 하는 대답에는 아무 영향이 없다.
"""
import re

from . import rules
from .content import Content
from .state import GameState

# 그날 밤이 아니라 평소를 묻는 말. 날이나 시각을 같이 말했으면 그날 얘기다
HABIT = re.compile(r"평소|평상시|보통|원래|항상|매일|맨날|언제나|주로|(?<![오하])늘(?!어)|(출근|퇴근|야근|교대|근무)[^.?!]*((하|하시)(길래|는데)|(하세요|하시나요?|하시는|하십니까|해요?|하나요|하냐|하니|합니까|이에요|예요|인가요)\W*$)"
                   r"|\b(usually|normally|always|typically|generally|most (days|nights)|every (day|night))\b|\bdo you (usually )?(leave|finish|start|work|get off)\b", re.I)
DATED = re.compile(r"어젯밤|어제|그날|그 날|목요일|\d+ ?시|(한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|열한|열두) ?시|last night|yesterday|that (night|day)|thursday|\d:\d\d|\d+ ?[ap]\.?m|o'?clock", re.I)
NIGHT = re.compile(r"어젯밤|그날 밤|목요일|last night|that night", re.I)


def habit(text: str) -> bool:
    """평소에 어떤지 묻는 말인가"""
    return bool(HABIT.search(text)) and not DATED.search(text)


def about_that_night(topic: dict) -> bool:
    """그날 밤을 묻는 화제인가 (평소를 묻는 말에 이 화제로 답하면 안 된다)"""
    return any(NIGHT.search(topic.get(k) or "") for k in ("say", "label", "prompt"))


def fits(text: str, rows: list[dict]) -> list[dict]:
    """평소를 묻는 말이면 그날 밤 화제는 뺀다"""
    return [t for t in rows if not about_that_night(t)] if habit(text) else rows


def match(content: Content, s: GameState, npc: str, text: str, rows: list[dict]) -> tuple[str, str] | None:
    """용의자에게 직접 친 말 → (화제, 할 말의 id). rows 는 지금 물을 수 있는 화제. 그 화제에 안 깨진 거짓말이 있으면 거짓말만 본다"""
    ch = content.characters[npc]
    told = set(s.npc[npc].revealed) | {t.lie_id for t in s.testimonies}
    found = []
    for t in fits(text, rows):
        lies = [l for l in ch["lies"] if l["topic"] == t["id"] and l["id"] not in s.npc[npc].contradicted and rules.lie_open(l, s, npc)]
        said = lies or [f for f in rules.allowed_facts(content, s, npc) if f.get("topic") == t["id"]]
        if said and re.fullmatch(re.escape(t["label"].replace(" ", "")) + r"(에대해.*|얘기.*|은요|는요|요)?\W*", text.replace(" ", ""), re.I):      # 화제 이름을 그대로 쳤다
            return t["id"], min(said, key=lambda x: x["id"] in told)["id"]
        found += [(x["id"] in told, t["id"], x["id"]) for x in said if (say := x.get("hear") or t.get("say")) and re.search(say, text, re.I)]
    return min(found, key=lambda x: x[0])[1:] if found else None      # 맞는 것이 여럿이면 안 한 말부터
