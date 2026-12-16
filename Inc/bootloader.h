
#ifndef BOOTLOADER_H
#define BOOTLOADER_H

#include "flash-ops.h"
#include "serial-PC.h"
#include "systick-ops.h"
#include "crc-ops.h"

#define UART_BAUDRATE 115200UL

#define SYSTICK_UNIT_TIME 1000U

#define SRAM_START 0x20000000U
#define SRAM_END_EXCLUSIVE 0x20018000U

#define APP_WR_START ((uint32_t)FLASH_SECTOR_2_START_ADDR)
#define FIRMWARE_FLASH_IDLE_TIME 3000U
#define FIRMWARE_CHUNK_SIZE_MAX 256U
#define FIRMWARE_VALID_MARKER 0x89ABCDEFUL
#define FIRMWARE_MARKER_ADDR (FLASH_SECTOR_7_END_ADDR - 3UL)

#define UART2_ACK 112
#define UART2_NACK 27
#define UART2_RESET 78
#define UART2_FIRM_SIZE_OV 7
#define UART_PACKET_SIZE ((uint32_t)(sizeof(firmware_packet_t)))

typedef enum _command_value {
    NOVALUE = -1,
    FIRST_CHUNK = 12,
    LAST_CHUNK = 57,
    FIRMWARE_READY = 100
} command_value_e;

typedef struct _firmware_packet {
    uint32_t crc32;
    uint16_t chunk_size;
    uint16_t chunk_idx;
    uint8_t chunk[FIRMWARE_CHUNK_SIZE_MAX];
    int8_t command;
} firmware_packet_t;

int8_t firmware_flashing(void);
void start_app(void);
uint8_t crc_check(uint32_t crc_value, const uint8_t *array, uint16_t size);

void bootloader_branch(uint32_t app_msp, uint32_t reset_entry);

#endif
