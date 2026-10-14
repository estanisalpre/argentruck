# Roadmap y estado

Fases del documento maestro (VISION.md §8) con su estado real. Una etapa se marca como
completa solo cuando sus criterios de aceptación se comprobaron en el editor.

| Fase | Tema | Estado |
|---|---|---|
| 0 | Preparación | Validada en editor (2026-10-14) |
| 1 | Personaje e interacción | En curso |
| 2 | Vehículo (Chaos Vehicles, motor, caja manual) | — |
| 3 | Remolque | — |
| 4 | Primer trabajo | — |
| 5 | Inmersión (necesidades, mate, descanso) | — |
| 6 | Mundo argentino (primera región) | — |
| 7 | Simulación ampliada | — |

---

## Fase 0 — Preparación

- [x] Verificar versión del motor: UE 5.8.
- [x] Proyecto C++ creado y compilando (editor y juego, Development Win64).
- [x] Git + Git LFS, remoto `git@github.com:estanisalpre/argentruck.git`.
- [x] Limpieza de la plantilla (variantes, mapa, plugins sin uso).
- [x] Estructura de carpetas de código y contenido.
- [x] Convenciones ([CONVENTIONS.md](CONVENTIONS.md)).
- [x] Escena de pruebas `L_Proto_Depot` como mapa por defecto.
- [x] Decisiones técnicas documentadas ([DECISIONS.md](DECISIONS.md)).
- [x] Scripts de compilación, automatización y verificación desde WSL.

**Validación en el editor (aprobada por el usuario el 2026-10-14):**
1. El editor abre directamente `L_Proto_Depot` sin errores en *Message Log*.
2. Content Browser muestra `ArgenTruck/` con la estructura nueva; no existen `ThirdPerson/`
   ni `Variant_*`.
3. *Play* (Alt+P): el personaje aparece en la playa de estacionamiento, camina, salta y
   mira con el mouse.
4. Se ve la ruta, la playa, el depósito y el cielo con iluminación correcta.

## Fase 1 — Personaje e interacción

Cámaras y teclas definidas en D-011: primera persona a pie, F para interactuar/subir/bajar,
C para alternar cabina ↔ exterior dentro del camión.

Objetivo: el jugador camina en primera persona, detecta objetos interactuables, sube a un
camión provisional y vuelve a bajar en una posición segura, sin perder el control.

Etapas, cada una se valida antes de pasar a la siguiente:

1. ✅ **Cámara en primera persona a pie** (validada en editor, 2026-10-14). `FirstPersonCamera`
   a ~1,66 m, el cuerpo gira con el mouse, malla propia invisible (`OwnerNoSee`). Se quitó el
   salto (`JumpAction`, `DoJumpStart/End`) por decisión de diseño: por ahora no se salta.
   1b. Pendiente: limpiar el soporte táctil heredado (PlayerController + `Input/Touch/*`).
2. **Sistema de interacción.** `IInteractable` (interfaz C++, implementable en Blueprint) +
   `UInteractionComponent` en el personaje: traza desde la cámara, detecta el objeto enfocado,
   expone el texto de acción ("Subir al camión") y ejecuta con `IA_Interact` (tecla F).
   Prueba: un actor de prueba que cambia de color al interactuar.
3. **Camión provisional.** Actor/pawn con caja simple, punto de interacción en la puerta del
   conductor, posición del asiento y puntos de salida configurables por vehículo.
4. **Entrada y salida.** Posesión del camión desde el PlayerController; el personaje se oculta,
   se desactiva su colisión y se adjunta. Al salir: se valida el punto de salida con un
   barrido de cápsula (sin geometría, con suelo debajo), se restaura todo y se vuelve a
   poseer al personaje. Cambio de Input Mapping Context a pie ↔ vehículo.

Criterios de aceptación de la fase (VISION.md §10):
- El personaje entra y sale del camión sin perder el control.
- No se puede entrar si el vehículo no admite la interacción.
- No se puede salir si el camión supera una velocidad configurable.
- Nunca aparece dentro de geometría, debajo del camión ni en el aire.
- Estados del personaje y del vehículo sincronizados tras 20 ciclos de entrar/salir.
