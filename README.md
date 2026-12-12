# Opterra: ala volante con INAV 9.1.0 (SpeedyBee F405 Mini + RadioMaster ER6 + GPS u-blox M10)

## Estado

- La placa está flasheada con **INAV 9.1.0** (target `SPEEDYBEEF405MINI`), con borrado completo.
- Respaldo de Betaflight: `backup/betaflight_4.4.3_diff_all.txt`.
- Configuración aplicada: `config/inav_9.1.0_flying_wing.txt`. Diff después de aplicarla: `backup/inav_9.1.0_diff_all_inicial.txt`.
- **Salidas:** `feature PWM_OUTPUT_ENABLE` es **obligatorio**. Sin él, INAV no manda señal a M1–M4 y el motor y los servos no responden, aunque el Configurator muestre valores.
- Sensores detectados: gyro y acelerómetro ICM42605 y **barómetro DPS310 OK**. El OSD va por MSP DisplayPort al DJI O4 (53×20).
- Diff con el O4 configurado: `backup/inav_9.1.0_diff_all_con_o4.txt`.
- **Configuración vigente (la que anda):** `backup/inav_9.1.0_diff_all_2026-12-06_wp_ok.txt` (`diff all` sacado de la placa después del vuelo del 2026-12-06 que hizo toda la misión WP bien). La anterior era `backup/inav_9.1.0_diff_all_gps_uart3.txt`. El GPS está en **UART3 a 115200 baud** (en UART6 no funcionaba; a 9600 los datos llegaban ~14 s tarde), con GPS + Galileo + BeiDou + GLONASS. `config/inav_9.1.0_flying_wing.txt` está actualizado para coincidir.

Para volver a aplicar la configuración (por ejemplo después de un reset):

```
python3 tools/apply_cli.py /dev/ttyACM0 config/inav_9.1.0_flying_wing.txt
```

## Cableado

### Salidas de motor y servos (cara inferior de la placa)

En INAV, S1–S4 son los pads **M1–M4** de la columna de 8 pads de la cara inferior, junto al conector JST SH de 8 pines. En el stack original ese conector va al ESC 4en1, que en esta ala no se usa.

![Cara inferior del F405 Mini: pads GND, BAT, M1–M4, CUR y TEL del conector de 8 pines](docs/img/f405mini_conector_8pines.png)

*Imagen del manual de SpeedyBee. El ESC 4en1 de la derecha es el del stack original y no se usa.*

| Pad (de arriba hacia abajo) | Conectar a |
|---|---|
| GND | Masa común: batería (−), GND del ESC y GND de los servos |
| BAT | Batería (+), 3S–6S. Alimenta la placa. Usar cable grueso (22–24 AWG), no el del conector SH. |
| **M1 (S1)** | Señal del ESC del motor |
| M2 (S2) | Libre. No sirve para servo porque comparte timer con el motor. |
| **M3 (S3)** | Señal del elevón izquierdo |
| **M4 (S4)** | Señal del elevón derecho |
| CUR | Sin usar |
| TEL | Sin usar |

El positivo (rojo) de los servos va al rojo del BEC del ESC. **No** conectarlo al 5V de la placa: son dos fuentes distintas. Poner el capacitor de 470 µF Low-ESR entre + y − de la batería, cerca de donde se alimenta la placa. Si se usa el cable de 8 pines, identificar cada hilo con el multímetro (continuidad contra el pad), no por el color.

### Resumen de conexiones

| Placa | Conectar a |
|---|---|
| **S1** | Señal del ESC del motor (verificado por MSP: S1/S2 = motor, S3/S4 = servos) |
| **S3** | Servo del elevón izquierdo (servo 1) |
| **S4** | Servo del elevón derecho (servo 2) |
| S2 | No usar. Comparte timer con el motor, así que no puede mover un servo. |
| **R2** (UART2 RX) | ER6 pin **TX** del conector CRSF de 4 pines (− + RX TX) |
| **T2** (UART2 TX) | ER6 pin **RX** del conector CRSF (telemetría) |
| **R3** (UART3 RX) | GPS **TX** (GPS a 115200 baud) |
| **T3** (UART3 TX) | GPS **RX** |
| **T1, R1, G** (fila inferior, cara superior) | **DJI O4**: OSD por MSP DisplayPort en UART1. El O4 se alimenta de una batería aparte; el pad 9V no se usa. |
| ~~SBUS~~ | **NO conectar** el cable SBUS del arnés DJI. Ese pad es R2, donde va el ELRS. |
| 5V / GND | ER6, pines **+** y **−** del conector CRSF (el ER6 acepta 4,5–8,4 V) |
| **4V5** / GND | GPS. El pad 4V5 tiene tensión también con la placa solo por USB; los pads de 5V solo con batería. |
| BAT / GND | Batería, para medir el voltaje en el OSD |

### DJI O4

Cable del O4: colores según el manual oficial (*DJI O4 Air Unit User Manual v1.0*):

| Cable | Función | Conectar a |
|---|---|---|
| Rojo | VCC, alimentación | **+ de la batería aparte** |
| Negro | GND de alimentación | **− de la batería aparte** |
| Blanco | UART_RX del O4 | **T1** |
| Gris | UART_TX del O4 | **R1** |
| Marrón | GND de señal | **G** de la placa (al lado de T1/R1). **Obligatorio**: es la única masa común entre las dos baterías. |
| Amarillo | S.Bus (DJI HDL) | **No conectar.** Cortar o sacar del conector y aislar. Si va al pad SBUS(R2), pelea con el ER6. |

- **Batería aparte:** O4 estándar **3,7–13,2 V** (1S a 3S como máximo; **una 4S lo quema**). O4 Pro 7,4–26,4 V (2S a 6S).
- **INAV:** UART1 como *MSP DisplayPort*, `osd_video_system = DJI_NATIVE` (OSD HD 53×20 con símbolos de INAV) y `enable_broken_o4_workaround = ON`. Esta última hace falta porque el firmware del O4 implementa mal MSP DisplayPort y, sin ella, el O4 no detecta el ARM (potencia de video y grabación). Ya está aplicado.
- **Antiparras:** actualizar el firmware de las antiparras y del O4, y activar el OSD personalizado (*Custom OSD / Canvas*) en el menú de pantalla. El diseño del OSD se arma en la pestaña OSD de INAV Configurator.

Los servos se alimentan del BEC del ESC o de un BEC aparte, nunca del pad de 5 V de la placa. Si el ESC tiene BEC, el cable rojo del ESC alimenta el riel de servos.

## RadioMaster ER6: salida CRSF

El ER6 tiene un **conector CRSF dedicado de 4 pines** (JST, marcado `− + RX TX` en el manual), separado de las salidas CH1–CH6. Las salidas PWM **no** pueden ser serie en el ER6: los pines serie del ESP32 (GPIO1/GPIO3) solo están en ese conector, por eso la web del receptor no ofrece *Serial TX/RX* en la tabla *PWM Output*.

| ER6 (conector CRSF) | Placa |
|---|---|
| TX | **R2** |
| RX | **T2** |
| + | 5V |
| − | GND |

1. Bindear el ER6 con la radio (misma bind phrase y versión de ELRS).
2. Entrar en WiFi: con el receptor encendido sin radio, a los ~60 s aparece la red `ExpressLRS RX` (clave `expresslrs`). Abrir http://10.0.0.1.
3. Pestaña **MODEL**, sección *Serial Protocol*: **CRSF**. Pestaña **OPTIONS**: *UART baud* **420000**. Las salidas PWM CH1–CH6 se dejan como están (no se usan). Guardar y reiniciar.
4. En la radio (RadioMaster GX12, EdgeTX 2.11): usar el modelo **INAV-OPT** (`MODELS/model02.yml` de la SD; copia en `backup/radio_gx12/`). Canales puros, sin mezclas ni dual rates, porque INAV hace la mezcla de elevones:

   | Canal | Fuente | INAV |
   |---|---|---|
   | CH1–CH4 | Ail, Ele, Thr, Rud al 100 % (AETR) | roll, pitch, throttle, yaw |
   | CH5–CH7 | SE, SC, SB | ver [Switches y modos](#switches-y-modos) |
   | CH8 | SF | sin uso (no hay modo asignado en INAV) |

   Al prender, la radio avisa si SE, SB o SF no están arriba. El modelo viejo `opterra` (plantilla de ala con mezcla en la radio) no sirve para INAV.

## Switches y modos

Radio RadioMaster GX12, modelo **INAV-OPT**. "Arriba" es −100 en EdgeTX (1000 µs), "abajo" es +100 = 2000 µs.

| Switch | Canal | Arriba | Medio | Abajo |
|---|---|---|---|---|
| **SE** | CH5 (AUX1) | desarmado | desarmado | **ARM** |
| **SC** | CH6 (AUX2) | **MANUAL** | **ANGLE** | **NAV WP** (misión) + ANGLE |
| **SB** | CH7 (AUX3) | — | — | **NAV RTH** |
| SF | CH8 (AUX4) | sin uso | sin uso | sin uso |

- **ARM (SE):** solo arma con el acelerador abajo del todo. ELRS manda CH5 como 1 bit, por eso arriba y medio son lo mismo (desarmado).
- **MANUAL (SC arriba):** los sticks van directo a los elevones, sin estabilización. NAV LAUNCH está siempre activo (ver abajo).
- **NAV LAUNCH (siempre activo, `feature FW_LAUNCH`, sin interruptor):** al armar queda en espera con el motor detenido aunque se suba el acelerador. Para lanzar: armar, subir el acelerador y tirar el ala. Cuando detecta el lanzamiento (aceleración y velocidad), espera 500 ms (`nav_fw_launch_motor_delay`) y arranca el motor a 1700 (`nav_fw_launch_thr`), subiendo a 18° con las alas niveladas. Termina al mover los sticks (el control pasa al piloto en `nav_fw_launch_end_time` = 3 s), a los 5 s (`nav_fw_launch_timeout`) o a los 50 m de altura (`nav_fw_launch_max_altitude`). **Al terminar, el motor pasa al stick de acelerador:** tenerlo arriba antes de tirar. Probar en el banco, sin hélice, que el OSD muestre el estado de lanzamiento al armar en ANGLE y en MANUAL.
- **ANGLE (SC medio):** estabilizado, el ala vuelve a nivel con los sticks sueltos y limita la inclinación. El acelerador lo maneja el piloto.
- **NAV WP (SC abajo):** ejecuta la misión cargada (subir a 3000 m y bajar). Acelerador automático: el stick de throttle no manda. **Sin misión cargada, INAV hace RTH en su lugar** (el OSD dice *EN ROUTE TO HOME*): es el comportamiento de INAV, no un error. La misión se pierde en cada reinicio salvo que esté guardada en la EEPROM y `nav_wp_load_on_boot = ON` (ya está en la configuración).
- **NAV RTH (SB abajo):** vuelve a casa y orbita a 50 m sobre el despegue. Acelerador automático. Tiene prioridad sobre SC (corta la misión).
- **Sin brújula, NAV no entra hasta que el ala se mueve.** INAV toma el rumbo del GPS y solo lo da por válido cuando, armada, va a **≥ 3 m/s (11 km/h) con ≥ 6 satélites**. Hasta entonces rechaza RTH y WP y sigue en ANGLE o MANUAL. Una vez que tuvo rumbo, lo mantiene hasta desarmar. En vuelo no es problema; en el banco hay que armar (sin hélice), caminar rápido o correr con el ala y después bajar SB o SC.
- En MANUAL, INAV ignora RTH y la misión: **pasar a MANUAL es la forma de recuperar el control total** ante cualquier problema.
- Antes de armar: **SB arriba** y acelerador abajo. Para probar ANGLE en el banco, sin hélice.

Failsafe (pérdida de enlace): **RTH**. Vuelve a casa a ≥ 50 m de altura y, al llegar, orbita bajando hasta **50 m sobre el despegue**. No aterriza solo.

## Telemetría en la PC durante el vuelo (mwp)

La telemetría CRSF (GPS, altura, velocidad, batería, actitud, modo, RSSI/LQ) baja por ELRS a la radio, y la radio la copia por USB a la PC.

1. Radio: **SYS → Hardware → USB-VCP = Telem Mirror**. Al enchufar el USB, elegir **USB Serial (VCP)**. Aparece como `Radiomaster GX12 Serial Port` (`/dev/ttyACM*`).
2. PC: `tools/telemetria.sh` abre **mwp** (instalado en `~/.local/bin/mwp`, compilado desde `~/src/mwptools`) en el puerto de la radio, sin enviar consultas (`-N`).
3. En mwp: selector de protocolo **CRSF** (no dejarlo en *Auto*) y **Connect**.

- Se actualiza cada 1–2 s (relación de telemetría ELRS 1:32). A gran altura o distancia puede cortarse un rato.
- Respaldo: logs en la SD de la radio (**MDL → Special Functions → SD Logs**) y el video con OSD grabado en las antiparras. mwp puede reproducir los logs de EdgeTX después del vuelo.

## Comprobaciones en banco (INAV Configurator, **SIN HÉLICE**)

1. **Calibrar el acelerómetro** (6 posiciones) en Setup / Calibration. Hasta hacerlo, la placa no arma.
2. **Alineación:** en Setup, inclinar el ala y comprobar que el modelo 3D se mueve igual. Si no, ajustar Board Alignment.
3. **Receptor:** en Receiver, comprobar que los sticks mueven los canales correctos y en el sentido correcto, y que CH5 a CH8 cambian con sus switches.
4. **Dirección de servos en MANUAL:**
   - Stick de roll a la derecha → elevón derecho **sube** y el izquierdo **baja**.
   - Stick de pitch hacia atrás → los dos elevones **suben**.
   - Si alguno va al revés, invertir en Outputs (servo reverse) o cambiar el signo en Mixer.
5. **Estabilización en ANGLE:**
   - Bajar la nariz con la mano → los elevones **suben**.
   - Bajar el ala derecha → elevón derecho **baja** y el izquierdo sube.
6. **Recorridos:** ajustar centro, mínimo y máximo de cada servo para que no fuercen.
7. **Motor:** en Outputs, con la hélice quitada, comprobar que gira y en qué sentido.
8. **Voltaje:** comparar la lectura del OSD con un multímetro y ajustar `vbat_scale` si hace falta.
9. **GPS** (al aire libre): debe conectar y dar fix 3D con ≥ 6 satélites (`gps_min_sats = 6`: con menos, INAV no da posición válida y los modos NAV no se activan). Si en `status` aparece `UBLOX Proto >= 15.0 required`, el módulo es un clon viejo (M7 o anterior) y no sirve con INAV 9.
10. **Failsafe:** sin hélice, armar en el piso y apagar la radio. El OSD debe mostrar FAILSAFE / RTH.

## Plan de vuelos (no saltar pasos)

1. **Vuelo 1, bajo (< 100 m):** despegar en MANUAL o ANGLE. Hacer AUTOTRIM y luego AUTOTUNE (se pueden asignar a un switch en Modes). Anotar el throttle de crucero y ajustar `nav_fw_cruise_thr`.
2. **Vuelo 2:** probar ALTHOLD/CRUISE, **RTH** con el switch y RTH por failsafe (apagar la radio unos segundos a baja altura).
3. **Vuelo 3:** misión corta de prueba a 100 m: `python3 tools/gen_mission.py LAT LON --alt 100 --end-alt 60`.
4. **Vuelo 4:** altura intermedia (por ejemplo 800 m), midiendo **tasa de ascenso y consumo (mAh/min)**.
5. Recién después, la misión de 3000 m.

## Misión de 3000 m

```
python3 tools/gen_mission.py LAT_DESPEGUE LON_DESPEGUE --alt 3000 --end-alt 120 --bearing <rumbo_a_barlovento>
```

- **WP1:** órbita (radio 75 m) a 200 m del despegue, subiendo hasta 3000 m. Con `nav_wp_enforce_altitude` el ala no sigue hasta llegar a esa altura (±10 m).
- **WP2:** misma órbita, bajando a 120 m (ángulo de descenso 15°).
- **WP3:** RTH. Orbita a 50 m sobre el despegue y el piloto aterriza en manual.

El archivo `.mission` se abre en INAV Configurator → **Mission Control** → *Load mission file*. Revisar en el mapa y luego *Save to FC* (y *Save to EEPROM*). En el campo: armar con fix 3D en el punto de despegue (ahí queda el *home*), subir a unos 50 m en ANGLE y pasar CH6 a NAV WP.

Las alturas son **relativas al punto de despegue**. Si los 3000 m son sobre el nivel del mar, generar la misión con `--amsl`.

### Riesgos técnicos

- **Batería:** estimado de 10 a 17 min para subir (3 a 5 m/s) y unos 12 min para bajar, o sea 25 a 30 min en total. Se valida con el vuelo 4 antes de intentarlo.
- **Viento en altura:** a 3000 m (unos 700 hPa) el viento suele superar la velocidad de crucero del Opterra (~15 m/s), y el ala puede no poder volver. Revisar el pronóstico a 700 hPa (por ejemplo en Windy) y no volar si supera unos 10 m/s.
- **Enlace:** las antenas dipolo tienen un nulo justo arriba. Por eso la órbita está desplazada 200 m. Usar packet rate 150 Hz o menos y potencia alta o dinámica en la radio.
- **Throttle de ascenso:** `nav_fw_max_thr = 1700` puede quedarse corto para subir. Ajustarlo con los datos del vuelo 4.
- **Frío:** unos 20 °C menos que en el suelo. La batería rinde menos.

### Legal

Volar a 3000 m es fuera de la vista (BVLOS) y en espacio aéreo controlado. En casi todos los países el límite general es de ~120 m. En Argentina (ANAC) es 122 m AGL con el ala siempre a la vista. Hace falta **autorización específica de la autoridad aeronáutica y coordinación de espacio aéreo (NOTAM)**, y lejos de aeródromos y rutas aéreas.
