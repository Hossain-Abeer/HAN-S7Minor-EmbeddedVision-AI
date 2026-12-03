cmake_minimum_required(VERSION 3.10)

project(evdk_unit_test)
add_compile_definitions(-D__EVDK_MAJOR__=6)
add_compile_definitions(-D__EVDK_MINOR__=0)

set(PROJECT_SRC_FOLDER        ".")
set(EVDK_OPERATORS_SRC_FOLDER "../../evdk_operators")
set(UNITY_SRC_FOLDER          "Unity/src")

include_directories(${PROJECT_SRC_FOLDER})
include_directories(${EVDK_OPERATORS_SRC_FOLDER})
include_directories(${UNITY_SRC_FOLDER})

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED TRUE)

add_compile_definitions(UNITY_INCLUDE_CONFIG_H)

file(GLOB PROJECT_SOURCES ${PROJECT_SRC_FOLDER}/*.c)
file(GLOB EVDK_OPERATOR_SOURCES ${EVDK_OPERATORS_SRC_FOLDER}/*.c)
file(GLOB UNITY_SOURCES ${UNITY_SRC_FOLDER}/*.c)

add_executable(evdk_unit_test
${PROJECT_SOURCES}
${EVDK_OPERATOR_SOURCES}
${UNITY_SOURCES}
)

target_link_libraries(evdk_unit_test PRIVATE m)
