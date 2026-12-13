#!/usr/bin/env bash
# Submit from the login node. Print only the job ID on stdout.
set -euo pipefail
cd "$(dirname "$0")/.."
case $(hostname -f) in
    *.iris-cluster.uni.lux) cluster=iris; constraint='skylake&batch' ;;
    *.aion-cluster.uni.lux) cluster=aion; constraint=epyc ;;
    *) echo "Submit on the Aion or Iris login node." >&2; exit 1 ;;
esac
nodes=${1:-2}
repeats=${2:-3}
if (( $# > 2 )) || [[ ! $nodes =~ ^[12]$ || ! $repeats =~ ^[1-9][0-9]*$ ]]; then
    echo "Usage: $0 [nodes: 1 or 2] [repeats]" >&2
    exit 2
fi
mkdir -p "runs/$cluster"
sbatch --parsable --nodes="$nodes" --constraint="$constraint" \
    --output="runs/$cluster/%j.log" scripts/run_easybuild.sh "$repeats" | cut -d';' -f1
