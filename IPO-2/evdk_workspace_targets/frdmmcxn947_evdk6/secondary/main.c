/*! ***************************************************************************
 *
 * \brief     EVDK main application - dual-core
 * \file      main.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \author
 * \date      October 2026
 *
 * \details   Successfully tested with:
 *            - MCUXpresso SDK 26.06.00
 *
 * \copyright 2026 HAN University of Applied Sciences. All Rights Reserved.
 *            \n\n
 *            Permission is hereby granted, free of charge, to any person
 *            obtaining a copy of this software and associated documentation
 *            files (the "Software"), to deal in the Software without
 *            restriction, including without limitation the rights to use,
 *            copy, modify, merge, publish, distribute, sublicense, and/or sell
 *            copies of the Software, and to permit persons to whom the
 *            Software is furnished to do so, subject to the following
 *            conditions:
 *            \n\n
 *            The above copyright notice and this permission notice shall be
 *            included in all copies or substantial portions of the Software.
 *            \n\n
 *            THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
 *            EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
 *            OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
 *            NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
 *            HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
 *            WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
 *            FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
 *            OTHER DEALINGS IN THE SOFTWARE.
 *
 * \copyright Copyright (c) 2016, Freescale Semiconductor, Inc.
 *            Copyright 2016-2018 NXP
 *            All rights reserved.
 *
 *            SPDX-License-Identifier: BSD-3-Clause
 *
 *****************************************************************************/
#include <sys/time.h>
#include "board.h"
#include "app_core1.h"
#include "fsl_mailbox.h"
#include "fsl_debug_console.h"

#include "scalefast_dualcore_core1.h"

#include "image_fundamentals.h"

/*******************************************************************************
 * Definitions
 ******************************************************************************/

/*******************************************************************************
 * Prototypes
 ******************************************************************************/

/*******************************************************************************
 * Variables
 ******************************************************************************/

/*******************************************************************************
 * Code
 ******************************************************************************/
int _gettimeofday(struct timeval *tv, void *tzvp)
{
    // This function is required by the newlib C library, which is used for
    // printf and other standard C functions. It is called by the library to get
    // the current time. The EVDK does not have a real-time clock, so we just
    // return 0 for the time. This is sufficient for the purposes of this project,
    // as we do not use any time-related functions that require a valid timestamp.
    (void)tv;
    (void)tzvp;
    return 0;
}

/*!
 * @brief Main function
 */
int main(void)
{
    // Init board hardware
    BOARD_InitHardware();

    scaleFast_dualcore_core1_init();

    while (1)
    {
        // Wait for Mailbox mutex
        while (MAILBOX_GetMutex(MAILBOX) == 0)
        {}

        // Check the requested action
        if ((dualcore_shared->action & ACTION_FIND_MINMAX) == ACTION_FIND_MINMAX)
        {
            LED_RED_TOGGLE();

            // Clear action flag
            dualcore_shared->action &= ~ACTION_FIND_MINMAX;

            // Cast shared data to applicable type
            dualcore_findminmax_t *dualcore_findminmax = (dualcore_findminmax_t *)(dualcore_shared->data);

            // Read shared data
            uint8_t *src_data = dualcore_findminmax->src->data +
                (dualcore_findminmax->src->cols * dualcore_findminmax->src->rows);
            uint32_t data_length = dualcore_findminmax->length;
            uint8_t *min = &(dualcore_findminmax->min);
            uint8_t *max = &(dualcore_findminmax->max);

            // Find min and max value and write back results
            findMinMax(src_data - data_length, data_length, min, max);
        }

        if ((dualcore_shared->action & ACTION_ASSIGN_LUT) == ACTION_ASSIGN_LUT)
        {
            LED_GREEN_TOGGLE();

            // Clear action flag
            dualcore_shared->action &= ~ACTION_ASSIGN_LUT;

            // Cast shared data to applicable type
            dualcore_assignlut_t *dualcore_assignlut = (dualcore_assignlut_t *)(dualcore_shared->data);

            // Read shared data
            uint8_t *src_data = dualcore_assignlut->src->data;
            uint8_t *dst_data = dualcore_assignlut->dst->data;
            uint32_t data_length = dualcore_assignlut->length;
            uint8_t *lut = dualcore_assignlut->lut;

            // Apply LUT to source data and write to destination
            assignLut(src_data + data_length, dst_data + data_length, data_length, lut);
        }

        // Notify core0 that processing is done
        MAILBOX_SetValue(MAILBOX, CORE0_MAILBOX_CPU_ID, CORE1_DONE_EVENT);
    }
}
