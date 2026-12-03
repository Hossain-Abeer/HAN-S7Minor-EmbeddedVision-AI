/*! ***************************************************************************
 *
 * \brief     EVDK main application
 * \file      main.h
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
 * \copyright Copyright 2024 NXP
 *            All rights reserved.
 *
 *            SPDX-License-Identifier: BSD-3-Clause
 *
 *****************************************************************************/
#ifndef _MAIN_H_
#define _MAIN_H_

#include "fsl_mailbox.h"

/*******************************************************************************
 * Definitions
 ******************************************************************************/
#define LCD_PAR_S035 0

#define DUALCORE_ENABLE 1

#define EVDK_CAMERA_RESOLUTION kVIDEO_ResolutionQQVGA

#define EVDK_SMARTDMA_API kSMARTDMA_CameraWholeFrameQVGA

#define EVDK_LCD_RST_GPIO GPIO4
#define EVDK_LCD_RST_PIN  7U
#define EVDK_LCD_CS_GPIO  GPIO0
#define EVDK_LCD_CS_PIN   12U
#define EVDK_LCD_RS_GPIO  GPIO0
#define EVDK_LCD_RS_PIN   7U

#define EVDK_FLEXIO              FLEXIO0
#define EVDK_FLEXIO_CLOCK_FREQ   CLOCK_GetFlexioClkFreq()
#define EVDK_FLEXIO_BAUDRATE_BPS 160000000U /* 16-bit data bus, baud rate on each pin is 1MHz. */

/* Macros for FlexIO shifter, timer, and pins. */
#define EVDK_FLEXIO_WR_PIN           1U
#define EVDK_FLEXIO_RD_PIN           0U
#define EVDK_FLEXIO_DATA_PIN_START   16U
#define EVDK_FLEXIO_TX_START_SHIFTER 0U
#define EVDK_FLEXIO_RX_START_SHIFTER 0U
#define EVDK_FLEXIO_TX_END_SHIFTER   7U
#define EVDK_FLEXIO_RX_END_SHIFTER   7U
#define EVDK_FLEXIO_TIMER            0U

/*******************************************************************************
 * Prototypes
 ******************************************************************************/
void BOARD_InitHardware(void);

#endif /* _MAIN_H_ */
