
#include "serial-PC.h"

void uart2_sm_read(void *data, uint32_t len) {
    uint8_t *mod_data = (uint8_t*)data;
    for(uint32_t idx = 0U; idx < len; idx++) {
        mod_data[idx] = uart2_sm_get_8b();
        if(mod_data[idx] == 0U) {
            break;
        }
    }

    return;
}

void uart2_sm_write(const void *data, uint32_t len) {
    const uint8_t *mod_data = (uint8_t*)data;
    for(uint32_t idx = 0U; idx < len; idx++) {
        if(mod_data[idx] == 0U) {
            break;
        }
        uart2_sm_put_8b(mod_data[idx]);
    }

    return;
}

void uart2_sm_put_8b(uint8_t byte) {
    while((USART2->SR & MASK_USART2_SR_TXE) == 0U);
    USART2->DR = byte;
    return;
}

uint8_t uart2_sm_get_8b(void) {
    while((USART2->SR & MASK_USART2_SR_RXNE) == 0U);
    return USART2->DR;
}

void uart2_sm_init(uint32_t baudrate) {
    RCC->AHB1ENR |= MASK_RCC_AHB1ENR_PORTA;
    GPIOA->MODER |= MASK_GPIOA_MODER_USART2_SET;
    GPIOA->AFR[0] |= (MASK_GPIOA_AFRL_USART2_AF7_PA2 | MASK_GPIOA_AFRL_USART2_AF7_PA3);
    RCC->APB1ENR |= MASK_RCC_APB1ENR_USART2;

    USART2->BRR = uart2_sm_baudrate(SYS_CLK, baudrate);
    USART2->CR1 |= (MASK_USART2_CR1_RE | MASK_USART2_CR1_TE);
    USART2->CR1 |= MASK_USART2_CR1_UE;

    return;
}

void uart2_sm_deinit(void) {
    RCC->AHB1ENR &= ~MASK_RCC_AHB1ENR_PORTA;
    GPIOA->MODER &= ~MASK_GPIOA_MODER_USART2_SET;
    RCC->APB1ENR &= ~MASK_RCC_APB1ENR_USART2;

    return;
}

static inline uint16_t uart2_sm_baudrate(uint32_t clk, uint32_t baud) {
    return ((clk + (baud/2U))/baud);
}
