import bluetooth
import time
from machine import Pin, PWM, time_pulse_us
from micropython import const


# UUID: deben coincidir con los de MIT App Inventor
UUID_SERVICIO_TEXTO = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UUID_ESTADO_TEXTO = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"

UUID_SERVICIO = bluetooth.UUID(UUID_SERVICIO_TEXTO)
UUID_ESTADO = bluetooth.UUID(UUID_ESTADO_TEXTO)


# Pines GPIO del ESP32-C3 Super Mini
PIN_PIR = 5
PIN_SERVO = 6
PIN_TRIG = 7
PIN_ECHO = 4


# Configuración del cesto
UMBRAL_LLENO_CM = 8
ANGULO_CERRADO = 0
ANGULO_ABIERTO = 90
INTERVALO_NOTIFICACION_MS = 1000


# Eventos BLE
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)


# Sensores
trig = Pin(PIN_TRIG, Pin.OUT)
echo = Pin(PIN_ECHO, Pin.IN)
pir = Pin(PIN_PIR, Pin.IN)

trig.value(0)


# Servo: señal en GPIO6, frecuencia de 50 Hz
servo = PWM(Pin(PIN_SERVO), freq=50)


def mover_servo(angulo):
    """Mueve el servo a un ángulo entre 0 y 180 grados."""
    angulo = max(0, min(180, angulo))

    pulso_us = 500 + int((angulo / 180) * 2000)
    duty = int(pulso_us * 65535 / 20000)

    servo.duty_u16(duty)


def leer_distancia_cm():
    """Lee la distancia; devuelve None si no recibe eco."""
    trig.value(0)
    time.sleep_us(3)

    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    try:
        duracion_us = time_pulse_us(echo, 1, 30000)
    except OSError:
        return None

    if duracion_us <= 0:
        return None

    return duracion_us / 58.0


# BLE
ble = bluetooth.BLE()
ble.active(True)
ble.config(gap_name="CestoInteligente")

caracteristica_estado = (
    UUID_ESTADO,
    bluetooth.FLAG_READ | bluetooth.FLAG_NOTIFY,
)

servicio_cesto = (UUID_SERVICIO, (caracteristica_estado,))

((handle_estado,),) = ble.gatts_register_services((servicio_cesto,))

conexion_activa = None
reanunciar = False


def al_evento_ble(evento, datos):
    global conexion_activa, reanunciar

    if evento == _IRQ_CENTRAL_CONNECT:
        conexion_activa = datos[0]
        print("App conectada")

    elif evento == _IRQ_CENTRAL_DISCONNECT:
        conexion_activa = None
        reanunciar = True
        print("App desconectada")


ble.irq(al_evento_ble)


def anunciar():
    """Anuncia el nombre y el UUID del servicio BLE."""
    nombre = b"CestoInteligente"

    # UUID de 128 bits en formato little-endian para el anuncio BLE
    uuid_servicio_le = bytes.fromhex(
        "9ECADC240EE5A9E093F3A3B50100406E"
    )

    # Anuncio: flags y UUID del servicio
    datos_anuncio = bytearray((2, 0x01, 0x06))
    datos_anuncio.extend((17, 0x07))
    datos_anuncio.extend(uuid_servicio_le)

    # Respuesta al escaneo: nombre del dispositivo
    respuesta_escaneo = bytearray((len(nombre) + 1, 0x09))
    respuesta_escaneo.extend(nombre)

    ble.gap_advertise(
        100_000,
        adv_data=datos_anuncio,
        resp_data=respuesta_escaneo,
        connectable=True
    )

    print("Anunciando como CestoInteligente")


def enviar_estado(mensaje):
    """Actualiza la característica y notifica a la app si está conectada."""
    datos = mensaje.encode("utf-8") + b"\x00"
    ble.gatts_write(handle_estado, datos)

    if conexion_activa is not None:
        try:
            ble.gatts_notify(conexion_activa, handle_estado, datos)
        except OSError as error:
            print("Error al notificar por BLE:", error)


# Inicio
print("Iniciando BLE...")
mover_servo(ANGULO_CERRADO)
ble.gatts_write(handle_estado, b"DISPONIBLE;--\x00")
anunciar()

estado_actual = "DISPONIBLE"
tapa_abierta = False
ultima_notificacion = time.ticks_ms()
ultima_impresion = time.ticks_ms()

print("Sistema iniciado")


# Bucle principal
while True:
    if reanunciar:
        reanunciar = False
        anunciar()

    distancia = leer_distancia_cm()

    # Determinar si el cesto está lleno
    if distancia is not None:
        if distancia <= UMBRAL_LLENO_CM:
            nuevo_estado = "LLENO"
        else:
            nuevo_estado = "DISPONIBLE"

        if nuevo_estado != estado_actual:
            estado_actual = nuevo_estado
            print("Estado:", estado_actual)

    # Abrir si hay movimiento y el cesto no está lleno
    hay_persona = pir.value() == 1
    debe_abrir = hay_persona and estado_actual != "LLENO"

    if debe_abrir != tapa_abierta:
        if debe_abrir:
            mover_servo(ANGULO_ABIERTO)
            print("Tapa abierta")
        else:
            mover_servo(ANGULO_CERRADO)
            print("Tapa cerrada")

        tapa_abierta = debe_abrir

    ahora = time.ticks_ms()

    # Enviar estado y distancia por BLE cada segundo
    if time.ticks_diff(ahora, ultima_notificacion) >= INTERVALO_NOTIFICACION_MS:
        if distancia is None:
            mensaje_ble = "{};SIN_ECO".format(estado_actual)
        else:
            mensaje_ble = "{};{:.1f}".format(estado_actual, distancia)

        enviar_estado(mensaje_ble)
        ultima_notificacion = ahora

    # Mostrar distancia en la consola serial cada segundo
    if time.ticks_diff(ahora, ultima_impresion) >= 1000:
        if distancia is None:
            print("No se pudo leer la distancia")
        else:
            print(
                "Distancia:",
                round(distancia, 1),
                "cm |",
                estado_actual
            )

        ultima_impresion = ahora

    time.sleep_ms(200)