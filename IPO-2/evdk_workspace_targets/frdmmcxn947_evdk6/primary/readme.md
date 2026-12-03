# FRDM-MCXN947 EVDK Core 0 project

## Project description

This project demonstrates the following features:

- Use smartDMA to get image data from camera interface
- Use USB in UVC mode to stream images to a laptop
- Optionally use 16-bit FlexIO LCD interface to display the captured image
- Use EVDK image processing library
- Use secondary Micro Cortex-M33 core to offload image processing tasks
- Use the mailbox module for inter-core communication

## References

This project is based on the following SDK examples:

- frdmmcxn947_camera_flexio_mculcd
- frdmmcxn947_mailbox_mutex_primary_core
