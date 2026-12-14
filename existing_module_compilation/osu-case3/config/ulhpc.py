# config/ulhpc.py
#
# ReFrame (4.x) configuration for the ULHPC clusters Aion and Iris.
#
# Usage, from the repository root on a compute node (after `si`):
#   module load env/testing/2025a
#   module load devel/ReFrame/4.8.4-GCCcore-14.2.0
#   reframe -C config/ulhpc.py --system aion:batch -c tests/osu_existing_module.py -r
#   reframe -C config/ulhpc.py --system iris:batch -c tests/osu_existing_module.py -r

site_configuration = {
  'systems': [
    {
      'name': 'aion',
      'descr': 'Aion compute nodes (AMD EPYC, 2 x 64 cores)',
      'hostnames': [r'aion-[0-9]{4}'],
      'modules_system': 'lmod',
      'partitions': [
        {
          'name': 'batch',
          'descr': 'Aion regular compute nodes',
          'scheduler': 'slurm',
          'launcher': 'srun',
          'access': [
            '--partition=batch',
            '--qos=normal',     # default QoS 'low' waits much longer in the queue
          ],
          'max_jobs': 8,
          'environs': [
            'foss-2025a',
          ],
        },
      ]
    },
    {
      'name': 'iris',
      'descr': 'Iris compute nodes (Intel Skylake, 2 x 14 cores)',
      'hostnames': [r'iris-[0-9]{3}'],
      'modules_system': 'lmod',
      'partitions': [
        {
          'name': 'batch',
          'descr': 'Iris regular CPU nodes, Skylake only',
          'scheduler': 'slurm',
          'launcher': 'srun',
          'access': [
            '--partition=batch',
            '--qos=normal',
            # Iris batch mixes Broadwell (iris-057..108) and Skylake
            # (iris-109..168) nodes: always use Skylake, so that the
            # reference values refer to one processor type.
            '--constraint=skylake',
          ],
          'max_jobs': 8,
          'environs': [
            'foss-2025a',
          ],
          # Workaround: with the 2025a OpenMPI, MPI_Init crashes on Iris
          # (PMIx gds_shmem2 PMIX_ERR_FILE_OPEN_FAILURE + segfault).
          # The simple 'hash' data store avoids it. Not needed on Aion.
          'env_vars': [['PMIX_MCA_gds', 'hash']],
        },
      ]
    },
    {
      # Login nodes (access1, access2 on both clusters): no modules there,
      # only useful for quick local checks such as `reframe -l`.
      'name': 'ulhpc_login',
      'descr': 'ULHPC login node',
      'hostnames': [r'access[0-9]+'],
      'modules_system': 'nomod',
      'partitions': [
        {
          'name': 'default',
          'scheduler': 'local',
          'launcher': 'local',
          'environs': [
            'system-gcc',
          ],
        },
      ]
    },
  ],
  'environments': [
    {
      # Toolchain of the project: GCC + OpenMPI from env/testing/2025a.
      # Case 3 only runs the prebuilt OSU module; cases 1 and 2 compile with it.
      'name': 'foss-2025a',
      'modules': [
        'env/testing/2025a',
      ],
      'cc': 'gcc',
      'cxx': 'g++',
      'ftn': 'gfortran',
      'target_systems': [
        'aion',
        'iris',
      ]
    },
    {
      'name': 'system-gcc',
      'cc': 'gcc',
      'cxx': 'g++',
      'ftn': 'gfortran',
      'target_systems': [
        'ulhpc_login',
      ]
    },
  ]
}
