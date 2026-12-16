cmake_minimum_required(VERSION 3.16)
project(sigscan CXX C)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)

# miniz 3.x (модульные исходники, статическая либа)
add_library(miniz STATIC
    third_party/miniz/miniz.c
    third_party/miniz/miniz_tdef.c
    third_party/miniz/miniz_tinfl.c
    third_party/miniz/miniz_zip.c)
target_include_directories(miniz PUBLIC third_party/miniz)

add_executable(sigscan
    src/main.cpp
    src/search.cpp
    src/scanner.cpp)
target_link_libraries(sigscan PRIVATE miniz)

if(MSVC)
    target_compile_options(sigscan PRIVATE /W4 /utf-8)
endif()
