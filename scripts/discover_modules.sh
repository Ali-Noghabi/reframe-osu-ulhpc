#!/usr/bin/env bash
# Step 2 helper: discover ULHPC Lmod modules, ReFrame, EasyBuild (eb -S OSU),
# foss/2025a, and OSU-Micro-Benchmarks (--help) using an interactive login bash shell
# so ULHPC's module environment is initialized identically to a user SSH session.
#
# Usage:
#   ./scripts/discover_modules.sh [cluster_name]
#
# Output:
#   topology/<cluster>_modules_report.txt

set +eu

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TOPO_DIR="${REPO_ROOT}/topology"
mkdir -p "${TOPO_DIR}"

detect_cluster() {
    if [[ -n "${1:-}" ]]; then
        echo "$1"
        return
    fi
    local cname=""
    if command -v scontrol >/dev/null 2>&1; then
        cname="$(scontrol show config 2>/dev/null | awk -F= '/ClusterName/{gsub(/[[:space:]]/, "", $2); print tolower($2); exit}')"
    fi
    if [[ -n "${cname}" ]]; then
        echo "${cname}"
        return
    fi
    hostname -s | sed -E 's/[-0-9].*//' | tr '[:upper:]' '[:lower:]'
}

CLUSTER="$(detect_cluster "${1:-}")"
OUT_FILE="${TOPO_DIR}/${CLUSTER}_modules_report.txt"

INNER_SCRIPT='
set +eu
section() {
    echo ""
    echo "================================================================================"
    echo "=== $1"
    echo "================================================================================"
}

echo "ULHPC Module, ReFrame, and EasyBuild Discovery Report"
echo "Generated: $(date -Is)"
echo "Hostname: $(hostname -f 2>/dev/null || hostname)"

section "1. Module / Lmod Initialization"
type module 2>&1 || true
declare -F module 2>&1 || true
echo "--- Safe Lmod / EasyBuild / ReFrame env vars ---"
env | grep -E "^(LMOD_|MODULES|MODULEPATH|RESIF_|REFRAME|EASYBUILD_|LOCAL_MODULES)" | sort || true
module --version 2>&1 || true

section "2. env/testing/2025a and Available Modules"
module avail env/testing 2>&1 || true
echo "--- Loading env/testing/2025a ---"
module load env/testing/2025a 2>&1 || true
module list 2>&1 || true
echo "--- module avail ReFrame ---"
module avail ReFrame 2>&1 || true
module avail reframe 2>&1 || true
echo "--- module avail EasyBuild ---"
module avail EasyBuild 2>&1 || true
echo "--- module avail foss/2025a ---"
module avail foss/2025a 2>&1 || true
echo "--- module avail OSU-Micro-Benchmarks ---"
module avail OSU-Micro-Benchmarks 2>&1 || true
echo "--- module avail Python ---"
module avail Python 2>&1 || true

section "3. ReFrame Version, Binary, and Existing Configs"
if command -v reframe >/dev/null 2>&1; then
    echo "reframe in default PATH: $(command -v reframe)"
    reframe --version 2>&1 || true
fi
reframe_mod="$(module avail -t ReFrame 2>&1 | grep -i "^reframe" | head -n 1 || true)"
if [[ -n "${reframe_mod}" ]]; then
    echo "Found ReFrame module: ${reframe_mod}"
    module show "${reframe_mod}" 2>&1 || true
    module load "${reframe_mod}" 2>&1 || true
    echo "reframe path: $(command -v reframe 2>/dev/null || echo not_found)"
    reframe --version 2>&1 || true
    if [[ -n "${EBROOTREFRAME:-}" ]]; then
        echo "EBROOTREFRAME=${EBROOTREFRAME}"
        find "${EBROOTREFRAME}" -maxdepth 4 -iname "*config*" -o -iname "*settings*" 2>/dev/null | head -n 50 || true
    fi
else
    echo "No ReFrame module found under env/testing/2025a."
fi
echo "--- Check user Python / pip / ~/.local ---"
python3 --version 2>&1 || true
ls -la "${HOME}/.local/bin" 2>/dev/null || true
if [[ -r "${HOME}/.reframe/reports/latest.json" ]]; then
    echo "--- Metadata from ~/.reframe/reports/latest.json (first 40 lines) ---"
    head -n 40 "${HOME}/.reframe/reports/latest.json" 2>&1 || true
fi

section "4. EasyBuild and OSU EasyConfigs (eb -S OSU)"
module purge >/dev/null 2>&1 || true
module load env/testing/2025a 2>&1 || true
eb_mod="$(module avail -t EasyBuild 2>&1 | grep -i "^tools/EasyBuild\|^EasyBuild" | head -n 1 || true)"
echo "Found EasyBuild module: ${eb_mod:-<none>}"
if [[ -n "${eb_mod}" ]]; then
    module load "${eb_mod}" 2>&1 || true
else
    module load EasyBuild 2>&1 || true
fi
echo "eb path: $(command -v eb 2>/dev/null || echo not_found)"
eb --version 2>&1 || true
eb --show-config 2>&1 || true
echo "--- eb -S OSU ---"
eb -S OSU 2>&1 || true
echo "--- eb -S foss-2025a (first 30) ---"
eb -S foss-2025a 2>&1 | head -n 30 || true

section "5. foss/2025a Toolchain Inspection"
module purge >/dev/null 2>&1 || true
module load env/testing/2025a foss/2025a 2>&1 || true
module list 2>&1 || true
echo "mpicc: $(command -v mpicc 2>/dev/null || echo not_found)"
mpicc --version 2>&1 | head -n 3 || true
echo "mpirun: $(command -v mpirun 2>/dev/null || echo not_found)"
mpirun --version 2>&1 | head -n 5 || true

section "6. Prebuilt OSU-Micro-Benchmarks Module & CLI Help"
module purge >/dev/null 2>&1 || true
module load env/testing/2025a 2>&1 || true
osu_mod="$(module avail -t OSU-Micro-Benchmarks 2>&1 | grep -E "OSU-Micro-Benchmarks/" | head -n 1 || true)"
echo "Found OSU module: ${osu_mod:-<none>}"
if [[ -n "${osu_mod}" ]]; then
    module show "${osu_mod}" 2>&1 || true
    module load "${osu_mod}" 2>&1 || true
    module list 2>&1 || true
    echo "osu_latency: $(command -v osu_latency 2>/dev/null || echo not_found)"
    echo "osu_bw: $(command -v osu_bw 2>/dev/null || echo not_found)"
    echo "--- osu_latency --help ---"
    osu_latency --help 2>&1 || true
    echo "--- osu_bw --help ---"
    osu_bw --help 2>&1 || true
fi
'

bash -ilc "${INNER_SCRIPT}" </dev/null > "${OUT_FILE}" 2>&1
echo "Saved module discovery report to: ${OUT_FILE}"
