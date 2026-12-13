# OSU MPI benchmarks on ULHPC

This project uses ReFrame to build OSU Micro-Benchmarks 7.5 with EasyBuild
and measure two-rank MPI latency and bandwidth on Aion and Iris. The assigned
EasyBuild checks use `env/testing/2025a`, `foss/2025a`, and EasyBuild 5.4.1.

## Run the EasyBuild checks

From the project checkout on an Aion or Iris login node:

```bash
job=$(scripts/submit.sh 2 3)
echo "Submitted $job"
squeue -j "$job"
```

The arguments select the number of nodes and the repeat count. Two nodes
include inter-node tests. A one-node smoke run is `scripts/submit.sh 1 1`.
Slurm requests exclusive CPU nodes in the interactive partition with debug
QoS. The script selects the EPYC nodes on Aion and regular Skylake nodes on
Iris. It loads ReFrame 4.8.4 from the 2025a environment, builds OSU 7.5, and
runs the placement tests serially.

## Iris launch detail

The 2025a Iris OpenMPI build fails during initialization when the benchmark
ranks are launched directly by `srun`. The Iris checks therefore start one
`mpirun` inside the Slurm step. OpenMPI maps ranks within a NUMA domain,
across sockets, or one per node. Aion continues to launch the ranks directly
with `srun`.

## Results

| Cluster and run | Placement | Latency, 8 KiB (µs) | Bandwidth, 1 MiB (MB/s) |
|---|---|---:|---:|
| Aion 16685051 | Same NUMA | 0.57 | 14,951.06 |
| Aion 16685051 | Different NUMA domains, same socket | 2.33 | 13,619.84 |
| Aion 16685051 | Different sockets | 3.76 | 9,948.55 |
| Aion 16685051 | Different nodes | 4.34 | 12,326.10 |
| Iris 6525931 | Same NUMA | 2.17 | 20,148.00 |
| Iris 6525931 | Different sockets | 3.99 | 19,623.99 |
| Iris 6525931 | Different nodes | 4.43 | 12,115.46 |

The Iris node has one NUMA domain per socket, so it has no separate
same-socket, cross-NUMA test. Each listed result is the mean of three
measurements from one allocation.

### Presentation charts

[Latency](results/comparison/latency.png) ·
[Bandwidth](results/comparison/bandwidth.png) ·
[Measurement report](docs/measurements.md)

![Aion and Iris latency comparison](results/comparison/latency.png)

![Aion and Iris bandwidth comparison](results/comparison/bandwidth.png)

Per-cluster raw samples and summaries are available in `results/aion/` and
`results/iris/`. 
