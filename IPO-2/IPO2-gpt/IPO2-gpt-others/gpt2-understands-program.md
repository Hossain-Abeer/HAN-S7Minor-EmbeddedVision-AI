Yes. Ready.

**Mental model — program mechanics**

| Stage | Function | Notes |
|---|---|---|
| Instream | OV7670 → SmartDMA → `cam` (UYVY, 160×120) | 30 fps, `camera_complete_flag` |
| Convert | `convertUyvyToUint8` → `src` | Y = `(*p>>8)&0xFF` |
| Pyramid | `zoomFactor` ZOOM_OUT ×4 → `small` 40×30 | 16× data cut |
| Segment | `threshold2Means(small, binary, DARK)` | K-means, `<=T`→1; Otsu exists but loses on real lighting |
| Clean | `removeBorderBlobsTwoPass` → `fillHolesTwoPass` | LUT two-pass, 4-conn, labels {0,1,2}, lutSize 4096 |
| Label | `labelTwoPass` 8-conn, compact 1..N | borders skipped |
| Select | largest blob by `area` | `area >= 10` gate |
| Features | `area` → `perimeter` → `circularity` | perimeter = Moore trace, weights 1.325 corner / 1.4142 middle; C = 4π·A/P² |
| Classify | C > 0.95 Circle / > 0.78 Square / > 0.45 Triangle else Unknown | PRINTF only if known |
| Upstream | overlay text → `convertUint8ToBgr888` → `usb` → UVC; PRINTF "Detected…/delta" | ~11.5 ms/frame |

Key facts I hold:
- 14 graded stubs all PASS (host 14/0); convexHull 46/0; convexHull **not** integrated (5.2 ms, redundant vs circularity).
- Final pipeline **not** using convolveFast/sobelFast/meanFast/scaleFast/Otsu/hu/convexHull — those were validated standalone.
- Thresholds final = 0.95 / 0.78 / 0.45 (6.1 tuning), not 0.72.
- Build: manual Sysbuild primary+secondary, JLink CLI flash (release ELF via flash.jlink; note flash_target.ps1 hardcodes debug).
- Known quirks: circularity INT_MAX when P=0; netlib-nano no %f; perimeter PERIM DBG guarded `#if !defined(__arm__)`; `TEST_ASSIGNMENTS_ONLY=0` currently.
- Untouched: SDK, Unity, fonts, noise, coding_and_compression, spatial_frequency_filters, affine/warp/zoom.

Give tasks.