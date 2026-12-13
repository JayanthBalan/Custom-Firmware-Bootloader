
add_library(crc-ops STATIC crc-ops.c)
target_include_directories(crc-ops PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
