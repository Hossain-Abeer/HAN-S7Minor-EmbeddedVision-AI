/*! ***************************************************************************
 *
 * \brief     Unit test functions for transforms functions
 * \file      test_transforms.c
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

#include "main.h"

void test_convexHull(void)
{
    // Create a 5x5 image with a 3x3 solid square in the middle
    uint8_pixel_t src_data[25] =
    {
        0, 0, 0, 0, 0,
        0, 1, 1, 1, 0,
        0, 1, 1, 1, 0,
        0, 1, 1, 1, 0,
        0, 0, 0, 0, 0
    };

    image_t src = {5, 5, IMGTYPE_UINT8, src_data};
    point_t hull_points[100];
    uint32_t num_points = 0;

    // Execute the operator
    convexHull(&src, NULL, hull_points, &num_points);

    // Verify the number of points
    TEST_ASSERT_EQUAL_MESSAGE(4, num_points, "A square should have exactly 4 hull points");

    // Verify that all 4 corners are present
    int found_tl = 0, found_tr = 0, found_bl = 0, found_br = 0;
    for (uint32_t i = 0; i < num_points; i++) {
        if (hull_points[i].x == 1 && hull_points[i].y == 1) found_tl = 1;
        if (hull_points[i].x == 3 && hull_points[i].y == 1) found_tr = 1;
        if (hull_points[i].x == 1 && hull_points[i].y == 3) found_bl = 1;
        if (hull_points[i].x == 3 && hull_points[i].y == 3) found_br = 1;
    }
    
    TEST_ASSERT_TRUE_MESSAGE(found_tl && found_tr && found_bl && found_br, "Hull is missing one or more corners");
}

