Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = $PSScriptRoot

$Groups = @{
    "Priority A" = @(
        "evdk_operators/image_fundamentals.c"
        "evdk_operators/histogram_operations.c"
        "evdk_operators/nonlinear_filters.c"
        "evdk_operators/spatial_filters.c"
        "evdk_operators/segmentation.c"
        "evdk_operators/morphological_filters.c"
        "evdk_operators/mensuration.c"
        "evdk_operators/transforms.c"
        "evdk_operators/transforms.h"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/main.c"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/scalefast/scalefast_dualcore_core0.c"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/clearuint8image_cm33.s"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/convertuyvytouint8_cm33.s"
        "evdk_workspace_apps/evdk_unit_test/main.c"
        "evdk_workspace_apps/evdk_unit_test/test_transforms.c"
        "evdk_workspace_apps/evdk_unit_test/test_transforms.h"
    )
    "Priority B" = @(
        "evdk_operators/image.h"
        "evdk_operators/image_fundamentals.h"
        "evdk_operators/segmentation.h"
        "evdk_operators/mensuration.h"
        "evdk_operators/operators.h"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/main.h"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/scalefast/scalefast_dualcore_core0.h"
    )
    "Priority C" = @(
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/CMakeLists.txt"
        "evdk_workspace_targets/frdmmcxn947_evdk6/secondary/CMakeLists.txt"
        "evdk_workspace_apps/evdk_unit_test/CMakeLists.txt"
        "evdk_workspace_apps/evdk_webcam/CMakeLists.txt"
        "evdk_workspace_apps/evdk_histogram_webcam/CMakeLists.txt"
        "flash.jlink"
        ".gitignore"
        "src/build_target.ps1"
        "src/flash_target.ps1"
        "src/capture_serial.ps1"
        "src/capture_detection.ps1"
    )
    "Priority D" = @(
        "evdk_workspace_apps/evdk_webcam/main.cpp"
        "evdk_workspace_apps/evdk_histogram_webcam/main.cpp"
    )
    "Priority E" = @(
        "evdk_workspace_targets/frdmmcxn947_evdk6/secondary/scalefast/scalefast_dualcore_core1.c"
        "evdk_workspace_targets/frdmmcxn947_evdk6/secondary/scalefast/scalefast_dualcore_core1.h"
        "evdk_workspace_targets/frdmmcxn947_evdk6/secondary/main.c"
    )
    "Priority F" = @(
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/usb/usb_device_descriptor.c"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/usb/usb_device_descriptor.h"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/usb/usb_device_config.h"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/usb/uvc_camera.c"
    )
    "Priority G" = @(
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/rotate180_cm33.s"
        "evdk_workspace_targets/frdmmcxn947_evdk6/primary/asm/scalefast_cm33.s"
    )
    "Priority H" = @(
        "evdk_operators/graphics_algorithms.c"
    )
}

$copied = 0
$missing = @()

foreach ($folder in ($Groups.Keys | Sort-Object)) {
    $destRoot = Join-Path $RepoRoot $folder
    New-Item -ItemType Directory -Path $destRoot -Force | Out-Null

    foreach ($relPath in $Groups[$folder]) {
        $src = Join-Path $RepoRoot ($relPath -replace '/', '\')
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) {
            $missing += "$folder : $relPath"
            continue
        }
        $dest = Join-Path $destRoot ($relPath -replace '/', '\')
        $destDir = Split-Path -Parent $dest
        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        Copy-Item -LiteralPath $src -Destination $dest -Force
        $copied++
    }
}

Write-Host "Copied: $copied files"
if ($missing.Count -gt 0) {
    Write-Warning "Missing ($($missing.Count)):"
    $missing | ForEach-Object { Write-Warning "  $_" }
}