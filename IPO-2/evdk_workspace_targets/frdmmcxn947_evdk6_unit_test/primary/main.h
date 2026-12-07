/*! ***************************************************************************
 *
 * \brief     EVDK unit test application for the FRDM-MCXN947 target
 * \file      main.h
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

#ifndef _MAIN_H_
#define _MAIN_H_

#include <stdio.h>
#include <string.h>
#include "fsl_debug_console.h"
#include "fsl_ctimer.h"
#include "unity.h"

#include "image.h"
#include "operators.h"

#include "test_common.h"
#include "test_coding_and_compression.h"
#include "test_graphics_algorithms.h"
#include "test_histogram_operations.h"
#include "test_image_fundamentals.h"
#include "test_mensuration.h"
#include "test_morphological_filters.h"
#include "test_nonlinear_filters.h"
#include "test_segmentation.h"
#include "test_spatial_filters.h"
#include "test_spatial_frequency_filters.h"
#include "test_transforms.h"

#include "fsl_ctimer.h"

// ----------------------------------------------------------------------------
// Defines
// ----------------------------------------------------------------------------
#define DEFAULT_NUM_ITERATIONS (100)
#define PRINT_EXECUTION_TIME (1)

/*******************************************************************************
 * Prototypes
 ******************************************************************************/
void BOARD_InitHardware(void);

/*!
 * \brief Pretty prints image data to stdout
 *
 * The data is pretty printed based on the image type.
 * The \p title is printed before the image data.
 *
 * \param[in] img
 * \param[in] title
 */
void prettyprint(const image_t *img, const char *title);

#endif /* _MAIN_H_ */
