# osu_existing_module.py
#
# ReFrame regression tests for the OSU Micro-Benchmarks 7.5 on the ULHPC
# clusters Aion and Iris.
# Binary source = case 3, "existing module": the prebuilt OSU binaries of the
# ULHPC software set (environment env/testing/2025a). Nothing is compiled.
#
# Tests:  osu_latency at 8192 bytes, osu_bw at 1 MiB (1048576 bytes),
#         each for every placement of the 2 MPI processes that exists on the
#         cluster:
#   same_l3                -> same NUMA node AND same L3 cache (Aion only)
#   same_numa              -> same NUMA node, different L3 cache
#                             (on Iris: same socket, which is also same L3)
#   diff_numa_same_socket  -> same socket, different NUMA nodes (Aion only)
#   diff_socket            -> same node, different sockets
#   diff_node              -> two different compute nodes (InfiniBand)
# Placements that do not exist on a cluster are SKIPPED with a reason.
#
# Each test checks that:
#   1. the benchmark printed a result for the message size under test,
#   2. both MPI ranks were pinned to the intended CPUs (from srun's
#      --cpu-bind=verbose output),
#   3. the result is within the tolerance of the cluster's reference value.
#
# Run from the repository root on a compute node (see README):
#   module load env/testing/2025a
#   module load devel/ReFrame/4.8.4-GCCcore-14.2.0
#   reframe -C config/ulhpc.py --system aion:batch -c tests/osu_existing_module.py -r --performance-report
#   reframe -C config/ulhpc.py --system iris:batch -c tests/osu_existing_module.py -r --performance-report

import reframe as rfm
import reframe.utility.sanity as sn
from reframe.core.builtins import (parameter, variable, run_after, run_before,
                                   sanity_function, performance_function)

# Prebuilt module (found with `module spider OSU-Micro-Benchmarks`)
OSU_MODULE = 'perf/OSU-Micro-Benchmarks/7.5-gompi-2025a'

# CPU (OS index) of rank 0 and rank 1 for each single-node placement.
# Read from `numactl -H` and `lstopo` (module system/hwloc) on a whole node.
CPU_PAIRS = {
    # Aion (AMD EPYC, checked on aion-0268):
    #   2 sockets x 64 cores, 4 NUMA nodes per socket (16 cores each),
    #   one 16 MB L3 cache per 4 cores (a "CCX": CPUs 0-3, 4-7, ...).
    #   CPUs numbered in blocks: socket 0 = CPUs 0-63, socket 1 = CPUs 64-127.
    'aion': {
        'same_l3':               (0, 1),
        'same_numa':             (0, 4),
        'diff_numa_same_socket': (0, 16),
        'diff_socket':           (0, 64),
    },
    # Iris (Intel Skylake, checked on iris-155):
    #   2 sockets x 14 cores, 1 NUMA node per socket, one 19 MB L3 per socket.
    #   CPUs INTERLEAVED: socket 0 = even CPUs (0,2,...,26),
    #   socket 1 = odd CPUs (1,3,...,27).
    #   same_l3 == same_numa here, and there is no "different NUMA, same socket".
    'iris': {
        'same_numa':             (0, 2),
        'diff_socket':           (0, 1),
    },
}

# Reference values: (value, lower_tolerance, upper_tolerance, unit)
# Value = MEDIAN of 6 ReFrame runs (2026-12-10), each run on a freshly
# allocated node or node pair. The median is used so that one odd run does
# not shift the reference.
#
# Latency: the test fails if latency is more than 10% HIGHER than the reference.
# (Lower latency is an improvement, not a regression.)
LATENCY_REFS = {
    'aion': {
        'same_l3':               (0.58, None, 0.10, 'us'),
        'same_numa':             (2.25, None, 0.10, 'us'),
        'diff_numa_same_socket': (2.32, None, 0.10, 'us'),
        'diff_socket':           (3.77, None, 0.10, 'us'),
        # diff_node: two groups of values (~3.88 and ~4.27 us), probably by
        # the number of network switches between the two nodes allocated;
        # 4.08 + 10% = 4.49 us covers both groups.
        'diff_node':             (4.08, None, 0.10, 'us'),
    },
    # Iris (Skylake nodes only): all runs within ~2% of the median.
    'iris': {
        'same_numa':             (1.95, None, 0.10, 'us'),
        'diff_socket':           (3.83, None, 0.10, 'us'),
        'diff_node':             (4.35, None, 0.10, 'us'),
    },
}

# Bandwidth: the test fails if bandwidth is more than 10% LOWER than the reference.
BANDWIDTH_REFS = {
    'aion': {
        'same_l3':               (14819, -0.10, None, 'MB/s'),
        # same_numa is noisier than the others (16 runs: dips of 4-11%, one
        # +16% spike); -10% gave 1 false alarm in 16 runs -> widened to -15%.
        'same_numa':             (11720, -0.15, None, 'MB/s'),
        'diff_numa_same_socket': (12057, -0.10, None, 'MB/s'),
        'diff_socket':           (9434,  -0.10, None, 'MB/s'),
        'diff_node':             (12329, -0.10, None, 'MB/s'),
    },
    # Iris (Skylake nodes only): all runs within ~4% of the median.
    'iris': {
        'same_numa':             (20125, -0.10, None, 'MB/s'),
        'diff_socket':           (19907, -0.10, None, 'MB/s'),
        'diff_node':             (12116, -0.10, None, 'MB/s'),
    },
}

# One line per rank printed by `srun --cpu-bind=verbose,map_cpu:...`, e.g.
#   cpu-bind=MAP  - aion-0027, task  1  1 [2481833]: mask 0x10 set
# group 1 = global rank, group 2 = CPU mask (bit N set = CPU N)
CPU_BIND_LINE = (r'cpu-bind=MAP\s+-\s+\S+,\s+task\s+(\d+)\s+\d+\s+'
                 r'\[\d+\]:\s+mask\s+(0x[0-9a-fA-F]+)\s+set')


class OSUExistingModuleBase(rfm.RunOnlyRegressionTest):
    '''Common part: modules, process placement, pinning and sanity checks.'''

    # Must match the system:partition and environment names in config/ulhpc.py
    valid_systems = ['aion:batch', 'iris:batch']
    valid_prog_environs = ['foss-2025a']

    placement = parameter(['same_l3', 'same_numa', 'diff_numa_same_socket',
                           'diff_socket', 'diff_node'])
    msg_size = variable(int)

    # env/testing/2025a is loaded by the foss-2025a environment (config/ulhpc.py)
    modules = [OSU_MODULE]
    # Each test takes ~10 s; a short limit lets Slurm backfill the job into gaps
    time_limit = '3m'
    tags = {'osu', 'existing_module'}

    @run_after('setup')
    def configure_placement(self):
        cluster = self.current_system.name
        self.num_tasks = 2
        # Whole nodes, so that no other job disturbs the measurement
        self.job.options = ['--exclusive']

        if self.placement == 'diff_node':
            self.num_tasks_per_node = 1      # 1 process per node -> 2 nodes
            self.cpu_map = '0,0'             # CPU 0 on each node
        else:
            pairs = CPU_PAIRS.get(cluster, {})
            self.skip_if(self.placement not in pairs,
                         f'placement {self.placement!r} does not exist on {cluster}')
            self.num_tasks_per_node = 2      # both processes on one node
            a, b = pairs[self.placement]
            self.cpu_map = f'{a},{b}'

        # Record which modules and binary were used and where the job ran
        self.prerun_cmds = ['module list 2>&1', f'which {self.executable}',
                            'srun --ntasks-per-node=1 hostname']

    @run_before('run')
    def pin_processes(self):
        # Slurm pins rank 0 to the first CPU of the map and rank 1 to the second;
        # 'verbose' prints each rank's CPU mask, which the sanity check verifies.
        self.job.launcher.options = [f'--cpu-bind=verbose,map_cpu:{self.cpu_map}']
        # Run only the message size under test
        self.executable_opts = ['-m', f'{self.msg_size}:{self.msg_size}']

    @sanity_function
    def validate_output(self):
        # 1. The benchmark printed a result line for the message size
        checks = [sn.assert_found(rf'(?m)^{self.msg_size}\s+\S+', self.stdout,
                                  msg='no result line for the message size')]

        # 2. Each rank was pinned to exactly the intended CPU
        masks = {}
        for out in (self.stdout, self.stderr):
            for rank, mask in sn.evaluate(sn.extractall(CPU_BIND_LINE, out, [1, 2])):
                masks[int(rank)] = int(mask, 16)
        for rank, cpu in enumerate(int(c) for c in self.cpu_map.split(',')):
            checks.append(sn.assert_eq(
                masks.get(rank), 1 << cpu,
                msg=f'rank {rank} not pinned to CPU {cpu} (found mask: {{0}})'))
        return sn.all(checks)

    def _set_reference(self, table):
        ref = table.get(self.current_system.name, {}).get(self.placement)
        if ref is not None:
            self.reference = {'*': {self.perf_name: ref}}


@rfm.simple_test
class OSULatencyExistingModule(OSUExistingModuleBase):
    descr = 'OSU latency, 8192 bytes, prebuilt module'
    executable = 'osu_latency'
    msg_size = 8192
    perf_name = 'latency'

    @run_after('setup')
    def set_refs(self):
        self._set_reference(LATENCY_REFS)

    @performance_function('us')
    def latency(self):
        return sn.extractsingle(rf'(?m)^{self.msg_size}\s+(\S+)',
                                self.stdout, 1, float)


@rfm.simple_test
class OSUBandwidthExistingModule(OSUExistingModuleBase):
    descr = 'OSU bandwidth, 1 MiB, prebuilt module'
    executable = 'osu_bw'
    msg_size = 1048576
    perf_name = 'bandwidth'

    @run_after('setup')
    def set_refs(self):
        self._set_reference(BANDWIDTH_REFS)

    @performance_function('MB/s')
    def bandwidth(self):
        return sn.extractsingle(rf'(?m)^{self.msg_size}\s+(\S+)',
                                self.stdout, 1, float)
