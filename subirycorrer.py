#!/usr/bin/env python3
"""Envía y ejecuta un archivo MicroPython en el ESP32 usando paste mode."""

import sys
import time

try:
    import serial
except ImportError:
    print("Falta pyserial. Instalalo con: python3 -m pip install pyserial")
    sys.exit(1)


def main():
    if len(sys.argv) != 3:
        print("Uso: python subir_y_correr.py <puerto> <archivo.py>")
        print("Ejemplo: python subir_y_correr.py /dev/cu.usbmodem101 cesto_ble.py")
        sys.exit(1)

    puerto = sys.argv[1]
    archivo = sys.argv[2]

    try:
        with open(archivo, "r", encoding="utf-8") as fuente:
            codigo = fuente.read()
    except OSError as error:
        print("No pude abrir el archivo:", error)
        sys.exit(1)

    # Normaliza los finales de línea para MicroPython.
    codigo = codigo.replace("\r\n", "\n").replace("\r", "\n")
    lineas = codigo.splitlines()

    print("Conectando a", puerto)

    # Configuramos DTR y RTS en falso antes de abrir el puerto.
    # Esto evita que interfieran con el reinicio de la placa en Mac.
    ser = serial.Serial()
    ser.port = puerto
    ser.baudrate = 115200
    ser.timeout = 0.1
    ser.write_timeout = 5
    ser.dtr = False
    ser.rts = False

    try:
        ser.open()
    except serial.SerialException as error:
        print("No pude abrir el puerto serial:", error)
        sys.exit(1)

    try:
        # Espera a que la conexión USB quede estable.
        time.sleep(1)

        # Interrumpe el programa que estuviera ejecutándose.
        print("Interrumpiendo el programa anterior...")
        ser.write(b"\x03")
        time.sleep(0.3)

        # Entra en paste mode.
        print("Entrando en paste mode (Ctrl-E)...")
        ser.write(b"\x05")
        time.sleep(0.5)

        # Envía el archivo línea por línea para no saturar el puerto.
        print("Enviando", len(lineas), "líneas...")
        for indice, linea in enumerate(lineas, start=1):
            ser.write((linea + "\r\n").encode("utf-8"))
            time.sleep(0.02)

            if indice % 20 == 0 or indice == len(lineas):
                print("  enviadas", indice, "de", len(lineas))

        # Sale de paste mode y ejecuta el programa.
        print("Ejecutando el código (Ctrl-D)...")
        ser.write(b"\x04")
        time.sleep(0.5)

        print("\n--- Salida del ESP32 (Ctrl+C para detener) ---\n")

        while True:
            datos = ser.read(ser.in_waiting or 1)
            if datos:
                sys.stdout.write(datos.decode("utf-8", errors="replace"))
                sys.stdout.flush()

    except KeyboardInterrupt:
        print("\nEnviando Ctrl-C al ESP32...")
        try:
            ser.write(b"\x03")
            time.sleep(0.2)

            datos = ser.read(ser.in_waiting or 1)
            if datos:
                sys.stdout.write(datos.decode("utf-8", errors="replace"))
                sys.stdout.flush()
        except serial.SerialException:
            pass

        print("\nEjecución detenida.")

    except serial.SerialException as error:
        print("\nError de comunicación serial:", error)

    finally:
        if ser.is_open:
            ser.close()


if __name__ == "__main__":
    main()