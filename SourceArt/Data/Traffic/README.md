# Datos del tránsito (Fase 8, D-062)

`DT_SpeedLimits.csv` — velocidad máxima (km/h) por tipo de vía (fila) y de vehículo (columna). Lo importa
`Tools/EditorPython/setup_traffic.py` como `DT_SpeedLimits` (filas `FTrafficSpeedLimitRow`).

Fuente: **Ley Nacional de Tránsito 24.449, art. 51** (texto actualizado en Infoleg:
https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/818/texact.htm).
- Zona urbana: calles 40, avenidas 60; rutas que atraviesan zonas urbanas 60 (salvo cartel).
- Zona rural: motos, autos y camionetas 110; micros y ómnibus 90; camiones 80.
- Semiautopistas: como la rural, motos y autos 120.
- Autopistas: como la rural, motos y autos 130, ómnibus 100.

Supuestos (no los dice la ley con esas palabras): utilitarios y furgones de hasta 3.500 kg (`VanKmh`) y
camionetas (`PickupKmh`) van como los autos también en semiautopistas y autopistas. Donde OpenStreetMap trae
`maxspeed` (el cartel real), manda el cartel (a camiones y micros no les sube su máxima).
