import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional


@dataclass
class BaseElement:
    """
    Clase base para todos los elementos XML.
    Maneja la conversión a xml.etree.ElementTree.Element.
    """

    def to_xml_element(self) -> ET.Element:
        # Obtener los datos de la dataclass
        data = asdict(self)

        # Determinar el nombre del tag:
        # 1. Si existe un campo 'blockName' y no es None, se usa ese (para Blocks dinámicos).
        # 2. Si no, se usa el nombre de la clase.
        tag_name = data.get("blockName")
        if not tag_name:
            tag_name = self.__class__.__name__

        # Crear diccionario de atributos filtrando None y excluyendo 'blockName'
        attributes: Dict[str, str] = {key: str(value) for key, value in data.items() if value is not None and key != "blockName"}

        return ET.Element(tag_name, attributes)
