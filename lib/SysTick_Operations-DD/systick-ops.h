
#ifndef SYSTICK_OPS_H
#define SYSTICK_OPS_H

#include <stdint.h>
#include "stm32f4xx.h"

#define CYCLES_PER_US 16UL

void systick_init(uint32_t unit_time_us);
uint32_t systick_gettime(void);
void systick_deinit(void);
void systick_blocking_delay(uint32_t delay, uint32_t repeats);

#endif
