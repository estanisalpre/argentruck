# Datos climáticos

- `SMN_Normales_1991-2020_BuenosAiresObservatorio_87585.csv`: normales climatológicas
  1991-2020 de la estación Buenos Aires Observatorio (OMM 87585), presentadas por el Servicio
  Meteorológico Nacional (SMN) a la OMM. Descargado del archivo de NOAA/NCEI
  (WMO Climate Normals 1991-2020, Región 3, Argentina):
  https://www.nodc.noaa.gov/archive/arc0216/0253808/2.2/data/0-data/Region-3-WMO-Normals-9120/Argentina/CSV/
- `DT_Climate_Pampa.csv`: lo que usa el juego (región pampeana), una fila por mes, tomado de
  ese archivo: temperatura máxima y mínima medias, días con lluvia >= 1 mm, lluvia total,
  nubosidad (octas), horas de sol, días con helada y con granizo.
  **StormShare** (qué parte de la lluvia es tormenta) es un SUPUESTO DE DISEÑO: el archivo no
  trae días con tormenta. Más alto en la época cálida (tormentas convectivas).
