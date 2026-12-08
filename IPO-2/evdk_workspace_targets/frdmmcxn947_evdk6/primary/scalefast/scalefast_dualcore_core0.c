/*! ***************************************************************************
 *
 * \brief     Fast scaling dualcore application
 * \file      scalefast_dualcore_core0.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \author
 * \date      January 2026
 *
 * \ref       NXP Semiconductors. (2025). MCX N Reference Manual - Supports
 *            MCX N94, N54, N53, N52 and N24. Document id MCXNP184M150F70RM.
 *            Rev. 7, 2025-10-10.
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
#include "board.h"
#include "main.h"
#include "fsl_gpio.h"
#include "fsl_debug_console.h"
#include "fsl_mailbox.h"

#include "app_core0.h"
#include "scalefast_dualcore_core0.h"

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
volatile bool dualcore_core1_done_flag = false;

// Shared data structs
volatile dualcore_shared_t dualcore_shared;

/*******************************************************************************
 * Code
 ******************************************************************************/

void scaleFast_dualcore_core0_init(void)
{
#if (DUALCORE_ENABLE == 1)

    // Enable non-secure access so core1 can use the LEDs for debugging
    GPIO_EnablePinControlNonSecure(BOARD_LED_RED_GPIO, (1 << BOARD_LED_RED_GPIO_PIN));
    GPIO_EnablePinControlNonSecure(BOARD_LED_GREEN_GPIO, (1 << BOARD_LED_GREEN_GPIO_PIN));
    GPIO_EnablePinControlNonSecure(BOARD_LED_BLUE_GPIO, (1 << BOARD_LED_BLUE_GPIO_PIN));

    // Init mailbox
    MAILBOX_Init(MAILBOX);

    // Enable mailbox interrupt
    NVIC_EnableIRQ(MAILBOX_IRQn);

    // Copy application from FLASH to RAM
    memcpy((void *)CORE1_BOOT_ADDRESS, CORE1_IMAGE_START, (uint32_t)CORE1_IMAGE_SIZE);

    // Set coprocessor (core1) boot address
    SYSCON->CPBOOT = (CORE1_BOOT_ADDRESS & SYSCON_CPBOOT_CPBOOT_MASK);

    // Get reset value of the multi processor control register
    int32_t temp = SYSCON->CPUCTRL;

    // The PROT bits must be written as 0xC0C4 for the write to have effect
    temp |= 0xC0C48000;

    // Reset core1 and enable its clock
    SYSCON->CPUCTRL = temp | SYSCON_CPUCTRL_CPU1RSTEN_MASK | SYSCON_CPUCTRL_CPU1CLKEN_MASK;

    // Release core1 from reset
    SYSCON->CPUCTRL = (temp | SYSCON_CPUCTRL_CPU1CLKEN_MASK) & (~SYSCON_CPUCTRL_CPU1RSTEN_MASK);

    // Wait for start and initialization of core1
    while (!dualcore_core1_done_flag)
    {}

    dualcore_core1_done_flag = false;

    // Send the address of the shared data struct to core1
    MAILBOX_SetValue(MAILBOX, CORE1_MAILBOX_CPU_ID, ((uint32_t)(&dualcore_shared)));
#endif
}

void MAILBOX_IRQHandler()
{
    uint32_t data = MAILBOX_GetValue(MAILBOX, CORE0_MAILBOX_CPU_ID);

    dualcore_core1_done_flag = (CORE1_DONE_EVENT == data);

    MAILBOX_ClearValueBits(MAILBOX, CORE0_MAILBOX_CPU_ID, 0xFFFFFFFF);
}

/*!
 * \brief Scales an uint8_pixel_t image to its full range (0-255) with a dual
 *        core implementation
 *
 * \param[in]  src A pointer to the source image
 * \param[out] dst A pointer to the destination image
 *
 * \todo Implement this function
 */
void scaleFast_dualcore(const image_t *src, image_t *dst)
{
        // $$ scaleFast_dualcore >
    // [DEVTRACKER 2.4] START - dualcore scaleFast
    uint32_t total_pixels = src->cols * src->rows;
    uint32_t half_length = total_pixels / 2;
    uint8_t min = 255, max = 0;

    // --- 1. FIND MINMAX ---
    // Core0 processes first half
    findMinMax((const uint8_t*)src->data, half_length, &min, &max);

    // Prepare shared struct for Core1 (second half)
    // MUST be static to avoid dangling pointer error
    static dualcore_findminmax_t dfm;
    dfm.src = (image_t *)src; // Cast to drop const qualifier
    dfm.length = half_length;
    dfm.min = 255;
    dfm.max = 0;

    // Trigger Core1
    dualcore_shared.action = ACTION_FIND_MINMAX;
    dualcore_shared.data = (void *)&dfm;
    MAILBOX_SetMutex(MAILBOX);

    // Wait for Core1 to finish
    while (!dualcore_core1_done_flag) {}
    dualcore_core1_done_flag = false;

    // Merge results
    if (dfm.min < min) min = dfm.min;
    if (dfm.max > max) max = dfm.max;

    // --- 2. BUILD LUT ---
    static uint8_t lut[256]; // Must be static for Core1 to access it safely
    if (min == max)
    {
        for (int i = 0; i < 256; i++) lut[i] = 128;
    }
    else
    {
        float scale_factor = 255.0f / (float)(max - min);
        for (int v = 0; v < 256; v++)
        {
            float val = scale_factor * (v - (float)min) + 0.5f;
            if (val < 0.0f) val = 0.0f;
            if (val > 255.0f) val = 255.0f;
            lut[v] = (uint8_t)val;
        }
    }

    // --- 3. ASSIGN LUT ---
    // Core0 processes first half
    assignLut((uint8_t*)src->data, (uint8_t*)dst->data, half_length, lut);

    // Prepare shared struct for Core1 (second half)
    // MUST be static to avoid dangling pointer error
    static dualcore_assignlut_t dal;
    dal.src = (image_t *)src; // Cast to drop const qualifier
    dal.dst = dst;
    dal.length = half_length;
    dal.lut = lut;

    // Trigger Core1
    dualcore_shared.action = ACTION_ASSIGN_LUT;
    dualcore_shared.data = (void *)&dal;
    MAILBOX_SetMutex(MAILBOX);

    // Wait for Core1 to finish
    while (!dualcore_core1_done_flag) {}
    dualcore_core1_done_flag = false;
    // [DEVTRACKER 2.4] END
    // < scaleFast_dualcore $$
}
