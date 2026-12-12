
add_library(flash-ops STATIC flash-ops.c)
target_include_directories(flash-ops PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
