# Pipeline Medallion con PySpark, Delta Lake y Azure Data Lake Storage

Pipeline de datos de tasas de cambio (base USD) con arquitectura Medallion (Bronze → Silver → Gold). Spark corre en local (VS Code, Windows) y las tablas Delta se escriben directamente en Azure Data Lake Storage Gen2. El resultado permite, por ejemplo, saber cuántos pesos colombianos (COP) vale una unidad de cualquiera de las ~166 monedas consultadas.

## Arquitectura

```
API de tasas de cambio ──► Bronze (Delta, append) ──► Silver (Delta, overwrite) ──► Gold (Delta, overwrite)
                              └──────────── Azure Data Lake Storage Gen2 (un container) ────────────┘
```

| Capa | Qué hace | Modo de escritura |
|---|---|---|
| **Bronze** | Guarda la respuesta de la API tal como llega, una fila por moneda, con la fecha de actualización de la API y el timestamp de ingesta (hora de Colombia, UTC-5). | `append` (conserva todo el histórico) |
| **Silver** | Estandariza códigos de moneda, tipa columnas, descarta tasas nulas o no positivas y deduplica por (moneda base, moneda destino, actualización de la API), conservando la ingesta más reciente. | `overwrite` (siempre refleja el histórico limpio completo) |
| **Gold** | `latest_rates`: última tasa por moneda y su valor en COP. `stats_rates`: observaciones, mínimo, máximo, promedio, desviación estándar, primera y última tasa y variación porcentual. | `overwrite` |

## Orquestación

`run_pipeline.py` ejecuta los tres notebooks en orden con [papermill](https://papermill.readthedocs.io/). Si una capa falla, se detiene y no ejecuta las siguientes. Cada ejecución guarda una copia de cada notebook, con sus salidas, en `runs/`. Una corrida completa tarda unos 6 a 7 minutos (cada notebook arranca su propia sesión de Spark).

## Estructura del repositorio

```
├── 01_ingesta_tasas_cambio.ipynb
├── 02_limpieza_transformacion.ipynb
├── 03_metricas_agregaciones.ipynb
├── setup.py        # sesión de Spark, conexión a Azure y rutas
├── run_pipeline.py       # orquestación con papermill
├── .env.example
└── README.md
```

## Cómo ejecutarlo

**Requisitos:** Python 3.11+, Java 17 o 21 (Spark 4), una cuenta de Azure con un Storage Account con namespace jerárquico (ADLS Gen2) y un container.

1. Crea el entorno e instala las dependencias:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install pyspark delta-spark papermill python-dotenv requests truststore tzdata ipykernel
   python -m ipykernel install --user --name medallion-fx
   ```
2. Copia `.env.example` a `.env` y completa `AZURE_STORAGE_KEY`. Ajusta en `spark_setup.py` el nombre de tu Storage Account y del container.
3. En Windows, Hadoop necesita `winutils.exe` y `hadoop.dll` en una carpeta como `C:\hadoop\bin`, con `HADOOP_HOME=C:\hadoop` (el script lo define).
4. Ejecuta el pipeline:
   ```
   python run_pipeline.py
   ```

## Decisiones de diseño y aprendizajes

- **Deduplicación por llave de negocio, no con `dropDuplicates()`.** Las filas repetidas tienen distinto `ingestion_timestamp`, así que se usa `row_number()` sobre una ventana y se conserva la más reciente.
- **Bronze con `append`, Silver y Gold con `overwrite`.** Bronze conserva todo lo que llega; las otras capas se reconstruyen a partir de él.
- **La clave de Azure vive en `.env`**, fuera del código y del repositorio.
- **Compatibilidad de versiones:** el conector `hadoop-azure` debe coincidir con la versión de Hadoop que trae PySpark (3.5.0 con PySpark 4.2.0).
- **Redes corporativas:** si la red inspecciona el tráfico HTTPS, Python (`truststore`) y Java (`trustStoreType=WINDOWS-ROOT`) deben usar el almacén de certificados de Windows.

## Limitaciones y próximos pasos

- La API actualiza una vez al día: correr el pipeline varias veces el mismo día no agrega observaciones nuevas, y `rate_stddev` y `variation_pct` solo cobran sentido con datos de varios días.
- La ejecución programada depende de que el computador esté encendido. Posibles mejoras: GitHub Actions o Apache Airflow.

## Fuente de datos

Tasas de cambio de [ExchangeRate-API](https://www.exchangerate-api.com) (endpoint abierto `open.er-api.com`).