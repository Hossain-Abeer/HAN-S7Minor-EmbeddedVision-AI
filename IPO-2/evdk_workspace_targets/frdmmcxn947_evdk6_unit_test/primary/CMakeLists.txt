# Copyright 2026 NXP
#
# SPDX-License-Identifier: BSD-3-Clause

cmake_minimum_required(VERSION 3.22.0)

cmake_path(APPEND conf_file_path ${CMAKE_CURRENT_LIST_DIR} ${board}_${core_id} prj.conf)
set(CONF_FILE ${conf_file_path} ${CONF_FILE})
include(${SdkRootDirPath}/cmake/extension/mcux.cmake)

project(frdmmcxn947_evdk6_unit_test_primary LANGUAGES C CXX ASM PROJECT_BOARD_PORT_PATH ${board_root}/${board}/demo_apps/hello_world/)

include("${board}_${core_id}/board_files.cmake")
include(${SdkRootDirPath}/CMakeLists.txt)

add_compile_definitions(UNITY_INCLUDE_CONFIG_H)
add_compile_definitions(TARGET_FRDM_MCXN947)

mcux_add_source(
    SOURCES main.c
            main.h
            unity_config.h
            ../../../evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/scalefast_cm33.s
            ../../../evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/clearuint8image_cm33.s
            ../../../evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/convertuyvytouint8_cm33.s
            ../../../evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/rotate180_cm33.s
            ../../../evdk_operators/coding_and_compression.c
            ../../../evdk_operators/coding_and_compression.h
            ../../../evdk_operators/fonts.c
            ../../../evdk_operators/fonts.h
            ../../../evdk_operators/graphics_algorithms.c
            ../../../evdk_operators/graphics_algorithms.h
            ../../../evdk_operators/histogram_operations.c
            ../../../evdk_operators/histogram_operations.h
            ../../../evdk_operators/image.h
            ../../../evdk_operators/image_fundamentals.c
            ../../../evdk_operators/image_fundamentals.h
            ../../../evdk_operators/mensuration.c
            ../../../evdk_operators/mensuration.h
            ../../../evdk_operators/morphological_filters.c
            ../../../evdk_operators/morphological_filters.h
            ../../../evdk_operators/noise.c
            ../../../evdk_operators/noise.h
            ../../../evdk_operators/nonlinear_filters.c
            ../../../evdk_operators/nonlinear_filters.h
            ../../../evdk_operators/operators.h
            ../../../evdk_operators/segmentation.c
            ../../../evdk_operators/segmentation.h
            ../../../evdk_operators/spatial_filters.c
            ../../../evdk_operators/spatial_filters.h
            ../../../evdk_operators/spatial_frequency_filters.c
            ../../../evdk_operators/spatial_frequency_filters.h
            ../../../evdk_operators/transforms.c
            ../../../evdk_operators/transforms.h
            ../../../evdk_unit_tests/Unity/src/unity.c
            ../../../evdk_unit_tests/Unity/src/unity.h
            ../../../evdk_unit_tests/Unity/src/unity_internals.h
            ../../../evdk_unit_tests/test_coding_and_compression.c
            ../../../evdk_unit_tests/test_coding_and_compression.h
            ../../../evdk_unit_tests/test_graphics_algorithms.c
            ../../../evdk_unit_tests/test_graphics_algorithms.h
            ../../../evdk_unit_tests/test_histogram_operations.c
            ../../../evdk_unit_tests/test_histogram_operations.h
            ../../../evdk_unit_tests/test_image_fundamentals.c
            ../../../evdk_unit_tests/test_image_fundamentals.h
            ../../../evdk_unit_tests/test_mensuration.c
            ../../../evdk_unit_tests/test_mensuration.h
            ../../../evdk_unit_tests/test_morphological_filters.c
            ../../../evdk_unit_tests/test_morphological_filters.h
            ../../../evdk_unit_tests/test_nonlinear_filters.c
            ../../../evdk_unit_tests/test_nonlinear_filters.h
            ../../../evdk_unit_tests/test_segmentation.c
            ../../../evdk_unit_tests/test_segmentation.h
            ../../../evdk_unit_tests/test_spatial_filters.c
            ../../../evdk_unit_tests/test_spatial_filters.h
            ../../../evdk_unit_tests/test_spatial_frequency_filters.c
            ../../../evdk_unit_tests/test_spatial_frequency_filters.h
            ../../../evdk_unit_tests/test_transforms.c
            ../../../evdk_unit_tests/test_transforms.h
)

mcux_add_include(
    INCLUDES .
             ../../../evdk_unit_tests/
             ../../../evdk_unit_tests/Unity/src
             ../../../evdk_operators
)

mcux_remove_armgcc_linker_script(
    TARGETS debug release
    BASE_PATH ${SdkRootDirPath}
    LINKER devices/${soc_portfolio}/${soc_series}/${device}/gcc/${CONFIG_MCUX_TOOLCHAIN_LINKER_DEVICE_PREFIX}_flash.ld
)

mcux_add_armgcc_linker_script(
    TARGETS debug release
    BASE_PATH ${CMAKE_CURRENT_LIST_DIR}
    LINKER MCXN947_cm33_core0_flash.ld
)
