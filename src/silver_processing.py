import sys
import os
from pathlib import Path
from datetime import datetime

# CONFIGURACIÓN DE HADOOP
HADOOP_HOME = r"C:\hadoop"
os.environ["HADOOP_HOME"] = HADOOP_HOME
os.environ["PATH"] = os.environ["PATH"] + ";" + os.path.join(HADOOP_HOME, "bin")

# Agrega la raiz al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, upper, lower, initcap, trim, when, lit, concat,
    to_date, datediff, current_date, year, month, dayofmonth,
    regexp_replace, coalesce, avg as spark_avg
)
from pyspark.sql.types import (
    StructType, StructField, StringType, IntegerType,
    DoubleType, DateType, BooleanType
)

from src.utils import (
    setup_logger,
    get_timestamp,
    ensure_directory,
    BRONZE_DIR,
    SILVER_DIR,
    remove_accents
)
from config.schema import (
    COMUNAS_NORMALIZADAS,
    RELIGIONES_NORMALIZADAS,
    ALIMENTACION_NORMALIZADA,
    DEFAULT_VALUES
)

logger = setup_logger('silver_processing', f'silver_{get_timestamp()}.log')


def create_spark_session() -> SparkSession:
    logger.info("Iniciando SparkSession...")

    spark = SparkSession.builder \
        .appName("Lidl_Silver_Processing") \
        .config("spark.sql.parquet.compression.codec", "snappy") \
        .config("spark.sql.shuffle.partitions", "4") \
        .config("spark.driver.memory", "2g") \
        .getOrCreate()

    # Configura logs de Spark
    spark.sparkContext.setLogLevel("WARN")

    logger.info("SparkSession iniciada correctamente")
    return spark


def load_bronze_data(spark: SparkSession, source: str):
    file_path = str(BRONZE_DIR / f"{source}_data.parquet")
    logger.info(f"Cargando datos de Bronze: {file_path}")

    df = spark.read.parquet(file_path)
    logger.info(f"Registros cargados de {source}: {df.count()}")

    return df


def normalize_text_columns(df, columns: list):
    for col_name in columns:
        if col_name in df.columns:
            df = df.withColumn(col_name, initcap(trim(col(col_name))))

    return df


def normalize_comuna(df):
    if 'comuna' not in df.columns:
        return df

    comuna_expr = col('comuna')

    for original, normalizado in COMUNAS_NORMALIZADAS.items():
        comuna_expr = when(col('comuna') == original, lit(normalizado)).otherwise(comuna_expr)

    df = df.withColumn('comuna', comuna_expr)

    return df


def normalize_religion(df):
    if 'religion' not in df.columns:
        return df

    religion_expr = col('religion')

    for original, normalizado in RELIGIONES_NORMALIZADAS.items():
        religion_expr = when(col('religion') == original, lit(normalizado)).otherwise(religion_expr)

    df = df.withColumn('religion', religion_expr)

    return df


def normalize_alimentacion(df):
    if 'tipo_alimentacion' not in df.columns:
        return df

    alimentacion_expr = col('tipo_alimentacion')

    for original, normalizado in ALIMENTACION_NORMALIZADA.items():
        alimentacion_expr = when(
            col('tipo_alimentacion') == original,
            lit(normalizado)
        ).otherwise(alimentacion_expr)

    df = df.withColumn('tipo_alimentacion', alimentacion_expr)

    return df


def standardize_dates(df):
    date_columns = ['fecha_nacimiento', 'ultima_compra']

    for col_name in date_columns:
        if col_name in df.columns:
            df = df.withColumn(col_name, to_date(col(col_name), 'yyyy-MM-dd'))

    return df


def handle_nulls(df, spark: SparkSession):
    # promedio_compras NULL = 0
    if 'promedio_compras' in df.columns:
        df = df.withColumn(
            'promedio_compras',
            coalesce(col('promedio_compras'), lit(DEFAULT_VALUES['promedio_compras']))
        )

    # tiempo_permanencia_min NULL = valor promedio (30 como default)
    if 'tiempo_permanencia_min' in df.columns:
        df = df.withColumn(
            'tiempo_permanencia_min',
            coalesce(col('tiempo_permanencia_min'), lit(DEFAULT_VALUES['tiempo_permanencia_min']))
        )

    return df


def convert_tarjeta_to_boolean(df):
    if 'tarjeta_beneficios' not in df.columns:
        return df

    df = df.withColumn(
        'tarjeta_beneficios',
        when(upper(col('tarjeta_beneficios')) == 'SI', lit(True)).otherwise(lit(False))
    )

    return df


def create_derived_columns(df):
    # Calcular edad por fecha_nacimiento
    if 'fecha_nacimiento' in df.columns:
        df = df.withColumn(
            'edad',
            (datediff(current_date(), col('fecha_nacimiento')) / 365).cast(IntegerType())
        )

    # Calcular dias desde ultima compra
    if 'ultima_compra' in df.columns:
        df = df.withColumn(
            'dias_desde_ultima_compra',
            datediff(current_date(), col('ultima_compra'))
        )

    # Crear nombre completo si existen nombre y apellido
    if 'nombre' in df.columns and 'apellido' in df.columns:
        df = df.withColumn(
            'nombre_completo',
            concat(initcap(col('nombre')), lit(' '), initcap(col('apellido')))
        )

    return df


def format_rut(rut_value):
    if rut_value is None:
        return None
    
    # Limpia el RUT, quita puntos, guiones y espacios
    rut_clean = rut_value.replace('.', '').replace('-', '').replace(' ', '').upper().strip()
    
    if len(rut_clean) < 2:
        return rut_value
    
    # Separa cuerpo y digito verificador
    cuerpo = rut_clean[:-1]
    dv = rut_clean[-1]
    
    # Verificar que el cuerpo sea numerico
    if not cuerpo.isdigit():
        return rut_value
    
    # Formatear con puntos de miles
    cuerpo_formateado = ""
    for i, digit in enumerate(reversed(cuerpo)):
        if i > 0 and i % 3 == 0:
            cuerpo_formateado = "." + cuerpo_formateado
        cuerpo_formateado = digit + cuerpo_formateado
    
    return f"{cuerpo_formateado}-{dv}"


def format_rut_spark(df):
    from pyspark.sql.functions import udf
    
    if 'rut' not in df.columns:
        return df

    # Crear UDF para formatear el RUT
    format_rut_udf = udf(format_rut, StringType())
    
    # Aplicar el formateo
    df = df.withColumn('rut', format_rut_udf(trim(col('rut'))))

    return df


def join_dataframes(df_csv, df_sql, df_txt):
    logger.info("Uniendo DataFrames...")

    # Renombra columnas de codigo para el join
    df_csv = df_csv.withColumnRenamed('codigo_cliente', 'codigo_cliente')
    df_sql = df_sql.withColumnRenamed('codigo', 'codigo_cliente')
    df_txt = df_txt.withColumnRenamed('codigo', 'codigo_cliente')

    # Eliminar metadata de Bronze antes del join
    metadata_cols = ['_source', '_ingestion_timestamp']
    for c in metadata_cols:
        if c in df_csv.columns:
            df_csv = df_csv.drop(c)
        if c in df_sql.columns:
            df_sql = df_sql.drop(c)
        if c in df_txt.columns:
            df_txt = df_txt.drop(c)

    # Realiza JOINS
    df_joined = df_csv.join(df_sql, on='codigo_cliente', how='inner')
    df_joined = df_joined.join(df_txt, on='codigo_cliente', how='inner')

    logger.info(f"Registros despues del JOIN: {df_joined.count()}")

    return df_joined


def save_to_silver(df, output_dir: Path):
    logger.info(f"Guardando datos en Silver: {output_dir}")

    # Agregar timestamp
    df = df.withColumn('_processing_timestamp', lit(datetime.now().isoformat()))

    # Crea carpeta si no existe
    ensure_directory(output_dir)

    # Guardar en formato Parquet usando Spark
    output_path = str(output_dir / "clientes_unificados.parquet")
    df.write.mode('overwrite').parquet(output_path)

    logger.info(f"Datos guardados exitosamente en: {output_path}")


def print_schema_and_sample(df, name: str):
    logger.info(f"ESQUEMA DE {name}")
    df.printSchema()

    logger.info(f"\nMUESTRA DE DATOS ({name}):")
    df.show(5, truncate=False)


def main():
    logger.info("INICIO DEL PROCESO SILVER - LIMPIEZA Y TRANSFORMACIÓN")

    start_time = datetime.now()

    # Verificar que existen archivos de Bronce
    bronze_files = list(BRONZE_DIR.glob("*.parquet"))
    if len(bronze_files) < 3:
        logger.error("No se encontraron todos los archivos en Bronze. Ejecute primero el proceso Bronze.")
        logger.error(f"Archivos encontrados: {bronze_files}")
        return

    try:
        # Crea sesion de Spark
        spark = create_spark_session()

        # PASO 1: Cargar datos de Bronze
        logger.info("PASO 1: Cargando datos de Bronze")

        df_csv = load_bronze_data(spark, "csv")
        df_sql = load_bronze_data(spark, "sql")
        df_txt = load_bronze_data(spark, "txt")

        # PASO 2: Unir DataFrames
        logger.info("PASO 2: Uniendo DataFrames")

        df_unified = join_dataframes(df_csv, df_sql, df_txt)

        # PASO 3: Normalizar texto
        logger.info("PASO 3: Normalizando texto")

        df_unified = normalize_text_columns(df_unified, ['nombre', 'apellido'])
        df_unified = normalize_comuna(df_unified)
        df_unified = normalize_religion(df_unified)
        df_unified = normalize_alimentacion(df_unified)

        # PASO 4: Estandarizar fechas
        logger.info("PASO 4: Estandarizando fechas")

        df_unified = standardize_dates(df_unified)

        # PASO 5: Manejar nulos
        logger.info("PASO 5: Manejando valores nulos")

        df_unified = handle_nulls(df_unified, spark)

        # PASO 6: Convertir tipos de datos
        logger.info("PASO 6: Convirtiendo tipos de datos")

        df_unified = convert_tarjeta_to_boolean(df_unified)
        df_unified = format_rut_spark(df_unified)

        # PASO 7: Crear columnas derivadas
        logger.info("PASO 7: Creando columnas derivadas")

        df_unified = create_derived_columns(df_unified)

        # PASO 8: Seleccionar y ordenar columnas finales
        logger.info("PASO 8: Seleccionando columnas finales")

        # orden de columnas
        final_columns = [
            'codigo_cliente',
            'nombre_completo',
            'nombre',
            'apellido',
            'comuna',
            'rut',
            'fecha_nacimiento',
            'edad',
            'religion',
            'tarjeta_beneficios',
            'tipo_cliente',
            'promedio_compras',
            'tipo_alimentacion',
            'tiempo_permanencia_min',
            'tipo_compra',
            'codigo_compra',
            'ultima_compra',
            'dias_desde_ultima_compra'
        ]

        # Filtrar solo columnas que existen
        existing_columns = [c for c in final_columns if c in df_unified.columns]
        df_final = df_unified.select(existing_columns)

        # Mostrar esquema y muestra
        print_schema_and_sample(df_final, "DATOS SILVER FINAL")

        # PASO 9: Guardar en Silver
        logger.info("PASO 9: Guardando en Silver")

        save_to_silver(df_final, SILVER_DIR)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        logger.info("RESUMEN FINAL DEL PROCESO SILVER")
        logger.info(f"Registros procesados: {df_final.count()}")
        logger.info(f"Columnas finales: {len(existing_columns)}")
        logger.info(f"Tiempo total: {duration:.2f} segundos")
        logger.info("Transformaciones aplicadas:")
        logger.info("  - Normalizacion de texto (nombre, apellido)")
        logger.info("  - Normalizacion de comuna (sin tildes, mayusculas)")
        logger.info("  - Normalizacion de religion")
        logger.info("  - Normalizacion de tipo alimentacion")
        logger.info("  - Estandarizacion de fechas (ISO format)")
        logger.info("  - Conversion de tarjeta_beneficios a boolean")
        logger.info("  - Manejo de valores nulos")
        logger.info("  - Calculo de edad")
        logger.info("  - Calculo de dias desde ultima compra")
        logger.info("  - Creacion de nombre_completo")
        logger.info("PROCESO SILVER COMPLETADO EXITOSAMENTE")

        # Mostrar estadisticas basicas
        logger.info("\nESTADÍSTICAS BÁSICAS:")

        logger.info("\nDistribucion por tipo_cliente:")
        df_final.groupBy('tipo_cliente').count().orderBy('tipo_cliente').show()

        logger.info("\nDistribucion por comuna:")
        df_final.groupBy('comuna').count().orderBy('count', ascending=False).show()

        logger.info("\nDistribucion por tipo_compra:")
        df_final.groupBy('tipo_compra').count().orderBy('count', ascending=False).show()

        # Detener Spark
        spark.stop()
        logger.info("\nSparkSession detenida correctamente")

    except Exception as e:
        logger.error(f"Error en el proceso Silver: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
