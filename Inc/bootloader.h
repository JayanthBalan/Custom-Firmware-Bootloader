
#ifndef BOOTLOADER_H
#define BOOTLOADER_H

#include "flash-ops.h"
#include "serial-PC.h"
#include "systick-ops.h"
#include "crc-ops.h"
#include <stdint.h>

#define UART_BAUDRATE 115200UL

#define SYSTICK_UNIT_TIME 1000U

#define APP_WR_START FLASH_SECTOR_2_START
#define FIRMWARE_FLASH_IDLE_TIME 3000U
#define FIRMWARE_CHUNK_SIZE_MAX 0xFFU

#define UART2_ACK 112
#define UART2_NACK 27
#define UART2_RESET 78
#define UART_PACKET_SIZE ((uint32_t)(sizeof(firmware_packet_t)))

typedef enum _command_value {
    NOVALUE = -1,
    FIRST_CHUNK = 12,
    LAST_CHUNK = 57,
    FIRMWARE_READY = 100
} command_value_e;

typedef struct _firmware_packet {
    int8_t command;
    uint8_t chunk_size;
    uint8_t chunk[FIRMWARE_CHUNK_SIZE_MAX];
    uint16_t chunk_idx;
    uint32_t crc32;
} firmware_packet_t;

void firmware_flashing(void);
void start_app(void);

#endif
