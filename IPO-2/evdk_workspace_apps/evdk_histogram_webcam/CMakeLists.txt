cmake_minimum_required(VERSION 3.10)

project(evdk_histogram_webcam)
add_compile_definitions(-D__EVDK_MAJOR__=6)
add_compile_definitions(-D__EVDK_MINOR__=0)

set(EVDK_OPERATORS_SRC_FOLDER "../../evdk_operators")

find_package(OpenCV REQUIRED)

include_directories(${EVDK_OPERATORS_SRC_FOLDER})
include_directories(${OpenCV_INCLUDE_DIRS})

file(GLOB EVDK_OPERATOR_SOURCES ${EVDK_OPERATORS_SRC_FOLDER}/*.c)

add_executable(evdk_histogram_webcam
${EVDK_OPERATOR_SOURCES}
main.cpp
)

target_link_libraries(evdk_histogram_webcam ${OpenCV_LIBS})
