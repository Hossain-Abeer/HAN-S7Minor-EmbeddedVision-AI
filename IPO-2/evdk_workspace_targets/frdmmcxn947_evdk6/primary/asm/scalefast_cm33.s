        .syntax unified
        .cpu cortex-m33
        .fpu fpv5-sp-d16
        .thumb

        .section .text.scaleFast_cm33
        .weak scaleFast_cm33
        .type scaleFast_cm33, %function

scaleFast_cm33:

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

        // $$ scaleFast_cm33 >
        // Remove this block when implementation starts

        // Implement this function

        // < scaleFast_cm33 $$

        BX lr
