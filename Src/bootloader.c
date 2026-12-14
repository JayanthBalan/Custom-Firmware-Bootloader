
#include "bootloader.h"

__attribute__((naked, noreturn))
void bootloader_branch(uint32_t app_msp, uint32_t reset_entry) {
    __asm volatile(
        "MSR MSP, R0  \n"
        "BX R1        \n"
    );
}
