#!/bin/zsh
# 더블클릭하면 강만수 대결을 켜고 브라우저를 연다. 끄려면 이 창을 닫거나 Ctrl+C.
REPO=${0:A:h:h}; PORT=${PORT:-8737}; URL="http://127.0.0.1:$PORT/?duel=mansu"
up() { curl -s -m 3 -o /dev/null "http://127.0.0.1:$PORT/api/ai"; }
if up; then echo "이미 켜져 있다: $URL"; [ -z "$NO_OPEN" ] && open "$URL"; exit 0; fi
# crime-scene 브랜치가 펼쳐진 폴더를 찾는다. 없으면(임시 폴더가 지워졌으면) ~/whiteout_대결 에 다시 펼친다
find_it() { git -C "$REPO" worktree list --porcelain | awk '/^worktree /{w=substr($0,10)} $0=="branch refs/heads/crime-scene"{print w}'; }
DIR=$(find_it)
if [ ! -f "$DIR/game/backend/try_duel.py" ]; then git -C "$REPO" worktree prune; git -C "$REPO" worktree add "$HOME/whiteout_대결" crime-scene || exit 1; DIR="$HOME/whiteout_대결"; fi
PY=/opt/anaconda3/envs/fintech/bin/python3; [ -x $PY ] || PY=python3
echo "켜는 중이다. 10초쯤 걸린다."
cd "$DIR/game/backend" && $PY -B try_duel.py $PORT & S=$!
trap 'kill $S 2>/dev/null; exit 0' INT TERM HUP
for i in {1..120}; do up && break; kill -0 $S 2>/dev/null || exit 1; sleep 1; done
[ -z "$NO_OPEN" ] && open "$URL"; wait $S
