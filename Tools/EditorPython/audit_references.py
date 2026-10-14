"""Lista dependencias y referencias de carpetas de contenido.

Escribe un informe en Saved/Audit/references.txt. Sirve para verificar qué assets
dependen de una carpeta antes de borrarla o moverla.
"""
import os
import unreal

ROOTS = [
    "/Game/Variant_Combat",
    "/Game/Variant_Platforming",
    "/Game/Variant_SideScrolling",
    "/Game/ThirdPerson",
    "/Game/Input",
    "/Game/LevelPrototyping",
    "/Game/Characters",
]

registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)
opts = unreal.AssetRegistryDependencyOptions(True, True, True, True, True)


def packages_under(root):
    assets = registry.get_assets_by_path(root, recursive=True)
    return sorted({str(a.package_name) for a in assets})


lines = []
for root in ROOTS:
    pkgs = packages_under(root)
    lines.append(f"===== {root} ({len(pkgs)} paquetes)")
    for pkg in pkgs:
        refs = registry.get_referencers(pkg, opts) or []
        deps = registry.get_dependencies(pkg, opts) or []
        ext_refs = sorted({str(r) for r in refs if not str(r).startswith(root + "/")})
        ext_deps = sorted({str(d) for d in deps if str(d).startswith("/Game/") and not str(d).startswith(root + "/")})
        lines.append(f"  {pkg}")
        for r in ext_refs:
            lines.append(f"      <- referenciado por {r}")
        for d in ext_deps:
            lines.append(f"      -> depende de {d}")

out_dir = os.path.join(unreal.Paths.project_saved_dir(), "Audit")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "references.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("AUDIT_DONE")
