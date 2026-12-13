"""
OSU latency / bandwidth regression tests -- AION
================================================

Purpose
-------
Detect performance changes of point-to-point MPI communication by measuring two OSU
micro-benchmarks between a pair of MPI ranks in different scenarios.

What is measured
---------------------------------------------
    osu_latency   8192-byte message   metric "latency"    [us]    lower  is better
    osu_bw        1 MiB message       metric "bandwidth"  [MB/s]  higher is better

A single message size per benchmark keeps the numbers comparable between runs
and clusters. Each OSU run uses 100 warm-up and 1000 timed iterations (-x 100 -i 1000).

Placements
-----------------------------------------------
    same_numa         both ranks on the same NUMA node (same socket)
    same_socket       same socket, different NUMA nodes
    different_socket  same node, different sockets
    different_node    one rank on each of two nodes (network path)

AION: 2 sockets x 4 NUMA nodes x 16 cores (AMD EPYC 7H12, no SMT).
Cores 0-15 = NUMA 0, 16-31 = NUMA 1, ..., 48-63 = NUMA 3 (socket 0);
64-127 = NUMA 4-7 (socket 1).

Binary source
-------------
Locally compiled binaries tested: build_osu_benchmark compiles
osu_latency.c and osu_bw.c from the src/ folder with mpicc, and the run tests
use the resulting binaries through a ReFrame fixture.

Reference values
----------------
See REFERENCES below. Reference values are specific to one cluster.
"""
import os
import glob
import reframe as rfm
import reframe.utility.sanity as sn


# ---------------------------------------------------------------------------
# 1. Topology-dependent CPU ids (AION).
# ---------------------------------------------------------------------------
# Defaults are the AION values.
CPU_SAME_NUMA = '0,1'       # two cores of the same NUMA node (NUMA 0)
CPU_SAME_SOCKET = '0,16'    # same socket, different NUMA nodes (NUMA 0 and 1)
CPU_DIFF_SOCKET = '0,64'    # different sockets (socket 0 and socket 1)


# ---------------------------------------------------------------------------
# 2. Build test (compile only)
# ---------------------------------------------------------------------------
class build_osu_benchmark(rfm.CompileOnlyRegressionTest):
    """Compile-only test: builds each OSU benchmark from src/ with mpicc.

    One build per source file (parameter `sourcefile`). It is used as a
    fixture by the run tests, so a failed build makes the dependent run tests
    fail instead of running a missing binary.
    """
    sourcesdir = 'src'
    build_system = 'SingleSource'
    sourcefile = parameter(['osu_latency.c', 'osu_bw.c'])
    valid_systems = ['*']
    valid_prog_environs = ['*']

    @run_before('compile')
    def configure_build(self):
        self.build_system.cc = 'mpicc'
        self.build_system.srcfile = self.sourcefile
        self.build_system.executable = self.sourcefile[:-2]   # "osu_latency"

        # The benchmarks call helper functions defined in osu_util*.c, so those files must be on the compile line.
        srcdir = os.path.join(self.prefix, self.sourcesdir)
        helpers = sorted(
            os.path.basename(f)
            for f in glob.glob(os.path.join(srcdir, 'osu_util*.c'))
            if 'pgas' not in f
        )
        self.build_system.cflags = ['-I.'] + helpers
        self.build_system.ldflags = ['-lm']

    @sanity_function
    def validate_build(self):
        return sn.assert_not_found(r'error', self.stderr)


# ---------------------------------------------------------------------------
# 3. Placements: how the two ranks are mapped / pinned by mpirun
# ---------------------------------------------------------------------------
def bind(cpus):
    """Pin rank 0 and rank 1 to the given comma-separated core list.

    `cpu-list:ordered` binds the ranks to the listed cores in the given order.
    """
    return ['--cpu-list', cpus, '--bind-to', 'cpu-list:ordered']


# placement name -> mpirun options
PLACEMENTS = {
    'same_numa':        bind(CPU_SAME_NUMA),
    'same_socket':      bind(CPU_SAME_SOCKET),
    'different_socket': bind(CPU_DIFF_SOCKET),
    # One rank per node. Each rank is bound to a core.
    'different_node':   ['--map-by', 'ppr:1:node', '--bind-to', 'core'],
}

# One message size per benchmark. `size` is the OSU row that is read, and is also passed to the benchmark with -m size:size so that only that size runs.
BENCHMARKS = {
    'osu_latency': {'size': 8192,    'metric': 'latency',   'unit': 'us'},
    'osu_bw':      {'size': 1048576, 'metric': 'bandwidth', 'unit': 'MB/s'},
}


# ---------------------------------------------------------------------------
# 4. Reference values for AION
#
# Key:   (benchmark, placement)
# Value: (reference, lower, upper)
#        lower / upper are relative fractions, as in ReFrame:
#          (ref, -0.1, None)  fails if value < 0.9 * ref   (bandwidth)
#          (ref, None,  0.1)  fails if value > 1.1 * ref   (latency)
#        None means an improvement never fails.
#
# Origin: mean of 5 serial runs on exclusive whole nodes;
# Tolerance: 10 %, the run-to-run spread was below this in all cases.
# Regenerate them after a change.
# ---------------------------------------------------------------------------
REFERENCES = {
    ('osu_bw', 'different_node'):        (12326.03, -0.1, None),
    ('osu_bw', 'different_socket'):      (8692.73,  -0.1, None),
    ('osu_bw', 'same_numa'):             (13758.36, -0.1, None),
    ('osu_bw', 'same_socket'):           (10881.46, -0.1, None),
    ('osu_latency', 'different_node'):   (3.92, None, 0.1),
    ('osu_latency', 'different_socket'): (3.74, None, 0.1),
    ('osu_latency', 'same_numa'):        (0.59, None, 0.1),
    ('osu_latency', 'same_socket'):      (2.28, None, 0.1),
}


# ---------------------------------------------------------------------------
# 5. Run tests
# ---------------------------------------------------------------------------
class osu_base(rfm.RunOnlyRegressionTest):
    """Base class: one benchmark, one message size, one placement.

    Subclasses provide the binary through bench() and binary(), which makes it
    possible to add other binary sources without touching this class.
    """
    placement = parameter(list(PLACEMENTS))
    valid_systems = ['*']
    valid_prog_environs = ['*']
    executable = 'mpirun'

    def bench(self):                 # benchmark name, e.g. "osu_bw"
        raise NotImplementedError

    def binary(self):                # path of the binary that mpirun launches
        raise NotImplementedError

    @run_after('init')
    def set_tags(self):
        # Select subsets with e.g.:  reframe -c <file> -t single_node -r
        kind = 'inter_node' if self.placement == 'different_node' \
            else 'single_node'
        self.tags = self.tags | {kind}

    @run_before('run')
    def prepare_run(self):
        # mpirun -np 2 <placement options> <binary> -m SIZE:SIZE -x 100 -i 1000
        # --report-bindings prints where each rank was pinned to stderr
        size = BENCHMARKS[self.bench()]['size']
        self.executable_opts = (
            ['-np', '2', '--report-bindings'] + PLACEMENTS[self.placement] +
            [self.binary(), '-m', f'{size}:{size}', '-x', '100', '-i', '1000']
        )

    @sanity_function
    def validate_test(self):
        # Only checks that the OSU row for the chosen size was printed.
        size = BENCHMARKS[self.bench()]['size']
        return sn.assert_found(rf'^{size}\s', self.stdout)

    @run_before('performance')
    def set_perf_vars(self):
        # Extract the value (second column of the OSU row for `size`) and attach the reference for this (benchmark, placement).
        info = BENCHMARKS[self.bench()]
        value = sn.extractsingle(rf"^{info['size']}\s+(\S+)",
                                 self.stdout, 1, float)
        self.perf_variables = {
            info['metric']: sn.make_performance_function(value, info['unit'])
        }
        ref, lower, upper = REFERENCES.get(
            (self.bench(), self.placement), (0, None, None))
        self.reference = {'*': {info['metric']: (ref, lower, upper,
                                                 info['unit'])}}


@rfm.simple_test
class osu_compiled_test(osu_base):
    """Binaries compiled from the sources in src/"""
    osu_binaries = fixture(build_osu_benchmark, scope='environment')

    def bench(self):
        return self.osu_binaries.sourcefile[:-2]       # strip ".c"

    def binary(self):
        return os.path.join(self.osu_binaries.stagedir, self.bench())
