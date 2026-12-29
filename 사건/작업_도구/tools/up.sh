#!/bin/zsh
# 내 시험 서버 둘을 다시 띄운다
S=/private/tmp/claude-501/s/604077061137/scratchpad; cd $S
for p in 8866 8868; do pid=$(lsof -tnP -iTCP:$p -sTCP:LISTEN); [ -n "$pid" ] && ps -o command= -p $pid | grep -q run_ux.py && kill $pid; done; sleep 1
PY=$(ps -o command= -p 40960 | awk '{print $1}')
nohup python3 tools/run_ux.py 8866 $S/ux/data_b2 > ux/s8866.log 2>&1 &
nohup python3 tools/run_ux.py 8868 $S/ux/data_c ai > ux/s8868.log 2>&1 &
for i in {1..60}; do sleep 1; curl -s -o /dev/null localhost:8866/api/ai && curl -s -o /dev/null localhost:8868/api/ai && break; done; echo up $i
