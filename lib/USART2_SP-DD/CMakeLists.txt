
add_library(serial-pc STATIC serial-PC.c)
target_include_directories(serial-pc PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
