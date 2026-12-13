# Regression tests and reference values (AION, IRIS)

## 1. Summary

`osu_latency` and `osu_bw` are run between two MPI ranks placed at increasing
distance: same NUMA node, same socket on another NUMA node (AION only),
different sockets, different nodes. Each test gives one number. The mean of
five serial runs on exclusive nodes is the reference, and a test fails if
latency rises or bandwidth drops by more than 10 %. Reproduction steps are in
[`README.md`](README.md).


## 3. Test selection

| Required situation | Test | AION | IRIS |
|---|---|---|---|
| Same NUMA node | `same_numa` | cores 0, 1 | cores 0, 1 |
| Same socket, different NUMA nodes | `same_socket` | cores 0, 16 | N/A |
| Different sockets | `different_socket` | cores 0, 64 | cores 0, 14 |
| Different nodes | `different_node` | one rank per node | one rank per node |

* **One value per test:** latency at 8192 B and bandwidth at 1 MiB, with 100
  warm-up and 1000 timed iterations, so every number is directly comparable.
* **Forced placement:** ranks are pinned with `--cpu-list` (hwloc *logical*
  core indices, which differ from OS ids on IRIS) and checked with
  `--report-bindings`. On IRIS the pair `0,1` stays on socket 0; `0,14` crosses
  sockets.
* **Conditions:** exclusive whole nodes and serial execution, to avoid
  interference.
* **Binary source:** locally compiled binaries from `src/`.

## 4. Reference values

Five serial runs per cluster; the run-to-run spread was below the 10 % floor
everywhere, so all tolerances are 10 %. Only the harmful direction fails.

| Cluster | Placement | Latency [µs] | Fails above | Bandwidth [MB/s] | Fails below |
|---|---|---|---|---|---|
| AION | same_numa | 0.59 | 0.649 | 13 758 | 12 383 |
| AION | same_socket | 2.28 | 2.508 | 10 881 | 9 793 |
| AION | different_socket | 3.74 | 4.114 | 8 693 | 7 823 |
| AION | different_node | 3.92 | 4.312 | 12 326 | 11 093 |
| IRIS | same_numa | 1.73 | 1.903 | 14 474 | 13 027 |
| IRIS | different_socket | 3.63 | 3.993 | 14 496 | 13 046 |
| IRIS | different_node | 4.20 | 4.620 | 12 039 | 10 835 |


The AION values agree with the typical figures of the task (about 2.3 µs
intra-node, 3.9 µs inter-node, about 12 000 MB/s).

## 5. Interpretation

* **AION:** latency grows with distance (0.59, 2.28, 3.74, 3.92 µs), and
  crossing sockets costs almost as much as the network. Intra-node bandwidth
  falls with distance, and cross-socket bandwidth (8 693 MB/s) is below
  inter-node (12 326 MB/s), so the inter-socket path is the slowest route for
  1 MiB messages.
* **IRIS:** latency also grows (1.73, 3.63, 4.20 µs), but same-NUMA and
  cross-socket bandwidth are equal within 0.2 % (about 14 480 MB/s), so only
  latency separates those two placements. Inter-node bandwidth is about the
  same as on AION.

## 6. Why the values should stay stable

**Controlled factors:** exclusive nodes and serial execution (no interference),
verified pinning (same data path every run), fixed message size, warm-up and
iteration count, and the same binaries and `mpirun` options.

**Observed:** all five-run series stayed within the 10 % floor, and an earlier
single AION run, taken before the references existed, was within 0.3 % of the
reference means for all eight tests.


| Change | Typically affects |
|---|---|
| MPI / UCX update or rebuild with new flags (transport, eager/rendezvous thresholds, shared memory) | all tests |
| NIC driver / OFED update, NIC or switch firmware | different node |
| Kernel, microcode, BIOS (NUMA-per-socket, SMT, frequency governor, mitigations) | intra-node tests |
| Different node generation or a degraded node | that node's tests |

