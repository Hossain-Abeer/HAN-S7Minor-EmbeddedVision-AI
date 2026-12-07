/*! ***************************************************************************
 *
 * \brief     Unity configuration for embedded target
 * \file      unity_config.h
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

#ifndef UNITY_CONFIG_H
#define UNITY_CONFIG_H

#include "fsl_debug_console.h"

#define UNITY_OUTPUT_COLOR

// Redirect Unity character output to the SDK debug console PUTCHAR (UART)
#define UNITY_OUTPUT_CHAR(a) (void)PUTCHAR(a)
#define UNITY_OUTPUT_FLUSH()

// Serial terminals on Windows usually expect \r\n for line endings
#define UNITY_PRINT_EOL() do { UNITY_OUTPUT_CHAR('\r'); UNITY_OUTPUT_CHAR('\n'); } while(0)

#endif // UNITY_CONFIG_H
