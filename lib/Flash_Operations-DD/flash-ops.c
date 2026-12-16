
#include "flash-ops.h"

static uint8_t erase_sector(uint8_t sector);
static inline void flash_bsy_wait(void);
static inline uint16_t error_detect(void);

void flash_init(void) {
    FLASH->KEYR = FLASH_KEYR_1;
    __NOP();
    FLASH->KEYR = FLASH_KEYR_2;

    flash_bsy_wait();
    FLASH->SR = FLASH_ERROR_FLAGS;
    FLASH->CR &= ~(3UL << 8U);

    return;
}

void flash_deinit(void) {
    FLASH->CR &= ~(FLASH_CR_PG | FLASH_CR_SER);
    FLASH->CR |= FLASH_CR_LOCK;

    return;
}

static inline uint16_t error_detect(void) {
    uint16_t status = FLASH->SR & FLASH_ERROR_FLAGS;
    if(status != 0U) {
        FLASH->SR = status;
    }

    return status;
}

static inline void flash_bsy_wait(void) {
    while((FLASH->SR & FLASH_SR_BSY) != 0U);

    return;
}

uint8_t flash_erase_sectors(uint8_t sectors) {
    uint8_t unfinished_sectors = sectors;

    for(uint8_t pos = 0U; pos < 8U; pos++) {
        if(((sectors >> pos) & 1U) == 1U) {
            if(erase_sector(pos) == 0U) {
                unfinished_sectors &= ~(1U << pos);
            }
        }
    }

    return unfinished_sectors;
}

static uint8_t erase_sector(uint8_t sector) {
    flash_bsy_wait();
    FLASH->CR |= FLASH_CR_SER;
    FLASH->CR &= ~((0x0FUL) << 3U);
    FLASH->CR |= (((uint32_t)sector & 0x07UL) << 3U);

    FLASH->CR |= FLASH_CR_STRT;
    flash_bsy_wait();
    if(error_detect() != 0U) {
        FLASH->CR &= ~(FLASH_CR_SER | FLASH_CR_STRT);
        return 1U;
    }

    FLASH->CR &= ~(FLASH_CR_SER | FLASH_CR_STRT);
    return 0U;
}

uint32_t flash_write(uint32_t addr, const void *buffer, uint32_t len) {
    volatile uint8_t *wr_addr = (volatile uint8_t*)addr;
    const uint8_t *buff_mod = (const uint8_t*)buffer;

    if((addr < FLASH_SECTOR_2_START_ADDR) || (addr >= FLASH_VALID_END_ADDR) || (len > (FLASH_VALID_END_ADDR - addr))) {
        return 0UL;
    }
    
    flash_bsy_wait();
    FLASH->CR |= FLASH_CR_PG;

    uint32_t idx;
    for(idx = 0UL; idx < len; idx++) {
        wr_addr[idx] = buff_mod[idx];
        flash_bsy_wait();
        if(error_detect() != 0U) {
            break;
        }
    }

    FLASH->CR &= ~FLASH_CR_PG;

    return idx;
}

uint32_t flash_read(uint32_t addr, void *buffer, uint32_t len) {
    uint8_t *buff_mod = (uint8_t*)buffer;
    const volatile uint8_t *rd_addr = (volatile uint8_t*)addr;

    if((addr < FLASH_SECTOR_2_START_ADDR) || (addr >= FLASH_VALID_END_ADDR) || (len > (FLASH_VALID_END_ADDR - addr))) {
        return 0UL;
    }

    uint32_t idx;
    flash_bsy_wait();
    for(idx = 0UL; idx < len; idx++) {
        buff_mod[idx] = rd_addr[idx];
        flash_bsy_wait();
        if(error_detect() != 0U) {
            break;
        }
    }

    return idx;
}
