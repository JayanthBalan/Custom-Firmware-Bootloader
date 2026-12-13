
add_library(systick-ops STATIC systick-ops.c)
target_include_directories(systick-ops PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
