
#ifndef CRC_OPS_H
#define CRC_OPS_H

#include <stdint.h>
#include "stm32f4xx.h"

#define RCC_CRC_EN_POS 12U

void crc_init(void);
void crc_deinit(void);
void crc_reg_empty(void);
void crc_reg_put(uint32_t value);
uint32_t crc_reg_get(void);

#endif
