
#ifndef TIMER_DEL_H
#define TIMER_DEL_H

#include "core_cm4.h"

#define CYCLES_PER_MS 16000UL

void systick_blocking_delay(uint32_t delay, uint32_t repeats);

#endif
