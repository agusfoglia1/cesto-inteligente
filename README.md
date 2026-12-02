# Cesto inteligente — prototipo BLE

Prototipo académico de monitoreo de nivel y apertura por movimiento, basado en un ESP32-C3 Super Mini, MicroPython y una app Android creada con MIT App Inventor. El proyecto puede demostrarse **sin construir un tacho real**: los sensores y el servo se prueban sobre una mesa; el sensor ultrasónico observa una superficie que se acerca o aleja para simular el nivel, y el servo puede mover un indicador liviano en lugar de una tapa.

> El alcance es una prueba de concepto. No es un producto listo para uso doméstico: no incluye una tapa mecánica construida ni una protección que evite atrapamientos.

## Contenido

- `CESTO_ic.aia`: proyecto editable de MIT App Inventor, con la pantalla, bloques, recursos gráficos y extensión BLE.
- `cesto_ble.py`: firmware MicroPython para los sensores, el servo y el servicio BLE.
- `subirycorrer.py`: herramienta Python que envía el firmware por USB serial usando paste mode y lo ejecuta en la placa.

## Requisitos

- ESP32-C3 Super Mini con MicroPython para ESP32-C3 instalado.
- Cable USB con datos.
- Sensor PIR HC-SR501, sensor ultrasónico HC-SR04 y servo pequeño.
- Teléfono Android con Bluetooth habilitado para ejecutar la app compilada desde MIT App Inventor o MIT AI2 Companion. La app utiliza BLE, no Bluetooth Classic.
- Python 3 en la computadora y `pyserial`.

## Conexiones del prototipo

| Módulo | Pin del módulo | ESP32-C3 |
| --- | --- | --- |
| PIR | OUT | GPIO 5 |
| Servo | señal | GPIO 6 |
| HC-SR04 | TRIG | GPIO 7 |
| HC-SR04 | ECHO | GPIO 4, **a través de divisor de tensión** |
| Todos | GND | GND común |

Alimentá el servo desde una fuente externa adecuada para su tensión y corriente; uní el GND de esa fuente con el GND del ESP32. No alimentes el servo desde un GPIO. El pin ECHO del HC-SR04 puede entregar 5 V: no lo conectes directamente al GPIO del ESP32-C3, que trabaja a 3,3 V. Usá un divisor resistivo o un adaptador de nivel lógico entre ECHO y GPIO 4. Alimentá cada módulo de acuerdo con su hoja de datos.

Para simular el nivel, colocá una superficie plana frente al HC-SR04: a una distancia de 8 cm o menos el firmware informa `LLENO`; a mayor distancia informa `DISPONIBLE`. El PIR activa el servo cuando detecta movimiento y el estado no es `LLENO`. Ajustá orientación, sensibilidad y tiempo de retención del PIR según el módulo. El servo debe quedar sin una tapa pesada durante esta prueba.

## 1. Preparar la app

1. Abrí [MIT App Inventor](https://ai2.appinventor.mit.edu/) e iniciá sesión.
2. Elegí **Projects → Import project (.aia) from my computer** y seleccioná `CESTO_ic.aia`.
3. En el Designer, revisá que se hayan importado `BluetoothLE1`, `ListView_BLE_devices`, los botones y las etiquetas de estado/distancia.
4. En Blocks, la app debe escanear BLE, conectarse al dispositivo `CestoInteligente`, suscribirse a la característica de notificación y procesar mensajes separados por `;`.
5. Generá el APK desde **Build** o probá en Android con **Connect → AI Companion**. Concedé los permisos de Bluetooth/dispositivos cercanos que solicite Android.
6. No emparejes el cesto desde los ajustes del teléfono: esta app se conecta por BLE desde su propia lista de dispositivos.

El firmware y la app comparten estos UUID:

- Servicio: `6E400001-B5A3-F393-E0A9-E50E24DCCA9E`
- Característica de estado/notificación: `6E400003-B5A3-F393-E0A9-E50E24DCCA9E`
- Nombre anunciado: `CestoInteligente`

El firmware envía una cadena como `DISPONIBLE;23.4` o `LLENO;7.2`. Si no obtiene eco ultrasónico, envía `DISPONIBLE;SIN_ECO` o `LLENO;SIN_ECO`.

## 2. Preparar Python y encontrar el puerto serial (macOS)

Cloná el repositorio (si todavía no lo tenés) y entrá a la carpeta:

```bash
git clone https://github.com/agusfoglia1/cesto-inteligente.git
cd cesto-inteligente
source .venv/bin/activate
python -m pip install pyserial
ls /dev/cu.*
```

Identificá el puerto que aparece al conectar la placa, normalmente `/dev/cu.usbmodem101` (puede cambiar). Si no existe el entorno virtual `.venv`, crealo e instalá la dependencia:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyserial
```

En los pasos siguientes reemplazá `/dev/cu.usbmodem101` por el nombre que te muestre `ls /dev/cu.*`. Cerrá VS Code Serial Monitor, `miniterm` y cualquier otra consola serial antes de ejecutar el cargador; solo un programa puede usar el puerto a la vez.

## 3. Ejecutar el firmware en la placa

Con la placa conectada por USB y desde el directorio que contiene `cesto_ble.py` y `subirycorrer.py`:

```bash
python subirycorrer.py /dev/cu.usbmodem101 cesto_ble.py
```

Esperá los mensajes de inicio y dejá esa terminal abierta mientras probás BLE. El cargador usa paste mode: interrumpe el programa anterior, envía el archivo y lo ejecuta. **La ejecución es temporal**: al reiniciar o desconectar la placa, volvé a ejecutar este comando. Para detener el firmware, presioná `Ctrl+C` en esa terminal.

Si aparece `Resource busy`, cerrá la otra aplicación serial. Si aparece `No such file or directory`, volvé a listar los puertos y usá el que exista actualmente. Si el dispositivo se desconecta durante la carga, reconectá el USB, esperá a que vuelva a aparecer el puerto y repetí el comando.

## 4. Probar la app y los sensores

1. Ejecutá el firmware y comprobá que la consola muestre `Anunciando como CestoInteligente` y `Sistema iniciado`.
2. Abrí la app en Android, tocá **Buscar cesto** y seleccioná `CestoInteligente`.
3. Confirmá que el indicador de conexión cambie a conectado y que la app muestre estado y distancia.
4. Acercá y alejá una superficie del HC-SR04: al cruzar el umbral de 8 cm debería cambiar entre `LLENO` y `DISPONIBLE`.
5. Movete frente al PIR y observá el servo; el servo abre cuando hay movimiento y el nivel no está lleno.
6. Probá **Desconectar** y volvé a conectar.

Para una evaluación reproducible, anotá la distancia de la superficie, el estado mostrado, la respuesta del servo y cualquier lectura `SIN_ECO`. No presentes las pruebas de banco como validación de una tapa real o de seguridad mecánica.

## Límites y solución de problemas

- El umbral de llenado está fijado en `UMBRAL_LLENO_CM = 8` dentro de `cesto_ble.py`.
- Lecturas ultrasónicas erráticas suelen deberse a mala alineación, superficie irregular, alimentación o conexiones; evitá que ECHO supere 3,3 V en GPIO 4.
- Si el servo tiembla o reinicia la placa, usá una fuente separada dimensionada para el servo y mantené GND común.
- El PIR puede necesitar un período de estabilización después de encenderse; verificá que OUT cambie y que el GND sea común.
- El cargador no guarda el script como `main.py`: solo lo ejecuta durante esa sesión.
- La app BLE funciona en Android; no asumas compatibilidad con iOS sin validarla por separado.

## Licencia y autoría

Proyecto académico de Agustina Foglia y Julieta Giordana. Agregá aquí la licencia que autoricen las autoras antes de permitir reutilización del código o los recursos gráficos.
