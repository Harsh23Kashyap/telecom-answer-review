#!/bin/zsh
# Clean rerun (PROTOCOL.md items 4 to 8) in a fresh venv, then the t = 0.7 seeds; arms re-queue up to 30 times.
PKG=${0:A:h:h}
TK=${PKG:h:h}/toolkit
ENVDIR=$PKG/private/rerun-env
PY=$ENVDIR/.venv/bin/python
L=$PKG/results/logs
MAX_QUEUE=30
export PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1 PIP_NO_CACHE_DIR=1
print "rerun chain start $(date +%Y-%m-%dT%H:%M:%S%z) pid $$" >> $L/rerun-chain.log

# 1. fresh environment from the sealed lock, no uv cache
if [[ ! -x $PY ]]; then
  (cd $TK && PRT_HEAVY_GB=2 UV_PROJECT_ENVIRONMENT=$ENVDIR/.venv python3 -m prt heavy -- \
     uv sync --frozen --no-cache --project $PKG/environment) > $L/rerun-venv.log 2>&1
  print "venv exit $? $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/rerun-chain.log
fi
[[ -x $PY ]] || { print "rerun chain end: no fresh venv" >> $L/rerun-chain.log; exit 1; }
$PY -c "import sys,numpy,scipy;print(sys.version.split()[0],numpy.__version__,scipy.__version__)" >> $L/rerun-chain.log 2>&1

run_arm() {  # $1 arm, $2 run id, rest extra args
  local arm=$1 rid=$2; shift 2
  local rc=1
  for q in $(seq 1 $MAX_QUEUE); do
    { print "queued $(date +%Y-%m-%dT%H:%M:%S%z)"
      (cd $TK && PRT_HEAVY_GB=6 python3 -m prt heavy -- $PY $PKG/scripts/run_arm_a1.py --arm $arm --cohort eval --run-id $rid "$@")
      rc=$?
      print "finished $(date +%Y-%m-%dT%H:%M:%S%z) exit $rc" } > $L/$rid.q$q.log 2>&1
    print "$rid queue $q exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/rerun-chain.log
    [[ $rc -eq 0 || -e $PKG/results/runs/$rid ]] && break
  done
  return $rc
}

rc=0
run_arm cite eval-cite-t0-rerun-a1 || rc=$?
[[ $rc -eq 0 ]] && { run_arm forced eval-forced-t0-rerun-a1 || rc=$? }
[[ $rc -eq 0 ]] && { run_arm nocontext eval-nocontext-t0-rerun-a1 || rc=$? }
if [[ $rc -eq 0 ]]; then
  $PY $PKG/scripts/analyze.py --cohort eval --cite eval-cite-t0-rerun-a1 --forced eval-forced-t0-rerun-a1 \
    --nocontext eval-nocontext-t0-rerun-a1 --out rerun > $L/analyze-rerun.log 2>&1
  rc=$?
  print "analyze rerun exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/rerun-chain.log
fi
$PY $PKG/validate/compare_rerun.py --chain-exit $rc > $L/compare-rerun.log 2>&1
print "compare_rerun exit $? $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/rerun-chain.log

# 2. sampling sensitivity (items 5 and 6), after the rerun record exists
r2=0
run_arm cite eval-cite-t07-s1-a1 --temperature 0.7 --seed 1 || r2=$?
[[ $r2 -eq 0 ]] && { run_arm cite eval-cite-t07-s2-a1 --temperature 0.7 --seed 2 || r2=$? }
if [[ $r2 -eq 0 ]]; then
  $PY $PKG/scripts/analyze.py --cohort eval --cite eval-cite-t0-a1 --forced eval-forced-t0-a1 \
    --nocontext eval-nocontext-t0-a1 --replicate eval-cite-t07-s1-a1 --replicate eval-cite-t07-s2-a1 \
    --out replicates > $L/analyze-replicates.log 2>&1
  r2=$?
  print "analyze replicates exit $r2 $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/rerun-chain.log
fi
print "rerun chain end rerun-exit $rc seeds-exit $r2 $(date +%Y-%m-%dT%H:%M:%S%z)" >> $L/rerun-chain.log
exit $rc
