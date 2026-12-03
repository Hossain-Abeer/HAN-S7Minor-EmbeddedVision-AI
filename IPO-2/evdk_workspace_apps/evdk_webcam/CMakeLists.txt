cmake_minimum_required(VERSION 3.10)

project(evdk_webcam)
add_compile_definitions(-D__EVDK_MAJOR__=6)
add_compile_definitions(-D__EVDK_MINOR__=0)

find_package(OpenCV REQUIRED)

include_directories(${OpenCV_INCLUDE_DIRS})

add_executable(evdk_webcam main.cpp)

target_link_libraries(evdk_webcam ${OpenCV_LIBS})
