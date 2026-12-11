/*! ***************************************************************************
 *
 * \brief     Two dimensional image transforms
 * \file      transforms.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \author
 * \date      January 2026
 *
 * \see       Myler, H. R., & Weeks, A. R. (2009). The pocket handbook of
 *            image processing algorithms in C. Prentice Hall Press.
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
#include "image_fundamentals.h"
#include "transforms.h"

#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

complex_pixel_t getComplexPixel(const image_t *img, const int32_t c, const int32_t r)
{
    return (*((complex_pixel_t *)(img->data) + (r * img->cols + c)));
}

void setComplexPixel(const image_t *img, const int32_t c, const int32_t r, const complex_pixel_t value)
{
    *((complex_pixel_t *)(img->data) + (r * img->cols + c)) = value;
}

// $$ transforms_extra >
// [DEVTRACKER 5.1] START - Convex Hull (Jarvis March)
static int32_t ccw(point_t a, point_t b, point_t c) {
    int32_t val = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    if (val == 0) return 0;
    return (val > 0) ? 1 : -1; // 1 for CCW, -1 for CW
}

static int32_t dist2(point_t a, point_t b) {
    return (b.x - a.x) * (b.x - a.x) + (b.y - a.y) * (b.y - a.y);
}

void convexHull(const image_t *src, image_t *dst, point_t *hull_points, uint32_t *num_points) {
    // 1. Collect all object pixels
    // MUST BE STATIC to prevent stack overflow (8KB is too big for the stack)
    static point_t points[1000];
    int32_t num_pts = 0;
    for (int32_t y = 0; y < src->rows; y++) {
        for (int32_t x = 0; x < src->cols; x++) {
            if (getUint8Pixel(src, x, y) > 0) {
                if (num_pts < 1000) {
                    points[num_pts].x = x;
                    points[num_pts].y = y;
                    num_pts++;
                }
            }
        }
    }

    if (num_pts < 3) {
        *num_points = 0;
        return;
    }

    // 2. Find leftmost point
    int32_t leftmost = 0;
    for (int32_t i = 1; i < num_pts; i++) {
        if (points[i].x < points[leftmost].x) {
            leftmost = i;
        }
    }

    // 3. Jarvis March
    int32_t current = leftmost;
    uint32_t count = 0;
    do {
        hull_points[count++] = points[current];
        int32_t next = -1;
        for (int32_t i = 0; i < num_pts; i++) {
            if (i == current) continue;
            if (next == -1) { next = i; continue; }
            
            int32_t val = ccw(points[current], points[next], points[i]);
            if (val == -1 || (val == 0 && dist2(points[current], points[i]) > dist2(points[current], points[next]))) {
                next = i;
            }
        }
        current = next;
    } while (current != leftmost && count < 100);

    *num_points = count;
    // [DEVTRACKER 5.1] END
}
// < transforms_extra $$