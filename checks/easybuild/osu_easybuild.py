import os

import reframe as rfm
import reframe.utility.sanity as sn
from reframe.core.builtins import (
    fixture,
    parameter,
    performance_function,
    run_before,
    sanity_function,
)


class build_osu_easybuild(rfm.CompileOnlyRegressionTest):
    descr = 'Build OSU Micro-Benchmarks 7.5 with EasyBuild and foss/2025a'
    valid_systems = ['*']
    valid_prog_environs = ['+mpi']
    sourcesdir = 'src'
    modules = ['env/testing/2025a', 'tools/EasyBuild/5.4.1']
    build_system = 'EasyBuild'

    @run_before('compile')
    def configure_easybuild(self):
        self.build_system.easyconfigs = [
            'OSU-Micro-Benchmarks-7.5-foss-2025a.eb'
        ]
        self.build_system.options = ['--robot', '-f']


# Linux CPU IDs from the captures under topology/aion and topology/iris.
CPU_MAPS = {
    'aion': {'same_numa': '0,1', 'cross_numa_same_socket': '0,16',
             'cross_socket': '0,64', 'inter_node': '0'},
    'iris': {'same_numa': 'ppr:2:numa', 'cross_socket': 'ppr:1:package',
             'inter_node': 'ppr:1:node'},
}


class osu_easybuild_base(rfm.RunOnlyRegressionTest):
    valid_systems = ['*']
    valid_prog_environs = ['+mpi']
    num_tasks = 2
    placement = parameter(['same_numa', 'cross_numa_same_socket',
                           'cross_socket', 'inter_node'])
    exclusive_access = True
    osu_build = fixture(build_osu_easybuild, scope='environment')

    @run_before('run')
    def load_easybuild_module(self):
        generated_modules_path = os.path.join(
            self.osu_build.stagedir,
            'easybuild',
            'modules',
            'all',
        )
        self.modules = [
            {'name': 'env/testing/2025a', 'collection': False},
            {'name': 'toolchain/foss/2025a', 'collection': False},
            {
                'name': 'perf/OSU-Micro-Benchmarks/7.5-foss-2025a',
                'collection': False,
                'path': generated_modules_path,
            },
        ]

    @run_before('run')
    def bind_ranks(self):
        system = self.current_system.name
        cpu_map = CPU_MAPS[system].get(self.placement)
        self.skip_if(cpu_map is None, f'{self.placement} unavailable on {system}')
        nodes = 2 if self.placement == 'inter_node' else 1
        self.num_tasks_per_node = 2 // nodes
        if system == 'iris':
            # Direct srun/PMIx launches fail on Iris. Start one mpirun in
            # the Slurm step and let OpenMPI launch the two benchmark ranks.
            self.num_tasks = 1
            self.num_tasks_per_node = 1
            self.num_cpus_per_task = 28
            self.job.launcher.options += [
                f'--nodes={nodes}', '--ntasks=1', '--cpu-bind=none',
            ]
            placement = cpu_map
            self.executable = 'mpirun'
            self.executable_opts = [
                '-np', '2', '--oversubscribe', '--map-by', placement,
                '--bind-to', 'core', '--report-bindings', '--',
                self.benchmark_executable, *self.executable_opts,
            ]
            return

        # Reserve the entire step CPU set so Slurm permits the explicit map.
        # Each MPI rank still binds to just one CPU.
        cores = {'aion': 128, 'iris': 28}[system]
        self.num_cpus_per_task = cores // self.num_tasks_per_node
        self.job.launcher.options += [
            f'--nodes={nodes}', '--ntasks=2',
            f'--ntasks-per-node={self.num_tasks_per_node}',
            f'--cpu-bind=verbose,map_cpu:{cpu_map}',
        ]

    @sanity_function
    def validate_output(self):
        return sn.assert_gt(self.measurement(), 0)

    def measurement(self):
        pattern = rf'^\s*{self.size}\s+([0-9]+(?:\.[0-9]+)?)\s*$'
        return sn.extractsingle(pattern, self.stdout, 1, float)


@rfm.simple_test
class osu_easybuild_latency(osu_easybuild_base):
    descr = 'OSU latency, two ranks, 8192-byte messages'
    executable = 'osu_latency'
    benchmark_executable = 'osu_latency'
    size = 8192
    executable_opts = [f'-m {size}:{size}']

    @performance_function('us')
    def latency(self):
        return self.measurement()


@rfm.simple_test
class osu_easybuild_bandwidth(osu_easybuild_base):
    descr = 'OSU bandwidth, two ranks, 1 MiB messages'
    executable = 'osu_bw'
    benchmark_executable = 'osu_bw'
    size = 1048576
    executable_opts = [f'-m {size}:{size}']

    @performance_function('MB/s')
    def bandwidth(self):
        return self.measurement()
