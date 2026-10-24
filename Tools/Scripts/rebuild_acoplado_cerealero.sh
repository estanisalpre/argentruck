#!/usr/bin/env bash
# Arma en Unreal el acoplado cerealero de 4 ejes (D-068) desde los FBX de SourceArt, en un solo paso, y lo
# pone en el playón del mapa de prueba 2 (11 combinaciones de colores).
# Pasos: [reset si ya estaba] -> importar -> física/Blueprints/pintura/texto -> luces -> playón -> verificación.
# Antes: Tools/Scripts/blender.sh Tools/Blender/make_acoplado_cerealero.py
# Requiere el editor cerrado. Se detiene en el primer paso que falle.
# Uso: Tools/Scripts/rebuild_acoplado_cerealero.sh [--reset]
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
LOG="$PROJECT_ROOT/Saved/Logs/$PROJECT_NAME.log"

# Corre un script y exige que el log contenga la marca de éxito ($2).
step() {
	echo "== $1"
	Tools/Scripts/editor_python.sh "Tools/EditorPython/$1" ${3:-} >/dev/null 2>&1 || true
	if ! grep -q "$2" "$LOG"; then
		echo "FALLÓ $1:" >&2
		grep -E "LogPython: (Error|Warning)|_ABORT|_FAIL|Failed to compile" "$LOG" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | head -20 >&2
		exit 1
	fi
	grep -E "LogPython: [A-Z0-9]+:|Failed to compile Material" "$LOG" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-220 | tail -12 || true
}

if [[ "${1:-}" == "--reset" ]]; then
	step reset_acoplado_cerealero.py ACCEREALRESET_DONE --gui
fi
step import_acoplado_cerealero.py ACCEREALIMPORT_DONE --gui
step setup_acoplado_cerealero.py ACCEREALSETUP_DONE --gui
step setup_vehicle_lights.py LIGHTSSETUP_DONE --gui
step setup_trailer_showroom.py SHOWROOM_DONE --gui
step verify_project.py VERIFY_OK
echo "REBUILD_OK"
