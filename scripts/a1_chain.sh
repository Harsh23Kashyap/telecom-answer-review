#!/bin/zsh
# AMENDMENT-1: PROTOCOL.md Unrun items 1 to 3, the registered analysis, then extension-run.json.
PKG=${0:A:h:h}
TK=${PKG:h:h}/toolkit
PY=$PKG/environment/.venv/bin/python
L=$PKG/results/logs
CMD="scripts/a1_chain.sh"
STARTED=$(date +%Y-%m-%dT%H:%M:%S%z)
rc=0
print "chain start $STARTED" >> $L/a1-chain.log
for spec in "cite eval-cite-t0-a1" "forced eval-forced-t0-a1" "nocontext eval-nocontext-t0-a1"; do
  arm=${spec%% *}; rid=${spec#* }
  { print "queued $(date +%Y-%m-%dT%H:%M:%S%z)"
    (cd $TK && python3 -m prt heavy -- $PY $PKG/scripts/run_arm_a1.py --arm $arm --cohort eval --run-id $rid)
    rc=$?
    print "finished $(date +%Y-%m-%dT%H:%M:%S%z) exit $rc" } > $L/$rid.log 2>&1
  print "$rid exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a1-chain.log
  [[ $rc -ne 0 ]] && break
done
if [[ $rc -eq 0 ]]; then
  $PY $PKG/scripts/analyze.py --cohort eval --cite eval-cite-t0-a1 --forced eval-forced-t0-a1 \
    --nocontext eval-nocontext-t0-a1 --out primary > $L/analyze-primary.log 2>&1
  rc=$?
  print "analyze exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a1-chain.log
fi
$PY $PKG/scripts/a1_finalize.py --exit-code $rc --command "$CMD" --started "$STARTED" \
  --finished "$(date +%Y-%m-%dT%H:%M:%S%z)" > $L/a1-finalize.log 2>&1
print "chain end exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/a1-chain.log
exit $rc
