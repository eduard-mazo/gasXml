import sqlite3
import json
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional


class TemplateEngine:
    def __init__(self, db_path=":memory:"):
        """Inicializa el motor de templates en memoria o archivo."""
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        cursor = self.conn.cursor()
        # Tabla para guardar la estructura plana del template
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_name TEXT,
                tag_name TEXT, 
                attributes JSON,
                parent_id INTEGER,
                is_root BOOLEAN DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_tpl_name ON templates(template_name);
        """
        )
        self.conn.commit()

    def load_templates_from_json(self, json_data: Dict[str, Any]):
        """Carga un diccionario de templates (como el del prompt) a la BD."""
        cursor = self.conn.cursor()

        def insert_element(key: str, value: Any, template_name: str, parent_id: Optional[int] = None):
            # Caso 1: El valor es un diccionario (Elemento XML)
            if isinstance(value, dict):
                # Extraer atributos (claves con valores string/int) vs hijos (claves con valores dict/list)
                attrs = {}
                children = {}

                for k, v in value.items():
                    if isinstance(v, (dict, list)):
                        children[k] = v
                    else:
                        attrs[k] = str(v)

                # Insertar este elemento
                cursor.execute(
                    "INSERT INTO templates (template_name, tag_name, attributes, parent_id, is_root) VALUES (?, ?, ?, ?, ?)",
                    (template_name, key, json.dumps(attrs), parent_id, 1 if parent_id is None else 0),
                )
                current_id = cursor.lastrowid

                # Procesar hijos recursivamente
                for child_key, child_val in children.items():
                    insert_element(child_key, child_val, template_name, current_id)

            # Caso 2: El valor es una lista (Múltiples elementos hijos del mismo tipo)
            elif isinstance(value, list):
                # Asumimos que la 'key' es el nombre del contenedor o se ignora si es lista de objetos
                # Para el formato dado: "Terminals": [ { "Name": "T1"...}, ... ]
                # Interpretamos que se crean tags con el nombre de la key "Terminals" o se infiere.
                # Para simplificar: Trataremos cada item de la lista como un hijo directo del padre actual.
                # Si la lista contiene diccionarios, usamos la key padre como tag?
                # En tu ejemplo: "Terminals": [...] -> Lista de objetos terminal.
                # Usaremos la convención: Tag = Key singularizada o Key directa.
                for item in value:
                    # Insertar un nodo intermedio si es necesario, o directamente los items
                    # Aquí asumo que la lista representa repeticiones de un tag.
                    # Hack simple: Insertar elemento con el nombre de la key para cada item
                    cursor.execute(
                        "INSERT INTO templates (template_name, tag_name, attributes, parent_id, is_root) VALUES (?, ?, ?, ?, ?)",
                        (template_name, key, json.dumps({k: str(v) for k, v in item.items() if not isinstance(v, (dict, list))}), parent_id, 0),
                    )
                    # Si el item de la lista tiene hijos complejos, recursión:
                    for k, v in item.items():
                        if isinstance(v, (dict, list)):
                            insert_element(k, v, template_name, cursor.lastrowid)

        # Iterar sobre las claves principales del JSON (ej: AjProGr1, BAH_07)
        for tpl_name, structure in json_data.items():
            # La estructura raíz es un dict, ej: "Breaker": {...}
            # key="Breaker", value={...}
            for root_tag, root_content in structure.items():
                insert_element(root_tag, root_content, tpl_name, None)

        self.conn.commit()

    def create_element(self, template_name: str, context: Dict[str, str]) -> Optional[ET.Element]:
        """
        Genera un ET.Element a partir de un template y un contexto de variables.
        Ej: context = {'AOR': '72', 'Name': 'MiBreaker'}
        """
        cursor = self.conn.cursor()

        # Buscar el nodo raíz del template
        cursor.execute("SELECT * FROM templates WHERE template_name = ? AND is_root = 1", (template_name,))
        roots = cursor.fetchall()

        if not roots:
            return None

        # Si hay múltiples raíces definidas (raro en XML válido), tomamos la primera o devolvemos lista
        # Asumiremos un solo raíz por template name para simplificar
        root_row = roots[0]
        return self._build_recursive(root_row, context)

    def _build_recursive(self, row: sqlite3.Row, context: Dict[str, str]) -> ET.Element:
        # Reemplazar variables en atributos
        attrs_raw = json.loads(row["attributes"])
        attrs_final = {}
        for k, v in attrs_raw.items():
            # Reemplazo simple de strings "{Key}"
            val = v
            for ctx_k, ctx_v in context.items():
                val = val.replace(f"{{{ctx_k}}}", str(ctx_v))
            attrs_final[k] = val

        element = ET.Element(row["tag_name"], attrs_final)

        # Buscar hijos
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM templates WHERE parent_id = ?", (row["id"],))
        children = cursor.fetchall()

        for child in children:
            child_elem = self._build_recursive(child, context)
            element.append(child_elem)

        return element
