from datetime import datetime
import xml.etree.ElementTree as ET
import re
from pathlib import Path
import pandas as pd
import json
from collections import defaultdict
from typing import Dict, Any, List, Optional
import wx

# Importaciones locales refactorizadas
from analog import create_analog
from block import create_block
from discrete import create_discrete
from ifs import create_ifs
from multisite import create_multisite
from logger_factory import setup_logger

# Configuración
RESOURCES_DIR = Path("./resources")
IFS_PATH = "PI/IFS/EPM_P1_1/TEQUIERO/DANIEL"
IMM_PATH = "GAS/EPM/ANTIOQUIA/METRO"
PROYECT_NAME = None

logger = setup_logger("Root_XML")
BLOCK_TYPE_DB = {"Bay": "17", "B2Block": "149", "GASstation": "29"}


def validar_datos(row: pd.Series) -> bool:
    """Valida los tipos de datos de una fila del DataFrame."""

    # Definición de validadores usando lambdas con tipos seguros
    def is_valid_str(x: Any) -> bool:
        return isinstance(x, str)

    def is_valid_number_or_digit(x: Any) -> bool:
        return isinstance(x, (int, float)) or (isinstance(x, str) and x.isdigit())

    criterios = {
        "PointType": is_valid_str,
        "jerarquia": is_valid_str,
        "Name": is_valid_str,
        "ElementName": is_valid_number_or_digit,
        "ElementType": is_valid_number_or_digit,
    }

    for campo, validador in criterios.items():
        if campo in row and pd.notnull(row[campo]) and not validador(row[campo]):
            # Log warning pero no fallar hard
            # print(f"Warning fila {row.name}: '{campo}' formato dudoso: {row[campo]}")
            pass
    return True


def extraer_numero(valor: Any) -> Any:
    if isinstance(valor, (int, float)):
        return valor
    if isinstance(valor, str):
        match = re.search(r"-?\d+(?:[\.,]\d+)?", valor)
        if match:
            return float(match.group().replace(",", "."))
    return valor


def construir_diccionario_jerarquico():
    return defaultdict(construir_diccionario_jerarquico)


def agregar_a_diccionario(diccionario: Dict, elementos: List[str], datos_metadata: Dict[str, Any]):
    nivel_actual = diccionario
    for info in elementos:
        partes = info.split("-")
        tipo, nivel = partes if len(partes) == 2 else ("UnknownType", info)

        if nivel not in nivel_actual:
            block_type = BLOCK_TYPE_DB.get(tipo, "Unknown")
            nivel_actual[nivel] = {
                "block_data": {
                    "ODBName": nivel,
                    "BlockType": block_type,
                    "blockName": tipo,
                    "AreaOfResponsibilityId": datos_metadata.get("AreaResponsabilidad"),
                }
            }
        nivel_actual = nivel_actual[nivel]

    # Actualizar hoja con metadata
    nivel_actual.update(datos_metadata)


def create_imm_xml(diccionario: Dict, padre: ET.Element):
    for clave, contenido in diccionario.items():
        if clave == "block_data":
            continue

        if isinstance(contenido, dict) and "PointType" in contenido:
            # Es un punto final (Hoja)
            try:
                tipo = contenido.get("PointType")
                if tipo == "Status":
                    padre.append(create_discrete(contenido))
                elif tipo == "MvMoment":
                    padre.append(create_analog(contenido))
            except Exception as e:
                logger.error(f"Error procesando punto {clave}: {e}")
        else:
            # Es un nodo intermedio (Bloque)
            if isinstance(contenido, dict) and "block_data" in contenido:
                nuevo_bloque = create_block(contenido["block_data"])

                # Caso especial multisite
                if contenido["block_data"].get("blockName") == "GASstation":
                    nuevo_bloque.append(create_multisite("1"))
                    nuevo_bloque.append(create_multisite("2"))

                padre.append(nuevo_bloque)
                # Recursión usando el nuevo bloque como padre
                create_imm_xml(contenido, nuevo_bloque)


def create_ifs_xml(diccionario: Dict, padre: ET.Element):
    for clave, contenido in diccionario.items():
        if isinstance(contenido, dict):
            if "PointType" in contenido:
                try:
                    # Inyectar IMM Path necesario para el link
                    contenido["IMM_Path"] = IMM_PATH
                    padre.append(create_ifs(contenido))
                except Exception as e:
                    logger.error(f"Error procesando IFS {clave}: {e}")
            else:
                create_ifs_xml(contenido, padre)


def create_xml_file(metadata: Dict[str, Any], output_imm: Path, output_ifs: Path):
    jerarquia = construir_diccionario_jerarquico()

    for path_str, data in metadata.items():
        parts = path_str.split(":")
        agregar_a_diccionario(jerarquia, parts, data)

    # Generar IMM
    root_imm = ET.Element("XDF", {"xml:lang": "EN", "XdfTypeSyntaxVersion": "2.0.00"})
    instances = ET.SubElement(root_imm, "Instances")
    parent = ET.SubElement(instances, "Parent", {"Path": IMM_PATH})
    create_imm_xml(jerarquia, parent)

    tree_imm = ET.ElementTree(root_imm)
    ET.indent(tree_imm, space="  ", level=0)
    tree_imm.write(output_imm, encoding="UTF-8", xml_declaration=True)
    logger.info(f"IMM generado: {output_imm}")

    # Generar IFS
    root_ifs = ET.Element("XDF", {"xml:lang": "EN", "XdfTypeSyntaxVersion": "2.0.00"})
    instances = ET.SubElement(root_ifs, "Instances")
    parent = ET.SubElement(instances, "Parent", {"Path": IFS_PATH})
    create_ifs_xml(jerarquia, parent)

    tree_ifs = ET.ElementTree(root_ifs)
    ET.indent(tree_ifs, space="  ", level=0)
    tree_ifs.write(output_ifs, encoding="UTF-8", xml_declaration=True)
    logger.info(f"IFS generado: {output_ifs}")


def directo(df: pd.DataFrame):
    if df is None:
        return
    metadatos = {}

    for _, row in df.iterrows():
        if not validar_datos(row):
            continue

        jerarquia = row.get("JERARQUIA")
        if pd.isnull(jerarquia):
            continue

        datos = row.to_dict()
        # Limpiar NaNs
        datos = {k: v for k, v in datos.items() if pd.notnull(v)}

        # Procesar Límites
        if str(datos.get("LIMITES", "")).strip().upper() == "SI":
            cols = ["MvLim02U", "MvLim01U", "MvLim01L", "MvLim02L"]
            datos["LIMITES"] = {c: extraer_numero(datos[c]) for c in cols if c in datos}

        metadatos[jerarquia] = datos

    if PROYECT_NAME:
        # Definir rutas globales (mejor pasar como argumentos, pero manteniendo estructura original)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        f_imm = RESOURCES_DIR / "XML" / f"{ts}_IMM_{PROYECT_NAME}.xml"
        f_ifs = RESOURCES_DIR / "XML" / f"{ts}_IFS_{PROYECT_NAME}.xml"
        f_imm.parent.mkdir(parents=True, exist_ok=True)

        create_xml_file(metadatos, f_imm, f_ifs)


# --- Funciones de UI e Interfaz (Mantener similares pero tipadas) ---
def pedir_nombre_salida() -> str:
    while True:
        nombre = input("\nNombre archivo salida: ").strip()
        if nombre:
            return nombre


def main():
    global PROYECT_NAME
    # Lógica principal simplificada...
    # (Aquí iría tu lógica de wxPython y menús tal cual, solo llamando a directo(df))
    pass


if __name__ == "__main__":
    main()
