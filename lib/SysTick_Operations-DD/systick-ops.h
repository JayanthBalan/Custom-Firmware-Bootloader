
#ifndef TIMER_DEL_H
#define TIMER_DEL_H

#include <stdint.h>
#include "core_cm4.h"

#define CYCLES_PER_US 16UL

void systick_blocking_delay(uint32_t delay, uint32_t repeats);

#endif
