# SourceArt/City — modelos de la ciudad (D-065)

Casas, edificios, faroles, muros y árboles **descargados por el usuario**, ya preparados para el juego por
`Tools/Blender/make_city_models.py`. Cada uno está en su tamaño real, con la fachada mirando a +Y en Unreal y el
origen en el piso, en el medio del frente. Las paredes para pintar van marcadas en el alfa de los colores de vértice.

- `<Id>/SM_City_<Id>.fbx`: casas, edificios, muros y el farol.
- `Trees/<Id>/SM_City_<Id>.fbx` y `Trees/T_*.png`: los árboles, con sus texturas.
- `Sidewalk/T_CitySidewalk_*.png`: la vereda de 64 panes. Es nuestra, hecha por código con `Tools/Textures/make_sidewalk.py`.
- `catalog.json`: tamaño, tipo, peso y "lo clara que es la pared" de cada modelo. Lo leen el armado de manzanas
  (`Tools/GeoPipeline/city_blocks.py`) y `setup_city.py`.

## Originales y licencias

Los archivos originales (OBJ/FBX) están en `Saved/Previews/Buildings/city/` y **no van a git** (`Saved/` está ignorado).
La lista de los originales está en `Tools/Blender/city_models.json`.

**PENDIENTE**: confirmar de dónde salió cada modelo y que su licencia permita el uso comercial (regla 7). Hasta entonces,
estos modelos son solo de prueba. Los textos que traen son genéricos ("HOSPITAL", "BAR") y no tienen marcas.
