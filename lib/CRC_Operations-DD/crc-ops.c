
#include "crc-ops.h"

void crc_init(void) {
    RCC->AHB1ENR |= (1UL << RCC_CRC_EN_POS);

    return;
}

void crc_deinit(void) {
    RCC->AHB1ENR &= ~(1UL << RCC_CRC_EN_POS);

    return;
}

void crc_reg_empty(void) {
    CRC->CR = 1UL;

    return;
}

void crc_reg_put(uint32_t value) {
    CRC->DR = value;

    return;
}

uint32_t crc_reg_get(void) {
    return CRC->DR;
}
