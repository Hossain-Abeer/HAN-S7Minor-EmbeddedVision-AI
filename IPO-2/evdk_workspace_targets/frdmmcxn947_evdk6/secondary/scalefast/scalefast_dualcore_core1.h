/*! ***************************************************************************
 *
 * \brief     Fast scaling dualcore application
 * \file      scalefast_dualcore_core1.h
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

#ifdef __cplusplus
extern "C" {
#endif

#ifndef _SCALE_FAST_DUALCORE_H_
#define _SCALE_FAST_DUALCORE_H_

#include "image.h"

/// \brief Mailbox event indicating that core1 has completed its task
#define CORE1_DONE_EVENT 0x80000000U

/// \brief Action types for dual-core processing
///
/// Each action type defines the operation to be performed by core1.
/// The data pointer in dualcore_shared_t will point to the corresponding
/// data structure for that action.
typedef enum action
{
    // Set one bit per action
    ACTION_FIND_MINMAX = 0x00000001U,
    ACTION_ASSIGN_LUT  = 0x00000002U

} action_t;

/// \brief Shared data structure for dual-core communication
///
/// This structure is placed in a shared memory region accessible by both cores.
/// The 'action' field specifies the operation to be performed by core1.
/// The 'data' field is a pointer to action-specific data structures.
typedef struct dualcore_shared
{
    action_t action;
    // Data pointer type is action dependent
    void *data;

} dualcore_shared_t;

/// @brief Data structure for ACTION_FIND_MINMAX
///
/// This structure holds the input image and length for finding min/max values.
typedef struct dualcore_findminmax
{
    image_t *src;
    uint32_t length;
    uint8_t min;
    uint8_t max;

} dualcore_findminmax_t;

/// @brief Data structure for ACTION_ASSIGN_LUT
///
/// This structure holds the source and destination images, length, and LUT
/// for assigning pixel values using a lookup table.
typedef struct dualcore_assignlut
{
    image_t *src;
    image_t *dst;
    uint32_t length;
    uint8_t *lut;

} dualcore_assignlut_t;

/// \brief Pointer to shared dualcore communication structure
///
/// This pointer is set by a mailbox interrupt from core0
extern volatile dualcore_shared_t *dualcore_shared;

void scaleFast_dualcore_core1_init(void);

#endif // _SCALE_FAST_DUALCORE_H_

#ifdef __cplusplus
}
#endif
