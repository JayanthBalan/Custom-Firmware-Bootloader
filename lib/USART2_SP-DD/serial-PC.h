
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

void uart2_init(uint32_t baudrate);
void uart2_deinit(void);
uint8_t uart2_get_8b(void);
uint8_t uart2_get_8b_nonblock(uint8_t *status);
void uart2_put_8b(uint8_t byte);
uint32_t uart2_read(void *data, uint32_t len);
uint32_t uart2_write(const void *data, uint32_t len);

#endif
