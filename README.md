# ReFrame OSU Micro-Benchmarks for ULHPC

This repository contains ReFrame-based approaches for building and running OSU Micro-Benchmarks 7.5 on the ULHPC Aion and Iris clusters. The tests measure two-rank MPI latency and bandwidth at different CPU and node placements.

## Repository contents

| Directory | Purpose | How it obtains OSU |
|---|---|---|
| [`easybuild_compilation/`](easybuild_compilation/README.md) | Build OSU with EasyBuild and run placement checks through ReFrame | EasyBuild recipe/environment |
| [`existing_module_compilation/`](existing_module_compilation/osu-case3/README.md) | Run OSU 7.5 from an already installed module | No compilation; prebuilt module |
| [`local_compilation/`](local_compilation/README.md) | Compile the OSU source locally and run cluster-specific ReFrame checks | Local source compilation |
