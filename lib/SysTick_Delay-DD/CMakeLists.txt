
add_library(systick-tim-del STATIC timer-del.c)
target_include_directories(systick-tim-del PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
