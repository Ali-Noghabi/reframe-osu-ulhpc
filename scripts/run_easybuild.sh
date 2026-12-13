#!/bin/bash -l
#SBATCH --job-name=osu-easybuild
#SBATCH --partition=interactive
#SBATCH --qos=debug
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=1
#SBATCH --exclusive
#SBATCH --time=00:20:00

set -eo pipefail
root=${SLURM_SUBMIT_DIR:?Submit with scripts/submit.sh}
cluster=${ULHPC_CLUSTER:-${SLURM_CLUSTER_NAME}}
run="$root/runs/$cluster/$SLURM_JOB_ID"
mkdir -p "$run/report"
cd "$run"
echo "Job $SLURM_JOB_ID on $SLURM_JOB_NODELIST ($cluster)"
echo "Results in $run"
module load env/testing/2025a
module load devel/ReFrame/4.8.4-GCCcore-14.2.0

filters=()
if [[ $SLURM_JOB_NUM_NODES == 1 ]]; then
    filters+=(-x inter_node)
fi
if [[ $cluster == iris ]]; then
    filters+=(-x cross_numa_same_socket)
fi
reframe -C "$root/config/ulhpc.py" --system="$cluster:allocation" \
    -c "$root/checks/easybuild/osu_easybuild.py" --exec-policy=serial \
    --repeat="${1:-3}" "${filters[@]}" -r
/usr/bin/python3 "$root/scripts/summarize_easybuild.py" report/run-report-*.json > summary.csv
cat summary.csv
