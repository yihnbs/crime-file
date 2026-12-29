#!/bin/zsh
# 검사 서버 여러 대: up_l.sh <포트들...>  → pid 를 $S/l_pids 에 적는다
S=/private/tmp/claude-501/s/604077061137/scratchpad
for p in "$@"; do D=$S/ld_$p; [ -d "$D" ] && mv "$D" "$D.old.$(date +%s)"; mkdir -p $D; nohup python3 $S/tools/run_lang.py /Users/yubin/whiteout/game/backend $p $D > $D/log 2>&1 & echo $! >> $S/l_pids; done
for p in "$@"; do for i in $(seq 80); do curl -sf localhost:$p/ >/dev/null && break; sleep .5; done; done
