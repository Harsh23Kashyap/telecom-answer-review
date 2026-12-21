#!/bin/zsh
# AMENDMENT-2: the AMENDMENT-1 chain, re-queued when a heavy wrapper is stopped before the runner starts.
PKG=${0:A:h:h}
TK=${PKG:h:h}/toolkit
PY=$PKG/environment/.venv/bin/python
L=$PKG/results/logs
CMD="scripts/a2_chain.sh"
STARTED=$(date +%Y-%m-%dT%H:%M:%S%z)
export PRT_HEAVY_GB=6
MAX_QUEUE=30
rc=0
print "chain start $STARTED" >> $L/a2-chain.log
for spec in "cite eval-cite-t0-a1" "forced eval-forced-t0-a1" "nocontext eval-nocontext-t0-a1"; do
  arm=${spec%% *}; rid=${spec#* }
  for q in $(seq 1 $MAX_QUEUE); do
    { print "queued $(date +%Y-%m-%dT%H:%M:%S%z)"
      (cd $TK && python3 -m prt heavy -- $PY $PKG/scripts/run_arm_a1.py --arm $arm --cohort eval --run-id $rid)
      rc=$?
      print "finished $(date +%Y-%m-%dT%H:%M:%S%z) exit $rc" } > $L/$rid.a2-q$q.log 2>&1
    print "$rid queue $q exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a2-chain.log
    [[ $rc -eq 0 || -e $PKG/results/runs/$rid ]] && break
  done
  [[ $rc -ne 0 ]] && break
done
if [[ $rc -eq 0 ]]; then
  $PY $PKG/scripts/analyze.py --cohort eval --cite eval-cite-t0-a1 --forced eval-forced-t0-a1 \
    --nocontext eval-nocontext-t0-a1 --out primary > $L/analyze-primary.log 2>&1
  rc=$?
  print "analyze exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a2-chain.log
fi
$PY $PKG/scripts/a2_finalize.py --exit-code $rc --command "$CMD" --started "$STARTED" \
  --finished "$(date +%Y-%m-%dT%H:%M:%S%z)" > $L/a2-finalize.log 2>&1
print "chain end exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a2-chain.log
exit $rc
