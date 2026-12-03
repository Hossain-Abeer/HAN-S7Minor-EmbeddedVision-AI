
# Copyright 2026 NXP
#
# SPDX-License-Identifier: BSD-3-Clause

cmake_minimum_required(VERSION 3.22.0)

cmake_path(APPEND conf_file_path ${CMAKE_CURRENT_LIST_DIR} ${board}_${core_id} prj.conf)
set(CONF_FILE ${conf_file_path} ${CONF_FILE})
include(${SdkRootDirPath}/cmake/extension/mcux.cmake)

project(frdmmcxn947_evdk6_primary LANGUAGES C CXX ASM PROJECT_BOARD_PORT_PATH ${board_root}/${board}/driver_examples/mailbox/mutex/)


include("${board}_${core_id}/board_files.cmake")
include(${SdkRootDirPath}/CMakeLists.txt)

# Add the core1 binary file to the build process so that it can be included in the core0 image
# when building for the secondary core. This is necessary for dual-core applications where core0
# needs to load core1's image into memory.
set(CORE1_BIN_FILE ${APPLICATION_BINARY_DIR}/../secondary/${CONFIG_TOOLCHAIN}/core1_image.bin)
set(INCBIN_ASM_FILE ${SdkRootDirPath}/components/misc_utilities/fsl_incbin.S)

if(EXISTS ${INCBIN_ASM_FILE})
    set_property(SOURCE ${INCBIN_ASM_FILE} APPEND PROPERTY
        OBJECT_DEPENDS ${CORE1_BIN_FILE}
    )
endif()

mcux_add_source(
    SOURCES main.c
            main.h
            asm/scalefast_cm33.s
            asm/clearuint8image_cm33.s
            asm/convertuyvytouint8_cm33.s
            asm/rotate180_cm33.s
            scalefast/scalefast_dualcore_core0.c
            scalefast/scalefast_dualcore_core0.h
            usb/usb_device_config.h
            usb/usb_device_descriptor.c
            usb/usb_device_descriptor.h
            usb/uvc_camera.c
            usb/uvc_camera.h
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
             asm
             scalefast
             usb
             ../../../evdk_operators
)

mcux_add_iar_configuration(
        CC "-DCORE1_IMAGE_COPY_TO_RAM"
        LD "--image_input=${APPLICATION_BINARY_DIR}/../secondary/iar/core1_image.bin,_core1_image,__core1_image,4 \
            --keep _core1_image"
)

mcux_add_armgcc_configuration(
        CC "-DCORE1_IMAGE_COPY_TO_RAM"
)

mcux_add_mdk_configuration(
        CC "-DCORE1_IMAGE_COPY_TO_RAM"
        LD "--library_type=standardlib --keep=*(*core1_code)"
)

mcux_add_include(
    TOOLCHAINS mdk armgcc
    BASE_PATH ${APPLICATION_BINARY_DIR}
    INCLUDES ../secondary/${CONFIG_TOOLCHAIN}/
)

mcux_remove_armgcc_linker_script(
    TARGETS debug release
    BASE_PATH ${SdkRootDirPath}
    LINKER devices/${soc_portfolio}/${soc_series}/${device}/gcc/${CONFIG_MCUX_TOOLCHAIN_LINKER_DEVICE_PREFIX}_flash.ld
)

mcux_add_armgcc_linker_script(
    TARGETS debug release
    BASE_PATH ${APPLICATION_BINARY_DIR}
    LINKER ../../primary/MCXN947_cm33_core0_flash.ld
)