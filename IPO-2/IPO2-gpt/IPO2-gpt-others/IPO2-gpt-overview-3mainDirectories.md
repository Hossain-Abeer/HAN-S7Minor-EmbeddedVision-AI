Here is the thorough breakdown.

---

## 1. The one-sentence version

| Folder | What it is | Where it runs |
|--------|-----------|---------------|
| `evdk_operators/` | The **algorithm library** — pure C functions that process images (convolve, threshold, label blobs, etc.) | Both PC and Board |
| `evdk_workspace_apps/` | **Host PC applications** — OpenCV programs that use the operator library to test/debug algorithms on your laptop | PC only (Windows) |
| `evdk_workspace_targets/` | **Embedded target firmware** — the real-time code that runs on the FRDM-MCXN947 board with the camera and LCD | Board only (MCXN947 microcontroller) |

---

## 2. Detailed look at each folder

### A. `evdk_operators/` — the shared algorithm library

This folder contains **only the image-processing math**. It does not know about cameras, LCDs, USB, or OpenCV. It only knows about `image_t` structs and pixels.

Files you have already parsed from here:
- `image_fundamentals.c` — `convertUyvyToUint8`, `scale`, `scaleFast`, `convolve`, `findMinMax`, `assignLut`, etc.
- `histogram_operations.c` — `histogram`, `brightness`, `contrast`
- `segmentation.c` — `threshold`, `threshold2Means`, `thresholdOtsu`
- `morphological_filters.c` — `dilation`, `erosion`, `fillHolesTwoPass`, etc.
- `mensuration.c` — `labelTwoPass`, `perimeter`, `circularity`, `huInvariantMoments`
- `spatial_filters.c` — `sobelFast`, `gaussianFilter_3x3`, etc.
- `graphics_algorithms.c` — `affineTransformation`, `warpPerspective`, `textPutstring`, `drawLineUint8`
- `noise.c` — `saltPepper`, `gaussian`, `uniform`
- And all the matching `.h` headers.

**Key fact:** The exact same `.c` file is compiled **twice** — once for your PC (host apps) and once for the board (target firmware). The algorithm logic is identical on both.

---

### B. `evdk_workspace_apps/` — PC-side test and debug applications

These are **Windows programs** built with **OpenCV** and **GCC on your laptop**. They do **not** run on the board. They use the operator library from `evdk_operators/` so you can develop and visually test algorithms without touching the hardware.

The three apps you parsed:

1. **`evdk_webcam/main.cpp`**
   - Opens the EVDK camera via OpenCV (`cv::VideoCapture cap(1)`)
   - Shows raw camera frames in a window
   - Pipeline is empty — no processing yet
   - Use case: "Does my camera work on this laptop?"

2. **`evdk_histogram_webcam/main.cpp`**
   - Captures camera frames
   - Calls C operators: `convertBgr888ToUint8`, `scale`
   - Draws histograms using `histogram()` + `drawLineUint8` + `textPutstring`
   - Shows 5 OpenCV windows: cam, src, dst, hst_src, hst_dst
   - Use case: "Does my brightness/contrast/histogram code look right visually?"

3. **`evdk_img_from_file/main.cpp`**
   - Loads a static image from disk (`affine-src.png`, etc.)
   - Calls `convertBgr888ToUint8`, then `affineTransformation`
   - Shows input vs output side by side
   - Use case: "Does my affine transform work on a known test image?"

**Build environment:** Windows, VS Code, CMake, OpenCV 4.10.0, GCC 14.2.0. You press F5 and it runs on your laptop instantly. No flashing, no board needed.

---

### C. `evdk_workspace_targets/` — the board firmware

This is **embedded C code** that runs on the **FRDM-MCXN947** microcontroller (ARM Cortex-M33). It has direct hardware access: the OV7670 camera, the ST7796S LCD, USB, SmartDMA, CTIMER, etc.

Files you have already parsed from here:
- `primary/main.c` — the main application framework (`EVDK_SystemInit`, `main()`, `EVDK_FinalAssignment()`, etc.)
- `primary/asm/*.s` — hand-written ARM assembly (`clearuint8image_cm33.s`, `convertuyvytouint8_cm33.s`)
- `primary/scalefast/scalefast_dualcore_core0.c/.h` — core0 side of dual-core scaling
- `secondary/scalefast/scalefast_dualcore_core1.c/.h` — core1 side
- `secondary/main.c` — core1 entry point (`secondary_main.c`)

**Key difference from host apps:** There is no OpenCV here. Images are allocated with `newUint8Image()` from the C library, frames come from SmartDMA (hardware DMA), output goes to LCD or USB. Everything must run in under 33 ms per frame (30 fps) or the pipeline breaks.

**Build environment:** MCUXpresso, ARM GCC, CMake, flashed to the board via debugger (MCU-Link / J-Link). You must compile, flash, and run on the physical board.

---

## 3. How the three folders fit together (the pipeline)

Here is the data flow for your final assignment, showing which folder owns which step:

```
CAMERA (OV7670 on board)
      |
      v  [SmartDMA hardware DMA]
evdk_workspace_targets/primary/main.c
      |  cam->data = UYVY image (160x120)
      v
convertUyvyToUint8()   <-- lives in evdk_operators/image_fundamentals.c
      |  src->data = uint8 image
      v
[YOUR OPERATORS: thresholdOtsu, labelTwoPass, perimeter, etc.]
      |  all live in evdk_operators/
      v
convertUint8ToBgr888() <-- lives in evdk_operators/image_fundamentals.c
      |  usb->data = BGR888 image
      v
evdk_workspace_targets/primary/main.c
      |  sends to LCD + USB
```

**Crucial point:** The operator functions in the middle (`convertUyvyToUint8`, `thresholdOtsu`, etc.) come from `evdk_operators/`. Both the PC apps and the board firmware call the **exact same functions**.

---

## 4. Concrete example: `scale()` used in all three places

The function `scale(src, dst)` lives in `evdk_operators/image_fundamentals.c`.

| Context | How it is used |
|---------|---------------|
| **Host app** (`evdk_histogram_webcam/main.cpp`) | `scale(src, dst);` — runs on your laptop, shows result in an OpenCV window instantly |
| **Target firmware** (`evdk_workspace_targets/primary/main.c`, `EVDK_ExampleTemplate`) | `scale(src, dst);` — runs on the MCU, timed with CTIMER, must finish in <2.5 ms |
| **Unity host test** (`evdk_workspace_apps/evdk_unit_test/test_image_fundamentals.c`) | `scaleFast(&src, &dst);` — checks bit-exact output on a 12x8 fixture |

Same algorithm, three different environments.

---

## 5. What you edit in each folder (your task map)

| If you want to... | Edit files in... |
|-------------------|------------------|
| Implement `threshold2Means`, `perimeter`, `labelTwoPass`, `sobelFast`, `scaleFast`, `contrast`, etc. | `evdk_operators/` (the `.c` stubs with `$$ ... $$` markers) |
| Write unit tests that run on PC | `evdk_workspace_apps/evdk_unit_test/test_*.c` |
| Debug algorithms visually on your laptop | `evdk_workspace_apps/evdk_histogram_webcam/` or `evdk_img_from_file/` |
| Write the final assignment pipeline (camera → classification → LCD/USB) | `evdk_workspace_targets/frdmmcxn947_evdk6/primary/main.c` (`EVDK_FinalAssignment()`) |
| Implement dual-core `scaleFast_dualcore()` | `evdk_workspace_targets/.../primary/scalefast/scalefast_dualcore_core0.c` |
| Write ARM assembly for `clearUint8Image_cm33` | `evdk_workspace_targets/.../primary/asm/*.s` |

---

## 6. Simple analogy

Think of it like a restaurant:

- **`evdk_operators/`** = the **recipe book**. It contains the instructions for how to cook each dish (threshold, convolve, label blobs). It does not own a stove or plates.
- **`evdk_workspace_apps/`** = a **home kitchen** on your PC. You can follow the recipes, taste the food, and adjust seasoning freely. No customers waiting.
- **`evdk_workspace_targets/`** = the **restaurant kitchen** on the board. The recipes must be executed fast, under pressure, with real customers (30 fps camera frames). If you are too slow, the food comes out late (frame drops).

---

## 7. Summary of the directory structure you are working in

```
D:\User\Hossain Abeer\OneDrive - HAN\HAN\Semester 7 Minor\IPO-2\Files\
├── evdk_operators/            ← algorithm library (shared C source)
│   ├── image_fundamentals.c
│   ├── segmentation.c
│   ├── mensuration.c
│   ├── *.h headers
│   └── operators.h            ← umbrella header
├── evdk_workspace_apps/       ← PC host applications
│   ├── evdk_unit_test/        ← Unity tests (host PC)
│   ├── evdk_webcam/           ← OpenCV webcam viewer
│   ├── evdk_histogram_webcam/ ← OpenCV + operators debug app
│   └── evdk_img_from_file/    ← OpenCV file loader + operators
├── evdk_workspace_targets/    ← embedded board firmware
│   └── frdmmcxn947_evdk6/
│       ├── primary/           ← core0: main.c, EVDK_FinalAssignment()
│       └── secondary/         ← core1: dual-core helper
```

**Bottom line:** You write the algorithm code once in `evdk_operators/`, test it quickly on PC in `evdk_workspace_apps/`, then deploy it to the board in `evdk_workspace_targets/` for the real-time final assignment.

Awaiting your next instruction.