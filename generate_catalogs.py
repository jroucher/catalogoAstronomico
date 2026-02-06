#!/usr/bin/env python3
"""
Script para generar ficheros markdown con catálogo de imágenes de objetos celestes.
Extrae metadatos EXIF de cada imagen JPG usando mdls (macOS).
"""

import os
import subprocess
import re
from pathlib import Path
from urllib.parse import quote

# Directorio base
BASE_DIR = Path(__file__).parent

# Descripciones de objetos celestes comunes
OBJECT_DESCRIPTIONS = {
    "M 1": "Nebulosa del Cangrejo - Remanente de supernova en Tauro",
    "M 13": "Cúmulo globular de Hércules - Uno de los cúmulos más brillantes del hemisferio norte",
    "M 15": "Cúmulo globular en Pegaso - Contiene un púlsar y posiblemente un agujero negro",
    "M 16": "Nebulosa del Águila - Famosa por los 'Pilares de la Creación'",
    "M 17": "Nebulosa Omega/Cisne - Región de formación estelar en Sagitario",
    "M 20": "Nebulosa Trífida - Nebulosa de emisión, reflexión y oscura en Sagitario",
    "M 24": "Nube estelar de Sagitario - Sección del brazo espiral de la Vía Láctea",
    "M 27": "Nebulosa Dumbbell - Nebulosa planetaria en Vulpecula",
    "M 31": "Galaxia de Andrómeda - La galaxia espiral más cercana a la Vía Láctea",
    "M 33": "Galaxia del Triángulo - Tercera galaxia más grande del Grupo Local",
    "M 42": "Nebulosa de Orión - La nebulosa difusa más brillante del cielo",
    "M 45": "Las Pléyades - Cúmulo abierto también conocido como las Siete Hermanas",
    "M 51": "Galaxia del Remolino - Galaxia espiral interactuando con NGC 5195",
    "M 57": "Nebulosa del Anillo - Nebulosa planetaria en Lyra",
    "M 71": "Cúmulo globular en Sagitta - Cúmulo poco concentrado",
    "M 74": "Galaxia espiral en Piscis - Ejemplo perfecto de galaxia espiral de diseño",
    "M 81": "Galaxia de Bode - Galaxia espiral brillante en Osa Mayor",
    "M 82": "Galaxia del Cigarro - Galaxia starburst compañera de M81",
    "M 101": "Galaxia del Molinete - Galaxia espiral de frente en Osa Mayor",
    "M 102": "Galaxia del Huso - Galaxia lenticular en Draco",
    "NGC 2175": "Nebulosa de la Cabeza de Mono - Región HII en Orión",
    "NGC 2244": "Cúmulo del Rosetón - Cúmulo abierto en la Nebulosa Roseta",
    "NGC 6946": "Galaxia de los Fuegos Artificiales - Galaxia espiral intermedia",
    "NGC 6960": "Nebulosa del Velo Occidental - Parte del remanente de supernova del Cisne",
    "NGC 6992": "Nebulosa del Velo Oriental - Parte del remanente de supernova del Cisne",
    "NGC 7000": "Nebulosa Norteamérica - Nebulosa de emisión en el Cisne",
    "IC 434": "Nebulosa Cabeza de Caballo - Nebulosa oscura en Orión",
    "IC 1318": "Nebulosa Mariposa/Gamma Cygni - Nebulosa de emisión en el Cisne",
    "IC 5070": "Nebulosa del Pelícano - Nebulosa de emisión adyacente a NGC 7000",
    "Betelgeuse": "Estrella supergigante roja en Orión - Una de las estrellas más grandes conocidas",
    "C2023 A3 (Tsuchinshan-ATLAS)": "Cometa descubierto en 2023 - Cometa de largo período",
}


def get_object_description(folder_name: str) -> str:
    """Obtiene la descripción del objeto celeste."""
    # Buscar coincidencia exacta
    if folder_name in OBJECT_DESCRIPTIONS:
        return OBJECT_DESCRIPTIONS[folder_name]
    
    # Buscar coincidencia parcial (sin sufijos como _mosaic)
    base_name = re.sub(r'[_-]?(mosaic|sub).*$', '', folder_name, flags=re.IGNORECASE).strip()
    if base_name in OBJECT_DESCRIPTIONS:
        return OBJECT_DESCRIPTIONS[base_name]
    
    # Buscar por clave similar
    for key, desc in OBJECT_DESCRIPTIONS.items():
        if key.lower() in folder_name.lower() or folder_name.lower() in key.lower():
            return desc
    
    return f"Objeto celeste: {folder_name}"


def extract_metadata_mdls(image_path: Path) -> dict:
    """Extrae metadatos EXIF usando mdls (macOS)."""
    metadata = {
        "marca": "N/A",
        "modelo": "N/A",
        "focal": "N/A",
        "exposicion": "N/A",
        "latitud": "N/A",
        "longitud": "N/A",
        "alpha": "N/A",
    }
    
    try:
        result = subprocess.run(
            ["mdls", str(image_path)],
            capture_output=True,
            text=True,
            timeout=10
        )
        output = result.stdout
        
        # Parsear los campos
        patterns = {
            "marca": r'kMDItemAcquisitionMake\s*=\s*"([^"]*)"',
            "modelo": r'kMDItemAcquisitionModel\s*=\s*"([^"]*)"',
            "focal": r'kMDItemFocalLength\s*=\s*(\d+(?:\.\d+)?)',
            "exposicion": r'kMDItemExposureTimeSeconds\s*=\s*(\d+(?:\.\d+)?)',
            "latitud": r'kMDItemLatitude\s*=\s*(-?\d+(?:\.\d+)?)',
            "longitud": r'kMDItemLongitude\s*=\s*(-?\d+(?:\.\d+)?)',
            "alpha": r'kMDItemHasAlphaChannel\s*=\s*(\d+)',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, output)
            if match:
                value = match.group(1)
                if key == "focal":
                    metadata[key] = f"{value} mm"
                elif key == "exposicion":
                    metadata[key] = f"{value} s"
                elif key == "alpha":
                    metadata[key] = "Sí" if value == "1" else "No"
                elif key in ("latitud", "longitud"):
                    metadata[key] = f"{float(value):.6f}°"
                else:
                    metadata[key] = value
                    
    except Exception as e:
        print(f"  ⚠️  Error extrayendo metadatos de {image_path.name}: {e}")
    
    return metadata


def should_skip_folder(folder_name: str) -> bool:
    """Determina si se debe ignorar una carpeta."""
    lower_name = folder_name.lower()
    # Ignorar carpetas que terminan en "sub" o contienen "_sub"
    if lower_name.endswith("sub") or "_sub" in lower_name or "-sub" in lower_name:
        return True
    # Ignorar carpetas de video
    if "video" in lower_name:
        return True
    return False


def should_skip_file(filename: str) -> bool:
    """Determina si se debe ignorar un fichero."""
    lower_name = filename.lower()
    name_without_ext = os.path.splitext(lower_name)[0]
    # Ignorar ficheros que terminan en "sub"
    if name_without_ext.endswith("sub") or "_sub" in lower_name or "-sub" in lower_name:
        return True
    # Ignorar thumbnails
    if "_thn" in lower_name:
        return True
    return False


def get_jpg_files(folder: Path) -> list[Path]:
    """Obtiene todos los ficheros JPG/JPEG de una carpeta (no recursivo)."""
    files = []
    for ext in ("*.jpg", "*.JPG", "*.jpeg", "*.JPEG"):
        files.extend(folder.glob(ext))
    
    # Filtrar ficheros que deben ser ignorados
    files = [f for f in files if not should_skip_file(f.name)]
    
    return sorted(files)


def generate_markdown(folder: Path) -> str:
    """Genera el contenido markdown para una carpeta."""
    folder_name = folder.name
    description = get_object_description(folder_name)
    
    lines = [
        f"# {folder_name}",
        "",
        f"## Descripción",
        description,
        "",
        "## Imágenes",
        "",
    ]
    
    jpg_files = get_jpg_files(folder)
    
    if not jpg_files:
        lines.append("*No se encontraron imágenes JPG en esta carpeta.*")
        return "\n".join(lines)
    
    for img_path in jpg_files:
        metadata = extract_metadata_mdls(img_path)
        
        lines.append(f"### {img_path.name}")
        lines.append("")
        lines.append(f"![{img_path.stem}]({quote(img_path.name)})")
        lines.append("")
        lines.append("| Campo | Valor |")
        lines.append("|-------|-------|")
        lines.append(f"| **Marca** | {metadata['marca']} |")
        lines.append(f"| **Modelo** | {metadata['modelo']} |")
        lines.append(f"| **Distancia focal** | {metadata['focal']} |")
        lines.append(f"| **Tiempo de exposición** | {metadata['exposicion']} |")
        lines.append(f"| **Canal alfa** | {metadata['alpha']} |")
        lines.append(f"| **Latitud** | {metadata['latitud']} |")
        lines.append(f"| **Longitud** | {metadata['longitud']} |")
        lines.append("")
    
    return "\n".join(lines)


def main():
    print("🔭 Generando catálogos de objetos celestes...")
    print(f"📁 Directorio base: {BASE_DIR}")
    print()
    
    # Obtener todas las subcarpetas
    folders = [f for f in BASE_DIR.iterdir() if f.is_dir() and not f.name.startswith('.')]
    
    processed = 0
    skipped = 0
    
    for folder in sorted(folders):
        if should_skip_folder(folder.name):
            print(f"⏭️  Ignorando: {folder.name}")
            skipped += 1
            continue
        
        jpg_files = get_jpg_files(folder)
        if not jpg_files:
            print(f"📭 Sin imágenes: {folder.name}")
            continue
        
        print(f"📝 Procesando: {folder.name} ({len(jpg_files)} imágenes)")
        
        markdown_content = generate_markdown(folder)
        output_file = folder / "README.md"
        
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        
        processed += 1
    
    print()
    print(f"✅ Completado: {processed} carpetas procesadas, {skipped} ignoradas")


if __name__ == "__main__":
    main()
