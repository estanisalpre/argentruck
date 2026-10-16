# Camionero Argentino

Simulador de vida camionera ambientado en Argentina. Unreal Engine 5.8, PC (Windows).

## Requisitos

- Unreal Engine 5.8 (Epic Games Launcher)
- Visual Studio 2026 con la carga de trabajo "Desarrollo de juegos con C++"
- Git y Git LFS (`git lfs install`)

## Primeros pasos

```bash
git clone git@github.com:estanisalpre/argentruck.git
cd argentruck
git lfs pull
```

Abrir `ArgenTruck.uproject` (Unreal ofrece compilar el módulo la primera vez) o, desde WSL,
compilar con `Tools/Scripts/build.sh`. La primera apertura compila shaders y tarda bastante;
las siguientes son mucho más rápidas.

## Contenido de terceros (no está en el repositorio)

Los mapas de las regiones usan cuatro packs de Fab que NO se suben a git (unos 8 GB; licencia de
Fab). Después de clonar, agregarlos al proyecto desde la biblioteca de Fab (botón "Agregar al
proyecto" del Epic Games Launcher), cada uno en su carpeta de `Content/`:

| Pack | Carpeta | Para qué |
|---|---|---|
| MetaRoad: CitySample | `Content/UnrealDrive_CitySample` | Asfalto, veredas y hormigón (D-049) |
| Landscape Pro 2.0 Auto-Generated Material | `Content/STF` | Yuyos, pastos, arbustos y árboles (D-050) |
| Grass Material Pack | `Content/GrassMat` | Pasto del suelo y lodo de los caminos (D-050) |
| Water Materials | `Content/WaterMaterials` | Agua (todavía sin usar) |

Sin ellos el proyecto abre, pero rutas, suelo y plantas se ven con el material por defecto.

## Documentación

- [Visión y documento maestro](docs/VISION.md)
- [Roadmap y estado](docs/ROADMAP.md)
- [Arquitectura](docs/ARCHITECTURE.md)
- [Convenciones](docs/CONVENTIONS.md)
- [Decisiones técnicas](docs/DECISIONS.md)
