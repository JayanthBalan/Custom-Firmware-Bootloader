#!/usr/bin/env python3
"""
STM32 UART firmware uploader for Project-MorningStar.

Requires: pyserial

The packet format mirrors the ARM GCC firmware_packet_t:
    uint32_t crc32;
    uint16_t chunk_size;
    uint16_t chunk_idx;
    uint8_t  chunk[256];
    int8_t   command;
    3 bytes trailing padding.
Total packet size: 268 bytes.
"""

from __future__ import annotations

import struct
import time
from pathlib import Path

import serial
from serial.tools import list_ports


# Bootloader protocol constants (must match bootloader.h)
BAUD_RATE = 115200

FIRMWARE_READY = 100
UART2_ACK = 112
UART2_NACK = 27
UART2_RESET = 78
UART2_FIRM_SIZE_OV = 7

FIRST_CHUNK = 12
LAST_CHUNK = 57
NOVALUE = -1

CHUNK_SIZE = 256

# Little-endian ARM GCC structure layout, including 3 bytes tail padding.
PACKET_FORMAT = "<IHH256sb3x"
PACKET_SIZE = struct.calcsize(PACKET_FORMAT)

INITIAL_ACK_TIMEOUT = 20.0
PACKET_ACK_TIMEOUT = 5.0
FINAL_ACK_TIMEOUT = 8.0
MAX_PACKET_RETRIES = 3

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
FIRMWARE_DIR = PROJECT_DIR / "Test-Applications"


def choose_firmware() -> Path:
    """Let the user select a BIN file from Test-Applications."""
    files = sorted(FIRMWARE_DIR.glob("*.bin"))

    if not files:
        raise FileNotFoundError(
            f"No .bin files found in {FIRMWARE_DIR}"
        )

    print("\nAvailable firmware images:")
    for number, path in enumerate(files, start=1):
        print(f"  {number}. {path.name} ({path.stat().st_size:,} bytes)")

    while True:
        try:
            choice = int(input("\nSelect firmware image: ").strip())
            if 1 <= choice <= len(files):
                return files[choice - 1]
        except ValueError:
            pass
        print("Invalid selection. Enter one of the listed numbers.")


def choose_serial_port() -> str:
    """List detected serial ports and let the user select the STM32 port."""
    ports = list(list_ports.comports())

    if not ports:
        raise RuntimeError("No serial ports detected. Check USB and its driver.")

    print("\nAvailable serial ports:")
    for number, port in enumerate(ports, start=1):
        print(f"  {number}. {port.device} - {port.description}")

    while True:
        try:
            choice = int(input("\nSelect STM32 serial port: ").strip())
            if 1 <= choice <= len(ports):
                return ports[choice - 1].device
        except ValueError:
            pass
        print("Invalid selection. Enter one of the listed numbers.")


def stm32_crc32(data: bytes) -> int:
    """
    Match crc_check() and the STM32F4 CRC peripheral:
    poly 0x04C11DB7, init 0xFFFFFFFF, no reflection, no final XOR.
    Bytes are fed MSB-first in 32-bit words; a partial final word is
    zero-padded on its least-significant side.
    """
    crc = 0xFFFFFFFF

    for offset in range(0, len(data), 4):
        word = data[offset:offset + 4].ljust(4, b"\x00")

        for byte in word:
            crc ^= byte << 24
            for _ in range(8):
                if crc & 0x80000000:
                    crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
                else:
                    crc = (crc << 1) & 0xFFFFFFFF

    return crc


def create_packet(chunk: bytes, chunk_index: int, command: int) -> bytes:
    """Serialize one packet exactly as firmware_packet_t is laid out."""
    if not 1 <= len(chunk) <= CHUNK_SIZE:
        raise ValueError("Chunk length must be between 1 and 256 bytes.")

    crc_value = stm32_crc32(chunk)
    padded_chunk = chunk.ljust(CHUNK_SIZE, b"\x00")

    packet = struct.pack(
        PACKET_FORMAT,
        crc_value,
        len(chunk),
        chunk_index,
        padded_chunk,
        command,
    )

    if len(packet) != PACKET_SIZE:
        raise RuntimeError("Internal packet-size mismatch.")

    return packet


def read_status(connection: serial.Serial, timeout: float) -> int:
    """Wait for one recognized bootloader status byte."""
    deadline = time.monotonic() + timeout
    recognized = {
        UART2_ACK,
        UART2_NACK,
        UART2_RESET,
        UART2_FIRM_SIZE_OV,
    }

    while time.monotonic() < deadline:
        data = connection.read(1)
        if not data:
            continue

        status = data[0]
        if status in recognized:
            return status

        print(f"\nIgnoring unexpected UART byte: 0x{status:02X}")

    raise TimeoutError("Timed out waiting for a bootloader response.")


def start_bootloader(connection: serial.Serial) -> None:
    """
    Send FIRMWARE_READY during the bootloader's 3-second startup window.
    Reset the STM32 immediately before pressing Enter.
    """
    input(
        "\nPress and release RESET on the STM32, then immediately "
        "press Enter here..."
    )

    connection.reset_input_buffer()
    connection.write(bytes([FIRMWARE_READY]))
    connection.flush()

    print("Waiting for initial bootloader ACK...")
    status = read_status(connection, INITIAL_ACK_TIMEOUT)

    if status == UART2_ACK:
        print("Bootloader ready.")
    elif status == UART2_NACK:
        raise RuntimeError("Unexpected NACK during initial handshake.")
    elif status == UART2_RESET:
        raise RuntimeError("STM32 reported a Flash/programming failure.")
    else:
        raise RuntimeError("STM32 reported firmware size overflow.")


def transmit_packet(
    connection: serial.Serial,
    packet: bytes,
    packet_number: int,
    total_packets: int,
) -> None:
    """
    Send a non-final packet. The STM32's next loop iteration sends ACK/NACK
    for the packet just received. On NACK, retransmit the same packet.
    """
    for attempt in range(1, MAX_PACKET_RETRIES + 1):
        written = connection.write(packet)
        connection.flush()

        if written != len(packet):
            raise RuntimeError(
                f"UART write incomplete ({written}/{len(packet)} bytes)."
            )

        status = read_status(connection, PACKET_ACK_TIMEOUT)

        if status == UART2_ACK:
            print(
                f"\rPacket {packet_number}/{total_packets} accepted "
                f"(attempt {attempt})",
                end="",
                flush=True,
            )
            return

        if status == UART2_NACK:
            print(
                f"\nPacket {packet_number} rejected; "
                f"retrying ({attempt}/{MAX_PACKET_RETRIES})."
            )
            continue

        if status == UART2_RESET:
            raise RuntimeError("STM32 reported Flash programming/readback failure.")

        raise RuntimeError("STM32 rejected the image due to size overflow.")

    raise RuntimeError(
        f"Packet {packet_number} failed after {MAX_PACKET_RETRIES} attempts."
    )


def transmit_final_packet(
    connection: serial.Serial,
    packet: bytes,
    packet_number: int,
    total_packets: int,
) -> None:
    """
    Send the final packet and wait for a final commit ACK.

    Firmware-side requirement:
    After the validity marker is successfully programmed and Flash/CRC are
    deinitialized, firmware_flashing() must transmit UART2_ACK before return.
    """
    for attempt in range(1, MAX_PACKET_RETRIES + 1):
        written = connection.write(packet)
        connection.flush()

        if written != len(packet):
            raise RuntimeError(
                f"Final UART write incomplete ({written}/{len(packet)} bytes)."
            )

        print(
            f"\rFinal packet {packet_number}/{total_packets} sent. "
            f"Waiting for response (attempt {attempt})...",
            end="",
            flush=True,
        )

        status = read_status(connection, FINAL_ACK_TIMEOUT)

        if status == UART2_ACK:
            print("\nFinal ACK received. Firmware update completed.")
            return

        if status == UART2_NACK:
            print("\nFinal packet rejected; retransmitting.")
            continue

        if status == UART2_RESET:
            raise RuntimeError(
                "STM32 reported Flash programming/readback failure."
            )

        raise RuntimeError("STM32 reported firmware size overflow.")

    raise RuntimeError(
        f"Final packet failed after {MAX_PACKET_RETRIES} attempts."
    )


def main() -> int:
    print("======================================")
    print(" STM32 UART Firmware Uploader")
    print(" Project-MorningStar")
    print("======================================")

    if PACKET_SIZE != 268:
        raise RuntimeError(
            f"Packet layout is {PACKET_SIZE} bytes; expected 268."
        )

    firmware_path = choose_firmware()
    firmware = firmware_path.read_bytes()

    if not firmware:
        raise ValueError("Selected firmware image is empty.")

    chunks = [
        firmware[offset:offset + CHUNK_SIZE]
        for offset in range(0, len(firmware), CHUNK_SIZE)
    ]

    print(f"\nFirmware : {firmware_path.name}")
    print(f"Size     : {len(firmware):,} bytes")
    print(f"Packets  : {len(chunks)}")
    print(f"Chunk    : {CHUNK_SIZE} bytes")
    print(f"Packet   : {PACKET_SIZE} bytes")

    port = choose_serial_port()
    print(f"\nOpening {port} at {BAUD_RATE} baud...")

    with serial.Serial(
        port=port,
        baudrate=BAUD_RATE,
        bytesize=serial.EIGHTBITS,
        parity=serial.PARITY_NONE,
        stopbits=serial.STOPBITS_ONE,
        timeout=0.1,
        write_timeout=3.0,
        xonxoff=False,
        rtscts=False,
        dsrdtr=False,
    ) as connection:
        time.sleep(0.2)
        start_bootloader(connection)

        for index, chunk in enumerate(chunks):
            if index == len(chunks) - 1:
                command = LAST_CHUNK
            elif index == 0:
                command = FIRST_CHUNK
            else:
                command = NOVALUE

            packet = create_packet(chunk, index, command)

            if index == len(chunks) - 1:
                transmit_final_packet(
                    connection, packet, index + 1, len(chunks)
                )
            else:
                transmit_packet(
                    connection, packet, index + 1, len(chunks)
                )

    print("\nUpload finished. Check that the STM32 application starts.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nUpload cancelled.")
        raise SystemExit(1)
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"\nERROR: {error}")
        raise SystemExit(1)
