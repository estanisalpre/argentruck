"""Fase 5.4: coloca el reloj del día (ADayNightCycle) en L_Proto_Depot.

Lo conecta al sol ("Sun") y a la niebla ("HeightFog") del mapa y toma la intensidad actual del
sol como la de día. El reloj trae su propia luna y la exposición de la cámara.
Los valores (horas de sol, intensidades, exposición) se ajustan en el actor "DayNightCycle"
del mapa (carpeta Lighting). También le pone el cielo estrellado (night_sky_tools, D-061).

Re-ejecutable: borra el reloj anterior y pone uno nuevo (con los valores por defecto).
Ejecutar con: Tools/Scripts/editor_python.sh Tools/EditorPython/setup_day_night.py --gui
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import night_sky_tools  # noqa: E402

MAP_PATH = "/Game/ArgenTruck/Maps/Prototype/L_Proto_Depot"
level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fail(msg):
    unreal.log_error("DAYNIGHT_ABORT: " + msg)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit(1)


if not level_editor.load_level(MAP_PATH):
    fail("no se pudo abrir el mapa")
by_label = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
sun, fog = by_label.get("Sun"), by_label.get("HeightFog")
if sun is None or fog is None:
    fail(f"falta el sol o la niebla (Sun: {sun}, HeightFog: {fog})")
for a in actors.get_all_level_actors():
    if a.get_class().get_name() == "DayNightCycle":
        actors.destroy_actor(a)

sun_light = sun.get_component_by_class(unreal.DirectionalLightComponent)
intensity = sun_light.get_editor_property("intensity")
clock = actors.spawn_actor_from_class(unreal.DayNightCycle, unreal.Vector(0.0, 0.0, 5000.0))
clock.set_actor_label("DayNightCycle")
clock.set_folder_path("Lighting")
clock.set_editor_property("sun", sun)
clock.set_editor_property("fog", fog)
clock.set_editor_property("sun_intensity", intensity)
fog_color = fog.get_component_by_class(unreal.ExponentialHeightFogComponent).get_editor_property("fog_inscattering_luminance")
clock.set_editor_property("day_fog_color", fog_color)
night_sky_tools.apply(clock)   # cielo estrellado (D-061)
if not level_editor.save_current_level():
    fail("no se pudo guardar el mapa")
unreal.log(f"DAYNIGHT_DONE sol {intensity} lux, niebla {fog_color}")
unreal.SystemLibrary.quit_editor()
