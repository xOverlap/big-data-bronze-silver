import os
import logging
from datetime import datetime
from pathlib import Path

# Configuración de rutas del proyecto
BASE_DIR = Path(__file__).parent.parent
DATA_SOURCE_DIR = BASE_DIR / "lidl_project"
BRONZE_DIR = BASE_DIR / "bronze" / "ventas"
SILVER_DIR = BASE_DIR / "silver" / "ventas"
DATABASE_DIR = BASE_DIR / "database"
LOG_DIR = BASE_DIR / "logs"

# Crear carpeta de logs si no existe
LOG_DIR.mkdir(parents=True, exist_ok=True)


def setup_logger(name: str, log_file: str = None) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Formato del log
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler para consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Handler para archivo
    if log_file:
        file_path = LOG_DIR / log_file
        file_handler = logging.FileHandler(file_path, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def clean_directory(path: Path) -> None:
    if path.exists():
        for file in path.iterdir():
            if file.is_file():
                file.unlink()
            elif file.is_dir():
                import shutil
                shutil.rmtree(file)


def normalize_text(text: str) -> str:
    if not text or not isinstance(text, str):
        return text
    return text.strip().title()


def remove_accents(text: str) -> str:
    if not text:
        return text

    replacements = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
        'Á': 'A', 'É': 'E', 'Í': 'I', 'Ó': 'O', 'Ú': 'U',
        'ñ': 'n', 'Ñ': 'N', 'ü': 'u', 'Ü': 'U'
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text


def format_rut(rut: str) -> str:
    if not rut or '-' not in rut:
        return rut

    try:
        numero, dv = rut.split('-')
        numero = numero.strip()
        dv = dv.strip().upper()

        # Agregar puntos cada 3 dígitos desde la derecha
        numero_formateado = ""
        for i, digit in enumerate(reversed(numero)):
            if i > 0 and i % 3 == 0:
                numero_formateado = "." + numero_formateado
            numero_formateado = digit + numero_formateado

        return f"{numero_formateado}-{dv}"
    except:
        return rut


def calculate_age(birth_date: datetime, reference_date: datetime = None) -> int:
    if reference_date is None:
        reference_date = datetime.now()

    age = reference_date.year - birth_date.year

    # Ajustar si aún no ha cumplido años este año
    if (reference_date.month, reference_date.day) < (birth_date.month, birth_date.day):
        age -= 1

    return age


def days_since_date(date: datetime, reference_date: datetime = None) -> int:
    if reference_date is None:
        reference_date = datetime.now()

    delta = reference_date - date
    return delta.days


class ValidationStats:
    def __init__(self):
        self.total_records = 0
        self.valid_records = 0
        self.invalid_records = 0
        self.errors = []
        self.warnings = []

    def add_error(self, record_id: int, field: str, message: str):
        #Registra un error de validación
        self.errors.append({
            "record_id": record_id,
            "field": field,
            "message": message
        })
        self.invalid_records += 1

    def add_warning(self, record_id: int, field: str, message: str):
        #Registra una advertencia de validación
        self.warnings.append({
            "record_id": record_id,
            "field": field,
            "message": message
        })

    def mark_valid(self):
        #Marca un registro como válido
        self.valid_records += 1

    def increment_total(self):
        #Incrementa el contador total de registros
        self.total_records += 1

    def get_summary(self) -> dict:
        #Retorna resumen de estadísticas
        return {
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "validation_rate": (self.valid_records / self.total_records * 100)
                              if self.total_records > 0 else 0
        }

    def print_summary(self, logger: logging.Logger):
        #Imprime resumen de estadísticas
        summary = self.get_summary()
        logger.info("RESUMEN DE VALIDACIÓN")
        logger.info(f"Total registros procesados: {summary['total_records']}")
        logger.info(f"Registros válidos: {summary['valid_records']}")
        logger.info(f"Registros inválidos: {summary['invalid_records']}")
        logger.info(f"Errores encontrados: {summary['error_count']}")
        logger.info(f"Advertencias: {summary['warning_count']}")
        logger.info(f"Tasa de validación: {summary['validation_rate']:.2f}%")