/*! ***************************************************************************
 *
 * \brief     Evaluation of features associated with objects in an image
 * \file      mensuration.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \author
 * \date      January 2026
 *
 * \see       Myler, H. R., & Weeks, A. R. (2009). The pocket handbook of
 *            image processing algorithms in C. Prentice Hall Press.
 * \see       Benkrid, K., Crookes, D., & Benkrid, A. (2000, September).
 *            Design and FPGA implementation of a perimeter estimator.
 *            In Proceedings of the Irish Machine Vision and Image Processing
 *            Conference (pp. 51-57).
 * \see       Gonzalez, R. (). 11.3.4 Moment Invariants. In Digital Image
 *            Processing. pp. 839-842. New Jersey: Pearson Prentice Hall.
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
#include "mensuration.h"
#include "morphological_filters.h"

#include <math.h>
#include <string.h>

// Local function prototypes
float ncm(const image_t *img, const uint8_t blobnr,
          const int32_t p, const int32_t q);

uint8_pixel_t lowestNeighbour(const image_t *img, const int32_t x,
                              const int32_t y, const eConnected c);

/*!
 * \brief Calculates the area of a BLOB in \p img by counting the number of
 *        pixels.
 *
 * The result is written into the BLOB info structure.
 *
 * \param[in]  img      A pointer to a binary or a labelled image
 * \param[out] blobinfo A pointer to a BLOB info structure
 * \param[in]  blobnr   \li In a binary image: must be 1
 *                      \li In a labelled image: the number of the BLOB of
 *                          interest
 */
void area(const image_t *img, blobinfo_t *blobinfo, const uint32_t blobnr)
{
    // Verify image validity
    ASSERT(img == NULL, "img image is invalid");
    ASSERT(img->data == NULL, "img data is invalid");

    uint32_t imsize = img->rows * img->cols;
    uint8_pixel_t *p = (uint8_pixel_t *)img->data;
    uint32_t cnt = 0;

    // Scan input image for blobnr
    for(uint32_t i=0; i<imsize; ++i)
    {
        if(*p++ == blobnr)
        {
            ++cnt;
        }
    }

    // Set the result
    blobinfo->area = cnt;
}

/*!
 * \brief Measures the geographic centre of an object
 *
 * Also known as the first central moment
 *
 * \param[in]  img      A pointer to a binary or a labelled image
 * \param[out] blobinfo A pointer to a BLOB info structure
 * \param[in]  blobnr   \li In a binary image: must be 1
 *                      \li In a labelled image: the number of the BLOB of
 *                          interest
 */
void centroid(const image_t *img, blobinfo_t *blobinfo, const uint32_t blobnr)
{
    // Verify image validity
    ASSERT(img == NULL, "img image is invalid");
    ASSERT(img->data == NULL, "img data is invalid");

    uint32_t cnt = 0;
    uint32_t xc = 0.0f;
    uint32_t yc = 0.0f;

    // Scan input image for blobnr
    // Pass through from left top to right bottom
    for(int32_t y = 0; y < img->rows; y++)
    {
        for(int32_t x = 0; x < img->cols; x++)
        {
            uint8_pixel_t p = getUint8Pixel(img,x,y);

            if(p == blobnr)
            {
                ++cnt;
                xc += x;
                yc += y;
            }
        }
    }

    // Set the result
    blobinfo->area = cnt;
    if(cnt == 0)
    {
        blobinfo->centroid.x = -1;
        blobinfo->centroid.y = -1;
    }
    else
    {
        blobinfo->centroid.x = (int32_t)((xc / cnt) + 1);
        blobinfo->centroid.y = (int32_t)((yc / cnt) + 1);
    }
}

/*!
 * \brief Counts and labels all BLOBs
 *
 * A BLOB is a Binary Linked Object and it’s pixels are either 4-connected or
 * 8-connected. Labelling is performed in ascending order from left-top to
 * right-bottom using an iterative algorithm. The algorithm scans the entire
 * image several times. The number of iterations depends on the object shapes.
 *
 * \param[in]  src       A pointer to the source image
 * \param[out] dst       A pointer to the destination image
 * \param[in]  connected The connectivity to determine how labels are
 *                       connected. Must be of type ::eConnected.
 *
 * \return The number of unique labels in the image
 */
uint32_t labelIterative(const image_t *src, const image_t *dst, const eConnected connected)
{
    // Verify image validity
    ASSERT(src == NULL, "src image is invalid");
    ASSERT(dst == NULL, "dst image is invalid");
    ASSERT(src->data == NULL, "src data is invalid");
    ASSERT(dst->data == NULL, "dst data is invalid");
    ASSERT(src->type != IMGTYPE_UINT8, "src type is invalid");
    ASSERT(dst->type != IMGTYPE_UINT8, "dst type is invalid");

    register int32_t blobcnt = 1;
    register uint32_t changed = 0;

    image_t * cnt = newInt32Image(src->cols, src->rows);

    if(cnt == NULL)
    {
        return 0;
    }

    // Assign numbers in ascending order from left-top to right-bottom
    for(int32_t r = 0; r < src->rows; r++)
    {
        for(int32_t c = 0; c < src->cols; c++)
        {
            uint8_pixel_t pixel = getUint8Pixel(src, c, r);
            setInt32Pixel(cnt, c, r, (pixel == 1) ? blobcnt++ : 0);
        }
    }

    do
    {
        changed = 0;

        // Pass through from left top to right bottom
        for(int32_t r = 0; r < cnt->rows; r++)
        {
            for(int32_t c = 0; c < cnt->cols; c++)
            {
                int32_pixel_t pixel = getInt32Pixel(cnt,c,r);

                // Is this an object pixel?
                if(pixel != 0)
                {
                    // +-+-+-+
                    // | |N| |
                    // +-+-+-+
                    // | |P| |
                    // +-+-+-+
                    // | | | |
                    // +-+-+-+
                    if(r > 0)
                    {
                        int32_pixel_t neighbour = getInt32Pixel(cnt,(c),(r-1));

                        if((neighbour != 0) && (neighbour < pixel))
                        {
                            setInt32Pixel(cnt,c,r,neighbour);
                            changed = 1;
                        }
                    }

                    // +-+-+-+
                    // | | | |
                    // +-+-+-+
                    // |N|P| |
                    // +-+-+-+
                    // | | | |
                    // +-+-+-+
                    if(c > 0)
                    {
                        int32_pixel_t neighbour = getInt32Pixel(cnt,(c-1),(r));

                        if((neighbour != 0) && (neighbour < pixel))
                        {
                            setInt32Pixel(cnt,c,r,neighbour);
                            changed = 1;
                        }
                    }


                    // +-+-+-+
                    // | | | |
                    // +-+-+-+
                    // | |P|N|
                    // +-+-+-+
                    // | | | |
                    // +-+-+-+
                    if(c < (cnt->cols-1))
                    {
                        int32_pixel_t neighbour = getInt32Pixel(cnt,(c+1),(r));

                        if((neighbour != 0) && (neighbour < pixel))
                        {
                            setInt32Pixel(cnt,c,r,neighbour);
                            changed = 1;
                        }
                    }

                    // +-+-+-+
                    // | | | |
                    // +-+-+-+
                    // | |P| |
                    // +-+-+-+
                    // | |N| |
                    // +-+-+-+
                    if(r < (cnt->rows-1))
                    {
                        int32_pixel_t neighbour = getInt32Pixel(cnt,(c),(r+1));

                        if((neighbour != 0) && (neighbour < pixel))
                        {
                            setInt32Pixel(cnt,c,r,neighbour);
                            changed = 1;
                        }
                    }

                    if(connected == CONNECTED_EIGHT)
                    {
                        // +-+-+-+
                        // |N| | |
                        // +-+-+-+
                        // | |P| |
                        // +-+-+-+
                        // | | | |
                        // +-+-+-+
                        if((c > 0) && (r > 0))
                        {
                            int32_pixel_t neighbour = getInt32Pixel(cnt,(c-1),(r-1));

                            if((neighbour != 0) && (neighbour < pixel))
                            {
                                setInt32Pixel(cnt,c,r,neighbour);
                                changed = 1;
                            }
                        }

                        // +-+-+-+
                        // | | |N|
                        // +-+-+-+
                        // | |P| |
                        // +-+-+-+
                        // | | | |
                        // +-+-+-+
                        if((c < (cnt->cols - 1)) && (r > 0))
                        {
                            int32_pixel_t neighbour = getInt32Pixel(cnt,(c+1),(r-1));

                            if((neighbour != 0) && (neighbour < pixel))
                            {
                                setInt32Pixel(cnt,c,r,neighbour);
                                changed = 1;
                            }
                        }

                        // +-+-+-+
                        // | | | |
                        // +-+-+-+
                        // | |P| |
                        // +-+-+-+
                        // |N| | |
                        // +-+-+-+
                        if((c > 0) && (r < (cnt->rows - 1)))
                        {
                            int32_pixel_t neighbour = getInt32Pixel(cnt,(c-1),(r+1));

                            if((neighbour != 0) && (neighbour < pixel))
                            {
                                setInt32Pixel(cnt,c,r,neighbour);
                                changed = 1;
                            }
                        }

                        // +-+-+-+
                        // | | | |
                        // +-+-+-+
                        // | |P| |
                        // +-+-+-+
                        // | | |N|
                        // +-+-+-+
                        if((c < (cnt->cols - 1)) && (r < (cnt->rows - 1)))
                        {
                            int32_pixel_t neighbour = getInt32Pixel(cnt,(c+1),(r+1));

                            if((neighbour != 0) && (neighbour < pixel))
                            {
                                setInt32Pixel(cnt,c,r,neighbour);
                                changed = 1;
                            }
                        }
                    }
                }
            }
        }
    }while(changed == 1);

    // Assign labels in the correct order
    blobcnt = 1;

    // Pass through from left top to right bottom
    for(int32_t r = 0; r < cnt->rows; r++)
    {
        for(int32_t c = 0; c < cnt->cols; c++)
        {
            int32_pixel_t pixel = getInt32Pixel(cnt,c,r);

            if((pixel != 0) && (pixel >= blobcnt))
            {
                // Set selected to value
                for(int32_t rr = 0; rr < cnt->rows; rr++)
                {
                    for(int32_t cc = 0; cc < cnt->cols; cc++)
                    {
                        if(getInt32Pixel(cnt,cc,rr) == pixel)
                        {
                            setInt32Pixel(cnt,cc,rr, blobcnt);
                        }
                    }
                }

                blobcnt++;
            }
        }
    }

    // Copy result
    for(int32_t r = 0; r < src->rows; r++)
    {
        for(int32_t c = 0; c < src->cols; c++)
        {
            int32_pixel_t pixel = getInt32Pixel(cnt, c, r);
            setUint8Pixel(dst, c, r, (uint8_pixel_t)(pixel % 255));
        }
    }

    // Cleanup
    deleteInt32Image(cnt);

    return(blobcnt-1);
}

/*!
 * \brief Counts and labels all BLOBs
 *
 * A BLOB is a Binary Linked Object and it’s pixels are either 4-connected or
 * 8-connected. Labelling is performed in ascending order from left-top to
 * right-bottom using an iterative algorithm. The algorithm scans the entire
 * image two times and keeps track of label equivalence in a lookup table.
 *
 * \param[in]  src       A pointer to the source image
 * \param[out] dst       A pointer to the destination image
 * \param[in]  connected The connectivity to determine how labels are
 *                       connected. Must be of type ::eConnected.
 * \param[in]  lutSize   The maximum number of labels to find. Is used to
 *                       dynamically allocate memory for the lookup table. A
 *                       lower value is faster, but is also able to find fewer
 *                       labels. The value is application dependent.
 *
 * \return The number of unique labels in the image
 *         Returns 0 if
 *         \li No unique labels in the image
 *         \li Memory allocation failed
 *         \li Lookup table is too small
 *
 * \todo Implement this function
 */
uint32_t labelTwoPass(const image_t *src, const image_t *dst,
                      const eConnected connected, const uint32_t lutSize)
{
        // $$ labelTwoPass >
    // [DEVTRACKER 4.1] START - labelTwoPass
    uint32_t *lut = (uint32_t *)malloc(lutSize * sizeof(uint32_t));
    if (!lut) return 0;
    memset(lut, 0, lutSize * sizeof(uint32_t));
    
    uint8_t *src_data = (uint8_t *)src->data;
    uint8_t *dst_data = (uint8_t *)dst->data;
    int32_t cols = src->cols;
    int32_t rows = src->rows;
    
    // Clear dst (borders remain 0)
    memset(dst_data, 0, rows * cols);
    
    lut[0] = 0;
    uint32_t next_label = 1;
    
    #define FIND_ROOT(idx) ({ \
        uint32_t _r = (idx); \
        while (lut[_r] != _r) { lut[_r] = lut[lut[_r]]; _r = lut[_r]; } \
        _r; \
    })
    
    // Pass 1: Interior Labeling
    for (int32_t y = 1; y < rows - 1; y++) {
        for (int32_t x = 1; x < cols - 1; x++) {
            int32_t idx = y * cols + x;
            if (src_data[idx] != 1) continue;
            
            uint32_t min_root = 0xFFFFFFFF;
            uint32_t neighbors[8];
            int num_neighbors = 4;
            neighbors[0] = idx - cols; neighbors[1] = idx - 1; 
            neighbors[2] = idx + 1; neighbors[3] = idx + cols;
            
            if (connected == CONNECTED_EIGHT) {
                neighbors[4] = idx - cols - 1; neighbors[5] = idx - cols + 1;
                neighbors[6] = idx + cols - 1; neighbors[7] = idx + cols + 1;
                num_neighbors = 8;
            }
            
            for (int n = 0; n < num_neighbors; n++) {
                uint8_t val = dst_data[neighbors[n]];
                if (val > 0) {
                    uint32_t root = FIND_ROOT(val);
                    if (root < min_root) min_root = root;
                }
            }
            
            if (min_root == 0xFFFFFFFF) {
                if (next_label >= lutSize) { free(lut); return 0; }
                min_root = next_label++;
                lut[min_root] = min_root;
            }
            dst_data[idx] = (uint8_t)min_root;
            
            for (int n = 0; n < num_neighbors; n++) {
                uint8_t val = dst_data[neighbors[n]];
                if (val > 0) {
                    uint32_t root = FIND_ROOT(val);
                    if (root != min_root) {
                        if (root < min_root) { lut[min_root] = root; min_root = root; }
                        else { lut[root] = min_root; }
                    }
                }
            }
        }
    }
    #undef FIND_ROOT
    
    // Step 5: Resolve equivalences
    for (uint32_t i = 1; i < next_label; i++) {
        uint32_t root = i;
        while (lut[root] != root) root = lut[root];
        lut[i] = root;
    }
    
    // Compaction: Assign ascending labels 1..N based on first appearance
    uint32_t *compact_lut = (uint32_t *)calloc(lutSize, sizeof(uint32_t));
    if (!compact_lut) { free(lut); return 0; }
    uint32_t current_label = 1;
    
    // Pass 2: Apply LUT and compact
    for (int32_t y = 0; y < rows; y++) {
        for (int32_t x = 0; x < cols; x++) {
            int32_t idx = y * cols + x;
            uint8_t val = dst_data[idx];
            if (val > 0) {
                uint32_t root = lut[val];
                if (compact_lut[root] == 0) {
                    compact_lut[root] = current_label++;
                }
                dst_data[idx] = (uint8_t)compact_lut[root];
            } else {
                dst_data[idx] = 0;
            }
        }
    }
    
    free(compact_lut);
    free(lut);
    return current_label - 1;
    // [DEVTRACKER 4.1] END
    // < labelTwoPass $$
}

/*!
 * \brief Calculates the circularity of the blob
 *
 * The circularity of a blob is defined as 4 * pi * (area / (perimeter^2))
 * The function calculates the area and/or perimeter first if either of these
 * fields in the blobinfo is zero.
 *
 * \param[in]  img      A pointer to a binary or a labelled image
 * \param[out] blobinfo A pointer to a BLOB info structure
 * \param[in]  blobnr   \li In a binary image: must be 1
 *                      \li In a labelled image: the number of the BLOB of
 *                          interest
 */
void circularity(const image_t *img, blobinfo_t *blobinfo, const uint32_t blobnr)
{
    if(blobinfo->area == 0)
    {
        area(img, blobinfo, blobnr);
    }

    if(blobinfo->perimeter == 0)
    {
        perimeter(img, blobinfo, blobnr);
    }

    blobinfo->circularity = 4 * 3.14159f *
        (blobinfo->area / (blobinfo->perimeter * blobinfo->perimeter));
}

/*!
 * \brief Calculates Hu invariant moments 1 to 4.
 *
 * \see Gonzalez, R. (). 11.3.4 Moment Invariants. In Digital Image
 *      Processing. pp. 839-842. New Jersey: Pearson Prentice Hall.
 *
 * The function calls the function ncm() for calculating the normalized central
 * moments.
 *
 * \param[in]  img      A pointer to a binary or a labelled image
 * \param[out] blobinfo A pointer to a BLOB info structure
 * \param[in]  blobnr   \li In a binary image: must be 1
 *                      \li In a labelled image: the number of the BLOB of
 *                          interest
 */
void huInvariantMoments(const image_t *img, blobinfo_t *blobinfo, const uint32_t blobnr)
{
    // Verify image validity
    ASSERT(img == NULL, "img image is invalid");
    ASSERT(img->data == NULL, "img data is invalid");
    ASSERT(img->type != IMGTYPE_UINT8, "img type is invalid");

    // Verify BLOB info validity
    ASSERT(blobinfo == NULL, "blobinfo is invalid");

    // Calculate normalized central moments
    float ncm_20 = ncm(img,blobnr,2,0);
    float ncm_02 = ncm(img,blobnr,0,2);
    float ncm_11 = ncm(img,blobnr,1,1);
    // float ncm_30 = ncm(img,blobnr,3,0);
    // float ncm_12 = ncm(img,blobnr,1,2);
    // float ncm_21 = ncm(img,blobnr,2,1);
    // float ncm_03 = ncm(img,blobnr,0,3);

    // Calculate the Hu invariant moments
    blobinfo->hu_moments[0] = ncm_20 + ncm_02;
    blobinfo->hu_moments[1] = powf(ncm_20 - ncm_02, 2) + (4 * powf(ncm_11, 2));
    // blobinfo->hu_moments[2] = powf(ncm_30 - (3*ncm_12), 2) + powf((3*ncm_21) - ncm_03, 2);
    // blobinfo->hu_moments[3] = powf(ncm_30 + ncm_12, 2) + powf(ncm_21 + ncm_03, 2);

    // Add more Hu invariant moments here if required by the application
}

/*!
 * \brief Calculates the two dimensional normalized central moments specified
 *        by \p p and \p q
 *
 * Two dimensional moments are used to describe the distributions of pixels.
 * The function takes advantage of several symmetry properties of the central
 * moments.
 *
 * \param[in] img    A pointer to the image
 * \param[in] blobnr \li In a binary image: must be 1
 *                   \li In a labelled image: the number of the BLOB of interest
 * \param[in] p      The moment in the horizontal direction
 * \param[in] q      The moment in the vertical direction
 *
 * \return The calculated normalized central moment
 */
float ncm(const image_t *img, const uint8_t blobnr, const int32_t p, const int32_t q)
{
    // Verify image validity
    ASSERT(img == NULL, "img image is invalid");
    ASSERT(img->data == NULL, "img data is invalid");
    ASSERT(img->type != IMGTYPE_UINT8, "img type is invalid");

    if((p==0) && (q==0))
    {
        return(1.0f);
    }

    if(((p==1) && (q==0)) || ((p==0) && (q==1)))
    {
        return(0.0f);
    }

    register int32_t c, r;
    float cc, rc;

    float m00 = 0.0f;
    float m10 = 0.0f;
    float m01 = 0.0f;
    float upq = 0.0f;

    // Calculate moments m00, m10 and m01
    for(r = (img->rows-1); r >= 0; r--)
    {
        for(c = (img->cols-1); c >= 0; c--)
            if(getUint8Pixel(img,c,r) == blobnr)
            {
                m00 += 1.0f;
                m10 += c;
                m01 += r;
            }
    }

    // Calculate centroids
    cc = m10/m00;
    rc = m01/m00;

    // Calculate central moments ...
    // ... when p=0
    if(p==0)
    {
        for(r = (img->rows-1); r >= 0; r--)
        {
            for(c = (img->cols-1); c >= 0; c--)
            {
                if(getUint8Pixel(img,c,r) == blobnr)
                {
                    upq += powf((float)(r-rc),(float)q);
                }
            }
        }
    }

    // ... when q=0
    else if(q==0)
    {
        for(r = (img->rows-1); r >= 0; r--)
        {
            for(c = (img->cols-1); c >= 0; c--)
            {
                if(getUint8Pixel(img,c,r) == blobnr)
                {
                    upq += powf((float)(c-cc),(float)p);
                }
            }
        }
    }
    else
    {
        // ... or when p!=0 and q!=0
        for(r = (img->rows-1); r >= 0; r--)
        {
            for(c = (img->cols-1); c >= 0; c--)
            {
                if(getUint8Pixel(img,c,r) == blobnr)
                {
                    upq += powf((float)(c-cc),(float)p) *
                           powf((float)(r-rc),(float)q);
                }
            }
        }
    }

    // Return normalized central moment
    return(upq / powf(m00,((((float)(p+q))/2.0f)+1.0f)));
}

/*!
 * \brief Estimates the perimeter of a BLOB
 *
 * The value 1 is equal to the length of a single pixel.
 * The perimeter calculation is based on the following work:
 * \see Benkrid, K., Crookes, D., & Benkrid, A. (2000, September).
 *      Design and FPGA implementation of a perimeter estimator.
 *      In Proceedings of the Irish Machine Vision and Image Processing
 *      Conference (pp. 51-57).
 * Changes have however been made to the contribution of horizontal or vertical
 * links combined with a diagonal link. Instead of adding the value
 * 1/2+1/2*sqrt(2), the value 1/2*sqrt(5) is added.
 *
 * \param[in]  img      A pointer to a binary or a labelled image
 * \param[out] blobinfo A pointer to a BLOB info structure
 * \param[in]  blobnr   \li In a binary image: must be 1
 *                      \li In a labelled image: the number of the BLOB of
 *                          interest
 *
 * \todo Implement this function
 */
void perimeter(const image_t *img, blobinfo_t *blobinfo, const uint32_t blobnr)
{
    // [DEVTRACKER 4.2] START - corner-aware alt-D perimeter
uint8_t *data = (uint8_t *)img->data;
int32_t cols = img->cols;
int32_t rows = img->rows;

// 1. Find first blob pixel
int32_t start_x = -1, start_y = -1;
for (int32_t y = 0; y < rows && start_x == -1; y++) {
    for (int32_t x = 0; x < cols; x++) {
        if (data[y * cols + x] == blobnr) {
            start_x = x; start_y = y; break;
        }
    }
}
if (start_x == -1) { blobinfo->perimeter = 0.0f; return; }

// 2. Trace contour, buffering step types (0=straight, 1=diagonal)
#define MAX_STEPS 1024
uint8_t steps[MAX_STEPS];
int n_steps = 0;
int truncated = 0;

int32_t curr_x = start_x, curr_y = start_y;
int32_t start_dir = 0, step_count = 0;

while (1) {
    int32_t dx[] = { 1, 1, 0, -1, -1, -1, 0, 1 };
    int32_t dy[] = { 0, 1, 1,  1,  0, -1, -1, -1 };
    int32_t found = 0;

    for (int32_t i = 0; i < 8; i++) {
        int32_t dir = (start_dir + i) % 8;
        int32_t nx = curr_x + dx[dir];
        int32_t ny = curr_y + dy[dir];
        if (nx >= 0 && nx < cols && ny >= 0 && ny < rows &&
            data[ny * cols + nx] == blobnr) {
            if (n_steps < MAX_STEPS) {
                steps[n_steps++] = (dir % 2 == 0) ? 0 : 1;
            } else { truncated = 1; }
            curr_x = nx; curr_y = ny;
            start_dir = (dir + 6) % 8;
            found = 1;
            break;
        }
    }
    if (!found || truncated) break;
    step_count++;
    if (curr_x == start_x && curr_y == start_y && step_count > 1) break;
}

// 3. Compute perimeter with corner-aware weights
const float W_CORNER = 1.325f;
const float W_MIDDLE = 1.4142f;  // sqrt(2)
float sum = 0.0f;
int n_straight = 0, n_diag_corner = 0, n_diag_middle = 0;

for (int i = 0; i < n_steps; i++) {
    if (steps[i] == 0) {
        sum += 1.0f;
        n_straight++;
    } else {
        int prev_d = (i > 0) ? (steps[i-1] == 1) : (steps[n_steps-1] == 1);
        int next_d = (i < n_steps-1) ? (steps[i+1] == 1) : (steps[0] == 1);
        if (prev_d && next_d) {
            sum += W_MIDDLE;
            n_diag_middle++;
        } else {
            sum += W_CORNER;
            n_diag_corner++;
        }
    }
}

#if !defined(__arm__)
printf("PERIM DBG: S=%d Dc=%d Dm=%d sum=%.4f\n",
       n_straight, n_diag_corner, n_diag_middle, sum);
#endif

blobinfo->perimeter = sum;
#undef MAX_STEPS
// [DEVTRACKER 4.2] END
// < perimeter $$
}

/*!
 * \brief Counts the number of pixels in the \p c connected neighbourhood that
 *        have value \p p
 *
 * \param[in] img A pointer to the image
 * \param[in] x   x-value coordinate
 * \param[in] y   y-value coordinate
 * \param[in] c   Neighbourhood connectivity defined by ::eConnected
 *
 * \return The number of neighbour pixels with value \p p
 */
uint8_pixel_t lowestNeighbour(const image_t *img, const int32_t x,
                              const int32_t y, const eConnected c)
{
    // Verify image validity
    ASSERT(img == NULL, "src image is invalid");
    ASSERT(img->data == NULL, "src data is invalid");
    ASSERT(img->type != IMGTYPE_UINT8, "src type is invalid");

    // Verify image consistency
    ASSERT(x < 0, "x-value is out of range");
    ASSERT(x >= img->cols, "x-value is out of range");
    ASSERT(y < 0, "y-value is out of range");
    ASSERT(y >= img->rows, "y-value is out of range");

    register uint8_pixel_t *s = (uint8_pixel_t *)(img->data + (y * img->cols + x));

    uint8_pixel_t val = UINT8_PIXEL_MAX;
    uint8_pixel_t pixel;

    // Left-top pixel
    if(x == 0 && y == 0)
    {
        pixel = *(s + sizeof(uint8_pixel_t)); // right
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + (img->cols * sizeof(uint8_pixel_t))); // down
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) + 1); // down-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    // Right-top pixel
    else if(x == img->cols-1 && y == 0)
    {
        pixel = *(s - sizeof(uint8_pixel_t)); // left
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + (img->cols * sizeof(uint8_pixel_t))); // down
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) - 1); // down-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    // Left-bottom pixel
    else if(x == 0 && y == img->rows-1)
    {
        pixel = *(s - (img->cols * sizeof(uint8_pixel_t))); // up
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + sizeof(uint8_pixel_t)); // right
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) + 1); // up-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }

    }
    // Right-bottom pixel
    else if(x == img->cols-1 && y == img->rows-1)
    {
        pixel = *(s - (img->cols * sizeof(uint8_pixel_t))); // up
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s - sizeof(uint8_pixel_t)); // left
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) - 1); // up-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    // Top border pixels
    else if(y == 0)
    {
        pixel = *(s - sizeof(uint8_pixel_t)); // left
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + sizeof(uint8_pixel_t)); // right
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + (img->cols * sizeof(uint8_pixel_t))); // down
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) - 1); // down-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) + 1); // down-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    // Bottom border pixels
    else if(y == img->rows-1)
    {
        pixel = *(s - (img->cols * sizeof(uint8_pixel_t))); // up
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s - sizeof(uint8_pixel_t)); // left
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + sizeof(uint8_pixel_t)); // right
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) - 1);  // up-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) + 1);  // up-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    // Left border pixels
    else if(x == 0)
    {
        pixel = *(s - (img->cols * sizeof(uint8_pixel_t))); // up
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + sizeof(uint8_pixel_t)); // right
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + (img->cols * sizeof(uint8_pixel_t))); // down
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) + 1); // up-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) + 1); // down-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    // Right border pixels
    else if(x == img->cols-1)
    {
        pixel = *(s - (img->cols * sizeof(uint8_pixel_t)));// up
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s - sizeof(uint8_pixel_t)); // left
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + (img->cols * sizeof(uint8_pixel_t))); // down
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) - 1); // up-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) - 1); // down-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }
    else
    {
        // Inner pixels
        pixel = *(s - (img->cols * sizeof(uint8_pixel_t))); // up
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s - sizeof(uint8_pixel_t)); // left
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + sizeof(uint8_pixel_t)); // right
        if((pixel < val) && (pixel > 1)){ val = pixel; }
        pixel = *(s + (img->cols * sizeof(uint8_pixel_t))); // down
        if((pixel < val) && (pixel > 1)){ val = pixel; }

        if(c == CONNECTED_EIGHT)
        {
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) - 1); // up-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s - (img->cols * sizeof(uint8_pixel_t)) + 1); // up-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) - 1); // down-left
            if((pixel < val) && (pixel > 1)){ val = pixel; }
            pixel = *(s + (img->cols * sizeof(uint8_pixel_t)) + 1); // down-right
            if((pixel < val) && (pixel > 1)){ val = pixel; }
        }
    }

    return val;
}

// $$ mensuration_extra >
// < mensuration_extra $$
