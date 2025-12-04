# Esquema de datos de clientes_info.csv
SCHEMA_CSV = {
    "codigo_cliente": {"type": "int", "nullable": False, "min": 1, "max": 9999},
    "tarjeta_beneficios": {"type": "str", "nullable": False, "allowed": ["SI", "NO"]},
    "tipo_cliente": {"type": "int", "nullable": False, "min": 1, "max": 5},
    "promedio_compras": {"type": "float", "nullable": False, "min": 0},
    "tipo_alimentacion": {"type": "str", "nullable": False, "allowed": ["normal", "vegetariano", "vegano", "No Aplica"]},
    "tiempo_permanencia_min": {"type": "int", "nullable": False, "min": 1, "max": 120}
}

# Esquema de datos de clientes.sql
SCHEMA_SQL = {
    "codigo": {"type": "int", "nullable": False, "min": 1, "max": 9999},
    "nombre": {"type": "str", "nullable": False, "max_length": 50},
    "apellido": {"type": "str", "nullable": False, "max_length": 50},
    "comuna": {"type": "str", "nullable": False, "allowed": [
        "Vitacura", "Providencia", "Las Condes", "Conchalí", "Renca"
    ]},
    "rut": {"type": "str", "nullable": False, "pattern": r"^\d{1,8}-[\dkK]$"},
    "fecha_nacimiento": {"type": "date", "nullable": False, "format": "%Y-%m-%d"},
    "religion": {"type": "str", "nullable": False, "allowed": [
        "Católica", "Evangélica", "Mormona", "Testigos de Jehová",
        "Agnóstica", "Atea", "Otra"
    ]}
}

# Esquema de datos de clientes_extra.txt
SCHEMA_TXT = {
    "codigo": {"type": "int", "nullable": False, "min": 1, "max": 9999},
    "tipo_compra": {"type": "str", "nullable": False, "allowed": ["APP", "LOCAL", "AMBOS"]},
    "codigo_compra": {"type": "str", "nullable": False, "pattern": r"^[A-Z0-9]{6}$"},
    "ultima_compra": {"type": "date", "nullable": False, "format": "%Y-%m-%d"}
}

# Esquema unificado para Silver, despues de JOIN
SCHEMA_SILVER = {
    "codigo_cliente": "int",
    "nombre_completo": "string",
    "comuna": "string",
    "rut": "string",
    "fecha_nacimiento": "date",
    "edad": "int",
    "religion": "string",
    "tarjeta_beneficios": "boolean",
    "tipo_cliente": "int",
    "promedio_compras": "double",
    "tipo_alimentacion": "string",
    "tiempo_permanencia_min": "int",
    "tipo_compra": "string",
    "codigo_compra": "string",
    "ultima_compra": "date",
    "dias_desde_ultima_compra": "int"
}

# Valores por defecto para campos nulos
DEFAULT_VALUES = {
    "promedio_compras": 0.0,
    "tiempo_permanencia_min": 30,  # Promedio aproximado
    "tipo_alimentacion": "SIN_ESPECIFICAR"
}

# Mapeo de comunas para normalizacion
COMUNAS_NORMALIZADAS = {
    "Vitacura": "VITACURA",
    "Providencia": "PROVIDENCIA",
    "Las Condes": "LAS CONDES",
    "Conchalí": "CONCHALI",
    "Renca": "RENCA"
}

# Mapeo de religiones normalizadas
RELIGIONES_NORMALIZADAS = {
    "Católica": "CATOLICA",
    "Evangélica": "EVANGELICA",
    "Mormona": "MORMONA",
    "Testigos de Jehová": "TESTIGOS_DE_JEHOVA",
    "Agnóstica": "AGNOSTICA",
    "Atea": "ATEA"
}

# Mapeo de tipo de alimentación normalizado
ALIMENTACION_NORMALIZADA = {
    "normal": "NORMAL",
    "vegetariano": "VEGETARIANO",
    "vegano": "VEGANO",
    "No Aplica": "SIN_ESPECIFICAR"
}
