cmake_minimum_required(VERSION 3.20)
project(ptcore VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(PTCORE_BUILD_TESTS "Build GoogleTest suite" OFF)
option(PTCORE_SANITIZE "Build with AddressSanitizer + UndefinedBehaviorSanitizer" OFF)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release)
endif()

add_library(ptcore_lib STATIC src/tokenize.cpp src/bm25.cpp src/vector_index.cpp src/fusion.cpp src/graph.cpp)
target_include_directories(ptcore_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
if(MSVC)
  target_compile_options(ptcore_lib PRIVATE /W4)
else()
  target_compile_options(ptcore_lib PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
  # No fused multiply-add: scores must be bit-identical to the Python reference on every CPU
  # (found by the Hypothesis parity test on Apple Silicon, where Clang contracts a*b+c by default).
  target_compile_options(ptcore_lib PRIVATE -ffp-contract=off)
endif()
if(PTCORE_SANITIZE)
  target_compile_options(ptcore_lib PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer -O1 -g)
  target_link_options(ptcore_lib PUBLIC -fsanitize=address,undefined)
endif()

# Python extension (built by scikit-build-core during `pip install ./engine`).
if(SKBUILD)
  set(PYBIND11_FINDPYTHON ON)
  find_package(pybind11 CONFIG REQUIRED)
  pybind11_add_module(_ptcore bindings/module.cpp)
  target_link_libraries(_ptcore PRIVATE ptcore_lib)
  install(TARGETS _ptcore LIBRARY DESTINATION ptcore)
endif()

if(PTCORE_BUILD_TESTS)
  include(FetchContent)
  FetchContent_Declare(googletest URL https://github.com/google/googletest/archive/refs/tags/v1.15.2.tar.gz
                       DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
  set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
  set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
  FetchContent_MakeAvailable(googletest)
  enable_testing()
  add_executable(ptcore_tests tests/test_tokenize.cpp tests/test_retrieval.cpp tests/test_graph.cpp)
  target_link_libraries(ptcore_tests PRIVATE ptcore_lib GTest::gtest_main)
  include(GoogleTest)
  gtest_discover_tests(ptcore_tests)
endif()
