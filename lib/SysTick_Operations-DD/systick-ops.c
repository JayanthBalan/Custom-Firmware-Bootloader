
#include "systick-ops.h"

static volatile uint32_t systick_counter;

void SystickIntHandler(void) {
    systick_counter++;

    return;
}

void systick_blocking_delay(uint32_t delay, uint32_t repeats) {
    SysTick->CTRL = 0U;
    SysTick->LOAD = (uint32_t)((delay*CYCLES_PER_US) + 1U);
    SysTick->VAL = 0U;

    systick_counter = 0U;

    SysTick->CTRL |= (SysTick_CTRL_ENABLE_Msk | SysTick_CTRL_CLKSOURCE_Msk | SysTick_CTRL_TICKINT_Msk);

    while(systick_counter <= repeats);
    systick_counter = 0U;

    return;
}
