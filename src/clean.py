import shutil
from pathlib import Path

# Rutas del proyecto
BASE_DIR = Path(__file__).parent.parent
BRONZE_DIR = BASE_DIR / "bronze" / "ventas"
SILVER_DIR = BASE_DIR / "silver" / "ventas"
DATABASE_DIR = BASE_DIR / "database"
LOGS_DIR = BASE_DIR / "logs"


def clean_directory(path: Path, name: str):
    #Limpia todos los archivos de un directorio
    if path.exists():
        count = 0
        for item in path.iterdir():
            if item.is_file():
                item.unlink()
                count += 1
            elif item.is_dir():
                shutil.rmtree(item)
                count += 1
        print(f"[OK] {name}: {count} elementos eliminados")
    else:
        print(f"[--] {name}: directorio no existe")


def main():
    print("LIMPIEZA DE ARCHIVOS GENERADOS")
    print()

    clean_directory(BRONZE_DIR, "Bronze (/bronze/ventas)")
    clean_directory(SILVER_DIR, "Silver (/silver/ventas)")
    clean_directory(DATABASE_DIR, "Database (/database)")
    clean_directory(LOGS_DIR, "Logs (/logs)")

    print()
    print("LIMPIEZA COMPLETADA")
    print()
    print("Ahora puedes ejecutar:")
    print("  python src/bronze_ingestion.py")
    print("  python src/silver_processing.py")


if __name__ == "__main__":
    main()
