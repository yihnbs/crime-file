# Vercel 에 올리기

이 `vercel` 브랜치가 올리는 판이다. 공개 주소에서 돌던 게임(`village` + `detective-mind`)과 같고, 저장하는 곳만 다르다.

1. vercel.com 에 깃허브 계정으로 로그인한다.
2. Add New → Project → `crime-file` 을 고른다. **Root Directory 를 `game` 으로** 바꾼다.
3. 프로젝트의 Storage 에서 Neon(Postgres)을 만들어 붙인다. 지역은 싱가포르. `DATABASE_URL` 이 저절로 생긴다. 없으면 서버가 안 켜진다.
4. Settings → Git 에서 Production Branch 를 `vercel` 로 바꾸고 다시 배포한다. 그 뒤로는 이 브랜치에 push 하면 저절로 올라간다.

AI: 꺼 두었다. `ANTHROPIC_API_KEY` 를 넣어도 정해진 대사로만 놀고 돈이 안 나간다. 일부러 켜려면 `server.py` 에서 `llm=MockLLM()` 을 빼고 키를 넣는다. 그러면 들어오는 사람 모두가 그 키로 돈을 쓴다. 횟수 제한은 없다.

바뀐 것: `server.py`(시작), `build.py`(모델 받기), `backend/app/cloud.py`(Postgres 저장, 브라우저마다 따로인 저장 칸), `backend/app/memory.py`(새 기억을 DB 에도).

용량이 1GB 를 넘어 Vercel 의 큰 함수(베타) 기능을 쓴다. 새 프로젝트는 기본으로 켜져 있다. 용량 오류가 나면 환경 변수 `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` 을 넣는다.
