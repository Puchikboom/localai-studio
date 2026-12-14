# Comparación de modelos — LocalAI Studio

Fecha: 2026-12-14 15:28 · NVIDIA GTX 1650 (4 GB) · generado por `backend/scripts/benchmark.py`.

## Metodología

- Ejecución **secuencial**: cada modelo se descarga (`keep_alive=0`) antes del siguiente.
- Mismos parámetros para ambos: `think=false`, `temperature=0.2`, `top_p=0.9`, `num_ctx=4096`.
- Métricas tomadas de los tiempos propios de Ollama (`eval_count` / `eval_duration`).
- VRAM del modelo leída de `/api/ps` (`size_vram`) con el modelo cargado.
- **Calidad determinista** (sin juez LLM): cada tarea define comprobaciones verificables:
  - `code_python`: bloque de código + `def is_prime(` + `return`.
  - `instruction_3lines`: exactamente 3 líneas y sin dígitos.
  - `spanish` / `english`: marcadores léxicos del idioma pedido.
  - `json_output`: JSON válido con las claves `name` y `age`.
  - `math`: contiene el resultado correcto (`391`).
- Puntuación = media de las comprobaciones de la tarea (0–1).

## Puntuación media por modelo

| Modelo | Tamaño (GB) | VRAM (MB) | Calidad media | Latencia media (ms) | tok/s medio |
|---|---|---|---|---|---|
| `qwen3.5:4b-q4_K_M` | 3.32 | 2242 | 1.00 | 4373 | 16.51 |
| `llama3.2:3b` | 2.02 | 2561 | 1.00 | 1533 | 69.43 |

## Lectura

- Calidad: `qwen3.5:4b-q4_K_M` 1.00 vs `llama3.2:3b` 1.00 — empate en este conjunto de tareas.
- Velocidad: `llama3.2:3b` es ~4.2× más rápido en tokens/s.
- Interpretación honesta: este conjunto es pequeño y la calidad puede variar entre ejecuciones (se observó una tarea de instrucciones resuelta de forma distinta en una segunda pasada). La elección depende de velocidad/VRAM (modelo pequeño) frente a calidad en tareas más complejas, que este conjunto no cubre.

## Detalle por tarea

### `qwen3.5:4b-q4_K_M`

| Tarea | Categoría | Calidad | tok | tok/s | ms | Notas |
|---|---|---|---|---|---|---|
| code_python | Generación de código | 1.00 | 109 | 16.3 | 14396.4 | fence:1.00, def:1.00, return:1.00 |
| instruction_3lines | Comprensión de instrucciones | 1.00 | 6 | 19.58 | 1008.8 | exactly3:1.00 (3 líneas), nodigits:1.00 |
| spanish | Respuesta en español | 1.00 | 57 | 16.27 | 4267.6 | spanish:1.00 (4 marcadores ES) |
| english | Respuesta en inglés | 1.00 | 50 | 14.63 | 4034.1 | english:1.00 (4 marcadores EN) |
| json_output | Salida estructurada (JSON) | 1.00 | 15 | 16.75 | 1630.5 | json:1.00 (claves ['age', 'name']) |
| math | Precisión (aritmética) | 1.00 | 4 | 15.51 | 901.0 | 391:1.00 |

### `llama3.2:3b`

| Tarea | Categoría | Calidad | tok | tok/s | ms | Notas |
|---|---|---|---|---|---|---|
| code_python | Generación de código | 1.00 | 94 | 56.53 | 5310.2 | fence:1.00, def:1.00, return:1.00 |
| instruction_3lines | Comprensión de instrucciones | 1.00 | 6 | 68.53 | 231.1 | exactly3:1.00 (3 líneas), nodigits:1.00 |
| spanish | Respuesta en español | 1.00 | 90 | 56.54 | 1731.6 | spanish:1.00 (5 marcadores ES) |
| english | Respuesta en inglés | 1.00 | 74 | 56.6 | 1413.5 | english:1.00 (7 marcadores EN) |
| json_output | Salida estructurada (JSON) | 1.00 | 13 | 60.79 | 356.2 | json:1.00 (claves ['age', 'name']) |
| math | Precisión (aritmética) | 1.00 | 2 | 117.6 | 157.3 | 391:1.00 |

## Respuestas (recortadas a 600 caracteres)

### `qwen3.5:4b-q4_K_M`
- **code_python** (1.00): ```python def is_prime(n):     if n <= 1:         return False     if n <= 3:         return True     if n % 2 == 0 or n % 3 == 0:         return False     i = 5     while i * i <= n:         if n % i == 0 or n % (i + 2) == 0:             return False         i += 6     return True ```
- **instruction_3lines** (1.00): Red Blue Yellow
- **spanish** (1.00): Una base de datos relacional organiza la información en tablas estructuradas mediante filas y columnas, donde cada tabla representa una entidad específica. Estas entidades se relacionan entre sí a través de claves comunes que permiten consultar y manipular los datos de manera coherente y eficiente.
- **english** (1.00): A relational database organizes data into structured tables consisting of rows and columns, where each table represents a specific entity or relationship. These tables are linked through common fields, allowing users to efficiently store, retrieve, and manipulate related information using SQL queries.
- **json_output** (1.00): {"name": "John Doe", "age": 30}
- **math** (1.00): 391

### `llama3.2:3b`
- **code_python** (1.00): ```python def is_prime(n):     if n <= 1:         return False     if n == 2:         return True     if n % 2 == 0:         return False     max_divisor = int(n**0.5) + 1     for d in range(3, max_divisor, 2):         if n % d == 0:             return False     return True ```
- **instruction_3lines** (1.00): Red Blue Yellow
- **spanish** (1.00): Una base de datos relacional es un tipo de almacenamiento de datos que organiza y relaciona información en tablas estructuradas, utilizando claves primarias y secundarias para establecer vínculos entre ellas. Cada tabla tiene una estructura definida, con columnas y filas, y se pueden realizar operaciones como insertar, actualizar y eliminar registros, así como realizar consultas y análisis de datos.
- **english** (1.00): A relational database is a type of database that organizes data into tables, with each table representing a collection of related data, and uses relationships between these tables to store and manage data. The data is structured in a way that allows for efficient querying and manipulation of data, using concepts such as primary keys, foreign keys, and joins to link related data across tables.
- **json_output** (1.00): {"name": "John", "age": 30}
- **math** (1.00): 391
