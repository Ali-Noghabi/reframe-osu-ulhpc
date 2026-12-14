# Case 3: OSU Micro-Benchmarks from the existing module

ReFrame regression tests that measure MPI latency and bandwidth between two processes on the
ULHPC clusters **Aion** and **Iris**, using the **prebuilt** OSU Micro-Benchmarks 7.5 module
(`perf/OSU-Micro-Benchmarks/7.5-gompi-2025a`, environment `env/testing/2025a`). Nothing is compiled.

## Files

| File | Content |
|---|---|
| `tests/osu_existing_module.py` | The tests: `osu_latency` (8192 bytes) and `osu_bw` (1 MiB) for every process placement, with reference values per cluster |
| `config/ulhpc.py` | ReFrame configuration for Aion and Iris (Slurm, `srun`, Lmod, partition `batch`, QoS `normal`, programming environment `foss-2025a`) |

## How to reproduce

ReFrame and the modules are only available on **compute nodes**, so start an interactive job first.
The commands are the same on both clusters; only the `--system` value changes.

**On Aion** (`ssh -p 8022 <user>@access-aion.uni.lu`):

```bash
si -t 1:00:00                      # interactive job on a compute node
cd <project folder>
module load env/testing/2025a
module load devel/ReFrame/4.8.4-GCCcore-14.2.0
reframe -C config/ulhpc.py --system aion:batch -c tests/osu_existing_module.py -r --performance-report
```

**On Iris** (`ssh -p 8022 <user>@access-iris.uni.lu`): the same, with `--system iris:batch`.

Expected result:

- **Aion:** 10 tests run and pass.
- **Iris:** 6 tests run and pass; 4 are skipped (`same_l3` and `diff_numa_same_socket` do not exist on Iris).

ReFrame submits one Slurm job per test to the `batch` partition (whole nodes, `--exclusive`), so the
run takes from a few seconds to several minutes depending on the queue. Every result is also
appended to `perflogs/<cluster>/batch/`.

Useful options: `-l` lists the tests without running them, `--repeat 5` runs every test 5 times.

## What is tested

Two MPI processes are pinned to chosen CPUs with `srun --cpu-bind=verbose,map_cpu:A,B`.
The CPU pairs come from `numactl -H` and `lstopo` (module `system/hwloc`).

| Placement | Meaning | Aion CPUs | Iris CPUs |
|---|---|---|---|
| `same_l3` | Same NUMA node and same L3 cache | 0, 1 | skipped |
| `same_numa` | Same NUMA node, different L3 cache (Iris: same socket) | 0, 4 | 0, 2 |
| `diff_numa_same_socket` | Same socket, different NUMA nodes | 0, 16 | skipped |
| `diff_socket` | Same node, different sockets | 0, 64 | 0, 1 |
| `diff_node` | Two nodes, one process each | 0 on each node | 0 on each node |

Each test checks that (1) the benchmark printed a result for the message size, (2) both ranks ran
on the intended CPUs (read from the `--cpu-bind=verbose` output), and (3) the value is within the
tolerance of the cluster's reference.

## Reference values

Median of 6 ReFrame runs on 2026-12-10. A latency test fails if the value is more than 10% above
the reference; a bandwidth test fails if it is more than 10% below (Aion `same_numa` bandwidth: 15%,
because that test is noisier).

| Cluster | Placement | Latency (µs) | Bandwidth (MB/s) |
|---|---|---|---|
| Aion | same_l3 | 0.58 | 14,819 |
| Aion | same_numa | 2.25 | 11,720 |
| Aion | diff_numa_same_socket | 2.32 | 12,057 |
| Aion | diff_socket | 3.77 | 9,434 |
| Aion | diff_node | 4.08 | 12,329 |
| Iris | same_numa | 1.95 | 20,125 |
| Iris | diff_socket | 3.83 | 19,907 |
| Iris | diff_node | 4.35 | 12,116 |

## Cluster-specific settings (in `config/ulhpc.py`)

- **Iris: `PMIX_MCA_gds=hash`.** Without it, the prebuilt OpenMPI crashes in `MPI_Init` on Iris
  (`PMIX_ERR_FILE_OPEN_FAILURE` in `gds_shmem2`, then a segmentation fault). Aion does not need it.
- **Iris: `--constraint=skylake`.** The Iris batch partition mixes Broadwell and Skylake nodes;
  the references are for Skylake nodes.
- **Both: `--qos=normal`.** With the default QoS (`low`) jobs wait much longer in the queue.
- **Both: environment `foss-2025a`.** Loads `env/testing/2025a` and sets the GCC compilers; the tests
  only run on this environment, so each test runs once per cluster.
