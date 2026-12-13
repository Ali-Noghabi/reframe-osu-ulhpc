site_configuration = {
    'systems': [
        {
            'name': 'aion',
            'descr': 'ULHPC Aion CPU nodes',
            'hostnames': [r'.*aion.*'],
            'modules_system': 'lmod',
            'partitions': [
                {
                    'name': 'allocation',
                    'descr': 'Run srun steps inside an existing Slurm job',
                    'scheduler': 'local',
                    'launcher': 'srun',
                    'environs': ['mpi2025a'],
                },
                {
                    'name': 'batch',
                    'descr': 'Aion CPU batch partition',
                    'scheduler': 'slurm',
                    'launcher': 'srun',
                    'access': ['--partition=batch', '--qos=normal'],
                    'environs': ['mpi2025a'],
                }
            ],
        },
        {
            'name': 'iris',
            'descr': 'ULHPC Iris regular Skylake CPU nodes',
            'hostnames': [r'.*iris.*'],
            'modules_system': 'lmod',
            'partitions': [
                {
                    'name': 'allocation',
                    'descr': 'Run srun steps inside an existing Slurm job',
                    'scheduler': 'local',
                    'launcher': 'srun',
                    'environs': ['mpi2025a'],
                },
                {
                    'name': 'interactive',
                    'descr': 'Iris regular Skylake CPU partition',
                    'scheduler': 'slurm',
                    'launcher': 'srun',
                    'access': [
                        '--partition=interactive',
                        '--qos=debug',
                        '--constraint=skylake&batch',
                    ],
                    'environs': ['mpi2025a'],
                }
            ],
        },
    ],
    'environments': [
        {
            'name': 'mpi2025a',
            'features': ['mpi'],
        }
    ],
    'general': [
        {
            'report_file': 'report/run-report-{sessionid}.json',
        }
    ],
    'logging': [
        {
            'handlers': [
                {
                    'type': 'file',
                    'name': 'report/reframe.log',
                    'level': 'info',
                    'format': '[%(asctime)s] %(levelname)s: %(message)s',
                    'datefmt': '%FT%T',
                    'append': False,
                }
            ],
            'handlers_perflog': [
                {
                    'type': 'filelog',
                    'prefix': '%(check_system)s/%(check_partition)s',
                    'level': 'info',
                    'format': '%(asctime)s|reframe %(version)s|%(check_info)s',
                    'datefmt': '%FT%T',
                    'append': True,
                }
            ],
        }
    ],
}
