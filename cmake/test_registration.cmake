enable_testing()

add_test(NAME TST-P0-001 COMMAND blitzar_lifecycle_test)
add_test(
    NAME TST-P2-006
    COMMAND blitzar_config_test
        tests/fixtures/FixtureSimulation.ini
)
set_tests_properties(
    TST-P2-006
    PROPERTIES WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
)
add_test(
    NAME TST-P2-007
    COMMAND blitzar_cli --config tests/fixtures/FixtureRun.ini
)
set_tests_properties(
    TST-P2-007
    PROPERTIES WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
)
add_test(NAME TST-P2-008 COMMAND blitzar_config_run_test)
add_test(NAME TST-P0-002 COMMAND blitzar_c_api_test)
add_test(NAME TST-P0-003 COMMAND blitzar_contract_test)
add_test(NAME TST-P6-001 COMMAND blitzar_snapshot_contract_test)
add_test(NAME TST-P6-002 COMMAND blitzar_snapshot_io_test)
add_test(NAME TST-P6-013 COMMAND blitzar_snapshot_delta_test)
add_test(NAME TST-P9-001 COMMAND blitzar_snapshot_v2_test roundtrip)
add_test(NAME TST-P9-002 COMMAND blitzar_snapshot_v2_test parity)
add_test(NAME TST-P9-003 COMMAND blitzar_snapshot_v2_test repartition)
add_test(NAME TST-P9-004 COMMAND blitzar_snapshot_v2_test identity)
add_test(NAME TST-P9-005 COMMAND blitzar_snapshot_v2_test reject)
add_test(NAME TST-P6-012 COMMAND blitzar_hdf5_test)
add_test(NAME TST-P6-003 COMMAND blitzar_metadata_io_test)
add_test(NAME TST-P6-004 COMMAND blitzar_cli_output_test)
add_test(NAME TST-P6-014 COMMAND blitzar_cli_hdf5_test)
add_test(NAME TST-P6-015 COMMAND blitzar_reproducibility_test)
add_test(NAME TST-P6-006 COMMAND blitzar_cli_summary_test)
add_test(NAME TST-P6-008 COMMAND blitzar_cli_restart_test)
if(BLITZAR_BUILD_CLI)
    add_test(
        NAME TST-P6-009
        COMMAND blitzar_cli_process_restart_test $<TARGET_FILE:blitzar_cli>
    )
    add_test(
        NAME TST-P6-010
        COMMAND blitzar_cli_postprocess_test $<TARGET_FILE:blitzar_cli>
    )
    add_test(
        NAME TST-P6-007
        COMMAND cmake
            -DBLITZAR_CLI=$<TARGET_FILE:blitzar_cli>
            -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/apps/blitzar/CliUsageTest.cmake
    )
endif()
add_test(NAME TST-P0-004 COMMAND blitzar_bounded_contract_test)
add_test(NAME TST-P0-005 COMMAND blitzar_abi_test)
add_test(NAME TST-P0-006 COMMAND blitzar_capability_test)
add_test(NAME TST-P1-001 COMMAND blitzar_dynamics_test)
add_test(NAME TST-P1-010 COMMAND blitzar_comoving_background_test)
add_test(NAME TST-P1-011 COMMAND blitzar_comoving_leapfrog_test)
add_test(NAME TST-P10-001 COMMAND blitzar_neighbor_index_test)
add_test(NAME TST-P10-002 COMMAND blitzar_sph_density_test)
add_test(NAME TST-P1-003 COMMAND blitzar_allocation_test)
add_test(
    NAME TST-P1-004
    COMMAND blitzar_scaling_test
        --particles 32
        --warmup 1
        --steps 3
        --seed 424242
        --distribution box-pair-v1
        --solver barnes-hut
        --tolerance 0.05
        --oracle
)
add_test(NAME TST-P1-005 COMMAND blitzar_layout_test)
add_test(NAME TST-P1-006 COMMAND blitzar_reduction_test)
add_test(NAME TST-P1-007 COMMAND blitzar_neighborhood_test)
add_test(NAME TST-P1-008 COMMAND blitzar_block_time_test)
add_test(NAME TST-P1-009 COMMAND blitzar_bvh_test)
add_test(NAME TST-P3-001 COMMAND blitzar_hierarchy_test)
add_test(NAME TST-P3-008 COMMAND blitzar_octree_resource_test)
add_test(NAME TST-P3-009 COMMAND blitzar_octree_view_test)
add_test(NAME TST-P3-010 COMMAND blitzar_periodic_domain_test)
add_test(NAME TST-P3-011 COMMAND blitzar_periodic_solver_test)
add_test(NAME TST-P3-002 COMMAND blitzar_fmm_test)
add_test(NAME TST-P3-006 COMMAND blitzar_kifmm_test)
add_test(NAME TST-P3-007 COMMAND blitzar_kifmm_qualification_test)
add_test(NAME TST-P5-001 COMMAND blitzar_pm_grid_test)
add_test(NAME TST-P5-004 COMMAND blitzar_grid_layout_test)
add_test(NAME TST-P5-002 COMMAND blitzar_pm_test)
add_test(NAME TST-P5-003 COMMAND blitzar_treepm_test)
add_test(NAME TST-P3-003 COMMAND blitzar_solver_resource_contract_test)
add_test(NAME TST-P3-004 COMMAND blitzar_spatial_resource_test)
add_test(NAME TST-P3-005 COMMAND blitzar_force_provider_test)
add_test(NAME TST-P1-002 COMMAND blitzar_numerical_test)
add_test(NAME TST-P6-005 COMMAND blitzar_conservation_test)
add_test(NAME TST-P4-001 COMMAND blitzar_accelerator_test)
add_test(
    NAME TST-P0-007
    COMMAND blitzar_scaling_test --particles 16 --steps 1 --seed 424242 --solver direct
)

if(BLITZAR_MPI_ENABLED)
    if(BLITZAR_BUILD_CLI)
        add_test(
            NAME TST-P6-011
            COMMAND cmake
                -DBLITZAR_CLI=$<TARGET_FILE:blitzar_cli>
                -DMPIEXEC_EXECUTABLE=${MPIEXEC_EXECUTABLE}
                -DMPIEXEC_NUMPROC_FLAG=${MPIEXEC_NUMPROC_FLAG}
                -DBLITZAR_TEST_ROOT=${CMAKE_CURRENT_BINARY_DIR}/blitzar-output-boundary-649
                -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/apps/blitzar/MpiOutputTest.cmake
        )
        set_tests_properties(TST-P6-011 PROPERTIES TIMEOUT 120)
        add_test(
            NAME TST-P7-006
            COMMAND cmake
                -DBLITZAR_CLI=$<TARGET_FILE:blitzar_cli>
                -DMPIEXEC_EXECUTABLE=${MPIEXEC_EXECUTABLE}
                -DMPIEXEC_NUMPROC_FLAG=${MPIEXEC_NUMPROC_FLAG}
                -DBLITZAR_TEST_ROOT=${CMAKE_CURRENT_BINARY_DIR}/blitzar-shard-output-685
                -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/apps/blitzar/MpiShardOutputTest.cmake
        )
        set_tests_properties(TST-P7-006 PROPERTIES TIMEOUT 120)
    endif()

    add_test(
        NAME TST-P7-001
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
            ${MPIEXEC_PREFLAGS} $<TARGET_FILE:blitzar_mpi_test>
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P7-002
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 4
            ${MPIEXEC_PREFLAGS} $<TARGET_FILE:blitzar_mpi_test>
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P8-001
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
            ${MPIEXEC_PREFLAGS} $<TARGET_FILE:blitzar_mpi_test> migration
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P7-003
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 1
            ${MPIEXEC_PREFLAGS} $<TARGET_FILE:blitzar_mpi_test> single
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P7-004
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
            ${MPIEXEC_PREFLAGS}
            $<TARGET_FILE:blitzar_mpi_test> barnes-hut-migration
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P7-005
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
            ${MPIEXEC_PREFLAGS} $<TARGET_FILE:blitzar_mpi_test> large-count
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P8-002
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
            ${MPIEXEC_PREFLAGS}
            $<TARGET_FILE:blitzar_mpi_test> out-of-domain
            ${MPIEXEC_POSTFLAGS}
    )
    add_test(
        NAME TST-P8-003
        COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
            ${MPIEXEC_PREFLAGS}
            $<TARGET_FILE:blitzar_mpi_test> overlap
            ${MPIEXEC_POSTFLAGS}
    )
    set_tests_properties(
        TST-P7-001 TST-P7-002 TST-P7-003 TST-P7-004 TST-P7-005
        TST-P8-001 TST-P8-002 TST-P8-003
        PROPERTIES TIMEOUT 120
    )
    # Four ranks may exceed the physical core count of small hosts. Open MPI 4
    # reads the ORTE variable; Open MPI 5 maps through PRRTE. MPICH ignores both.
    set_tests_properties(
        TST-P7-001 TST-P7-002 TST-P7-003 TST-P7-004 TST-P7-005
        TST-P8-001 TST-P8-002 TST-P8-003
        PROPERTIES ENVIRONMENT
            "OMPI_MCA_rmaps_base_oversubscribe=1;PRTE_MCA_rmaps_default_mapping_policy=:oversubscribe"
    )
endif()

if(BLITZAR_BUILD_EXAMPLES)
    add_test(NAME TST-P2-001 COMMAND blitzar_c_example)
    add_test(NAME TST-P2-002 COMMAND blitzar_cpp_example)
    add_test(NAME TST-P2-005 COMMAND blitzar_c_v2_example)
endif()

if(BLITZAR_BUILD_CLI)
    add_test(NAME TST-P2-003 COMMAND blitzar_cli)
endif()

add_test(
    NAME TST-P2-004
    COMMAND cmake
        -DBLITZAR_BUILD_DIR=${CMAKE_BINARY_DIR}
        -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/package/ConsumerTest.cmake
)
add_test(
    NAME TST-P0-008
    COMMAND cmake
        -DBLITZAR_SOURCE_DIR=${CMAKE_CURRENT_SOURCE_DIR}
        -DBLITZAR_BUILD_DIR=${CMAKE_BINARY_DIR}
        -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/package/CliContractTest.cmake
)
