#!/usr/bin/env bash
# Arma en Unreal el camión 1114 con su acoplado (D-057) desde los FBX de SourceArt, en un solo paso.
# Pasos: [reset si ya estaba] -> importar camión y acoplado -> física/Blueprints -> luces -> vidrios
#        -> contratos (usan el acoplado) -> poner el 1114 en los mapas -> verificación del proyecto.
# Antes: Tools/Scripts/blender.sh Tools/Blender/make_truck_1114.py y .../make_acoplado.py.
# Requiere el editor cerrado. Se detiene en el primer paso que falle.
# Uso: Tools/Scripts/rebuild_1114.sh [--reset]
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$PROJECT_ROOT"
LOG="$PROJECT_ROOT/Saved/Logs/$PROJECT_NAME.log"

# Corre un script y exige que el log contenga la marca de éxito ($2).
step() {
	echo "== $1"
	Tools/Scripts/editor_python.sh "Tools/EditorPython/$1" ${3:-} >/dev/null 2>&1 || true
	if ! grep -q "$2" "$LOG"; then
		echo "FALLÓ $1:" >&2
		grep -E "LogPython: (Error|Warning)|_ABORT|_FAIL" "$LOG" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | head -20 >&2
		exit 1
	fi
	grep -E "LogPython: [A-Z0-9]+:" "$LOG" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-200 | tail -8 || true
}

if [[ "${1:-}" == "--reset" ]]; then
	step reset_1114.py RESET1114_DONE --gui
fi
step import_truck_1114.py T1114IMPORT_DONE --gui
step import_acoplado.py ACOPLADOIMPORT_DONE --gui
step setup_truck_1114.py TRUCK1114_DONE --gui
step setup_acoplado.py ACOPLADOSETUP_DONE --gui
step setup_vehicle_lights.py LIGHTSSETUP_DONE --gui
step setup_truck_mule_glass.py GLASS_DONE
step setup_jobs.py JOBSETUP_DONE --gui
step replace_truck_1114.py REPLACE1114_DONE --gui
step verify_project.py VERIFY_OK
echo "REBUILD_OK"
