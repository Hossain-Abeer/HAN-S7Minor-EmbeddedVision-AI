
# Copyright 2026 NXP
#
# SPDX-License-Identifier: BSD-3-Clause


externalmcuxproject_add(

    APPLICATION secondary
    SOURCE_DIR ${APP_DIR}/../secondary
    core_id ${SB_CONFIG_secondary_core_id}
    config ${SB_CONFIG_secondary_config}
    toolchain armgcc
)

add_dependencies(${DEFAULT_IMAGE} secondary)
