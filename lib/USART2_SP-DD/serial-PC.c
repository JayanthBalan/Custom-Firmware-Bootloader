
#include "serial-PC.h"

static inline uint16_t uart2_baudrate(uint32_t clk, uint32_t baud);

uint32_t uart2_read(void *data, uint32_t len) {
    uint32_t read = 0U;
    uint8_t *mod_data = (uint8_t*)data;
    for(uint32_t idx = 0U; idx < len; idx++) {
        mod_data[idx] = uart2_get_8b();
        read++;
    }

    return read;
}

uint32_t uart2_write(const void *data, uint32_t len) {
    uint32_t written = 0U;
    const uint8_t *mod_data = (uint8_t*)data;
    for(uint32_t idx = 0U; idx < len; idx++) {
        written++;
        uart2_put_8b(mod_data[idx]);
    }

    return written;
}

void uart2_put_8b(uint8_t byte) {
    while((USART2->SR & MASK_USART2_SR_TXE) == 0U);
    USART2->DR = byte;
    return;
}

uint8_t uart2_get_8b_nonblock(uint8_t *status) {
    *status = 1U;
    if((USART2->SR & MASK_USART2_SR_RXNE) == 0U) {
        *status = 0U;
        return 0xFFU;
    }
    return (uint8_t)(USART2->DR);
}

uint8_t uart2_get_8b(void) {
    while((USART2->SR & MASK_USART2_SR_RXNE) == 0U);
    return (uint8_t)(USART2->DR);
}

void uart2_init(uint32_t baudrate) {
    RCC->AHB1ENR |= MASK_RCC_AHB1ENR_PORTA;
    GPIOA->MODER |= MASK_GPIOA_MODER_USART2_SET;
    GPIOA->AFR[0] |= (MASK_GPIOA_AFRL_USART2_AF7_PA2 | MASK_GPIOA_AFRL_USART2_AF7_PA3);
    RCC->APB1ENR |= MASK_RCC_APB1ENR_USART2;

    USART2->BRR = uart2_baudrate(SYS_CLK, baudrate);
    USART2->CR1 |= (MASK_USART2_CR1_RE | MASK_USART2_CR1_TE);
    USART2->CR1 |= MASK_USART2_CR1_UE;

    return;
}

void uart2_deinit(void) {
    GPIOA->MODER &= ~MASK_GPIOA_MODER_USART2_SET;
    RCC->AHB1ENR &= ~MASK_RCC_AHB1ENR_PORTA;
    RCC->APB1ENR &= ~MASK_RCC_APB1ENR_USART2;

    return;
}

static inline uint16_t uart2_baudrate(uint32_t clk, uint32_t baud) {
    return ((clk + (baud/2U))/baud);
}
