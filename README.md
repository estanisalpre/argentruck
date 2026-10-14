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

## Documentación

- [Visión y documento maestro](docs/VISION.md)
- [Roadmap y estado](docs/ROADMAP.md)
- [Arquitectura](docs/ARCHITECTURE.md)
- [Convenciones](docs/CONVENTIONS.md)
- [Decisiones técnicas](docs/DECISIONS.md)
