"""Clean rerun of one AMENDMENT-4 seed: the sealed a4_run.main, unchanged, writing to `<run id>-rerun` directories.

Only the run id differs, so the sealed run's files are never read or appended to. Called by validate/rerun_a4_chain.sh.
"""
import sys

import a4_run

_sealed_run_id = a4_run.run_id
a4_run.run_id = lambda seed: _sealed_run_id(seed) + "-rerun"

if __name__ == "__main__":
    sys.exit(a4_run.main())
