#!/usr/bin/env bash
# download.sh
# Baja los datos crudos del pipeline geográfico (NO se versionan: son grandes y se pueden
# volver a bajar). Quedan en ~/.cache/argentruck-geo (disco de WSL, más rápido que /mnt/c).
# Ejemplo: Tools/GeoPipeline/download.sh   -> argentina-261014.osm.pbf verificado con MD5.
#
# OSM_DATE fija la "foto" de OpenStreetMap usada (Geofabrik guarda las de días anteriores):
# así el mundo se regenera igual aunque OSM cambie. Para actualizar, cambiar la fecha.
# Datos © colaboradores de OpenStreetMap, licencia ODbL (ver D-039).
set -euo pipefail
OSM_DATE="${OSM_DATE:-261014}"
CACHE="${GEO_CACHE:-$HOME/.cache/argentruck-geo}"
mkdir -p "$CACHE"
cd "$CACHE"
FILE="argentina-$OSM_DATE.osm.pbf"
URL="https://download.geofabrik.de/south-america/$FILE"
if [ ! -f "$FILE" ]; then
  echo "Bajando $URL ..."
  curl -fL --retry 3 -o "$FILE.part" "$URL"
  mv "$FILE.part" "$FILE"
fi
curl -fsL -o "$FILE.md5" "$URL.md5"
md5sum -c "$FILE.md5"

# Mojones (postes kilométricos) de las rutas nacionales, Vialidad Nacional (relevamiento 2018/2019),
# del servicio WFS del Observatorio Nacional de Transporte. El servidor no manda la cadena de
# certificados completa: curl de WSL no lo valida y el de Windows sí (completa la cadena), así que
# se usa curl.exe en vez de desactivar la verificación.
POSTS="postes_km_2018.geojson"
if [ ! -s "$POSTS" ]; then
  WFS="https://ide.transporte.gob.ar/geoserver/observ/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=observ:_3.4.1.1.4.poste_1km_2018&maxFeatures=28000&outputFormat=application/json"
  /mnt/c/Windows/System32/curl.exe -fsS -o "$POSTS.part" "$WFS"
  mv "$POSTS.part" "$POSTS"
fi
echo "Mojones: $(grep -o '"totalFeatures":[0-9]*' "$POSTS")"

# Países de Natural Earth (dominio público), versión "punto de vista argentino": incluye las
# Islas Malvinas como parte de la Argentina (Ley 26.651, mapa bicontinental). Se usa solo para
# las islas que el extracto de OSM no trae (D-041).
NE="ne_10m_admin_0_countries_arg"
if [ ! -s "$NE.zip" ]; then
  curl -fL --retry 3 -o "$NE.zip.part" "https://naciscdn.org/naturalearth/10m/cultural/$NE.zip"
  mv "$NE.zip.part" "$NE.zip"
fi
python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$NE.zip" "$NE"
echo "DOWNLOAD_OK $CACHE"
