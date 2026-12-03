/*! ***************************************************************************
 *
 * \brief     Fast scaling dualcore application
 * \file      scalefast_dualcore_core1.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \author
 * \date      January 2026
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
 *****************************************************************************/
#include "app_core1.h"
#include "board.h"
#include "fsl_gpio.h"
#include "fsl_debug_console.h"
#include "fsl_mailbox.h"

#include "scalefast_dualcore_core1.h"

/*******************************************************************************
 * Definitions
 ******************************************************************************/

/*******************************************************************************
 * Prototypes
 ******************************************************************************/

 /*******************************************************************************
 * Variables
 ******************************************************************************/

// Shared data structs
volatile dualcore_shared_t *dualcore_shared = NULL;

/*******************************************************************************
 * Code
 ******************************************************************************/

void scaleFast_dualcore_core1_init(void)
{
    // Initialize Mailbox
    MAILBOX_Init(MAILBOX);

    // Enable mailbox interrupt
    NVIC_EnableIRQ(MAILBOX_IRQn);

    // Let core0 know the application is up and running
    MAILBOX_SetValue(MAILBOX, CORE0_MAILBOX_CPU_ID, CORE1_DONE_EVENT);

    // Initial read of the mutex, because after reset the mutex is available
    // In this example, however, wait for mutex is made available by core0
    MAILBOX_GetMutex(MAILBOX);
}

void MAILBOX_IRQHandler()
{
    dualcore_shared =
        (dualcore_shared_t *)MAILBOX_GetValue(MAILBOX, CORE1_MAILBOX_CPU_ID);

    MAILBOX_ClearValueBits(MAILBOX, CORE1_MAILBOX_CPU_ID, 0xFFFFFFFF);
}
