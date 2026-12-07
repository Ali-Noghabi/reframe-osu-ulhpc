#!/usr/bin/env bash
# Step 2 helper: capture hwloc/lstopo, lscpu, and numactl topology from one regular CPU compute node.
# Saves outputs into a distinct subfolder per cluster/partition/qos/constraint so runs never overwrite.
#
# Usage:
#   ./scripts/capture_topology.sh [--cluster <name>] [--partition <part>] [--account <acct>] [--qos <qos>] [--constraint <feat>] [--tag <name>]
#
# If already running inside a Slurm allocation (SLURM_JOB_ID is set), runs directly on the allocated node.
# Otherwise launches a short 1-node exclusive srun step.
#
# Outputs:
#   topology/<cluster>/<tag>/<cluster>_hwloc.txt
#   topology/<cluster>/<tag>/<cluster>_node_info.txt

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TOPO_DIR="${REPO_ROOT}/topology"

CLUSTER=""
PARTITION=""
ACCOUNT=""
QOS=""
CONSTRAINT=""
TAG=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --cluster)
            CLUSTER="$2"
            shift 2
            ;;
        --partition|-p)
            PARTITION="$2"
            shift 2
            ;;
        --account|-A)
            ACCOUNT="$2"
            shift 2
            ;;
        --qos|-q)
            QOS="$2"
            shift 2
            ;;
        --constraint|-C)
            CONSTRAINT="$2"
            shift 2
            ;;
        --tag)
            TAG="$2"
            shift 2
            ;;
        -h|--help)
            sed -n '2,16p' "$0"
            exit 0
            ;;
        *)
            echo "Unknown argument: $1" >&2
            exit 1
            ;;
    esac
done

if [[ -z "${CLUSTER}" ]]; then
    if command -v scontrol >/dev/null 2>&1; then
        CLUSTER="$(scontrol show config 2>/dev/null | awk -F= '/ClusterName/{gsub(/[[:space:]]/, "", $2); print tolower($2); exit}')"
    fi
    if [[ -z "${CLUSTER}" ]]; then
        CLUSTER="$(hostname -s | sed -E 's/[-0-9].*//' | tr '[:upper:]' '[:lower:]')"
    fi
fi

if [[ -z "${TAG}" ]]; then
    if [[ -n "${SLURM_JOB_ID:-}" ]]; then
        TAG="salloc_${SLURM_JOB_PARTITION:-default}"
    else
        parts=()
        parts+=("${PARTITION:-default}")
        parts+=("${QOS:-default}")
        if [[ -n "${CONSTRAINT}" ]]; then
            parts+=("${CONSTRAINT}")
        fi
        TAG="$(IFS=_; echo "${parts[*]}")"
    fi
    # Sanitize tag for directory names
    TAG="$(echo "${TAG}" | tr -cs 'A-Za-z0-9._-' '_' | sed 's/_$//')"
fi

OUT_DIR="${TOPO_DIR}/${CLUSTER}/${TAG}"
mkdir -p "${OUT_DIR}"

HWLOC_OUT="${OUT_DIR}/${CLUSTER}_hwloc.txt"
INFO_OUT="${OUT_DIR}/${CLUSTER}_node_info.txt"

NODE_CMD='
set +u
if ! command -v lstopo >/dev/null 2>&1 && ! command -v hwloc-ls >/dev/null 2>&1; then
    for f in /etc/profile.d/ulhpc.sh /etc/profile.d/ulhpc_resif.sh /etc/profile.d/z00_lmod.sh /usr/share/lmod/lmod/init/bash /etc/profile /etc/bashrc; do
        if ! type module >/dev/null 2>&1 && [[ -r "${f}" ]]; then
            source "${f}" >/dev/null 2>&1 || true
        fi
    done
    if type module >/dev/null 2>&1; then
        module load env/testing/2025a >/dev/null 2>&1 || true
        hwmod="$(module avail -t hwloc 2>&1 | grep -i "^hwloc/" | head -n 1 || true)"
        if [[ -n "${hwmod}" ]]; then
            module load "${hwmod}" >/dev/null 2>&1 || true
        fi
    fi
fi

echo "=== NODE_INFO_START ==="
echo "Captured: $(date -Is)"
echo "Node: $(hostname -f 2>/dev/null || hostname)"
echo "--- lscpu ---"
lscpu 2>&1 || true
echo "--- numactl --hardware ---"
if command -v numactl >/dev/null 2>&1; then
    numactl --hardware 2>&1 || true
else
    echo "numactl not installed"
fi
echo "=== HWLOC_START ==="
if command -v lstopo >/dev/null 2>&1; then
    lstopo --whole-system --of console 2>&1 || lstopo --of console 2>&1 || true
elif command -v hwloc-ls >/dev/null 2>&1; then
    hwloc-ls --whole-system --of console 2>&1 || hwloc-ls --of console 2>&1 || hwloc-ls 2>&1 || true
else
    echo "ERROR: Neither lstopo nor hwloc-ls found." >&2
    exit 1
fi
'

RAW_TMP="$(mktemp)"
trap 'rm -f "${RAW_TMP}"' EXIT

if [[ -n "${SLURM_JOB_ID:-}" ]]; then
    echo "Running inside existing Slurm allocation (SLURM_JOB_ID=${SLURM_JOB_ID})..."
    srun --nodes=1 --ntasks=1 bash -c "${NODE_CMD}" > "${RAW_TMP}"
else
    SRUN_ARGS=(--nodes=1 --ntasks=1 --exclusive --time=00:05:00)
    if [[ -n "${PARTITION}" ]]; then
        SRUN_ARGS+=(--partition="${PARTITION}")
    fi
    if [[ -n "${ACCOUNT}" ]]; then
        SRUN_ARGS+=(--account="${ACCOUNT}")
    fi
    if [[ -n "${QOS}" ]]; then
        SRUN_ARGS+=(--qos="${QOS}")
    fi
    if [[ -n "${CONSTRAINT}" ]]; then
        SRUN_ARGS+=(--constraint="${CONSTRAINT}")
    fi
    echo "Requesting 1 node via: srun ${SRUN_ARGS[*]}"
    srun "${SRUN_ARGS[@]}" bash -c "${NODE_CMD}" > "${RAW_TMP}"
fi

{
    echo "Cluster: ${CLUSTER}"
    echo "Tag: ${TAG}"
    echo "Partition: ${PARTITION:-<default>}"
    echo "QOS: ${QOS:-<default>}"
    echo "Account: ${ACCOUNT:-<default>}"
    echo "Constraint: ${CONSTRAINT:-<none>}"
    awk '/^=== NODE_INFO_START ===$/{flag=1;next}/^=== HWLOC_START ===$/{flag=0}flag' "${RAW_TMP}"
} > "${INFO_OUT}"

awk '/^=== HWLOC_START ===$/{flag=1;next}flag' "${RAW_TMP}" > "${HWLOC_OUT}"

echo "Saved node info to: ${INFO_OUT}"
echo "Saved hwloc topology to: ${HWLOC_OUT}"
