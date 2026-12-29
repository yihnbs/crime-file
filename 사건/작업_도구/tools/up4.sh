#!/bin/zsh
# 빈 저장으로 시작하는 내 시험 서버 넷 (8855~8858). 전에 띄운 내 것만 끄고 새 폴더로 다시 띄운다
S=/private/tmp/claude-501/s/604077061137/scratchpad; cd $S; R=$(date +%H%M%S)
for p in 8855 8856 8857 8858; do pid=$(lsof -tnP -iTCP:$p -sTCP:LISTEN); [ -n "$pid" ] && ps -o command= -p $pid | grep -q "run_ux.py $p" && kill $pid; done; sleep 1
for p in 8855 8856 8857 8858; do nohup python3 tools/run_ux.py $p $S/ux/t_${R}_$p > ux/s$p.log 2>&1 & done
for p in 8855 8856 8857 8858; do for i in {1..90}; do curl -s -o /dev/null localhost:$p/api/ai && break; sleep 1; done; done; echo up
