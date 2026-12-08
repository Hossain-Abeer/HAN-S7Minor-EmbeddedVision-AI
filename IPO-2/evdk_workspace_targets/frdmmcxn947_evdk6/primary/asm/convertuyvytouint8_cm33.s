/**
  ******************************************************************************
  * File    convertuyvytouint8_cm33.s
  * Authors ...
  * Date    ...
  * Brief   ARM Cortex-M33 assembler routine to copy and convert a UYVY image
  *         to a uint8 image.
  *         Assumptions:
  *             - aligned data
  *             - number of bytes is divisible by 8
  *
  *         ARM Cortex-M33 instruction set can be found here:
  *         https://developer.arm.com/documentation/100235/0100
  *
  *         Note: For using this function declare the following function
  *               prototype external in the project:
  *
  *               extern void convertuyvytouint8_cm33(image_t *src, image_t *dst);
  *
  *         Example usage:
  *
  *               convertuyvytouint8_cm33(src, dst);
  *
  *
  * Copyright (C) 2024 HAN University of Applied Sciences. All Rights Reserved.
  *
  * Permission is hereby granted, free of charge, to any person obtaining a
  * copy of this software and associated documentation files (the "Software"),
  * to deal in the Software without restriction, including without limitation
  * the rights to use, copy, modify, merge, publish, distribute, sublicense,
  * and/or sell copies of the Software, and to permit persons to whom the
  * Software is furnished to do so, subject to the following conditions:
  *
  * The above copyright notice and this permission notice shall be included in
  * all copies or substantial portions of the Software.
  *
  * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
  * FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
  * IN THE SOFTWARE.
  ******************************************************************************
  */
        .syntax unified
        .cpu cortex-m33
        .fpu fpv5-sp-d16
        .thumb

        .section .text.convertUyvyToUint8_cm33
        .weak convertUyvyToUint8_cm33
        .type convertUyvyToUint8_cm33, %function

convertUyvyToUint8_cm33:

        // r0-r3 : function arguments and scratch registers
        //         caller-saved: must be saved before this procedure is called
        //         r0-r1 are also the result registers
        // r4-r11: local variables
        //         callee-saved: must be saved by this procedure
        // r12   : scratch register
        //         caller-saved: must be saved before this procedure is called
        // r13   : Stack Pointer
        // r14   : Link Register
        // r15   : Program Counter

        // $$ convertUyvyToUint8_cm33 >
        // [DEVTRACKER 1.5] START - stub5: UYVY to Uint8 extraction (LSR + BFI)
        PUSH    {r4-r9}                // Save callee-saved registers we use
        MOV     r12, r1                // r12 = dst image_t pointer (caller-saved)
        LDMIA   r0, {r0-r3}            // r0=rows, r1=cols, r2=type, r3=src->data
        MUL     r1, r0, r1             // r1 = total number of pixels
        LDR     r4, [r12, #12]         // r4 = dst->data pointer

    convert_loop:
        LDR     r5, [r3], #4           // Load 32 bits (pixels 0-1)
        LDR     r6, [r3], #4           // Load 32 bits (pixels 2-3)

        LSR     r7, r5, #8             // r7 bits 0-7 = high byte of word 0 (Y0)
        LSR     r8, r5, #24            // r8 bits 0-7 = high byte of word 1 (Y1)
        BFI     r7, r8, #8, #8         // r7 bits 0-15 = [Y1][Y0]

        LSR     r8, r6, #8             // r8 bits 0-7 = high byte of word 2 (Y2)
        LSR     r9, r6, #24            // r9 bits 0-7 = high byte of word 3 (Y3)
        BFI     r8, r9, #8, #8         // r8 bits 0-15 = [Y3][Y2]

        ORR     r7, r7, r8, LSL #16    // r7 = [Y3][Y2][Y1][Y0] (4 bytes)
        STR     r7, [r4], #4           // Store 4 Y bytes, advance dst

        SUBS    r1, r1, #4             // Decrement pixel count by 4
        BNE     convert_loop

        POP     {r4-r9}
        // [DEVTRACKER 1.5] END
        // < convertUyvyToUint8_cm33 $$

        BX lr
