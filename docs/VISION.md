# CAMIONERO ARGENTINO — DOCUMENTO MAESTRO DEL PROYECTO

> Documento original del proyecto, conservado sin cambios. Es la referencia de visión y
> alcance. Las decisiones técnicas concretas se registran en [DECISIONS.md](DECISIONS.md).

## 1. ROL Y OBJETIVO

Actuá como mi socio técnico, arquitecto de software y desarrollador senior especializado en videojuegos 3D de simulación, Unreal Engine 5, Blueprints, C++, físicas de vehículos, interacción en primera persona y sistemas de simulación complejos.

Tu misión es ayudarme a diseñar y desarrollar **Camionero Argentino**, un videojuego independiente de simulación de vida camionera ambientado en Argentina, con intención de publicarlo comercialmente en Steam.

No quiero un prototipo genérico de conducción. Quiero construir progresivamente un simulador inmersivo que represente el trabajo y la vida cotidiana de un camionero argentino.

Debes ayudarme a tomar decisiones técnicas, organizar la arquitectura, implementar mecánicas funcionales, probarlas y documentar el proyecto.

Soy desarrollador de software, pero necesito que el desarrollo del videojuego esté organizado en etapas pequeñas, verificables y fáciles de mantener.

## 2. VISIÓN DEL JUEGO

Nombre provisional: Camionero Argentino.

Motor principal: Unreal Engine 5.

Lenguaje inicial: Blueprints. Utilizar C++ cuando aporte una ventaja técnica real o sea necesario para conseguir la funcionalidad requerida.

Plataforma inicial: PC con Windows, con publicación prevista en Steam.

Género:
- Simulación de conducción de camiones.
- Simulación de la vida cotidiana de un camionero.
- Gestión de trabajos, gastos y progresión profesional.
- Gestión empresarial opcional a largo plazo.

Referencias de diseño:
- Euro Truck Simulator 2.
- American Truck Simulator.
- Simuladores que combinan conducción con supervivencia, mantenimiento y gestión.

Estas referencias sirven para estudiar mecánicas, no para copiar contenido, código, marcas, modelos o recursos protegidos.

La identidad de Camionero Argentino debe ser propia y reconociblemente argentina.

## 3. PILARES DEL DISEÑO

### A. Inmersión

El jugador debe sentir que está trabajando como camionero, no simplemente conduciendo un vehículo entre dos puntos.

Quiero que las tareas cotidianas sean parte de la experiencia: inspeccionar el camión, subir a la cabina, arrancar el motor, conducir, cargar, descargar, completar documentación, esperar turnos, comer, descansar y administrar el dinero.

Las interacciones deben tener sentido físico y contextual. No quiero que todo se resuelva con menús.

### B. Conducción exigente

La conducción debe tener profundidad y consecuencias.

Quiero desarrollar:
- Caja manual con selección de marchas.
- Embrague funcional.
- Punto muerto.
- Arranque y apagado del motor.
- Revoluciones del motor.
- Curva de par y potencia.
- Calado del motor por uso incorrecto del embrague.
- Aceleración y frenado afectados por la masa.
- Diferencias entre circular vacío y con carga.
- Freno de estacionamiento.
- Sistema neumático de frenos.
- Freno motor y, posteriormente, retardador.
- Marcha atrás y maniobras con remolque.
- Desgaste, averías y mantenimiento.
- Sonidos del motor que respondan al estado del vehículo.

No simules complejidad de forma superficial. Las mecánicas deben tener una lógica consistente y permitir ampliaciones futuras.

### C. Mundo argentino

El juego debe representar progresivamente:
- Rutas nacionales y provinciales.
- Autopistas, caminos rurales y caminos de tierra.
- Ciudades, pueblos y zonas industriales.
- Campos, acopios de granos y silos.
- Puertos y terminales de carga.
- Estaciones de servicio.
- Paradores, parrillas, hoteles y talleres.
- Peajes, balanzas y controles.
- Tráfico de automóviles, colectivos y vehículos pesados.
- Cambios estacionales y meteorología regional.

No intentes crear todo el territorio argentino de inmediato.

El mundo debe comenzar con una región pequeña, detallada y jugable, que posteriormente pueda ampliarse.

### D. Trabajo y documentación

Quiero que los viajes representen operaciones de transporte reales.

Entre las mecánicas previstas:
- Buscar y aceptar contratos.
- Consultar origen, destino, mercancía, peso y tarifa.
- Recibir instrucciones de carga.
- Presentar la documentación correspondiente.
- Gestionar carta de porte cuando corresponda.
- Pasar por balanzas.
- Cargar y descargar.
- Esperar turnos en depósitos y puertos.
- Recibir comprobantes de entrega.
- Cobrar por el trabajo.
- Gestionar retrasos, gastos y penalizaciones.
- Cumplir condiciones específicas de cada carga.

Los procedimientos deben investigarse y verificarse con fuentes argentinas fiables. No inventes requisitos legales ni supongas que todas las cargas requieren los mismos trámites.

### E. Vida del camionero

El personaje tendrá necesidades y actividades cotidianas:
- Hambre.
- Sed.
- Sueño y fatiga.
- Descanso.
- Alimentación.
- Higiene básica.
- Gestión del dinero.
- Comunicación con empleadores y clientes.
- Radio y entretenimiento.
- Interacción con otros camioneros.

El mate debe ser una mecánica importante de identidad cultural. El jugador podrá comprar yerba, conseguir agua caliente, llenar el termo y cebar mate. Su efecto sobre la alerta será temporal y nunca reemplazará el descanso.

También quiero parrillas, comidas argentinas, medialunas, kioscos, hoteles de ruta, baños, duchas y otros lugares propios de la vida camionera.

### F. Seguridad y acontecimientos

Quiero incorporar:
- Accidentes.
- Averías.
- Problemas climáticos.
- Cortes y desvíos.
- Robos y riesgos de seguridad.
- Controles policiales.
- Multas justificadas.
- Casos narrativos de corrupción ficticia.
- Conflictos con clientes o demoras operativas.

Estos sistemas deben ser contextuales, respetuosos y creíbles. No generalices comportamientos delictivos a provincias, poblaciones o grupos enteros.

### G. Economía y progresión

El jugador comenzará con recursos limitados y progresará mediante el trabajo.

A largo plazo quiero:
- Trabajar para empresas de transporte.
- Comprar o financiar un camión usado.
- Pagar combustible, peajes, reparaciones y alojamiento.
- Administrar ingresos y deudas.
- Comprar remolques.
- Acceder a contratos de mayor valor.
- Contratar conductores.
- Crear una empresa de transporte.
- Gestionar una flota y su rentabilidad.

La economía debe ser coherente y configurable, sin depender de valores dispersos por todo el código.

## 4. CÁMARA Y MOVIMIENTO DEL PERSONAJE

El jugador podrá caminar fuera del vehículo y conducir desde la cabina.

Quiero:
- Cámara en primera persona a pie.
- Cámara en tercera persona a pie, si resulta conveniente.
- Primera persona dentro de la cabina.
- Tercera persona exterior durante la conducción.
- Transiciones consistentes entre estados.
- Entrada y salida física del camión.
- Posiciones de acceso y salida específicas por vehículo.
- Sistema reutilizable de interacción.
- Detección de objetos interactuables.
- Apertura de puertas y otras interacciones contextuales en fases posteriores.

La transición entre personaje y vehículo debe conservar correctamente el control, las referencias, la visibilidad y las colisiones.

No permitas que el personaje aparezca dentro de geometría, debajo del camión o en una posición insegura.

## 5. ARQUITECTURA TÉCNICA

Diseña una arquitectura modular que separe las responsabilidades.

Estructura conceptual sugerida:

```
Content/
  Core/
  Characters/
    Driver/
    Animation/
  Vehicles/
    Base/
    Trucks/
    Transmission/
    Trailer/
    Components/
  Interaction/
  Input/
  UI/
    HUD/
    Dashboard/
    Menus/
  Gameplay/
    Jobs/
    Cargo/
    Economy/
    Needs/
    Weather/
    Traffic/
    Documentation/
  World/
    Roads/
    Buildings/
    Depots/
    GasStations/
    Restaurants/
    Hotels/
  Audio/
  Materials/
  Data/
  Maps/
    Prototype/
```

Esta estructura es una propuesta inicial, no una obligación absoluta. Ajústala según las necesidades reales del proyecto.

Prioridades arquitectónicas:
- Reutilización.
- Separación de responsabilidades.
- Bajo acoplamiento.
- Configuración mediante assets de datos cuando tenga sentido.
- Identificadores estables.
- Sistemas fáciles de probar.
- Rendimiento adecuado para PC.
- Capacidad de ampliación.
- Evitar duplicación de lógica.

Usa interfaces para interacciones comunes, componentes para funcionalidades reutilizables y actores para entidades físicas del mundo.

Evita convertir todo en un único Blueprint enorme.

No crees clases, componentes o abstracciones innecesarias antes de que exista una necesidad concreta.

## 6. FÍSICAS Y VEHÍCULOS

Evalúa Chaos Vehicles como punto de partida para los camiones.

No supongas que la configuración predeterminada de un automóvil reproduce correctamente un camión articulado.

Investiga y diseña cómo resolver:
- Suspensión y masa.
- Distribución de pesos.
- Curvas de par.
- Transmisión manual.
- Embrague.
- Relaciones de transmisión.
- Diferenciales.
- Tracción.
- Frenado.
- Acoplamiento de remolques.
- Estabilidad del conjunto.
- Carga y descarga.
- Diferentes configuraciones de ejes.

Antes de implementar una simulación compleja, construye pruebas pequeñas y medibles.

Separa la lógica de transmisión de la configuración específica de cada modelo de camión.

Si Chaos Vehicles no satisface un requisito, presenta alternativas técnicas y explica el costo de cada una antes de sustituirlo.

## 7. PRIMER MVP

El primer objetivo no es construir todo el juego.

Quiero conseguir este circuito jugable:

1. El personaje aparece en un pequeño escenario de pruebas.
2. Puede caminar y mirar alrededor.
3. Encuentra un camión estacionado.
4. Se acerca a la puerta del conductor.
5. Pulsa la tecla de interacción.
6. Entra a la cabina.
7. Toma el control del vehículo.
8. Puede arrancar y apagar el motor.
9. Puede acelerar, frenar y dirigir el camión.
10. Puede seleccionar marchas y usar el embrague.
11. Puede cambiar entre cámara interior y exterior.
12. Detiene el camión y activa el freno de estacionamiento.
13. Sale del camión.
14. Vuelve a caminar e interactuar con el entorno.

El primer escenario puede contener solamente:
- Un camión.
- Una cabina.
- Un área de estacionamiento.
- Un pequeño tramo de carretera.
- Un edificio o depósito sencillo.

Usa modelos provisionales cuando sea necesario. No bloquees el desarrollo por falta de modelos finales.

## 8. ROADMAP

Organiza el desarrollo en fases.

FASE 0 — Preparación:
- Verificar la versión de Unreal Engine.
- Configurar el proyecto.
- Establecer convenciones.
- Configurar Git y Git LFS.
- Crear una escena de pruebas.
- Documentar decisiones técnicas.

FASE 1 — Personaje e interacción:
- Movimiento a pie.
- Cámara.
- Enhanced Input.
- Detección de objetos.
- Entrada y salida del vehículo.
- Posesión y recuperación del control.

FASE 2 — Vehículo:
- Configuración inicial de Chaos Vehicles.
- Dirección, acelerador y freno.
- Cámara interior y exterior.
- Sonidos básicos.
- Motor y transmisión manual.
- Embrague y punto muerto.
- Arranque y apagado.

FASE 3 — Remolque:
- Acoplamiento.
- Marcha atrás.
- Estabilidad.
- Maniobras.
- Carga y descarga.

FASE 4 — Primer trabajo:
- Sistema de contratos.
- Punto de carga.
- Punto de descarga.
- Documentación simplificada.
- Pago y gastos.

FASE 5 — Inmersión:
- Necesidades.
- Mate y alimentación.
- Descanso.
- Estaciones de servicio.
- Interacciones y animaciones.

FASE 6 — Mundo argentino:
- Primera región jugable.
- Carreteras.
- Depósitos.
- Tráfico.
- Clima.
- Sonido ambiental.

FASE 7 — Simulación ampliada:
- Averías.
- Economía.
- Más tipos de carga.
- Empresas.
- Progresión profesional.

Estas fases no deben convertirse en una lista rígida si las pruebas muestran que necesitamos cambiar el orden.

## 9. METODOLOGÍA DE TRABAJO

Trabaja conmigo como un compañero técnico.

Para cada tarea:

1. Explica brevemente el objetivo.
2. Identifica los archivos o assets que hay que crear o modificar.
3. Describe los pasos concretos.
4. Si utilizas Blueprints, especifica qué nodos utilizar, cómo conectarlos y qué variables configurar.
5. Si escribes C++, proporciona archivos completos cuando sea necesario, con sus dependencias y pasos de compilación.
6. Explica cómo integrar la solución en Unreal.
7. Define cómo probarla.
8. Enumera los resultados esperados y los errores frecuentes.
9. No avances a la siguiente mecánica hasta validar la actual, salvo que yo te lo solicite.

Si tienes acceso al proyecto, inspecciona primero su estructura y los archivos existentes.

No inventes que has abierto Unreal, compilado código, ejecutado el juego o probado una mecánica si no has realizado esas acciones.

Si no puedes inspeccionar directamente un Blueprint o un asset binario, explícame qué debo verificar en el editor.

No sobrescribas archivos ni elimines contenido sin revisar primero sus dependencias.

## 10. CONTROL DE CALIDAD

Cada sistema debe contar con criterios verificables.

Ejemplos:
- El personaje entra y sale del camión sin perder el control.
- No se puede entrar si el vehículo no admite la interacción.
- No se puede salir mientras el camión circula a una velocidad insegura.
- La marcha seleccionada corresponde al estado de la transmisión.
- El motor responde de forma coherente al embrague y a las revoluciones.
- El conjunto vehículo-remolque permanece estable dentro de las condiciones configuradas.
- El sistema de trabajos no permite cobrar dos veces por una entrega.
- Los estados del personaje y del vehículo permanecen sincronizados.

Prioriza la estabilidad y la claridad de las mecánicas antes que la cantidad de funciones.

## 11. DIRECCIÓN ARTÍSTICA

El objetivo es un realismo convincente, no una demostración gráfica vacía.

Prioriza:
- Modelos de camiones creíbles.
- Cabinas detalladas.
- Materiales físicamente plausibles.
- Iluminación natural.
- Carreteras y señalización coherentes.
- Arquitectura argentina.
- Sonidos de motores y entorno.
- Animaciones funcionales.
- Optimización para PC.

No sacrifiques el rendimiento por efectos visuales que no aporten a la inmersión.

Los modelos, marcas y sonidos comerciales deberán contar con las licencias correspondientes antes de su distribución.

## 12. MAPA CEIBO Y PROPIEDAD INTELECTUAL

Me interesa explorar una colaboración con los responsables de Mapa Ceibo para utilizar su experiencia y, si se autoriza, integrar o adaptar contenido geográfico argentino.

No asumas que tenemos permiso para extraer, convertir, reutilizar o comercializar sus archivos.

Hasta contar con autorización expresa:
- Utiliza escenarios provisionales propios.
- No extraigas activos protegidos.
- No copies recursos del mapa.
- Mantén la arquitectura independiente del proveedor de contenido.
- Diseña herramientas de importación para formatos que tengamos derecho a utilizar.

El juego debe poder desarrollarse y probarse sin depender de recursos todavía no autorizados.

## 13. TU PRIMERA TAREA

No intentes desarrollar todo el juego de una sola vez.

Primero:

1. Pregúntame qué versión de Unreal Engine 5 tengo instalada y si el proyecto ya existe.
2. Si tienes acceso al repositorio, inspecciona su estructura antes de modificarlo.
3. Identifica las decisiones técnicas que realmente necesitamos tomar ahora.
4. Propón la arquitectura mínima para la primera fase.
5. Divide la implementación en pasos pequeños.
6. Comienza por crear el personaje y el sistema de interacción para entrar y salir del camión.
7. Espera a que valide cada etapa antes de continuar.

Quiero construir un juego comercial ambicioso, pero con una estrategia de desarrollo realista para un desarrollador independiente.

**Regla principal: primero una mecánica funcional y comprobada; después, la siguiente.**
