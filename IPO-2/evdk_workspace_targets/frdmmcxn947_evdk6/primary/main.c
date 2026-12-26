/*! ***************************************************************************
 *
 * \brief     EVDK main application
 * \file      main.c
 * \author    Hugo Arends - HAN Embedded Vision and Machine Learning
 * \author
 * \date      October 2026
 *
 * \details   Successfully tested with:
 *            - MCUXpresso SDK 26.06.00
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
 * \copyright Copyright 2024 NXP
 *            All rights reserved.
 *
 *            SPDX-License-Identifier: BSD-3-Clause
 *
 *****************************************************************************/
#include "main.h"
#include <sys/time.h>
#include "pin_mux.h"
#include "clock_config.h"
#include "board.h"
#include "fsl_flexio_mculcd.h"
#include "fsl_debug_console.h"
#include "fsl_st7796s.h"
#include "fsl_gpio.h"
#include "fsl_smartdma.h"
#include "fsl_smartdma_prv.h"
#include "fsl_inputmux.h"
#include "fsl_ov7670.h"
#include "fsl_ctimer.h"
#include "uvc_camera.h"

#include "image.h"

#include "coding_and_compression.h"
#include "fonts.h"
#include "graphics_algorithms.h"
#include "histogram_operations.h"
#include "image_fundamentals.h"
#include "mensuration.h"
#include "morphological_filters.h"
#include "noise.h"
#include "nonlinear_filters.h"
#include "operators.h"
#include "segmentation.h"
#include "spatial_filters.h"
#include "spatial_frequency_filters.h"
#include "transforms.h"
#include "scalefast_dualcore_core0.h"

/*******************************************************************************
 * Definitions
 ******************************************************************************/

/*******************************************************************************
 * Prototypes
 ******************************************************************************/

 #if (LCD_PAR_S035 == 1)

void BOARD_SetCSPin(bool set);
void BOARD_SetRSPin(bool set);
void BOARD_SetResetPin(bool set);

static void EVDK_InitFlexioMcuLcd(void);
static void EVDK_InitPanel(void);
static status_t EVDK_LcdWriteCommand(void *dbiXferHandle, uint32_t command);
static status_t EVDK_LcdWriteData(void *dbiXferHandle, void *data,
    uint32_t len_byte);
static status_t EVDK_LcdWriteMemory(void *dbiXferHandle, uint32_t command,
    const void *data, uint32_t len_byte);
static void EVDK_DrawWindow(uint16_t startX, uint16_t startY, uint16_t endX,
    uint16_t endY, const uint8_t *data, uint32_t pixelLen);

#endif

static void EVDK_InitCamera(void);
static void EVDK_InitSmartDma(void);

void EVDK_SystemInit(void);

void EVDK_ExampleWebcamBgr888(void);
void EVDK_ExampleWebcamBgr888TestPattern(void);
void EVDK_ExampleWebcamUint8(void);
void EVDK_ExampleTemplate(void);
void EVDK_ExampleDualcore(void);
void EVDK_FinalAssignment(void);

// $$ main_extra_h >
// < main_extra_h $$

/*******************************************************************************
 * Variables
 ******************************************************************************/

#if (LCD_PAR_S035 == 1)

// The FlexIO MCU LCD device
static FLEXIO_MCULCD_Type flexioLcdDev =
{
    .flexioBase          = EVDK_FLEXIO,
    .busType             = kFLEXIO_MCULCD_8080,
    .dataPinStartIndex   = EVDK_FLEXIO_DATA_PIN_START,
    .ENWRPinIndex        = EVDK_FLEXIO_WR_PIN,
    .RDPinIndex          = EVDK_FLEXIO_RD_PIN,
    .txShifterStartIndex = EVDK_FLEXIO_TX_START_SHIFTER,
    .txShifterEndIndex   = EVDK_FLEXIO_TX_END_SHIFTER,
    .rxShifterStartIndex = EVDK_FLEXIO_RX_START_SHIFTER,
    .rxShifterEndIndex   = EVDK_FLEXIO_RX_END_SHIFTER,
    .timerIndex          = EVDK_FLEXIO_TIMER,
    .setCSPin            = BOARD_SetCSPin,
    .setRSPin            = BOARD_SetRSPin,
    .setRDWRPin          = NULL // Not used in 8080 mode
};

// The functions used to drive the panel
static dbi_xfer_ops_t s_flexioDbiOps =
{
    .writeCommand          = EVDK_LcdWriteCommand,
    .writeData             = EVDK_LcdWriteData,
    .writeMemory           = EVDK_LcdWriteMemory,
    .readMemory            = NULL, // No reading in this project
    .setMemoryDoneCallback = NULL, // Write memory is blocking function, don't
                                   // need callback.
};

// Panel handle
static st7796s_handle_t lcdHandle;

#endif

// Camera resource
const ov7670_resource_t resource =
{
    .i2cSendFunc    = BOARD_Camera_I2C_SendSCCB,
    .i2cReceiveFunc = BOARD_Camera_I2C_ReceiveSCCB,
    // Some camera modules produce horizontal artifacts with 12 MHz XCLK,
    // Use kOV7670_InputClock24MHZ to avoid this if needed
    .xclock         = kOV7670_InputClock12MHZ,
};

// Camera handle
camera_device_handle_t handle =
{
    .resource = (void *)&resource,
    .ops      = &ov7670_ops,
};

// SmartDMA core needs its own stack. The file fsl_smartdma_mcxn.h
// describes that this shall be at least 64 bytes.
static volatile uint8_t smartdma_stack[64] = {0};
static volatile bool camera_complete_flag = false;

// Note: The heap (malloc()) is used for allocating image data
//
// uint8_pixel_t : 160 * 120 * 1 = 19200 bytes per image
// int16_pixel_t : 160 * 120 * 2 = 38400 bytes per image
// int32_pixel_t : 160 * 120 * 4 = 76800 bytes per image
// uyvy_pixel_t  : 160 * 120 * 2 = 38400 bytes per image
// bgr888_pixel_t: 160 * 120 * 3 = 57600 bytes per image
// float_pixel_t : 160 * 120 * 4 = 76800 bytes per image
// bgr565_pixel_t: 160 * 120 * 2 = 38400 bytes per image
//
// Notes
// - RAMX is used for running SMARTDMA code.
// - RAM error correction (ECC) is disbaled for all RAM regions.
//   Error correction uses extra bits, reducing available memory.
//   In this project, extra memory is preferred over error correction.
// - RAMH (32kB) is used for core1, both for code execution and data.
//   Refer to the core1 linker script MCXN947_cm33_core1_ram.ld to see how
//   this is arranged.
// - The core0 heap is configured to fit 17 images of type  uint8_pixel_t.

// Globally shared images. Allocation of these images is taken care of in
// main(). Not static, so these can be referenced externally in other source
// files.
image_t *cam;
image_t *usb;

// Variable for USB
// Not static, because referenced in uvc_camera.c
volatile uint32_t g_image_available_for_usb = 0;

// For dual core synchronization
volatile bool g_core1_boot_flag = false;

/*******************************************************************************
 * Code
 ******************************************************************************/
int _gettimeofday(struct timeval *tv, void *tzvp)
{
    // This function is required by the newlib C library, which is used for
    // printf and other standard C functions. It is called by the library to get
    // the current time. The EVDK does not have a real-time clock, so we just
    // return 0 for the time. This is sufficient for the purposes of this project,
    // as we do not use any time-related functions that require a valid timestamp.
    (void)tv;
    (void)tzvp;
    return 0;
}

static void SDMA_CompleteCallback(void *param)
{
    camera_complete_flag = true;
}

#if (LCD_PAR_S035 == 1)

void BOARD_SetCSPin(bool set)
{
    GPIO_PinWrite(EVDK_LCD_CS_GPIO, EVDK_LCD_CS_PIN, set ? 1U : 0U);
}

void BOARD_SetRSPin(bool set)
{
    GPIO_PinWrite(EVDK_LCD_RS_GPIO, EVDK_LCD_RS_PIN, set ? 1U : 0U);
}

void BOARD_SetResetPin(bool set)
{
    GPIO_PinWrite(EVDK_LCD_RST_GPIO, EVDK_LCD_RST_PIN, set ? 1U : 0U);
}

static status_t EVDK_LcdWriteCommand(void *dbiXferHandle, uint32_t command)
{
    // dbiXferHandle is actually flexioLcdDev, set by LCD_Init 4th parameter
    FLEXIO_MCULCD_Type *flexioLCD = (FLEXIO_MCULCD_Type *)dbiXferHandle;

    FLEXIO_MCULCD_StartTransfer(flexioLCD);
    FLEXIO_MCULCD_WriteCommandBlocking(flexioLCD, command);
    FLEXIO_MCULCD_StopTransfer(flexioLCD);

    return kStatus_Success;
}

static status_t EVDK_LcdWriteData(void *dbiXferHandle, void *data,
    uint32_t len_byte)
{
    // dbiXferHandle is actually flexioLcdDev, set by LCD_Init 4th parameter
    FLEXIO_MCULCD_Type *flexioLCD = (FLEXIO_MCULCD_Type *)dbiXferHandle;

    FLEXIO_MCULCD_StartTransfer(flexioLCD);
    FLEXIO_MCULCD_WriteDataArrayBlocking(flexioLCD, data, len_byte);
    FLEXIO_MCULCD_StopTransfer(flexioLCD);

    return kStatus_Success;
}

static status_t EVDK_LcdWriteMemory(void *dbiXferHandle, uint32_t command,
    const void *data, uint32_t len_byte)
{
    // dbiXferHandle is actually flexioLcdDev, set by LCD_Init 4th parameter
    FLEXIO_MCULCD_Type *flexioLCD = (FLEXIO_MCULCD_Type *)dbiXferHandle;

    FLEXIO_MCULCD_StartTransfer(flexioLCD);
    FLEXIO_MCULCD_WriteCommandBlocking(flexioLCD, command);
    FLEXIO_MCULCD_WriteDataArrayBlocking(flexioLCD, data, len_byte);
    FLEXIO_MCULCD_StopTransfer(flexioLCD);

    return kStatus_Success;
}

static void EVDK_InitFlexioMcuLcd(void)
{
    status_t status;

    flexio_mculcd_config_t flexioMcuLcdConfig;

    const gpio_pin_config_t pinConfig = {
        .pinDirection = kGPIO_DigitalOutput,
        .outputLogic  = 1,
    };

    // Set LCD CS, RS, and reset pin to output
    GPIO_PinInit(EVDK_LCD_RST_GPIO, EVDK_LCD_RST_PIN, &pinConfig);
    GPIO_PinInit(EVDK_LCD_CS_GPIO, EVDK_LCD_CS_PIN, &pinConfig);
    GPIO_PinInit(EVDK_LCD_RS_GPIO, EVDK_LCD_RS_PIN, &pinConfig);

    /*
     * Initialize the flexio MCU LCD
     *
     * flexioMcuLcdConfig.enable = true;
     * flexioMcuLcdConfig.enableInDoze = false;
     * flexioMcuLcdConfig.enableInDebug = true;
     * flexioMcuLcdConfig.enableFastAccess = true;
     * flexioMcuLcdConfig.baudRate_Bps = 96000000U;
     */
    FLEXIO_MCULCD_GetDefaultConfig(&flexioMcuLcdConfig);
    flexioMcuLcdConfig.baudRate_Bps = EVDK_FLEXIO_BAUDRATE_BPS;

    status = FLEXIO_MCULCD_Init(&flexioLcdDev, &flexioMcuLcdConfig,
        EVDK_FLEXIO_CLOCK_FREQ);

    if (kStatus_Success != status)
    {
        PRINTF("FlexIO MCULCD init failed\r\n");
        while (1)
        {}
    }
}

static void EVDK_InitPanel(void)
{
    status_t status;

    const st7796s_config_t st7796sConfig =
    {
        .driverPreset    = kST7796S_DriverPresetLCDPARS035,
        // Cannot use kST7796S_PixelFormatBGR888, as this seems not to be
        // supported by the ST7796S controller in 16-bit parallel mode
        .pixelFormat     = kST7796S_PixelFormatRGB565,
        .orientationMode = kST7796S_Orientation180,
        .teConfig        = kST7796S_TEDisabled,
        .invertDisplay   = true,
        .flipDisplay     = false,
        .bgrFilter       = false
    };

    // Reset the LCD controller
    BOARD_SetResetPin(false);
    SDK_DelayAtLeastUs(1, SystemCoreClock);
    BOARD_SetResetPin(true);
    SDK_DelayAtLeastUs(5000, SystemCoreClock);

    status = ST7796S_Init(&lcdHandle, &st7796sConfig, &s_flexioDbiOps, &flexioLcdDev);

    if (kStatus_Success != status)
    {
        PRINTF("LCD initialization failed\r\n");
        while (1)
        {}
    }

    ST7796S_EnableDisplay(&lcdHandle, true);
}

/*
 * Draw the given window with array of pixels
 */
static void EVDK_DrawWindow(uint16_t startX, uint16_t startY, uint16_t endX,
     uint16_t endY, const uint8_t *data, uint32_t pixelLen)
{
    ST7796S_SelectArea(&lcdHandle, startX, startY, endX, endY);
    ST7796S_WritePixels(&lcdHandle, (uint16_t *)data, pixelLen);
}

#endif

static void EVDK_InitCamera(void)
{
    // Init ov7670 module with default setting.
    camera_config_t camconfig =
    {
        // Although the define says YUYV, the OV7670 camera module is
        // configured as follows after initialization (also see OV7670
        // datasheet):
        // TSLB:  0x08 = 0b0000_1000
        // COM13: 0x88 = 0b1000_1000
        // TSLB[3], COM13[0] = 10 => UYVY
        //
        // This means pixels are stored in memory as follows (U/V is LSB, Y
        // is MSB):
        //  31                                0
        // |YYYYYYYY VVVVVVVV|YYYYYYYY UUUUUUUU|
        // |     pixel 1     |     pixel 0     |
        .pixelFormat                = kVIDEO_PixelFormatYUYV,
        .resolution                 = EVDK_CAMERA_RESOLUTION,
        .framePerSec                = 30,
        .interface                  = kCAMERA_InterfaceGatedClock,
        .frameBufferLinePitch_Bytes = 0, // Not used
        .controlFlags               = 0, // Not used
        .bytesPerPixel              = 0, // Not used
        .mipiChannel                = 0, // Not used
        .csiLanes                   = 0, // Not used
    };

    BOARD_Camera_I2C_Init();
    CAMERA_DEVICE_Init(&handle, &camconfig);
}

static void EVDK_InitSmartDma(void)
{
    static smartdma_camera_param_t smartdmaParam;

    // Init smartdma for camera
    SMARTDMA_InitWithoutFirmware();
    SMARTDMA_InstallFirmware(SMARTDMA_CAMERA_MEM_ADDR,
        s_smartdmaCameraFirmware, SMARTDMA_CAMERA_FIRMWARE_SIZE);
    SMARTDMA_InstallCallback(SDMA_CompleteCallback, NULL);
    NVIC_EnableIRQ(SMARTDMA_IRQn);
    NVIC_SetPriority(SMARTDMA_IRQn, 3);

    // Boot smartdma
    smartdmaParam.smartdma_stack = (uint32_t *)smartdma_stack;
    smartdmaParam.p_buffer       = (uint32_t *)cam->data;
    // The frame size that the firmware fetches must be smaller than or
    // equal to the camera resolution. In this case it is half of the camera
    // resolution
    SMARTDMA_Boot(EVDK_SMARTDMA_API, &smartdmaParam, 0x2);
}

void EVDK_SystemInit(void)
{
    // -------------------------------------------------------------------------
    // Image allocation
    // -------------------------------------------------------------------------
    cam = newUyvyImage(EVDK_WIDTH, EVDK_HEIGHT);
    usb = newBgr888Image(EVDK_WIDTH, EVDK_HEIGHT);

    if(usb == NULL)
    {
        PRINTF("Error. Could not allocate image memory\r\n");
        while(1)
        {}
    }

    // -------------------------------------------------------------------------
    // Memory
    // -------------------------------------------------------------------------
    // Make sure that ECC is disabled for all memory banks, so the entire RAM
    // memory (RAMA to RAMH) is available for use by the application
    SYSCON->ECC_ENABLE_CTRL = 0;

    // -------------------------------------------------------------------------
    // Board
    // -------------------------------------------------------------------------
    BOARD_InitHardware();
    EVDK_InitCamera();
    EVDK_InitSmartDma();
    #if (LCD_PAR_S035 == 1)
    EVDK_InitFlexioMcuLcd();
    EVDK_InitPanel();
    #endif
    USB_DeviceApplicationInit();

    // -------------------------------------------------------------------------
    // Clear the LCD
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    // Use the usb data section for clearing the screen in muliple windows
    memset((void *)usb->data, 0x00,
        sizeof(bgr888_pixel_t) * usb->cols * usb->rows);
    for(uint32_t y=0; y<4U; y++)
    {
        for(uint32_t x=0; x<2U; x++)
        {
            uint32_t startx = x * usb->cols;
            uint32_t starty = y * usb->rows;
            EVDK_DrawWindow(startx, starty, startx + usb->cols - 1,
                starty + usb->rows - 1, (const uint8_t *)(usb->data),
                usb->cols * usb->rows);
        }
    }

    #endif
    // -------------------------------------------------------------------------
    // Start timer for performance measurements
    // -------------------------------------------------------------------------

    ctimer_config_t config =
    {
        .mode = kCTIMER_TimerMode,
        .prescale = 0,
        .input = kCTIMER_Capture_0 // Not used in Timer mode
    };

    CTIMER_Init(CTIMER0, &config);
    CTIMER_StartTimer(CTIMER0);
}

/*!
 * @brief Main function
 */
int main(void)
{
    // -------------------------------------------------------------------------
    // Initialize the system
    // -------------------------------------------------------------------------
    EVDK_SystemInit();

    PRINTF("EVDK Application start\r\n");
    PRINTF("%s\r\n", __func__);

    // -------------------------------------------------------------------------
    // Start BGR888 webcam mode if SW2 is pressed during startup
    // Note. SW3 (P0_6) cannot be used to detect a switch press at reset,
    //       because it is also used as an ISP pin.
    // -------------------------------------------------------------------------
    if(GPIO_PinRead(BOARD_SW2_GPIO, BOARD_SW2_GPIO_PIN) == 0)
    {
        PRINTF("SW2 pressed - starting bgr888 webcam mode\r\n");
        EVDK_ExampleWebcamBgr888();
    }

    // -------------------------------------------------------------------------
    // Select one example
    // -------------------------------------------------------------------------

    // [DEVTRACKER 1.1] Switch to Uint8 for on-target verification
    // EVDK_ExampleWebcamBgr888();
    // EVDK_ExampleWebcamBgr888TestPattern();
    // EVDK_ExampleWebcamUint8();
    // EVDK_ExampleTemplate(); // tests the UniqOp: Convex Hull
    // EVDK_ExampleDualcore();
     EVDK_FinalAssignment(); // actual pipeline

    // $$ main_extra_function_calls >
    // < main_extra_function_calls $$

    // -------------------------------------------------------------------------
    // Should never reach this
    // -------------------------------------------------------------------------
    PRINTF("Error. Should never reach this when one of the examples is " \
        "enabled\r\n");

    while(1U)
    {
        // Intentionally left blank
    }
}

void EVDK_ExampleWebcamBgr888(void)
{
    PRINTF("%s\r\n", __func__);

    // -------------------------------------------------------------------------
    // Local image memory allocation
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    const char *font = Dialog_plain_12;

    image_t *lcd_txt = newBgr565Image(320, font[1]);
    image_t *lcd_img = newBgr565Image(EVDK_WIDTH, EVDK_HEIGHT);

    if(lcd_img == NULL)
    {
        PRINTF("Could not allocate image memory\r\n");
        while(1)
        {}
    }

    #endif
    // -------------------------------------------------------------------------
    // LCD info
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    textSetfont(font);
    textSetFlipCharacters(true);
    textSetBgr565Colors(0x0000, 0x7BEF);
    textSetxy(0, 0);
    textPutstring(lcd_txt, __func__);

    EVDK_DrawWindow(0, lcd_txt->rows, lcd_txt->cols - 1, 2 * lcd_txt->rows - 1,
        (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

    clearBgr565Image(lcd_txt);

    #endif

    while(1U)
    {
        // ---------------------------------------------------------------------
        // Wait for camera image complete
        // ---------------------------------------------------------------------
        while(camera_complete_flag == 0)
        {}

        camera_complete_flag = 0;

        // GPIO_PortToggle(BOARD_LED_GREEN_GPIO, 1U << BOARD_LED_GREEN_GPIO_PIN);

        uint32_t interval_us = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Reset timer
        // ---------------------------------------------------------------------
        CTIMER_Reset(CTIMER0);

        // Copy timestamp
        uint32_t us1 = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Display interval on LCD
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        char str[16];
        sprintf(str, "%03ld ms", interval_us / 1000);

        textSetBgr565Colors(0x0000, 0xFFFF);
        textSetxy(0, 0);
        textPutstring(lcd_txt, str);

        EVDK_DrawWindow(0, 0, lcd_txt->cols - 1, lcd_txt->rows - 1,
            (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

        PRINTF("%s | ", str);

        #else

        PRINTF("%04d ms | ", interval_us / 1000);

        #endif
        // ---------------------------------------------------------------------
        // Image processing pipeline
        // ---------------------------------------------------------------------

        convertUyvyToBgr888(cam, usb);

        // ---------------------------------------------------------------------
        // Optionally wait while frame is being handled by USB.
        // This will wait forever if there is no USB connection!
        // ---------------------------------------------------------------------
        #if 0

        while(g_image_available_for_usb == 1)
        {}

        #endif
        // ---------------------------------------------------------------------
        // Image on LCD display
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        convertToBgr565(usb, lcd_img);

        // Image centering
        uint32_t startx = (320U / 2U) - (EVDK_WIDTH / 2U);
        uint32_t starty = (480U / 2U) - (EVDK_HEIGHT / 2U);

        EVDK_DrawWindow(startx, starty, startx + EVDK_WIDTH - 1,
            starty + EVDK_HEIGHT - 1, (const uint8_t *)(lcd_img->data),
            lcd_img->cols * lcd_img->rows);

        #endif
        // ---------------------------------------------------------------------
        // Set flag for USB interface that a new frame is available
        // ---------------------------------------------------------------------
        g_image_available_for_usb = 1;

        // Copy timestamp
        uint32_t us2 = CTIMER_GetTimerCountValue(CTIMER0);

        // Print debug info
        PRINTF("delta: %d us\r\n", us2 - us1);
    }
}

void EVDK_ExampleWebcamBgr888TestPattern(void)
{
    PRINTF("%s\r\n", __func__);

    // -------------------------------------------------------------------------
    // Local image memory allocation
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    const char *font = Dialog_plain_12;

    image_t *lcd_txt = newBgr565Image(320, font[1]);
    image_t *lcd_img = newBgr565Image(EVDK_WIDTH, EVDK_HEIGHT);

    #endif

    image_t *bgr888 = newBgr888Image(EVDK_WIDTH, EVDK_HEIGHT);

    if(bgr888 == NULL)
    {
        PRINTF("Could not allocate image memory\r\n");
        while(1)
        {}
    }

    // -------------------------------------------------------------------------
    // LCD info
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    textSetfont(font);
    textSetFlipCharacters(true);
    textSetBgr565Colors(0x0000, 0x7BEF);
    textSetxy(0, 0);
    textPutstring(lcd_txt, __func__);

    EVDK_DrawWindow(0, lcd_txt->rows, lcd_txt->cols - 1, 2 * lcd_txt->rows - 1,
        (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

    clearBgr565Image(lcd_txt);

    #endif
    // -------------------------------------------------------------------------
    // Test pattern color lookup table
    // -------------------------------------------------------------------------
    const bgr888_pixel_t colorLut[] =
    {
        {.b=0x00, .g=0x00, .r=0xFF}, // Red
        {.b=0x00, .g=0xFF, .r=0x00}, // Green
        {.b=0xFF, .g=0x00, .r=0x00}, // Blue
        {.b=0x00, .g=0xFF, .r=0xFF}, // Yellow
        {.b=0xFF, .g=0x00, .r=0xFF}, // Magenta
        {.b=0xFF, .g=0xFF, .r=0x00}, // Cyan
        {.b=0xFF, .g=0xFF, .r=0xFF}, // White
        {.b=0x00, .g=0x00, .r=0x00}, // Black
    };

    const uint32_t numberOfColors = sizeof(colorLut) / sizeof(bgr888_pixel_t);
    bgr888_pixel_t color = {0x00, 0x00, 0x00};
    uint32_t cnt = 0;
    uint32_t cnt30ms = 0;

    while(1U)
    {
        // ---------------------------------------------------------------------
        // Wait for camera image complete
        // ---------------------------------------------------------------------
        while(camera_complete_flag == 0)
        {}

        camera_complete_flag = 0;

        uint32_t interval_us = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Reset timer
        // ---------------------------------------------------------------------
        CTIMER_Reset(CTIMER0);

        // Copy timestamp
        uint32_t us1 = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Display interval on LCD
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        char str[16];
        sprintf(str, "%03ld ms", interval_us / 1000);

        textSetBgr565Colors(0x0000, 0xFFFF);
        textSetxy(0, 0);
        textPutstring(lcd_txt, str);

        EVDK_DrawWindow(0, 0, lcd_txt->cols - 1, lcd_txt->rows - 1,
            (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

        PRINTF("%s | ", str);

        #else

        PRINTF("%04d ms | ", interval_us / 1000);

        #endif
        // ---------------------------------------------------------------------
        // Image processing pipeline
        // ---------------------------------------------------------------------

        // Change color approximately every second, assuming camera framerate is
        // 30 fps
        cnt30ms++;
        if(cnt30ms >= 30U)
        {
            cnt30ms = 0;

            // Set color
            color = colorLut[cnt];

            // Calculate next index
            cnt = (cnt == (numberOfColors-1)) ? 0 : cnt + 1;

            PRINTF("Color: B=0x%02X G=0x%02X R=0x%02X\r\n         ",
                color.b, color.g, color.r);

            // Set LEDs according to color
            // GPIO_PinWrite(BOARD_LED_RED_GPIO, BOARD_LED_RED_GPIO_PIN, color.r == 0);
            // GPIO_PinWrite(BOARD_LED_GREEN_GPIO, BOARD_LED_GREEN_GPIO_PIN, color.g == 0);
            // GPIO_PinWrite(BOARD_LED_BLUE_GPIO, BOARD_LED_BLUE_GPIO_PIN, color.b == 0);
        }



        // \todo Copy-and-paste week 1 code here



        // Convert bgr888_pixel_t image to USB
        copyBgr888Image(bgr888, usb);

        // ---------------------------------------------------------------------
        // Image on LCD display
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        convertToBgr565(usb, lcd_img);

        // Image centering
        uint32_t startx = (320U / 2U) - (EVDK_WIDTH / 2U);
        uint32_t starty = (480U / 2U) - (EVDK_HEIGHT / 2U);

        EVDK_DrawWindow(startx, starty, startx + EVDK_WIDTH - 1,
            starty + EVDK_HEIGHT - 1, (const uint8_t *)(lcd_img->data),
            lcd_img->cols * lcd_img->rows);

        #endif
        // ---------------------------------------------------------------------
        // Set flag for USB interface that a new frame is available
        // ---------------------------------------------------------------------

        g_image_available_for_usb = 1;

        // Copy timestamp
        uint32_t us2 = CTIMER_GetTimerCountValue(CTIMER0);

        // Print debug info
        PRINTF("delta: %d us\r\n", us2 - us1);
    }
}

void EVDK_ExampleWebcamUint8(void)
{
    PRINTF("%s\r\n", __func__);

    // -------------------------------------------------------------------------
    // Local image memory allocation
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    const char *font = Dialog_plain_12;

    image_t *lcd_txt = newBgr565Image(320, font[1]);
    image_t *lcd_img = newBgr565Image(EVDK_WIDTH, EVDK_HEIGHT);

    #endif

    image_t *src = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    image_t *dst = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);

    if(dst == NULL)
    {
        PRINTF("Could not allocate image memory\r\n");
        while(1)
        {}
    }

    // -------------------------------------------------------------------------
    // LCD info
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    textSetfont(font);
    textSetFlipCharacters(true);
    textSetBgr565Colors(0x0000, 0x7BEF);
    textSetxy(0, 0);
    textPutstring(lcd_txt, __func__);

    EVDK_DrawWindow(0, lcd_txt->rows, lcd_txt->cols - 1, 2 * lcd_txt->rows - 1,
        (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

    clearBgr565Image(lcd_txt);

    #endif

    while(1U)
    {
        // ---------------------------------------------------------------------
        // Wait for camera image complete
        // ---------------------------------------------------------------------
        while(camera_complete_flag == 0)
        {}

        camera_complete_flag = 0;

        uint32_t interval_us = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Reset timer
        // ---------------------------------------------------------------------
        CTIMER_Reset(CTIMER0);

        // Copy timestamp
        uint32_t us1 = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Display interval on LCD
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        char str[16];
        sprintf(str, "%03ld ms", interval_us / 1000);

        textSetBgr565Colors(0x0000, 0xFFFF);
        textSetxy(0, 0);
        textPutstring(lcd_txt, str);

        EVDK_DrawWindow(0, 0, lcd_txt->cols - 1, lcd_txt->rows - 1,
            (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

        PRINTF("%s | ", str);

        #else

        PRINTF("%04d ms | ", interval_us / 1000);

        #endif
        // ---------------------------------------------------------------------
        // Image processing pipeline
        // ---------------------------------------------------------------------
        // Convert uyvy_pixel_t camera image to uint8_pixel_t image
        convertUyvyToUint8(cam, src);

        // Examples, select one!

        copyUint8Image(src, dst);
        // scale(src, dst);
        // brightness(src, dst, 100);
        // contrast(src, dst, 2.0f);

        // Convert uint8_pixel_t image to bgr888_pixel_t image for USB
        convertUint8ToBgr888(dst, usb);

        // ---------------------------------------------------------------------
        // Image on LCD display
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        convertToBgr565(usb, lcd_img);

        // Image centering
        uint32_t startx = (320U / 2U) - (EVDK_WIDTH / 2U);
        uint32_t starty = (480U / 2U) - (EVDK_HEIGHT / 2U);

        EVDK_DrawWindow(startx, starty, startx + EVDK_WIDTH - 1,
            starty + EVDK_HEIGHT - 1, (const uint8_t *)(lcd_img->data),
            lcd_img->cols * lcd_img->rows);

        #endif
        // ---------------------------------------------------------------------
        // Set flag for USB interface that a new frame is available
        // ---------------------------------------------------------------------

        g_image_available_for_usb = 1;

        // Copy timestamp
        uint32_t us2 = CTIMER_GetTimerCountValue(CTIMER0);

        // Print debug info
        PRINTF("delta: %d us\r\n", us2 - us1);
    }
}

void EVDK_ExampleTemplate(void)
{
    PRINTF("%s\r\n", __func__);

    // -------------------------------------------------------------------------
    // Local image memory allocation
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    const char *font = Dialog_plain_12;

    image_t *lcd_txt = newBgr565Image(320, font[1]);
    image_t *lcd_img = newBgr565Image(EVDK_WIDTH, EVDK_HEIGHT);

    #endif

    image_t *src = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    image_t *dst = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    // Allocate outside the loop to prevent fragmentation
    image_t *labeled = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);

    if(dst == NULL || labeled == NULL)
    {
        PRINTF("Could not allocate image memory\r\n");
        while(1)
        {}
    }

    // -------------------------------------------------------------------------
    // LCD info
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    textSetfont(font);
    textSetFlipCharacters(true);
    textSetBgr565Colors(0x0000, 0x7BEF);
    textSetxy(0, 0);
    textPutstring(lcd_txt, __func__);

    EVDK_DrawWindow(0, lcd_txt->rows, lcd_txt->cols - 1, 2 * lcd_txt->rows - 1,
        (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

    clearBgr565Image(lcd_txt);

    #endif

    uint32_t us1, us2;

    while(1U)
    {
        // ---------------------------------------------------------------------
        // Wait for camera image complete
        // ---------------------------------------------------------------------
        while(camera_complete_flag == 0)
        {}

        camera_complete_flag = 0;

        uint32_t interval_us = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Reset timer
        // ---------------------------------------------------------------------
        CTIMER_Reset(CTIMER0);

        // Copy timestamp
        us1 = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Display interval on LCD
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        char str[16];
        sprintf(str, "%03ld ms", interval_us / 1000);

        textSetBgr565Colors(0x0000, 0xFFFF);
        textSetxy(0, 0);
        textPutstring(lcd_txt, str);

        EVDK_DrawWindow(0, 0, lcd_txt->cols - 1, lcd_txt->rows - 1,
            (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

        PRINTF("%s | ", str);

        #else

        PRINTF("%04d ms | ", interval_us / 1000);

        #endif
        // ---------------------------------------------------------------------
        // Image processing pipeline
        // ---------------------------------------------------------------------
        // Convert UYVY to Uint8 for the next steps
        convertUyvyToUint8(cam, src);

        /*
        // [DEVTRACKER 1.5] START - Test UYVY->Uint8 speed (KEPT FOR LOGBOOK)
        extern void convertUyvyToUint8_cm33(const image_t *src, const image_t *dst);
        uint32_t c_start = CTIMER_GetTimerCountValue(CTIMER0);
        convertUyvyToUint8(cam, src);
        uint32_t c_end = CTIMER_GetTimerCountValue(CTIMER0);
        uint32_t asm_start = CTIMER_GetTimerCountValue(CTIMER0);
        convertUyvyToUint8_cm33(cam, dst);
        uint32_t asm_end = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF("uyvy_C: %04d us | uyvy_ASM: %04d us | ", c_end - c_start, asm_end - asm_start);
        // [DEVTRACKER 1.5] END
        */
       /*
        // [DEVTRACKER 1.7] START - Test scaleFast speed
        // 1. Time standard C scale()
        uint32_t scale_c_start = CTIMER_GetTimerCountValue(CTIMER0);
        scale(src, dst);
        uint32_t scale_c_end = CTIMER_GetTimerCountValue(CTIMER0);

        // 2. Time our scaleFast()
        uint32_t scale_fast_start = CTIMER_GetTimerCountValue(CTIMER0);
        scaleFast(src, dst);
        uint32_t scale_fast_end = CTIMER_GetTimerCountValue(CTIMER0);

        PRINTF("scale_C: %04d us | scaleFast: %04d us | ", scale_c_end - scale_c_start, scale_fast_end - scale_fast_start);
        // [DEVTRACKER 1.7] END
        */

        /*
        // [DEVTRACKER 2.5] START - Test convolveFast speed
        image_t *src_int16 = newInt16Image(EVDK_WIDTH, EVDK_HEIGHT);
        image_t *dst_int16 = newInt16Image(EVDK_WIDTH, EVDK_HEIGHT);
        image_t *msk = newInt16Image(3, 3);

        // 3x3 Laplacian edge-detection mask
        setInt16Pixel(msk, 0, 0, 0);  setInt16Pixel(msk, 1, 0, -1); setInt16Pixel(msk, 2, 0, 0);
        setInt16Pixel(msk, 0, 1, -1); setInt16Pixel(msk, 1, 1, 4);  setInt16Pixel(msk, 2, 1, -1);
        setInt16Pixel(msk, 0, 2, 0);  setInt16Pixel(msk, 1, 2, -1); setInt16Pixel(msk, 2, 2, 0);

        convertUyvyToInt16(cam, src_int16);

        uint32_t us3 = CTIMER_GetTimerCountValue(CTIMER0);
        convolveFast(src_int16, dst_int16, msk);
        uint32_t us4 = CTIMER_GetTimerCountValue(CTIMER0);

        PRINTF("convolveFast: %04d us | ", us4-us3);

        // Scale the Int16 result back to Uint8 so we can see the edges on the LCD/USB
        scaleInt16ToUint8(dst_int16, dst);

        // Free the temporary images to prevent heap exhaustion
        deleteInt16Image(src_int16);
        deleteInt16Image(dst_int16);
        deleteInt16Image(msk);
        // [DEVTRACKER 2.5] END
        */


        /*
        // [DEVTRACKER 2.6] START - Test meanFast speed
        uint32_t mean_start = CTIMER_GetTimerCountValue(CTIMER0);
        meanFast(src, dst);
        uint32_t mean_end = CTIMER_GetTimerCountValue(CTIMER0);

        PRINTF("meanFast: %04d us | ", mean_end - mean_start);
        // [DEVTRACKER 2.6] END
        */

        /*
        // [DEVTRACKER 2.7] START - Test sobelFast speed
        // Allocate int16 images for Sobel (src is already converted to int16 in previous steps)
        image_t *src_int16 = newInt16Image(EVDK_WIDTH, EVDK_HEIGHT);
        image_t *mag_int16 = newInt16Image(EVDK_WIDTH, EVDK_HEIGHT);
        
        convertUyvyToInt16(cam, src_int16);

        uint32_t sobel_start = CTIMER_GetTimerCountValue(CTIMER0);
        sobelFast(src_int16, mag_int16);
        uint32_t sobel_end = CTIMER_GetTimerCountValue(CTIMER0);

        PRINTF("sobelFast: %04d us | ", sobel_end - sobel_start);

        // Visualize the edges
        scaleInt16ToUint8(mag_int16, dst);

        deleteInt16Image(src_int16);
        deleteInt16Image(mag_int16);
        // [DEVTRACKER 2.7] END
        */

        /*
        // [DEVTRACKER 3.1] START - Test threshold2Means speed & visual
        uint32_t thresh_start = CTIMER_GetTimerCountValue(CTIMER0);
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        uint32_t thresh_end = CTIMER_GetTimerCountValue(CTIMER0);
        
        PRINTF("threshold2Means: %04d us | ", thresh_end - thresh_start);
        
        // The output is binary (0 or 1), which will look almost entirely black on screen.
        // We apply scaleFast to stretch the binary output to 0/255 for visualization.
        image_t *thresh_img = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        copyUint8Image(dst, thresh_img);
        scaleFast(thresh_img, dst);
        deleteUint8Image(thresh_img);
        // [DEVTRACKER 3.1] END
        */

        /*
        // [DEVTRACKER 3.2] START - Test thresholdOtsu speed & visual
        uint32_t otsu_start = CTIMER_GetTimerCountValue(CTIMER0);
        thresholdOtsu(src, dst, BRIGHTNESS_DARK);
        uint32_t otsu_end = CTIMER_GetTimerCountValue(CTIMER0);
        
        PRINTF("thresholdOtsu: %04d us | ", otsu_end - otsu_start);
        
        // Stretch the binary output (0/1) to 0/255 for visualization
        image_t *otsu_img = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        copyUint8Image(dst, otsu_img);
        scaleFast(otsu_img, dst);
        deleteUint8Image(otsu_img);
        // [DEVTRACKER 3.2] END
        */

                /*
        // [DEVTRACKER 3.2] START - Test thresholdOtsu (KEPT FOR LOGBOOK)
        uint32_t otsu_start = CTIMER_GetTimerCountValue(CTIMER0);
        thresholdOtsu(src, dst, BRIGHTNESS_DARK);
        uint32_t otsu_end = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF("thresholdOtsu: %04d us | ", otsu_end - otsu_start);
        image_t *otsu_img = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        copyUint8Image(dst, otsu_img);
        scaleFast(otsu_img, dst);
        deleteUint8Image(otsu_img);
        // [DEVTRACKER 3.2] END
        */

                /*
        // [DEVTRACKER 3.3] START - Test removeBorderBlobsTwoPass (KEPT FOR LOGBOOK)
        convertUyvyToUint8(cam, src);
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        image_t *morph_dst = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        uint32_t morph_start = CTIMER_GetTimerCountValue(CTIMER0);
        uint32_t res = removeBorderBlobsTwoPass(dst, morph_dst, CONNECTED_FOUR, 4096);
        uint32_t morph_end = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF("removeBorderBlobs: %04d us | status: %d | ", morph_end - morph_start, res);
        copyUint8Image(morph_dst, dst); 
        scaleFast(dst, dst);            
        deleteUint8Image(morph_dst);
        // [DEVTRACKER 3.3] END
        */

        /*
        // [DEVTRACKER 3.4] START - Test fillHolesTwoPass
        convertUyvyToUint8(cam, src);
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        
        image_t *morph_dst = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        
        uint32_t morph_start = CTIMER_GetTimerCountValue(CTIMER0);
        uint32_t res = fillHolesTwoPass(dst, morph_dst, CONNECTED_FOUR, 4096);
        uint32_t morph_end = CTIMER_GetTimerCountValue(CTIMER0);
        
        PRINTF("fillHoles: %04d us | status: %d | ", morph_end - morph_start, res);
        
        copyUint8Image(morph_dst, dst); 
        scaleFast(dst, dst);            
        
        deleteUint8Image(morph_dst);
        // [DEVTRACKER 3.4] END
        */
        /*
        // [DEVTRACKER 4.1] START - Test labelTwoPass (KEPT FOR LOGBOOK)
        convertUyvyToUint8(cam, src);
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        removeBorderBlobsTwoPass(dst, src, CONNECTED_FOUR, 4096);
        fillHolesTwoPass(src, dst, CONNECTED_FOUR, 4096);
        image_t *labeled = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        uint32_t start = CTIMER_GetTimerCountValue(CTIMER0);
        uint32_t num_blobs = labelTwoPass(dst, labeled, CONNECTED_EIGHT, 4096);
        uint32_t end = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF("labelTwoPass: %04d us | blobs: %d | ", end - start, num_blobs);
        copyUint8Image(labeled, dst);
        scaleFast(dst, dst);            
        deleteUint8Image(labeled);
        // [DEVTRACKER 4.1] END
        */

        /*
        // [DEVTRACKER 4.2] START - Test perimeter
        convertUyvyToUint8(cam, src);
        
        // Full pipeline pre-processing
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        removeBorderBlobsTwoPass(dst, src, CONNECTED_FOUR, 4096);
        fillHolesTwoPass(src, dst, CONNECTED_FOUR, 4096);
        
        image_t *labeled = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        uint32_t num_blobs = labelTwoPass(dst, labeled, CONNECTED_EIGHT, 4096);
        
        if (num_blobs > 0) {
            blobinfo_t info;
            uint32_t per_start = CTIMER_GetTimerCountValue(CTIMER0);
            perimeter(labeled, &info, 1); // Measure first blob
            uint32_t per_end = CTIMER_GetTimerCountValue(CTIMER0);
            
            PRINTF("perimeter: %04d us | val: %.2f | ", per_end - per_start, info.perimeter);
        } else {
            PRINTF("perimeter: no blobs | ");
        }
        
        // Visualize the labeled blobs
        copyUint8Image(labeled, dst);
        scaleFast(dst, dst);            
        
        deleteUint8Image(labeled);
        // [DEVTRACKER 4.2] END
        */

        /*
        // [DEVTRACKER 4.3] START - Feature Extraction (KEPT FOR LOGBOOK)
        convertUyvyToUint8(cam, src);
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        removeBorderBlobsTwoPass(dst, src, CONNECTED_FOUR, 4096);
        fillHolesTwoPass(src, dst, CONNECTED_FOUR, 4096);
        image_t *labeled = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
        uint32_t num_blobs = labelTwoPass(dst, labeled, CONNECTED_EIGHT, 4096);
        for (uint32_t i = 1; i <= num_blobs && i <= 3; i++) {
            blobinfo_t info;
            area(labeled, &info, i);
            perimeter(labeled, &info, i);
            circularity(labeled, &info, i);
            huInvariantMoments(labeled, &info, i);
            PRINTF("Blob %d | A: %d | P: %d | C: %d | Hu0: %d | Hu1: %d\r\n", 
                   i, info.area, (int)info.perimeter, (int)(info.circularity * 1000),
                   (int)(info.hu_moments[0] * 1000), (int)(info.hu_moments[1] * 1000));
        }
        copyUint8Image(labeled, dst);
        scaleFast(dst, dst);            
        deleteUint8Image(labeled);
        // [DEVTRACKER 4.3] END
        */

        // [DEVTRACKER 5.1] START - Test Convex Hull
        convertUyvyToUint8(cam, src);
        threshold2Means(src, dst, BRIGHTNESS_DARK);
        // Note: 'labeled' is already allocated at the top of this function
        uint32_t num_blobs = labelTwoPass(dst, labeled, CONNECTED_EIGHT, 4096);

        if (num_blobs > 0) {
            point_t hull[100];
            uint32_t hull_count = 0;
            
            uint32_t hull_start = CTIMER_GetTimerCountValue(CTIMER0);
            convexHull(labeled, NULL, hull, &hull_count);
            uint32_t hull_end = CTIMER_GetTimerCountValue(CTIMER0);

            PRINTF("Hull: %04d us | Points: %d | ", hull_end - hull_start, hull_count);

            // Draw the hull on the dst image
            for (uint32_t i = 0; i < hull_count; i++) {
                uint32_t j = (i + 1) % hull_count;
                drawLineUint8(dst, hull[i], hull[j], 255);
            }
        }
        // Removed deleteUint8Image(labeled); to prevent heap fragmentation
        scaleFast(dst, dst);
        // [DEVTRACKER 5.1] END


        // Convert uint8_pixel_t image to bgr888_pixel_t image for USB
        convertUint8ToBgr888(dst, usb);

        // ---------------------------------------------------------------------
        // Image on LCD display
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        convertToBgr565(usb, lcd_img);

        // Image centering
        uint32_t startx = (320U / 2U) - (EVDK_WIDTH / 2U);
        uint32_t starty = (480U / 2U) - (EVDK_HEIGHT / 2U);

        EVDK_DrawWindow(startx, starty, startx + EVDK_WIDTH - 1,
            starty + EVDK_HEIGHT - 1, (const uint8_t *)(lcd_img->data),
            lcd_img->cols * lcd_img->rows);

        #endif
        // ---------------------------------------------------------------------
        // Set flag for USB interface that a new frame is available
        // ---------------------------------------------------------------------
        g_image_available_for_usb = 1;

        // Copy timestamp
        us2 = CTIMER_GetTimerCountValue(CTIMER0);

        // Print debug info
        PRINTF("total: %d us\r\n", us2 - us1);
    }
}

void EVDK_ExampleDualcore(void)
{
    PRINTF("%s\r\n", __func__);

    PRINTF("Booting core1\r\n");
    scaleFast_dualcore_core0_init();

    // -------------------------------------------------------------------------
    // Local image memory allocation
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    const char *font = Dialog_plain_12;

    image_t *lcd_txt = newBgr565Image(320, font[1]);
    image_t *lcd_img = newBgr565Image(EVDK_WIDTH, EVDK_HEIGHT);

    #endif

    image_t *src = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    image_t *dst_fast = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    image_t *dst_dualcore = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    image_t *dst = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);

    if(dst == NULL)
    {
        PRINTF("Could not allocate image memory\r\n");
        while(1)
        {}
    }

    // -------------------------------------------------------------------------
    // LCD info
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    textSetfont(font);
    textSetFlipCharacters(true);
    textSetBgr565Colors(0x0000, 0x7BEF);
    textSetxy(0, 0);
    textPutstring(lcd_txt, __func__);

    EVDK_DrawWindow(0, lcd_txt->rows, lcd_txt->cols - 1, 2 * lcd_txt->rows - 1,
        (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

    clearBgr565Image(lcd_txt);

    #endif

    uint32_t us1, us2;

    while(1U)
    {
        // ---------------------------------------------------------------------
        // Wait for camera image complete
        // ---------------------------------------------------------------------
        while(camera_complete_flag == 0)
        {}

        camera_complete_flag = 0;

        uint32_t interval_us = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Reset timer
        // ---------------------------------------------------------------------
        CTIMER_Reset(CTIMER0);

        // ---------------------------------------------------------------------
        // Display interval on LCD
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        char str[16];
        sprintf(str, "%03ld ms", interval_us / 1000);

        textSetBgr565Colors(0x0000, 0xFFFF);
        textSetxy(0, 0);
        textPutstring(lcd_txt, str);

        EVDK_DrawWindow(0, 0, lcd_txt->cols - 1, lcd_txt->rows - 1,
            (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

        PRINTF("%s | ", str);

        #else

        PRINTF("%04d ms | ", interval_us / 1000);

        #endif
        // ---------------------------------------------------------------------
        // Image processing pipeline
        // ---------------------------------------------------------------------
        // Convert uyvy_pixel_t camera image to uint8_pixel_t image
        convertUyvyToUint8(cam, src);

        // Prepare
        clearUint8Image(dst);

        us1 = CTIMER_GetTimerCountValue(CTIMER0);
        scale(src, dst);
        us2 = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF("%04d us", us2-us1);

        // Prepare
        clearUint8Image(dst_fast);

        us1 = CTIMER_GetTimerCountValue(CTIMER0);
        scaleFast(src, dst_fast);
        us2 = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF(" | %04d us", us2-us1);

        // Prepare
        clearUint8Image(dst_dualcore);

        us1 = CTIMER_GetTimerCountValue(CTIMER0);
        scaleFast_dualcore(src, dst_dualcore);
        us2 = CTIMER_GetTimerCountValue(CTIMER0);
        PRINTF(" | %04d us", us2-us1);

        // Select one
        // convertUint8ToBgr888(dst, usb);
        // convertUint8ToBgr888(dst_fast, usb);
        convertUint8ToBgr888(dst_dualcore, usb);

        // ---------------------------------------------------------------------
        // Image on LCD display
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        convertToBgr565(usb, lcd_img);

        // Image centering
        uint32_t startx = (320U / 2U) - (EVDK_WIDTH / 2U);
        uint32_t starty = (480U / 2U) - (EVDK_HEIGHT / 2U);

        EVDK_DrawWindow(startx, starty, startx + EVDK_WIDTH - 1,
            starty + EVDK_HEIGHT - 1, (const uint8_t *)(lcd_img->data),
            lcd_img->cols * lcd_img->rows);

        #endif
        // ---------------------------------------------------------------------
        // Set flag for USB interface that a new frame is available
        // ---------------------------------------------------------------------
        g_image_available_for_usb = 1;

        PRINTF(" \r\n");
    }
}

void EVDK_FinalAssignment(void)
{
    PRINTF("%s\r\n", __func__);

    // -------------------------------------------------------------------------
    // Local image memory allocation
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    const char *font = Dialog_plain_12;

    image_t *lcd_txt = newBgr565Image(320, font[1]);
    image_t *lcd_img = newBgr565Image(EVDK_WIDTH, EVDK_HEIGHT);

    #endif

    image_t *src = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    image_t *dst = newUint8Image(EVDK_WIDTH, EVDK_HEIGHT);
    
    // Allocate pyramid images ONCE to prevent heap fragmentation
    image_t *small = newUint8Image(EVDK_WIDTH / 4, EVDK_HEIGHT / 4);
    image_t *binary = newUint8Image(EVDK_WIDTH / 4, EVDK_HEIGHT / 4);
    image_t *labeled = newUint8Image(EVDK_WIDTH / 4, EVDK_HEIGHT / 4);

    if(dst == NULL || small == NULL || binary == NULL || labeled == NULL)
    {
        PRINTF("Could not allocate image memory\r\n");
        while(1)
        {}
    }

    // -------------------------------------------------------------------------
    // LCD info
    // -------------------------------------------------------------------------
    #if (LCD_PAR_S035 == 1)

    textSetfont(font);
    textSetFlipCharacters(true);
    textSetBgr565Colors(0x0000, 0x7BEF);
    textSetxy(0, 0);
    textPutstring(lcd_txt, __func__);

    EVDK_DrawWindow(0, lcd_txt->rows, lcd_txt->cols - 1, 2 * lcd_txt->rows - 1,
        (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

    clearBgr565Image(lcd_txt);

    #endif

    while(1U)
    {
        // ---------------------------------------------------------------------
        // Wait for camera image complete
        // ---------------------------------------------------------------------
        while(camera_complete_flag == 0)
        {}

        camera_complete_flag = 0;

        uint32_t interval_us = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Reset timer
        // ---------------------------------------------------------------------
        CTIMER_Reset(CTIMER0);

        // Copy timestamp
        uint32_t us1 = CTIMER_GetTimerCountValue(CTIMER0);

        // ---------------------------------------------------------------------
        // Display interval on LCD
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        char str[16];
        sprintf(str, "%03ld ms", interval_us / 1000);

        textSetBgr565Colors(0x0000, 0xFFFF);
        textSetxy(0, 0);
        textPutstring(lcd_txt, str);

        EVDK_DrawWindow(0, 0, lcd_txt->cols - 1, lcd_txt->rows - 1,
            (const uint8_t *)(lcd_txt->data), lcd_txt->cols * lcd_txt->rows);

        PRINTF("%s | ", str);

        #else

        PRINTF("%04d ms | ", interval_us / 1000);

        #endif
        // ---------------------------------------------------------------------
        // Image processing pipeline
        // ---------------------------------------------------------------------
        // 1. Convert uyvy_pixel_t camera image to uint8_pixel_t image
        convertUyvyToUint8(cam, src);

        // 2. Downscale to 40x30 (Pyramid) to save processing time
        zoomFactor(src, small, 0, 0, EVDK_WIDTH, EVDK_HEIGHT, ZOOM_OUT, 4);

        // 3. Segmentation & Morphology on the small image
        threshold2Means(small, binary, BRIGHTNESS_DARK);
        removeBorderBlobsTwoPass(binary, small, CONNECTED_FOUR, 4096);
        fillHolesTwoPass(small, binary, CONNECTED_FOUR, 4096);

        // 4. Labeling
        uint32_t num_blobs = labelTwoPass(binary, labeled, CONNECTED_EIGHT, 4096);

        // 5. Feature Extraction & Classification
        //devTacker-6.1
        // char result_str[64] = "Unknown";
        
        // [DEVTRACKER 6.2] Multi-blob declarations
        char overlay[64] = "";
        const char *seen[3] = {NULL, NULL, NULL};
        int n_seen = 0;

        // devTracker-6.1
        /*
        // Find the LARGEST blob (to ignore noise)
        uint32_t largest_blob = 0;
        uint32_t max_area = 0;
        for (uint32_t i = 1; i <= num_blobs; i++) {
            blobinfo_t info;
            area(labeled, &info, i);
            if (info.area > max_area) {
                max_area = info.area;
                largest_blob = i;
            }
        }
        
        // Classify the largest blob
        if (largest_blob > 0 && max_area >= 10) {
            blobinfo_t info;
            area(labeled, &info, largest_blob);
            perimeter(labeled, &info, largest_blob);
            circularity(labeled, &info, largest_blob);
            
            int is_known = 0;
            // Final tuned thresholds based on your 2-minute stress test
            if (info.circularity > 0.95f) {
                sprintf(result_str, "Circle");
                is_known = 1;
            } else if (info.circularity > 0.78f) {
                sprintf(result_str, "Square");
                is_known = 1;
            } else if (info.circularity > 0.45f) {
                sprintf(result_str, "Triangle");
                is_known = 1;
            } else {
                sprintf(result_str, "Unknown");
            }
            
            // ONLY print to serial if it's a known shape
            if (is_known) {
                PRINTF("Detected: %s | C: %d | Area: %d\r\n", result_str, (int)(info.circularity * 100), info.area);
            }
        }
        */


                // [DEVTRACKER 6.2] Per-blob classification loop
        for (uint32_t i = 1; i <= num_blobs; i++) {
            blobinfo_t info;
            area(labeled, &info, i);
            if (info.area < 10) continue;

            perimeter(labeled, &info, i);
            circularity(labeled, &info, i);

            const char *full = NULL;
            const char *short_tok = NULL;
            if (info.circularity > 0.95f) {
                full = "Circle";   short_tok = "Cir";
            } else if (info.circularity > 0.78f) {
                full = "Square";   short_tok = "Sq";
            } else if (info.circularity > 0.45f) {
                full = "Triangle"; short_tok = "Tri";
            } else {
                continue; // unknown: silent serial + overlay
            }

            // Serial: one line per blob
            PRINTF("Detected: %s | C: %d | Area: %d\r\n",
                   full, (int)(info.circularity * 100), info.area);

            // Dedupe for overlay (first appearance wins)
            int already = 0;
            for (int k = 0; k < n_seen; k++) {
                if (strcmp(seen[k], full) == 0) { already = 1; break; }
            }
            if (!already && n_seen < 3) {
                seen[n_seen++] = full;
                if (overlay[0] != '\0') strcat(overlay, ", ");
                strcat(overlay, short_tok);
            }
        }

        if (overlay[0] == '\0') {
            strcpy(overlay, "Unknown");
        }

        // 6. Draw the result text directly onto the source image (no copy needed)
        textSetfont(Dialog_plain_12);
        textSetUint8Colors(0, 255); // Black background, white text
        textSetxy(10, 10);
        // devTracker-6.1
        // textPutstring(src, result_str);
        
        //devTracker-6.2
        textPutstring(src, overlay);

        // 7. Convert uint8_pixel_t image to bgr888_pixel_t image for USB
        convertUint8ToBgr888(src, usb);

        // ---------------------------------------------------------------------
        // Image on LCD display
        // ---------------------------------------------------------------------
        #if (LCD_PAR_S035 == 1)

        convertToBgr565(usb, lcd_img);

        // Image centering
        uint32_t startx = (320U / 2U) - (EVDK_WIDTH / 2U);
        uint32_t starty = (480U / 2U) - (EVDK_HEIGHT / 2U);

        EVDK_DrawWindow(startx, starty, startx + EVDK_WIDTH - 1,
            starty + EVDK_HEIGHT - 1, (const uint8_t *)(lcd_img->data),
            lcd_img->cols * lcd_img->rows);

        #endif
        // ---------------------------------------------------------------------
        // Set flag for USB interface that a new frame is available
        // ---------------------------------------------------------------------

        g_image_available_for_usb = 1;

        // Copy timestamp
        uint32_t us2 = CTIMER_GetTimerCountValue(CTIMER0);

        // Print debug info
        PRINTF("delta: %d us\r\n", us2 - us1);
    }
}

// $$ main_extra_functions >
// < main_extra_functions $$
