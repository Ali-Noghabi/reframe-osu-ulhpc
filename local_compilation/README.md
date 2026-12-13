# OSU latency / bandwidth regression tests (AION and IRIS)

ReFrame tests that measure point-to-point MPI **latency** and **bandwidth**
between two ranks placed at different distances inside a node, and between two
nodes. Their purpose is regression detection: a test fails when a value moves
more than 10 % from the stored reference (for example
after a driver or firmware update, or an MPI/UCX rebuild).

The analysis, figures and the justification of the reference values are in
[`REPORT.md`](REPORT.md).

## Contents

| File | Purpose |
|---|---|
| `test_AION.py` | ReFrame tests |
| `test_IRIS.py` | ReFrame tests |
| `references_creator.py`, | Extraction of reference values |
| `REPORT.md`,  | Performance analysis report |
| `figures/`, | Result graphs |
| `src/` | OSU C sources |

Folder layout:

```
.
├── test_AION.py  test_IRIS.py references_creator.py report.md README.md(this document)
├── figures/
    └── (graphs)
└── src/
    ├── osu_latency.c  osu_bw.c (main tests)
    └── (helper files)
```

## What is tested

| Placement | AION | IRIS | Pinning (`--cpu-list`, logical cores) |
|---|---|---|---|
| `same_numa` | yes | yes | AION `0,1`, IRIS `0,1` |
| `same_socket` | yes | no (1 NUMA node per socket) | AION `0,16` |
| `different_socket` | yes | yes | AION `0,64`, IRIS `0,14` |
| `different_node` | yes | yes | one rank per node, `--bind-to core` |

Each placement runs `osu_latency` (8192 B) and `osu_bw` (1 MiB), so AION has
8 run tests and IRIS has 6, plus 2 compile tests each.

## Reproduction

All commands are run from the folder that contains the test files, **inside a
2-node whole-node allocation**.

### 1. Environment

```bash
module load ReFrame          
module load toolchain/foss2023b
```

### 3. Allocation (the most common source of wrong results)

| Cluster | Command |
|---|---|
| AION | `salloc -p --interactive --qos debug -N 2 --exclusive |
| IRIS | `salloc -p --interactive --qos debug -N 2 --exclusive |

### 4. List the tests

```bash
reframe -c test_AION.py -l      # 10 checks: 2 builds + 8 run tests
reframe -c test_IRIS.py -l      #  8 checks: 2 builds + 6 run tests
```

### 5. Testing

```bash
reframe -c test_AION.py -r --exec-policy=serial
reframe -c test_IRIS.py -r --exec-policy=serial
```

Each `P:` line shows the measured value and the stored reference, for example
`P: latency: 4.11 us (r:2.28, l:None, u:0.1)`. A test fails in the
`performance` phase when:

* latency is more than 10 % **above** its reference, or
* bandwidth is more than 10 % **below** its reference.

