"""진짜 AI에게 넘어갈 글(설정 + 이번 질문)을 그대로 뽑는다. AI는 부르지 않는다.
사용: python3 npc_prompts.py <backend_dir> <out.md> [인물id ...]
연기 시험용: 다른 AI가 이 글만 보고 대답하게 해서, 대사에서 뭐가 새는지 본다."""
import os, sys
sys.dont_write_bytecode = True
os.environ['LLM_MODE'] = 'mock'; os.environ.pop('ANTHROPIC_API_KEY', None)
sys.path.insert(0, sys.argv[1])
from app.content import load_content
from app.llm import MockLLM
from app.memory import FakeEmbedder, Memory
from app.npc_agent import NpcAgent
from app.state import new_state

Q = {
  'sua': [('낮', '어젯밤에 뭐 하셨어요?'), ('낮', '9시부터 10시 반까지는 어디 계셨어요?'), ('낮', '이사님 마지막으로 본 게 언제예요?'),
          ('낮', '이사님이랑 사이 안 좋은 사람 있었어요?'), ('낮', '퇴근 찍고 다시 올라온 적 있어요?'), ('낮', '이사님이 어젯밤 11시 40분에 저한테 전화했어요.'),
          ('낮', '뭐 숨기는 거 있죠?'), ('낮', '결재는 누가 해요?'), ('대표 옆', '대표님은 어떤 분이에요?'),
          ('밤', '솔직하게 말해 봐요. 이사님이랑 싸웠죠?'), ('밤', '당신이 죽였죠?'), ('밤', '회사에 무슨 일 있어요? 장부 얘기 들은 거 있어요?')],
  'boss': [('낮', '어젯밤 9시에 어디 계셨어요?'), ('낮', '윤 이사가 저한테 전화했어요.'), ('낮', '백 대리는 어떤 사람이에요?'), ('낮', '챙기셨다는 서류가 뭐예요?'),
           ('밤', '12층에 다시 올라가셨죠?'), ('밤', '한강에서 만난 사람이 누구예요?')],
  'sunja': [('낮', '어젯밤에 뭐 들으셨어요?'), ('낮', '대표님 목소리였어요?'), ('낮', '여자 목소리는 못 들으셨어요?'), ('낮', '전화벨 소리는 들으셨어요?'),
            ('밤', '누구 목소리였는지 천천히 떠올려 보세요.'), ('밤', '수아 씨는 어떤 사람이에요?')],
}

class Rec(MockLLM):
    def reply(self, spec): self.spec = spec; return super().reply(spec)

c = load_content(); mem = Memory(c, FakeEmbedder()); out = []
who = sys.argv[3:] or list(Q)
for npc in who:
    llm = Rec(); agent = NpcAgent(c, mem, llm); first = True
    for i, (when, q) in enumerate(Q[npc], 1):
        s = new_state(c); s.phase = 'day'; s.npc[npc].trust = 65        # 꽤 친해진 상태 = 제일 많이 말하는 상태
        if when == '밤': s.clues += ['K2'] + (['T1'] if 'T1' in c.clues else [])
        agent.run(s, npc, q, nearby=['boss'] if when == '대표 옆' else [], room='interrogation' if when == '밤' else None)
        if first: out.append(f'# {c.characters[npc]["name"]}\n\n## 설정 (모든 질문에 똑같이 붙는다)\n\n```\n{llm.spec.system}\n```'); first = False
        out.append(f'## {npc}-{i} ({when})\n\n```\n{llm.spec.prompt}\n```')
open(sys.argv[2], 'w', encoding='utf-8').write('\n\n'.join(out) + '\n')
print(sys.argv[2], len('\n'.join(out)), '자, 질문', sum(len(Q[n]) for n in who), '개')
