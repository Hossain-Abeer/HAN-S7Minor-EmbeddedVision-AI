/*! ***************************************************************************
 *
 * \brief     Unit test functions for image fundamentals
 * \file      test_image_fundamentals.h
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

#ifndef _TEST_IMAGE_FUNDAMENTALS_H_
#define _TEST_IMAGE_FUNDAMENTALS_H_

/// \brief Unit test function for convertUyvyToUint8()
void test_convertUyvyToUint8(void);

/// \brief Unit test function for scaleFast()
void test_scaleFast(void);

/// \brief Unit test function for convolve()
void test_convolve(void);

/// \brief Unit test function for convolveFast()
void test_convolveFast(void);

/// \brief Unit test function for test_findMinMax()
void test_findMinMax(void);

/// \brief Unit test function for test_assignLut()
void test_assignLut(void);

#endif // _TEST_IMAGE_FUNDAMENTALS_H_
