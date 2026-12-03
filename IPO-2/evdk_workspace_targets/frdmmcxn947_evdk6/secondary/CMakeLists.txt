
# Copyright 2026 NXP
#
# SPDX-License-Identifier: BSD-3-Clause

cmake_minimum_required(VERSION 3.22.0)

cmake_path(APPEND conf_file_path ${CMAKE_CURRENT_LIST_DIR} ${board}_${core_id} prj.conf)
set(CONF_FILE ${conf_file_path} ${CONF_FILE})
include(${SdkRootDirPath}/cmake/extension/mcux.cmake)

project(frdmmcxn947_evdk6_secondary LANGUAGES C CXX ASM PROJECT_BOARD_PORT_PATH ${board_root}/${board}/driver_examples/mailbox/mutex/)


include("${board}_${core_id}/board_files.cmake")
include(${SdkRootDirPath}/CMakeLists.txt)


mcux_add_source(
    SOURCES main.c
            main.h
            scalefast/scalefast_dualcore_core1.c
            scalefast/scalefast_dualcore_core1.h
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
)

mcux_add_include(
    INCLUDES .
             scalefast
             ../../../evdk_operators
)

mcux_convert_binary(
    TOOLCHAINS armgcc mdk iar
    BINARY ${APPLICATION_BINARY_DIR}/${CONFIG_TOOLCHAIN}/core1_image.bin
)

mcux_remove_armgcc_linker_script(
    TARGETS debug release
    BASE_PATH ${SdkRootDirPath}
    LINKER devices/${soc_portfolio}/${soc_series}/${device}/gcc/${CONFIG_MCUX_TOOLCHAIN_LINKER_DEVICE_PREFIX}_ram.ld
)

mcux_add_armgcc_linker_script(
    TARGETS debug release
    BASE_PATH ${APPLICATION_BINARY_DIR}
    LINKER ../../secondary/MCXN947_cm33_core1_ram.ld
)