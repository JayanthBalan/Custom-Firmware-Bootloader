
#ifndef SERIAL_PC_H
#define SERIAL_PC_H

#include <stdint.h>
#include "stm32f4xx.h"

#define SYS_CLK 16000000UL
#define MASK_RCC_APB1ENR_USART2 (1U << 17)
#define MASK_RCC_AHB1ENR_PORTA (1U)
#define MASK_GPIOA_MODER_USART2_SET (0x0AU << 4)
#define MASK_GPIOA_AFRL_USART2_AF7_PA2 (7U << 8)
#define MASK_GPIOA_AFRL_USART2_AF7_PA3 (7U << 12)
#define MASK_USART2_CR1_UE (1U << 13)
#define MASK_USART2_CR1_RE (1U << 2)
#define MASK_USART2_CR1_TE (1U << 3)
#define MASK_USART2_SR_RXNE (1U << 5)
#define MASK_USART2_SR_TXE (1U << 7)
#define DEFAULT_UART_BAUDRATE 9600U

void uart2_sm_init(uint32_t baudrate);
void uart2_sm_deinit(void);
uint8_t uart2_sm_get_8b(void);
void uart2_sm_put_8b(uint8_t byte);
void uart2_sm_read(void *data, uint32_t len);
void uart2_sm_write(const void *data, uint32_t len);
static inline uint16_t uart2_sm_baudrate(uint32_t clk, uint32_t baud);

#endif
