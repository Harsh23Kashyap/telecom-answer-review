#!/bin/zsh
# Clean rerun of AMENDMENT-4 seed $1 (default 3) in a fresh venv; compare once both runs are done; delete the venv.
PKG=${0:A:h:h}
TK=${PKG:h:h}/toolkit
SEED=${1:-3}
ENVDIR=$PKG/private/a4-rerun-env
PY=$ENVDIR/.venv/bin/python
L=$PKG/results/logs
ORIG=$PKG/results/runs/eval-cite-t07-s$SEED-a4
NEW=$PKG/results/runs/eval-cite-t07-s$SEED-a4-rerun
LOG=$L/a4-rerun-chain.log
export PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1 PIP_NO_CACHE_DIR=1
print "rerun start seed $SEED $(date +%Y-%m-%dT%H:%M:%S%z) pid $$" >> $LOG

if [[ ! -x $PY ]]; then
  (cd $TK && PRT_HEAVY_GB=2 UV_PROJECT_ENVIRONMENT=$ENVDIR/.venv python3 -m prt heavy -- \
     uv sync --frozen --no-cache --project $PKG/environment) > $L/a4-rerun-venv.log 2>&1
  print "venv exit $? $(date +%Y-%m-%dT%H:%M:%S%z)" >> $LOG
fi
[[ -x $PY ]] || { print "rerun end: no fresh venv" >> $LOG; exit 1; }
$PY -c "import sys,numpy,scipy;print(sys.version.split()[0],numpy.__version__,scipy.__version__)" >> $LOG 2>&1

rc=1
for t in $(seq 1 30); do
  [[ -e $NEW/done.json ]] && { rc=0; break; }
  (cd $TK && PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy -- $PY $PKG/scripts/a4_rerun.py --seed $SEED) \
    >> $L/eval-cite-t07-s$SEED-a4-rerun.log 2>&1
  rc=$?
  print "rerun try $t exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $LOG
  [[ -e $NEW/done.json ]] && { rc=0; break; }
  sleep 60
done

# the sealed seed must be complete before the comparison (poll up to 12 hours)
for w in $(seq 1 720); do [[ -e $ORIG/done.json ]] && break; sleep 60; done
if [[ $rc -eq 0 && -e $ORIG/done.json ]]; then
  $PY $PKG/validate/compare_rerun_a4.py --seed $SEED > $L/a4-rerun-compare.log 2>&1
  rc=$?
  print "compare exit $rc $(date +%Y-%m-%dT%H:%M:%S%z)" >> $LOG
else
  print "compare skipped: rerun rc $rc, sealed done $([[ -e $ORIG/done.json ]] && print yes || print no)" >> $LOG
fi
rm -rf $ENVDIR
print "rerun end exit $rc venv removed $(date +%Y-%m-%dT%H:%M:%S%z)" >> $LOG
exit $rc
