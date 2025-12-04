import re
from datetime import datetime
from typing import Any, Tuple, Optional

# Importar esquemas
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config.schema import SCHEMA_CSV, SCHEMA_SQL, SCHEMA_TXT


def validate_not_null(value: Any, field_name: str) -> Tuple[bool, str]:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return False, f"El campo '{field_name}' no puede ser nulo o vacio"
    return True, ""


def validate_integer(value: Any, field_name: str, min_val: int = None, max_val: int = None) -> Tuple[bool, str]:
    try:
        int_value = int(value)

        if min_val is not None and int_value < min_val:
            return False, f"El campo '{field_name}' debe ser mayor o igual a {min_val}, valor: {int_value}"

        if max_val is not None and int_value > max_val:
            return False, f"El campo '{field_name}' debe ser menor o igual a {max_val}, valor: {int_value}"

        return True, ""
    except (ValueError, TypeError):
        return False, f"El campo '{field_name}' debe ser un numero entero, valor: {value}"


def validate_float(value: Any, field_name: str, min_val: float = None) -> Tuple[bool, str]:
    try:
        float_value = float(value)

        if min_val is not None and float_value < min_val:
            return False, f"El campo '{field_name}' debe ser mayor o igual a {min_val}, valor: {float_value}"

        return True, ""
    except (ValueError, TypeError):
        return False, f"El campo '{field_name}' debe ser un numero, valor: {value}"


def validate_allowed_values(value: Any, field_name: str, allowed: list) -> Tuple[bool, str]:
    if value not in allowed:
        return False, f"El campo '{field_name}' debe ser uno de {allowed}, valor: {value}"
    return True, ""


def validate_date(value: Any, field_name: str, date_format: str = "%Y-%m-%d") -> Tuple[bool, str]:
    try:
        if isinstance(value, datetime):
            return True, ""

        datetime.strptime(str(value), date_format)
        return True, ""
    except (ValueError, TypeError):
        return False, f"El campo '{field_name}' debe ser una fecha valida (formato: {date_format}), valor: {value}"


def validate_rut(rut: str) -> Tuple[bool, str]:
    if not rut or not isinstance(rut, str):
        return False, "RUT invalido: valor nulo o no es string"

    # Limpiar RUT: quitar puntos, guiones y espacios
    rut_clean = rut.replace('.', '').replace('-', '').replace(' ', '').upper().strip()

    if len(rut_clean) < 2:
        return False, f"RUT invalido: formato incorrecto '{rut}'"

    cuerpo, dv_ingresado = rut_clean[:-1], rut_clean[-1]

    if not cuerpo.isdigit():
        return False, f"RUT invalido: formato incorrecto '{rut}'"

    # Calcular digito verificador (modulo 11)
    suma = sum(int(d) * (2 + i % 6) for i, d in enumerate(reversed(cuerpo)))
    resto = 11 - (suma % 11)
    dv_calculado = {11: '0', 10: 'K'}.get(resto, str(resto))

    if dv_ingresado != dv_calculado:
        return False, f"RUT invalido: digito verificador incorrecto (esperado: {dv_calculado}, recibido: {dv_ingresado})"

    return True, ""


def validate_string_length(value: str, field_name: str, max_length: int) -> Tuple[bool, str]:
    if value and len(str(value)) > max_length:
        return False, f"El campo '{field_name}' excede la longitud maxima de {max_length} caracteres"
    return True, ""


def validate_pattern(value: str, field_name: str, pattern: str) -> Tuple[bool, str]:
    if not re.match(pattern, str(value)):
        return False, f"El campo '{field_name}' no coincide con el patron esperado, valor: {value}"
    return True, ""


def validate_csv_record(record: dict, record_id: int) -> Tuple[bool, list]:
    errors = []

    # Validar codigo_cliente
    valid, msg = validate_not_null(record.get('codigo_cliente'), 'codigo_cliente')
    if not valid:
        errors.append(msg)
    else:
        valid, msg = validate_integer(record.get('codigo_cliente'), 'codigo_cliente', min_val=1)
        if not valid:
            errors.append(msg)

    # Validar tarjeta_beneficios
    valid, msg = validate_allowed_values(record.get('tarjeta_beneficios'), 'tarjeta_beneficios', ['SI', 'NO'])
    if not valid:
        errors.append(msg)

    # Validar tipo_cliente
    valid, msg = validate_integer(record.get('tipo_cliente'), 'tipo_cliente', min_val=1, max_val=5)
    if not valid:
        errors.append(msg)

    # Validar promedio_compras
    valid, msg = validate_float(record.get('promedio_compras'), 'promedio_compras', min_val=0)
    if not valid:
        errors.append(msg)

    # Validar tipo_alimentacion
    valid, msg = validate_allowed_values(
        record.get('tipo_alimentacion'),
        'tipo_alimentacion',
        ['normal', 'vegetariano', 'vegano', 'No Aplica']
    )
    if not valid:
        errors.append(msg)

    # Validar tiempo_permanencia_min
    valid, msg = validate_integer(record.get('tiempo_permanencia_min'), 'tiempo_permanencia_min', min_val=1, max_val=120)
    if not valid:
        errors.append(msg)

    return len(errors) == 0, errors


def validate_sql_record(record: dict, record_id: int) -> Tuple[bool, list]:
    errors = []

    # Validar codigo
    valid, msg = validate_not_null(record.get('codigo'), 'codigo')
    if not valid:
        errors.append(msg)
    else:
        valid, msg = validate_integer(record.get('codigo'), 'codigo', min_val=1)
        if not valid:
            errors.append(msg)

    # Validar nombre
    valid, msg = validate_not_null(record.get('nombre'), 'nombre')
    if not valid:
        errors.append(msg)
    else:
        valid, msg = validate_string_length(record.get('nombre'), 'nombre', 50)
        if not valid:
            errors.append(msg)

    # Validar apellido
    valid, msg = validate_not_null(record.get('apellido'), 'apellido')
    if not valid:
        errors.append(msg)
    else:
        valid, msg = validate_string_length(record.get('apellido'), 'apellido', 50)
        if not valid:
            errors.append(msg)

    # Validar comuna
    valid, msg = validate_allowed_values(
        record.get('comuna'),
        'comuna',
        ['Vitacura', 'Providencia', 'Las Condes', 'Conchalí', 'Renca']
    )
    if not valid:
        errors.append(msg)

    # Validar RUT
    valid, msg = validate_rut(record.get('rut'))
    if not valid:
        errors.append(msg)

    # Validar fecha_nacimiento
    valid, msg = validate_date(record.get('fecha_nacimiento'), 'fecha_nacimiento')
    if not valid:
        errors.append(msg)

    # Validar religion
    valid, msg = validate_not_null(record.get('religion'), 'religion')
    if not valid:
        errors.append(msg)

    return len(errors) == 0, errors


def validate_txt_record(record: dict, record_id: int) -> Tuple[bool, list]:
    errors = []

    # Validar codigo
    valid, msg = validate_not_null(record.get('codigo'), 'codigo')
    if not valid:
        errors.append(msg)
    else:
        valid, msg = validate_integer(record.get('codigo'), 'codigo', min_val=1)
        if not valid:
            errors.append(msg)

    # Validar tipo_compra
    valid, msg = validate_allowed_values(
        record.get('tipo_compra'),
        'tipo_compra',
        ['APP', 'LOCAL', 'AMBOS']
    )
    if not valid:
        errors.append(msg)

    # Validar codigo_compra
    valid, msg = validate_pattern(record.get('codigo_compra'), 'codigo_compra', r'^[A-Z0-9]{6}$')
    if not valid:
        errors.append(msg)

    # Validar ultima_compra
    valid, msg = validate_date(record.get('ultima_compra'), 'ultima_compra')
    if not valid:
        errors.append(msg)

    return len(errors) == 0, errors
