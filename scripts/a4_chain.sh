#!/bin/zsh
# AMENDMENT-4: 8 cite-arm seeds at t = 0.7 through prt heavy, resumed per question until each seed is done.
PKG=${0:A:h:h}
TK=${PKG:h:h}/toolkit
PY=${A4_PY:-$PKG/private/a4-env/.venv/bin/python}
L=$PKG/results/logs
CMD="scripts/a4_chain.sh"
STARTED=$(date +%Y-%m-%dT%H:%M:%S%z)
export PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6
MAX_TRIES=30
rc=0
print "chain start $STARTED" >> $L/a4-chain.log
for seed in 3 4 5 6 7 8 9 10; do
  rid=eval-cite-t07-s$seed-a4
  for t in $(seq 1 $MAX_TRIES); do
    [[ -e $PKG/results/runs/$rid/done.json ]] && { rc=0; break; }
    { print "queued $(date +%Y-%m-%dT%H:%M:%S%z)"
      (cd $TK && python3 -m prt heavy -- $PY $PKG/scripts/a4_run.py --seed $seed)
      rc=$?
      print "finished $(date +%Y-%m-%dT%H:%M:%S%z) exit $rc" } >> $L/$rid.log 2>&1
    print "$rid try $t exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a4-chain.log
    [[ -e $PKG/results/runs/$rid/done.json ]] && { rc=0; break; }
    [[ $rc -eq 0 ]] && rc=1
    sleep 60
  done
  [[ $rc -ne 0 ]] && break
done
if [[ $rc -eq 0 ]]; then
  $PY $PKG/scripts/a4_analyze.py > $L/a4-analyze.log 2>&1
  rc=$?
  print "analyze exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a4-chain.log
fi
$PY $PKG/scripts/a4_finalize.py --exit-code $rc --command "$CMD" --started "$STARTED" \
  --finished "$(date +%Y-%m-%dT%H:%M:%S%z)" > $L/a4-finalize.log 2>&1
print "chain end exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a4-chain.log
exit $rc
