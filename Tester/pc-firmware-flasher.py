#!/usr/bin/env python3

"""
STM32 UART firmware flasher.
"""

from pathlib import Path
import struct
import time
import serial
from serial.tools import list_ports

FIRMWARE_FILE = "Dummy100.bin"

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
PACKET_FORMAT = "<IHH256sb3x"
PACKET_SIZE = struct.calcsize(PACKET_FORMAT)

INITIAL_ACK_TIMEOUT = 20.0
PACKET_ACK_TIMEOUT = 5.0
FINAL_ACK_TIMEOUT = 8.0
MAX_PACKET_RETRIES = 3

SCRIPT_DIR = Path(__file__).resolve().parent
FIRMWARE_DIR = SCRIPT_DIR.parent / "Test-Applications"

def choose_serial_port():
    for port in list_ports.comports():
        port_data = " ".join(str(value) for value in (port.device, port.description, port.manufacturer, port.product, port.hwid) if value)
        if any(name in port_data for name in ("STLink", "STMicroelectronics")):
            print(f"STM32 Port: {port.device}")
            return port.device

    raise RuntimeError("STM32 Serial Port Not Found.")

def stm32_crc32(data):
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


def create_packet(chunk, chunk_index, command):
    if not 1 <= len(chunk) <= CHUNK_SIZE:
        raise ValueError("Invalid chunk size.")

    return struct.pack(PACKET_FORMAT, stm32_crc32(chunk), len(chunk), chunk_index, chunk.ljust(CHUNK_SIZE, b"\x00"), command)


def read_status(connection, timeout):
    deadline = time.monotonic() + timeout
    recognized = {UART2_ACK, UART2_NACK, UART2_RESET, UART2_FIRM_SIZE_OV}
    while time.monotonic() < deadline:
        data = connection.read(1)

        if data and data[0] in recognized:
            return data[0]

    raise TimeoutError("Bootloader response timeout.")


def start_bootloader(connection):
    input("---READY---")

    connection.reset_input_buffer()
    connection.write(bytes([FIRMWARE_READY]))
    connection.flush()

    status = read_status(connection, INITIAL_ACK_TIMEOUT)
    if status != UART2_ACK:
        raise RuntimeError("Bootloader handshake failed.")

    print("Bootloader ready.")


def transmit_packet(connection, packet, packet_number, total_packets):
    for attempt in range(1, MAX_PACKET_RETRIES + 1):
        written = connection.write(packet)
        connection.flush()

        if written != len(packet):
            raise RuntimeError("Incomplete UART write.")

        status = read_status(connection, PACKET_ACK_TIMEOUT)

        if status == UART2_ACK:
            print(f"Packet {packet_number}/{total_packets} transferred.")
            return

        if status == UART2_NACK:
            print(f"Packet {packet_number} rejected. Retrying ({attempt}/{MAX_PACKET_RETRIES}).")
            continue

        if status == UART2_RESET:
            raise RuntimeError("Flash programming/readback failure.")

        raise RuntimeError("Firmware size overflow.")

    raise RuntimeError(f"Packet {packet_number} failed.")


def transmit_final_packet(connection, packet, packet_number, total_packets):
    for attempt in range(1, MAX_PACKET_RETRIES + 1):
        written = connection.write(packet)
        connection.flush()

        if written != len(packet):
            raise RuntimeError("Incomplete final UART write.")

        print(f"Final packet ({packet_number}/{total_packets}) transmitted.")

        status = read_status(connection, FINAL_ACK_TIMEOUT)
        if status == UART2_ACK:
            print("Firmware update completed.")
            return
        if status == UART2_NACK:
            print("Final packet rejected. Retrying...")
            continue
        if status == UART2_RESET:
            raise RuntimeError("Flash programming/readback failure.")

        raise RuntimeError("Firmware size overflow.")

    raise RuntimeError("Final packet failed.")


def main():
    firmware_path = FIRMWARE_DIR / FIRMWARE_FILE

    if not firmware_path.is_file():
        raise FileNotFoundError(f"Firmware not found: {firmware_path}")

    firmware = firmware_path.read_bytes()
    if not firmware:
        raise ValueError("Firmware file is empty.")

    chunks = [firmware[offset:offset + CHUNK_SIZE] for offset in range(0, len(firmware), CHUNK_SIZE)]
    print(f"Firmware: {FIRMWARE_FILE} ({len(firmware)} bytes)")
    print(f"Packets: {len(chunks)}")

    if PACKET_SIZE != 268:
        raise RuntimeError("Invalid packet size.")

    port = choose_serial_port()

    with serial.Serial(port=port, baudrate=BAUD_RATE, bytesize=serial.EIGHTBITS, parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE, timeout=0.1, write_timeout=3.0, xonxoff=False, rtscts=False, dsrdtr=False) as connection:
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
                transmit_final_packet(connection, packet, index + 1, len(chunks))
            else:
                transmit_packet(connection, packet, index + 1, len(chunks))

    print("Firmware Flashed.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nUpload cancelled.")
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"\nERROR: {error}")
