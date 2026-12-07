#!/usr/bin/env bash
# Step 2 helper: discover ReFrame, env/testing/2025a modules, EasyBuild easyconfigs,
# existing OSU module/flags, and Slurm partition/account configuration on a ULHPC login node.
#
# Usage:
#   ./scripts/discover_cluster.sh [cluster_name]
#
# Output:
#   topology/<cluster>_discovery.txt

# Diagnostic script: continue through all sections without aborting on unset vars or non-zero checks.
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
OUT_FILE="${TOPO_DIR}/${CLUSTER}_discovery.txt"

section() {
    echo ""
    echo "================================================================================"
    echo "=== $1"
    echo "================================================================================"
}

{
    echo "ULHPC Environment Discovery Report"
    echo "Generated: $(date -Is)"
    echo "Cluster (detected/given): ${CLUSTER}"
    echo "Hostname: $(hostname -f 2>/dev/null || hostname)"
    echo "User: ${USER:-unknown}"

    section "1. OS and Relevant Path Variables"
    if [[ -r /etc/os-release ]]; then
        cat /etc/os-release
    fi
    echo "--- Safe environment path variables ---"
    for var in SCRATCH WORK PROJECT TMPDIR SLURM_CONF MODULEPATH; do
        printf '%s=%s\n' "${var}" "${!var-<unset>}"
    done

    section "2. Module System and env/testing/2025a"
    init_lmod() {
        if type module >/dev/null 2>&1; then
            return 0
        fi
        local f
        for f in \
            /etc/profile.d/ulhpc.sh \
            /etc/profile.d/ulhpc_resif.sh \
            /etc/profile.d/00-modulepath.sh \
            /etc/profile.d/z00_lmod.sh \
            /etc/profile.d/lmod.sh \
            /etc/profile.d/modules.sh \
            /usr/share/lmod/lmod/init/bash \
            /opt/apps/lmod/lmod/init/bash \
            /etc/profile \
            /etc/bashrc; do
            if [[ -r "${f}" ]]; then
                # shellcheck disable=SC1090
                source "${f}" >/dev/null 2>&1 || true
                if type module >/dev/null 2>&1; then
                    echo "Initialized 'module' from: ${f}"
                    return 0
                fi
            fi
        done
        # Last resort: check Lmod binaries under common local prefixes (avoid slow /cvmfs scan)
        local lmod_init
        lmod_init="$(find /usr/share/lmod /opt/apps /opt/ohpc -maxdepth 5 -path '*/lmod/*/init/bash' 2>/dev/null | head -n 1 || true)"
        if [[ -n "${lmod_init}" && -r "${lmod_init}" ]]; then
            # shellcheck disable=SC1090
            source "${lmod_init}" >/dev/null 2>&1 || true
            if type module >/dev/null 2>&1; then
                echo "Initialized 'module' from: ${lmod_init}"
                return 0
            fi
        fi
        return 1
    }

    if init_lmod; then
        module --version 2>&1 || true
        echo "--- Current MODULEPATH directories ---"
        ls -la /opt/apps/easybuild/environment/modules 2>/dev/null || true
        echo "--- Checking env/testing ---"
        module avail env/testing 2>&1 || true

        # If env/testing/2025a is not directly visible, check common ULHPC module roots
        if ! module avail -t env/testing/2025a 2>&1 | grep -q 'env/testing/2025a'; then
            echo "--- env/testing/2025a not in default MODULEPATH; checking /opt/apps ---"
            ls -d /opt/apps/* /opt/apps/resif/* /opt/apps/resif/*/* /opt/apps/easybuild/* 2>/dev/null || true
        fi

        echo "--- Loading env/testing/2025a ---"
        if module load env/testing/2025a 2>&1; then
            echo "Loaded env/testing/2025a successfully."
        else
            echo "WARNING: Failed to load env/testing/2025a directly."
        fi

        echo "--- module avail ReFrame ---"
        module avail ReFrame 2>&1 || true
        module avail reframe 2>&1 || true

        echo "--- module avail EasyBuild ---"
        module avail EasyBuild 2>&1 || true

        echo "--- module avail foss/2025a ---"
        module avail foss/2025a 2>&1 || true

        echo "--- module avail OSU-Micro-Benchmarks ---"
        module avail OSU-Micro-Benchmarks 2>&1 || true

        echo "--- module avail hwloc ---"
        module avail hwloc 2>&1 || true

        echo "--- module avail Python ---"
        module avail Python 2>&1 || true
    else
        echo "ERROR: 'module' command not found even after sourcing profile/lmod init scripts."
        echo "--- Inspecting /etc/profile.d/ulhpc*.sh ---"
        head -n 80 /etc/profile.d/ulhpc.sh /etc/profile.d/ulhpc_resif.sh 2>/dev/null || true
    fi

    section "3. ReFrame Availability and Existing Site Configs"
    if module avail -t ReFrame 2>&1 | grep -qi 'reframe'; then
        reframe_mod="$(module avail -t ReFrame 2>&1 | grep -i '^reframe' | head -n 1)"
        echo "Trying module load ${reframe_mod}"
        module load "${reframe_mod}" 2>&1 || true
    fi
    if command -v reframe >/dev/null 2>&1; then
        echo "reframe path: $(command -v reframe)"
        reframe --version 2>&1 || true
    else
        echo "reframe CLI not found in PATH."
    fi
    echo "python3: $(command -v python3 2>/dev/null || echo 'not found') ($(python3 --version 2>&1 || true))"
    echo "pip3: $(command -v pip3 2>/dev/null || echo 'not found')"

    echo "--- Searching for existing ULHPC ReFrame configs ---"
    find /etc /opt/apps -maxdepth 5 -iname "*reframe*" 2>/dev/null | head -n 100 || true
    ls -la "${HOME}/.reframe" 2>/dev/null || echo "No ~/.reframe directory"
    find "${HOME}/.reframe" -maxdepth 3 2>/dev/null || true

    section "4. EasyBuild and OSU EasyConfigs (eb -S OSU)"
    if type module >/dev/null 2>&1; then
        # Reload env/testing/2025a in a clean subshell-like check for EasyBuild
        if module load env/testing/2025a EasyBuild 2>&1; then
            echo "eb path: $(command -v eb 2>/dev/null || echo 'not found')"
            eb --version 2>&1 || true
            echo "--- eb -S OSU ---"
            eb -S OSU 2>&1 || true
            echo "--- eb -S foss-2025a (first 30 matches) ---"
            eb -S foss-2025a 2>&1 | head -n 30 || true
        else
            echo "WARNING: Could not load EasyBuild under env/testing/2025a."
        fi
    fi

    section "5. Prebuilt OSU-Micro-Benchmarks Module Check"
    if type module >/dev/null 2>&1; then
        module purge >/dev/null 2>&1 || true
        if module load env/testing/2025a 2>&1; then
            osu_mod="$(module avail -t OSU-Micro-Benchmarks 2>&1 | grep -E '^OSU-Micro-Benchmarks/' | head -n 1 || true)"
            if [[ -n "${osu_mod}" ]]; then
                echo "Found module: ${osu_mod}"
                module show "${osu_mod}" 2>&1 || true
                if module load "${osu_mod}" 2>&1; then
                    echo "which osu_latency: $(command -v osu_latency 2>/dev/null || echo 'not found')"
                    echo "which osu_bw: $(command -v osu_bw 2>/dev/null || echo 'not found')"
                    echo "--- osu_latency --help ---"
                    osu_latency --help 2>&1 || true
                    echo "--- osu_bw --help ---"
                    osu_bw --help 2>&1 || true
                fi
            else
                echo "No OSU-Micro-Benchmarks module found under env/testing/2025a."
            fi
        fi
    fi

    section "6. Slurm Configuration, Partitions, and User Associations"
    if command -v scontrol >/dev/null 2>&1; then
        scontrol show config 2>&1 | grep -iE 'ClusterName|SchedulerType|SelectType|MpiDefault|DefMemPer|MaxMemPer' || true
    fi
    if command -v sinfo >/dev/null 2>&1; then
        echo "--- sinfo ---"
        sinfo -o "%20P %5a %10l %6D %6t %10c %10m %30f %G" 2>&1 || true
    fi
    if command -v scontrol >/dev/null 2>&1; then
        echo "--- scontrol show partition ---"
        scontrol show partition 2>&1 || true
    fi
    if command -v sacctmgr >/dev/null 2>&1; then
        echo "--- sacctmgr associations for ${USER} ---"
        sacctmgr -nP show assoc where user="${USER}" format=Cluster,Account,Partition,QOS,DefaultQOS 2>&1 || true
        echo "--- sacctmgr qos ---"
        sacctmgr -nP show qos format=Name,Priority,MaxWall,MaxJobsPU,MaxSubmitPU 2>&1 || true
    fi
} > "${OUT_FILE}" 2>&1

echo "Saved discovery report to: ${OUT_FILE}"
