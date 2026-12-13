
add_library(serial-pc-ops STATIC serial-PC.c)
target_include_directories(serial-pc-ops PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
