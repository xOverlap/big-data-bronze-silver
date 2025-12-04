import sys
import re
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils import (
    setup_logger,
    get_timestamp,
    ensure_directory,
    DATA_SOURCE_DIR,
    BRONZE_DIR,
    DATABASE_DIR,
    ValidationStats
)
from src.validators import (
    validate_csv_record,
    validate_sql_record,
    validate_txt_record
)

logger = setup_logger('bronze_ingestion', f'bronze_{get_timestamp()}.log')


def read_csv_file(file_path: Path) -> pd.DataFrame:
    logger.info(f"Leyendo archivo CSV: {file_path}")

    try:
        df = pd.read_csv(file_path)
        logger.info(f"CSV leido exitosamente. Registros: {len(df)}")
        return df
    except Exception as e:
        logger.error(f"Error al leer CSV: {e}")
        raise


def read_sql_file(file_path: Path, db_path: Path) -> pd.DataFrame:
    logger.info(f"Leyendo archivo SQL: {file_path}")

    try:
        # Lee archivo SQL
        with open(file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()

        # Crea conexion a SQLite
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Ejecuta SQL
        statements = sql_content.split(';')
        for statement in statements:
            statement = statement.strip()
            if statement:
                try:
                    cursor.execute(statement)
                except sqlite3.Error as e:
                    if "already exists" not in str(e):
                        logger.warning(f"Error SQL: {e}")

        conn.commit()

        # Lee datos de la tabla
        df = pd.read_sql_query("SELECT * FROM clientes", conn)
        conn.close()

        logger.info(f"SQL procesado exitosamente. Registros: {len(df)}")
        return df

    except Exception as e:
        logger.error(f"Error al procesar SQL: {e}")
        raise


def read_txt_file(file_path: Path) -> pd.DataFrame:
    logger.info(f"Leyendo archivo TXT: {file_path}")

    try:
        # El archivo TXT esta separado por comas como un csv
        records = []

        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) == 4:
                        records.append({
                            'codigo': int(parts[0]),
                            'tipo_compra': parts[1],
                            'codigo_compra': parts[2],
                            'ultima_compra': parts[3]
                        })

        df = pd.DataFrame(records)
        logger.info(f"TXT leido exitosamente, Registros: {len(df)}")
        return df

    except Exception as e:
        logger.error(f"Error al leer TXT: {e}")
        raise


def validate_dataframe(df: pd.DataFrame, validator_func, source_name: str) -> tuple:
    logger.info(f"Validando datos de {source_name}...")
    stats = ValidationStats()
    valid_indices = []

    for idx, row in df.iterrows():
        stats.increment_total()
        record = row.to_dict()

        is_valid, errors = validator_func(record, idx)

        if is_valid:
            stats.mark_valid()
            valid_indices.append(idx)
        else:
            for error in errors:
                stats.add_error(idx, source_name, error)
                logger.debug(f"Error en registro {idx}: {error}")

    # solo registros validos
    valid_df = df.loc[valid_indices].copy()

    stats.print_summary(logger)
    return valid_df, stats


def save_to_bronze(df: pd.DataFrame, source_name: str, output_dir: Path):
    logger.info(f"Guardando datos de {source_name} en Bronze...")

    # Agregar metadata
    df['_source'] = source_name
    df['_ingestion_timestamp'] = datetime.now().isoformat()

    # Crea carpeta si no existe
    ensure_directory(output_dir)

    output_file = output_dir / f"{source_name}_data.parquet"
    df.to_parquet(output_file, index=False, engine='pyarrow')

    logger.info(f"Datos guardados en: {output_file}")
    logger.info(f"Registros guardados: {len(df)}")


def main():
    logger.info("=" * 60)
    logger.info("INICIO DEL PROCESO BRONZE - INGESTA DE DATOS")
    logger.info("=" * 60)

    start_time = datetime.now()

    # Verifica que la fuente de los datos si existe
    csv_file = DATA_SOURCE_DIR / "clientes_info.csv"
    sql_file = DATA_SOURCE_DIR / "clientes.sql"
    txt_file = DATA_SOURCE_DIR / "clientes_extra.txt"

    if not csv_file.exists():
        logger.error(f"Archivo no encontrado: {csv_file}")
        return
    if not sql_file.exists():
        logger.error(f"Archivo no encontrado: {sql_file}")
        return
    if not txt_file.exists():
        logger.error(f"Archivo no encontrado: {txt_file}")
        return

    # Crea la carpeta de la base de datos
    ensure_directory(DATABASE_DIR)
    db_path = DATABASE_DIR / "lidl.db"

    # Si la base de datos existe, se elimina y se vuelve a crear
    if db_path.exists():
        db_path.unlink()

    try:
        # PASO 1: Procesar archivo CSV
        logger.info("-" * 40)
        logger.info("PASO 1: Procesando CSV")
        logger.info("-" * 40)

        df_csv = read_csv_file(csv_file)
        df_csv_valid, stats_csv = validate_dataframe(
            df_csv,
            validate_csv_record,
            "CSV"
        )
        save_to_bronze(df_csv_valid, "csv", BRONZE_DIR)

        # PASO 2: Procesar archivo SQL
        logger.info("-" * 40)
        logger.info("PASO 2: Procesando SQL")
        logger.info("-" * 40)

        df_sql = read_sql_file(sql_file, db_path)
        df_sql_valid, stats_sql = validate_dataframe(
            df_sql,
            validate_sql_record,
            "SQL"
        )
        save_to_bronze(df_sql_valid, "sql", BRONZE_DIR)

        # PASO 3: Procesar archivo TXT
        logger.info("-" * 40)
        logger.info("PASO 3: Procesando TXT")
        logger.info("-" * 40)

        df_txt = read_txt_file(txt_file)
        df_txt_valid, stats_txt = validate_dataframe(
            df_txt,
            validate_txt_record,
            "TXT"
        )
        save_to_bronze(df_txt_valid, "txt", BRONZE_DIR)

        # RESUMEN FINAL
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        logger.info("RESUMEN FINAL DEL PROCESO BRONZE")
        logger.info(f"Archivos procesados: 3")
        logger.info(f"Tiempo total: {duration:.2f} segundos")
        logger.info("CSV:")
        logger.info(f"  - Total: {stats_csv.total_records}")
        logger.info(f"  - Validos: {stats_csv.valid_records}")
        logger.info("SQL:")
        logger.info(f"  - Total: {stats_sql.total_records}")
        logger.info(f"  - Validos: {stats_sql.valid_records}")
        logger.info("TXT:")
        logger.info(f"  - Total: {stats_txt.total_records}")
        logger.info(f"  - Validos: {stats_txt.valid_records}")
        logger.info("PROCESO BRONZE COMPLETADO EXITOSAMENTE")

        # Muestra la ubicacion de archivos generados para el bronce
        logger.info(f"\nArchivos generados en: {BRONZE_DIR}")
        for f in BRONZE_DIR.glob("*.parquet"):
            logger.info(f"  - {f.name}")

    except Exception as e:
        logger.error(f"Error en el proceso Bronze: {e}")
        raise


if __name__ == "__main__":
    main()
