# Aion and Iris measurements

Each value below is the mean of three OSU Micro-Benchmarks 7.5 measurements
from one allocation per cluster. OSU was built through EasyBuild with
`foss/2025a`. Both clusters used OpenMPI 5.0.7 and GCC 14.2.0.

| Cluster and run | Placement | Latency, 8 KiB (µs) | Bandwidth, 1 MiB (MB/s) |
|---|---|---:|---:|
| Aion, 16685051 | Same NUMA domain | 0.57 | 14,951.06 |
| Aion, 16685051 | Different NUMA domains, same socket | 2.33 | 13,619.84 |
| Aion, 16685051 | Different sockets | 3.76 | 9,948.55 |
| Aion, 16685051 | Different nodes | 4.34 | 12,326.10 |
| Iris, 6525931 | Same NUMA domain | 2.17 | 20,148.00 |
| Iris, 6525931 | Different sockets | 3.99 | 19,623.99 |
| Iris, 6525931 | Different nodes | 4.43 | 12,115.46 |

Iris has one NUMA domain per socket, so a separate same-socket,
cross-NUMA case is not available on the captured nodes. All three ReFrame
runs passed. Binding output was checked for every Iris sample. Same-NUMA
ranks were on package 0 and NUMA 0. Cross-socket ranks were on packages 0
and 1. Inter-node ranks were on separate hosts.

## Latency

![Aion and Iris latency at 8192 bytes](../results/comparison/latency.png)

On each cluster, latency increased when the ranks moved to a different
socket and again when they moved to another node. Iris measured 2.17 µs
within a NUMA domain and 3.99 µs across sockets. Its inter-node result was
4.43 µs. Aion measured 0.57, 3.76 and 4.34 µs for those placements.

## Bandwidth

![Aion and Iris bandwidth at 1 MiB](../results/comparison/bandwidth.png)

Iris measured about 20,148 MB/s within a NUMA domain and 19,624 MB/s across
sockets. Aion measured 14,951 and 9,949 MB/s in those placements. Inter-node
bandwidth was similar, at about 12,326 MB/s on Aion and 12,115 MB/s on Iris.

The within-node numbers differ across processor generations, memory systems
and MPI configurations. These two allocations do not isolate which factor
caused each difference. The bandwidth rankings also show why latency and
large-message throughput should be discussed separately.

## Methods and limits

Aion used `srun` to start the two MPI ranks. On Iris, direct `srun` caused
OpenMPI/PMIx startup failures. The passing Iris tests start one `mpirun`
process inside an `srun` step. OpenMPI maps ranks by NUMA domain, socket or
node. The rank binding reports and host names were checked against the
captured topologies. The earlier Iris result from job 6525802 used an
incorrect cross-socket mapping and is excluded. The corrected result is job
6525931.

The charts show means and the observed minimum-to-maximum range from three
repeats in one allocation. They are initial references, not estimates of
long-term cluster variation. Repeat on several node pairs before setting
regression thresholds. The ReFrame checks currently require successful OSU
output and a positive measurement, without a performance threshold.

Raw values are in [Aion samples](../results/aion/samples.csv) and
[Iris samples](../results/iris/samples.csv). Cluster summaries are in
[Aion CSV](../results/aion/summary.csv) and
[Iris CSV](../results/iris/summary.csv).
