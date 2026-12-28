#!/bin/zsh
# 더블클릭하면 게임 서버를 켜고 브라우저를 연다. 끄려면 이 창을 닫거나 Ctrl+C 를 누른다.
# (PORT=번호 로 다른 포트, NO_OPEN=1 로 브라우저를 열지 않고 켤 수 있다)
cd "$(dirname "$0")/backend" || exit 1
PORT=${PORT:-8731}; URL="http://localhost:$PORT"
bye() { echo; read -k1 "?아무 키나 누르면 이 창을 닫는다. "; exit ${1:-0}; }
ours() { curl -s -m 3 "$URL/api/slots" 2>/dev/null | grep -q '"slots"'; }

echo "크라임 파일"
echo
if ours; then echo "게임이 이미 켜져 있다. 브라우저만 연다: $URL"; [ -z "$NO_OPEN" ] && open "$URL"; exit 0; fi
if lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  echo "$PORT 번 포트를 다른 프로그램이 쓰고 있다. 그 프로그램을 끄고 다시 연다."; bye 1
fi

# 필요한 꾸러미가 다 깔린 파이썬을 찾는다: 이 폴더의 가상환경, 지금 잡히는 python3, 콘다 환경들 순서로
NEED='import fastapi, uvicorn, chromadb, fastembed, langgraph, anthropic, dotenv, pydantic'
PY=
for p in .venv/bin/python(N) ../.venv/bin/python(N) ${commands[python3]} ${commands[python]} \
         {/opt/anaconda3,/opt/miniconda3,$HOME/anaconda3,$HOME/miniconda3,$HOME/miniforge3,/opt/homebrew/Caskroom/miniconda/base}/envs/*/bin/python(N) \
         /opt/homebrew/bin/python3(N) /usr/local/bin/python3(N); do
  [ -x "$p" ] && "$p" -c "$NEED" >/dev/null 2>&1 && { PY=$p; break; }
done
if [ -z "$PY" ]; then
  if (( ! $+commands[python3] )); then
    echo "파이썬이 없다. https://www.python.org/downloads/ 에서 받아 깐 뒤 다시 연다."
  else
    echo "게임에 필요한 꾸러미가 아직 안 깔렸다. 터미널에 아래 두 줄을 한 번만 치고 다시 연다:"
    echo
    echo "  cd \"$PWD\""
    echo "  python3 -m pip install -r requirements.txt"
  fi
  bye 1
fi

echo "서버를 켜는 중이다. 처음에는 모델을 내려받느라 몇 분 걸릴 수 있다."
"$PY" -m uvicorn app.main:app --port $PORT --log-level warning &
SERVER=$!
trap 'kill $SERVER 2>/dev/null; exit 0' INT TERM HUP
for i in {1..600}; do
  ours && break
  kill -0 $SERVER 2>/dev/null || { echo; echo "서버가 켜지지 못했다. 위에 나온 오류를 확인한다."; bye 1; }
  sleep 1
done
ours || { echo "서버가 10분이 지나도 안 켜졌다."; kill $SERVER 2>/dev/null; bye 1; }

echo
echo "켜졌다: $URL"
echo "게임을 끝내려면 이 창을 닫는다. (하던 것은 저절로 저장된다)"
[ -z "$NO_OPEN" ] && open "$URL"
wait $SERVER
