# FRDM-MCXN947 EVDK Unit Test Project

## Project description

This project is configured for unit testing the EVDK image processing library on actual hardware (FRDM-MCXN947).

Features:
- Runs directly on Cortex-M33 Core 0
- Integrated with Unity test framework (`evdk_workspace_apps/evdk_unit_test/Unity/`)
- Test output is streamed over UART debug console (Virtual COM Port, 115200 baud, 8N1)
- Optionally, test output can be visualized using the RGB LED on the FRDM-MCXN947 board (green = pass, red = one or more failures)
- Links to the EVDK image processing files (`evdk_operators`)
- Links to assembly optimized routines (`evdk_workspace_targets\frdmmcxn947_evdk6\primary\asm`)
- Configurable to run a subset of tests, up-and-until a specific week of the EVD1 course. This is achieved by setting the define `SET_TEST_WEEK` in `evdk_workspace_apps/evdk_unit_test/test_common.h` or in the project settings (e.g. preprocessor definitions in CMakeLists.txt or in the IDE project settings).

## Configuration

Connect the FRDM-MCXN947 board to a PC using a USB cable (J17 MCU-Link). The board will enumerate as a Virtual COM Port (VCP) device. Use a terminal program (e.g., Serial Monitor, Tera Term, PuTTY, RealTerm) to connect to the VCP at 115200 baud, 8 data bits, no parity, 1 stop bit (8N1). The test output will be printed to the terminal. If the test output shows no line endings, try to enable "Carriage Return" or "CR" in the terminal program settings.

Example terminal output:

```TXT
========================================
FRDM-MCXN947 EVDK Unit tests
========================================

  -- week 1 of 6 --
test_image_fundamentals.c:150:test_convertUyvyToUint8:FAIL: Element 0 Expected 64 Was 0. Test case 1 of 2
test_histogram_operations.c:299:test_contrast:FAIL: Values Not Within Delta 1 Element 24 Expected 2 Was 0. Test case 1 of 4

  -- week 2 of 6 --
test_image_fundamentals.c:268:test_scaleFast:FAIL: Element 12 Expected 36 Was 0. Test case 1 of 2
test_image_fundamentals.c:322:test_scaleFast_performance:INFO: Execution time = 3 us
test_image_fundamentals.c:326:test_scaleFast_performance:FAIL: Expected 32 Was 0. Pixel value error.
test_image_fundamentals.c:1225:test_clearUint8Image_cm33_performance:INFO: Execution time = 3 us
test_image_fundamentals.c:1229:test_clearUint8Image_cm33_performance:FAIL: Expected 0 Was 255. Pixel value error.

  -- week 3 of 6 --
test_image_fundamentals.c:985:test_findMinMax:FAIL: Expected 7 Was 255. Test case 1 of 6
test_image_fundamentals.c:1172:test_assignLut:FAIL: Element 12 Expected 36 Was 0. Test case 1 of 6
test_image_fundamentals.c:803:test_convolveFast:FAIL: Element 13 Expected 1 Was 0. Test case 1 of 6
test_image_fundamentals.c:867:test_convolveFast_performance:INFO: Execution time = 0 ms
test_image_fundamentals.c:879:test_convolveFast_performance:FAIL: Expected 300 Was 0. Pixel value error.
test_nonlinear_filters.c:459:test_meanFast:FAIL: Element 13 Expected 14 Was 0. Test case 1 of 3
test_nonlinear_filters.c:514:test_meanFast_performance:INFO: Execution time = 0 ms
test_nonlinear_filters.c:526:test_meanFast_performance:FAIL: Expected 113 Was 0. Pixel value error.
test_spatial_filters.c:427:test_sobelFast:FAIL: Element 17 Expected 4 Was 0. Test case 1 of 1
test_spatial_filters.c:481:test_sobelFast_performance:INFO: Execution time = 0 ms
test_spatial_filters.c:491:test_sobelFast_performance:FAIL: Expected 600 Was 0. Pixel value error.

  -- week 4 of 6 --
test_segmentation.c:477:test_threshold2Means:FAIL: Element 0 Expected 1 Was 0. Test case 1 of 8
test_segmentation.c:659:test_thresholdOtsu:FAIL: Element 0 Expected 1 Was 0. Test case 1 of 6

  -- week 5 of 6 --
test_morphological_filters.c:1697:test_removeBorderBlobsTwoPass:FAIL: Element 18 Expected 1 Was 0. Test case 1 of 12
test_morphological_filters.c:1071:test_fillHolesTwoPass:FAIL: Element 26 Expected 1 Was 0. Test case 1 of 6

  -- week 6 of 6 --
test_mensuration.c:736:test_labelTwoPass:FAIL: Element 18 Expected 1 Was 0. Test case 1 of 12
test_mensuration.c:844:test_perimeter:FAIL: Expected 13.48 Was 1.401298e-45. Test case 1 of 4


-----------------------
19 Tests 19 Failures 0 Ignored
FAIL
```

## References

This project is based on the following examples:

- frdmmcxn947_evdk6
