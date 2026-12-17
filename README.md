# Custom Firmware Bootloader

A bare-metal UART bootloader for the STM32F401RE. Receives firmware from a PC, verifies packets using CRC32, programs the application into internal Flash and transfers execution to the updated firmware.

## Hardware & Tools

- **MCU:** STM32F401RE (ARM Cortex-M4)
- **Board:** NUCLEO-F401RE
- **IDE:** STM32CubeIDE
- **Compiler:** ARM GCC (`arm-none-eabi-gcc`)
- **Build system:** CMake
- **Communication:** USART2, 115200 baud
- **PC utility:** Python 3 + PySerial

## Debugging

- **Debugger:** GNU GDB (`arm-none-eabi-gdb`)
- **Debug probe:** ST-Link
- **Interface:** SWD (Serial Wire Debug)
- **Server:** ST-LINK GDB Server

## Memory Layout

The 512 KB internal Flash is divided between the bootloader and application.

| Flash region | Address | Purpose |
|---|---|---|
| Sector 0–1 | `0x08000000 – 0x08007FFF` | Bootloader |
| Sector 2–7 | `0x08008000 – 0x0807FFFF` | Application |
| Validity marker | `0x0807FFFC` | Firmware validity marker |

The application is linked to start at `0x08008000`. The final four bytes of Flash are reserved for the validity marker (`0x89ABCDEF`).

## Bootloader Operation

1. Initializes USART2 and SysTick.
2. Waits for a firmware update request during the startup window.
3. If an update is requested, erases application Flash sectors.
4. Receives firmware packets over UART.
5. Verifies each packet using CRC32.
6. Programs the packet into Flash and verifies the written data through readback comparison.
7. Writes the firmware validity marker after the final packet.
8. Deinitializes bootloader peripherals and prepares the processor for application handover.
9. Loads the application's initial stack pointer, updates VTOR and branches to the application's Reset Handler.

If no update is requested, the bootloader validates the existing firmware marker and attempts to start the application.

## UART Protocol

The PC uploader communicates with the bootloader using a fixed packet structure.

| Field | Size |
|---|---:|
| CRC32 | 4 bytes |
| Chunk size | 2 bytes |
| Chunk index | 2 bytes |
| Firmware data | 256 bytes |
| Command | 1 byte |
| Padding | 3 bytes |
| **Total** | **268 bytes** |

- Maximum firmware payload per packet: 256 bytes.
- CRC32 uses the STM32F4 hardware CRC peripheral.
- The PC utility calculates the matching CRC before transmission.
- ACK indicates packet acceptance; NACK requests retransmission.
- The final packet uses a separate completion response.

## Project Structure

```text
Project-MorningStar/
│
├── Inc/
│   ├── bootloader.h
|   ├── stm32f4xx.h
|   └── ... (other STM32 support headers)
│
├── Src/
│   ├── main.c
│   ├── bootloader.c
│   └── startup_stm32f401xx.S
│
├── lib/
│   ├── Flash_Operations-DD/
│   ├── USART2_SP-DD/
│   ├── SysTick_Operations-DD/
│   └── CRC_Operations-DD/
│
├── Tester/
│   └── pc-firmware-flasher.py
│
├── Test-Applications/
│   └── *.bin
│
├── cmake/
├── CMakeLists.txt
├── stm32f401xe_flash.ld
└── README.md
```

## Firmware Upload

Install the Python dependency:

```bash
pip install pyserial
```

Select the firmware image in `Tester/pc-firmware-flasher.py`:

```python
FIRMWARE_FILE = "Dummy100.bin"
```

Run the uploader from the project directory:

```bash
python Tester/pc-firmware-flasher.py
```

The uploader detects the ST-Link Virtual COM Port, waits for the STM32 reset, initiates the bootloader handshake and transfers the firmware.

Press RESET on the board when prompted.

## Example Output

```text
Firmware: Dummy100.bin (1180 bytes)
Packets: 5
STM32 Port: COM4
---READY---
Bootloader ready.
Packet 1/5 transferred.
Packet 2/5 transferred.
Packet 3/5 transferred.
Packet 4/5 transferred.
Final packet (5/5) transmitted.
Firmware update completed.
Firmware Flashed.
```

## Application Requirements

Application firmware must be built specifically for the application Flash region.

- Linker Flash origin must be `0x08008000`.
- Application must re-enable IRQs through `PRIMASK` register.
- The vector table must be placed at the beginning of the application image.
- The initial MSP must point into valid SRAM.
- The Reset Handler must point into the application Flash region.
- The generated `.bin` file must contain the application image starting with its vector table.

## Implementation Scope

- Register-level peripheral configuration and operation.
- UART-based firmware transfer.
- Packet-level CRC32 verification.
- Flash programming and readback verification.
- Application validity marker.
- Application vector table relocation and execution handover.
