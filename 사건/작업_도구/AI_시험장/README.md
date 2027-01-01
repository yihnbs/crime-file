# AI 시험장 켜는 법

「수상한 마을」 아홉 명과 「상장 전야」 용의자 세 명의 AI 대답을 게임을 켜지 않고 바로 시험하는 로컬 웹페이지예요.

## 1. 가짜 대답 모드로 켜기 (무료 · 화면 확인용)

터미널에서 레포 최상단 폴더로 이동한 뒤 아래 명령어를 입력해요.

```bash
LLM_MODE=mock ANTHROPIC_API_KEY= game/backend/.venv/bin/python 사건/작업_도구/AI_시험장/server.py
```

브라우저에서 http://127.0.0.1:8765 를 열면 됩니다.

## 2. 진짜 AI 모드로 켜기 (Claude Haiku 5.5)

먼저 `game/.env` 파일에 본인의 `ANTHROPIC_API_KEY`가 들어 있어야 해요. 그다음 아래 명령어로 켭니다.

```bash
game/backend/.venv/bin/python 사건/작업_도구/AI_시험장/server.py
```

브라우저에서 http://127.0.0.1:8765 를 엽니다.

- 진짜 AI는 **대답 200번 또는 비용 $2.00** 중 먼저 닿는 한도에서 자동으로 멈춰요.
- 쓴 횟수와 비용은 `data/budget.json`에 남아 껐다 켜도 이어집니다.
- 시험 기록은 `data/records.json`에 자동 저장되며, 화면에서 언제든 CSV로 내려받을 수 있어요.
- `127.0.0.1`에서만 열리며 외부에 공개되지 않아요.
