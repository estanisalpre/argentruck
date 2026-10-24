# Comandos de consola de testeo

# Tiempo - Reloj
ArgenTruck.Hora 19:30 - Para ir a esa hora
ArgenTruck.Escala 300 - Para avanzar rápido el tiempo (lo normal es 10)

# Clima
ArgenTruck.Clima Tormenta - Para poner el clima (Soleado / Nublado / Tapado / Lluvia / Tormenta)
ArgenTruck.Fecha 15/07 - Salta a esa fecha (para ver estaciones)
ArgenTruck.ClimaInfo - Escribe en el log, mes por mes, la salida, puesta del sol, probabilidades de cada tiempo
ArgenTruck.Rayo 2 - Hace caer un relámpago a esa distancia en km (sin número: 1 km). El trueno llega con la demora real (a 2 km, ~6 s)
ArgenTruck.Clima Lluvia suave - Con "suave" al final, el tiempo cambia de a poco (transición)
ArgenTruck.Rayo 1 - 1: cercano | 5: para escuchar como tarda el trueno
ArgenTruck.GotasPantalla 0 - Apaga las gotas de lluvia en la pantalla (1 las vuelve a prender)

# HUD
F1 - Muestra u oculta el HUD del jugador (para fotos limpias)
ArgenTruck.HudDev 1 - HUD de desarrollo (el de antes: todo en texto y con las teclas); 0 vuelve al HUD del jugador

# Menú
ESC - Abre el menú (juego en pausa) y vuelve a jugar. En el editor ESC corta Play: usar F10
ArgenTruck.Menu 0 - Antes de Play: arranca directo jugando, sin pantalla inicial ni menú (para pruebas); 1 lo vuelve a poner

# Mapas (D-065)
ArgenTruck.Mapa 2 - Va al mapa de prueba, al lado de la manzana de la ciudad (ese mapa no guarda partida)
ArgenTruck.Mapa 1 - Vuelve a la provincia, donde quedó el camión (se guarda al salir de cada mapa)
ArgenTruck.Mapa 3 - Prueba de carga: una ciudad de 15 x 15 manzanas (7.768 casas, 2.700 faroles, 4.135 árboles)
ArgenTruck.Mapa - Sin número: muestra la lista de mapas en el log

# Rendimiento
ArgenTruck.FPS 0 - Oculta el contador de cuadros por segundo de abajo a la derecha (1 lo vuelve a mostrar)
  "58 FPS   17,2 ms   peor 31 ms": promedio del último medio segundo y el cuadro más lento (los tirones)
r.Shadow.Virtual.Enable 0 - apaga las sombras
ShowFlag.InstancedStaticMeshes 0 - oculta las plantas
ArgenTruck.Campo 0/1 - para medir rendimiento
ArgenTruck.Calidad 0-3 - niveles de calidad

# Tránsito
ArgenTruck.TransitoDebug 1 - Dibuja los carriles del tránsito alrededor de la cámara (0 lo apaga). Verde ruta, celeste autovía, amarillo ruta en pueblo, naranja avenida, gris calle, ROJO = no se adelanta; en los cruces: verde tiene paso, rojo cede, violeta prioridad de la derecha
ArgenTruck.TransitoDebugRadio 500 - Hasta dónde dibuja (m; por defecto 300)
ArgenTruck.Transito 0 - Apaga el tránsito automático (1 lo vuelve a prender; normal = prendido)
ArgenTruck.TransitoCruces 0 - Apaga las reglas de los cruces (ceder el paso), para comparar; 1 las vuelve a prender
ArgenTruck.TransitoLog 1 - Escribe en el log cada 5 s cuántos vehículos hay, cuántos tendría que haber y cuánto tarda
ArgenTruck.TransitoSombras 0 - Los vehículos que aparezcan después, sin sombra (para medir)
ArgenTruck.TransitoAca 3 - Pone 3 vehículos de prueba adelante tuyo, en tu carril (uno cada 40 m). Con tipo: ArgenTruck.TransitoAca 2 Truck (o Car, Moto, PICKUP para la camioneta gris)
ArgenTruck.TransitoPrueba 20 - Pone 20 vehículos de prueba al azar alrededor tuyo (hasta 500 m)
ArgenTruck.TransitoBorrar - Saca todos los vehículos del tránsito
ArgenTruck.TransitoInfo - Escribe en el log cada vehículo: tipo de vía, límite, objetivo y velocidad
  (con ArgenTruck.TransitoDebug 1, cada vehículo muestra arriba "velocidad / objetivo km/h"; en amarillo, la distancia
   al de adelante, "(vos)" si sos vos, "esperando N s" si está parado detrás de alguien y "cede el paso" en los cruces)

# Teclado
ArgenTruck.MostrarTeclas 1 - Muestra en pantalla el nombre de cada tecla que apretás (0 lo apaga). Sirve si ´ o + no hacen nada en tu teclado