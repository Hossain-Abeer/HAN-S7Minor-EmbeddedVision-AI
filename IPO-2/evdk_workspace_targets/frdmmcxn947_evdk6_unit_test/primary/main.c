/*! ***************************************************************************
 *
 * \brief     EVDK unit test application for the FRDM-MCXN947 target
 * \file      main.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \date      November 2026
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

#include "main.h"
#include <sys/time.h>
#include "board.h"
#include "fsl_clock.h"
#include "fsl_common.h"
#include "fsl_ctimer.h"
#include "fsl_port.h"

/*******************************************************************************
 * Definitions
 ******************************************************************************/

/*******************************************************************************
 * Prototypes
 ******************************************************************************/
void show_result_on_led(uint32_t failures, bool redEnabled);

/*******************************************************************************
 * Variables
 ******************************************************************************/

/*******************************************************************************
 * Code
 ******************************************************************************/
int _gettimeofday(struct timeval *tv, void *tzvp)
{
    // Required by newlib C library
    (void)tv;
    (void)tzvp;
    return 0;
}

// Unity: called before each test
void setUp(void)
{
    CTIMER_Reset(CTIMER0);
}

// Unity: called after each test
void tearDown(void)
{
}

/*!
 * @brief Main function
 */
int main(void)
{
    // -------------------------------------------------------------------------
    // Initialize the hardware
    // -------------------------------------------------------------------------
    BOARD_InitHardware();

    // Make sure that ECC is disabled for all memory banks, so the entire RAM
    // memory (RAMA to RAMH) is available for use by the application
    SYSCON->ECC_ENABLE_CTRL = 0;

    // Start CTIMER0 for performance measurements
    ctimer_config_t ctimer0_config =
    {
        .mode = kCTIMER_TimerMode,
        .prescale = 0,
        .input = kCTIMER_Capture_0
    };
    CTIMER_Init(CTIMER0, &ctimer0_config);
    CTIMER_StartTimer(CTIMER0);

    // VT100 command to the debug console to clear the screen
    PRINTF("\033[2J\033[H");
    PRINTF("\r\n");
    PRINTF("========================================\r\n");
    PRINTF("FRDM-MCXN947 EVDK Unit tests\r\n");
    PRINTF("========================================\r\n");
    PRINTF("\r\n");

    UNITY_BEGIN();

    #if (SET_TEST_WEEK >= 1)
    PRINTF("  -- week 1 of 6 -- \r\n");
    RUN_TEST(test_convertUyvyToUint8);
    RUN_TEST(test_contrast);
    PRINTF("\r\n");
    #endif

    #if (SET_TEST_WEEK >= 2)
    PRINTF("  -- week 2 of 6 -- \r\n");
    RUN_TEST(test_scaleFast);
    RUN_TEST(test_scaleFast_performance);
    RUN_TEST(test_clearUint8Image_cm33_performance);
    PRINTF("\r\n");
    #endif

    #if (SET_TEST_WEEK >= 3)
    PRINTF("  -- week 3 of 6 -- \r\n");
    RUN_TEST(test_findMinMax);
    RUN_TEST(test_assignLut);
    RUN_TEST(test_convolveFast);
    RUN_TEST(test_convolveFast_performance);
    RUN_TEST(test_meanFast);
    RUN_TEST(test_meanFast_performance);
    RUN_TEST(test_sobelFast);
    RUN_TEST(test_sobelFast_performance);
    PRINTF("\r\n");
    #endif

    #if (SET_TEST_WEEK >= 4)
    PRINTF("  -- week 4 of 6 -- \r\n");
    RUN_TEST(test_threshold2Means);
    RUN_TEST(test_thresholdOtsu);
    PRINTF("\r\n");
    #endif

    #if (SET_TEST_WEEK >= 5)
    PRINTF("  -- week 5 of 6 -- \r\n");
    RUN_TEST(test_removeBorderBlobsTwoPass);
    RUN_TEST(test_fillHolesTwoPass);
    PRINTF("\r\n");
    #endif

    #if (SET_TEST_WEEK >= 6)
    PRINTF("  -- week 6 of 6 -- \r\n");
    RUN_TEST(test_labelTwoPass);
    RUN_TEST(test_perimeter);
    PRINTF("\r\n");
    #endif

    int testFailures = UNITY_END();

    show_result_on_led((uint32_t)testFailures, false);

    while (1)
    {}
}

// ----------------------------------------------------------------------------
void prettyprint(const image_t *img, const char *title)
{
    PRINTF("\r\n%s\r\n", title);

    for(int r = 0; r < img->rows; r++)
    {
        for(int c = 0; c < img->cols; c++)
        {
            if(img->type == IMGTYPE_UINT8)
            {
                PRINTF("%3d, ", getUint8Pixel(img, c, r));
            }
            else if(img->type == IMGTYPE_INT16)
            {
                PRINTF("%5d, ", getInt16Pixel(img, c, r));
            }
            else if(img->type == IMGTYPE_INT32)
            {
                PRINTF("%5d, ", getInt32Pixel(img, c, r));
            }
            else if(img->type == IMGTYPE_FLOAT)
            {
                PRINTF("%8.3f, ", getFloatPixel(img, c, r));
            }
            else if(img->type == IMGTYPE_UYVY)
            {
                PRINTF("0x%04X, ", getUyvyPixel(img, c, r));
            }
            else
            {
                PRINTF("Image type not supported\r\n");
                return;
            }
        }
        PRINTF("\r\n");
    }

    PRINTF("\r\n");
}

/**
 * \brief Shows the result on the LED to indicate the test outcome.
 *
 * The green LED is used to indicate that all tests passed.
 * The red LED can be used to indicate that one or more tests failed.
 *
 * The green LED is connected to CTIMER0_MAT3.
 * The red LED is connected to CTIMER0_MAT0.
 *
 * \param failures The number of test failures.
 * \param redEnabled Whether the red LED is enabled.
 *
 */
void show_result_on_led(uint32_t failures, bool redEnabled)
{
    if(!redEnabled)
    {
        return;
    }

    // Reconfigure CTIMER0 to generate a 1 kHz PWM
    ctimer_config_t ctimer0_config =
    {
        .mode = kCTIMER_TimerMode,
        .prescale = 0,
        .input = kCTIMER_Capture_0
    };

    CTIMER_StopTimer(CTIMER0);
    CTIMER_Init(CTIMER0, &ctimer0_config);

    ctimer_match_t ledChannel = (failures == 0) ? kCTIMER_Match_3 : kCTIMER_Match_0;
    uint32_t ledPin = (failures == 0) ? BOARD_LED_GREEN_GPIO_PIN : BOARD_LED_RED_GPIO_PIN;

    // Set CTIMER0_MATn as the pin mux function
    PORT_SetPinMux(PORT0, ledPin, kPORT_MuxAlt4);

    uint32_t timerClockHz = CLOCK_GetCTimerClkFreq(0U);

    if (timerClockHz < 1000U)
    {
        PRINTF("CTIMER0 clock is too slow for 1 kHz PWM\r\n");
        return;
    }

    // Use MAT1 channel as the 1 kHz PWM period.
    status_t status = CTIMER_SetupPwm(CTIMER0, kCTIMER_Match_1, ledChannel,
        100U, 1000U, timerClockHz, false);

    if (status != kStatus_Success)
    {
        PRINTF("Failed to configure result LED PWM: %d\r\n", (int)status);
        return;
    }

    CTIMER_StartTimer(CTIMER0);

    // Ramp LED brightness up and down between 90% and 105% duty cycle
    uint8_t dutyCycle = 100U;
    int8_t dutyDirection = -1;

    while (1)
    {
        SDK_DelayAtLeastUs(50000U, SystemCoreClock);

        if (dutyCycle <= 95U)
        {
            dutyDirection = 1;
        }
        else if (dutyCycle >= 105U)
        {
            dutyDirection = -1;
        }

        dutyCycle = (uint8_t)((int)dutyCycle + dutyDirection);

        status = CTIMER_UpdatePwmDutycycle(CTIMER0, kCTIMER_Match_1,
            ledChannel, (dutyCycle > 100U) ? 100U : dutyCycle);

        if (status != kStatus_Success)
        {
            PRINTF("Failed to update result LED PWM: %d\r\n", (int)status);
            return;
        }
    }
}