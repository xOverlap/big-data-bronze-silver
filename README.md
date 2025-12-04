# Proyecto Big Data Lidl - Equipo A

Proyecto de procesamiento de datos con arquitectura Bronze & Silver usando Apache Spark.

## Integrantes:
**Felipe Salazar**

**Bryan Pheng**

## Requisitos previos

### Java
Apache Spark requiere Java 8, 11 o 17 instalado

```bash
java -version
```

Si no tienes Java, descargalo [Oracle JDK](https://www.oracle.com/java/technologies/downloads/) o [OpenJDK](https://adoptium.net/).

### Apache Spark
1. Descarga Apache Spark 3.5.0 [spark.apache.org](https://spark.apache.org/downloads.html)
2. Extrae el archivo en una ubicacion de tu preferencia
3. Configura las variables de entorno:
   - `SPARK_HOME`: ruta donde extrajiste Spark
   - `JAVA_HOME`: ruta de tu instalacion de Java
   - Anade `%SPARK_HOME%\bin` al PATH

### Python
Solo se ha testeado con la version Python **3.14.0**. Otras versiones pueden funcionar pero no lo hemos probado así que no aseguramos nada.

## Instalacion

1. Clona el repositorio:
```baspowershell
git clone https://github.com/xOverlap/big-data-bronze-silver.git
cd big-data
```

2. Crea un entorno virtual:
```powershell
python -m venv venv
```

3. Activa el entorno virtual:

```powershell
venv\Scripts\activate
```

4. Instala las dependencias:
```powershell
pip install -r requirements.txt
```

## Estructura del proyecto

```
big-data/
   bronze/ # Arquitectura Bronze
   silver/ # Arquitectura Silver
   config/ # Archivos de configuracion
   database/  # Base de datos
   logs/   # Logs de ejecucion
   src/ # Codigo fuente
      bronze_ingestion.py   # Ingestion de datos Bronze
      silver_processing.py  # Procesamiento Silver
      clean.py  # Para limpiar los datos para volver a ejecutar los scripts
      validators.py   # Validadores
      utils.py  # Utilidades
   requirements.txt # Dependencias Python
```

## Ejecucion

Para ejcutar los scripts debes tener activado el venv

### Ingestion Bronze
```powershell
python src/bronze_ingestion.py
```

### Procesamiento Silver
```powershell
python src/silver_processing.py
```

### Limpiar los datos (solo por si quieres volver a ejecutar el scripts en el caso de que hayan problemas)
```powershell
python src/clean.py
```