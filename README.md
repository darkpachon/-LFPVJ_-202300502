# PixelLang - Analizador Léxico y Pintor (Proyecto)

Este repositorio contiene una implementación en Python de un analizador léxico, un intérprete
y una interfaz gráfica mínima para el lenguaje PixelLang (pixel art basado en instrucciones).

Contenido principal
- `lexer.py`: analizador léxico carácter por carácter (tokens, posiciones y errores).
- `interpreter.py`: parser / intérprete que genera el tablero y reportes.
- `gui.py`: interfaz gráfica (Tkinter) para editar, analizar, ver reportes y exportar imagen.
- `main.py`: entrypoint que lanza la GUI.
- `tests/`: pruebas unitarias con `unittest` para lexer e interpreter.

Requisitos
- Python 3.10+ (el entorno usado en desarrollo es 3.14).
- Dependencias (ver `requirements.txt`):
  - Pillow

Instalación rápida
```bash
python -m venv .venv
. .venv/bin/activate   # Linux/Mac
.venv\Scripts\Activate.ps1  # PowerShell Windows
python -m pip install -r requirements.txt
```

Ejecutar la aplicación (GUI)
```bash
python main.py
```

Ejecutar tests
```bash
python -m unittest discover -v
```

Formato de entrada (PixelLang)
- El archivo debe iniciar con `PixelLang {` y terminar con `}`.
- Bloque `config` con `BOARD: columns <N> rows <M>;` y `NAME: "nombre";`.
- Bloque `paint` con instrucciones terminadas en `;`:
  - `PIXEL: x y #RRGGBB;`
  - `HORIZONTAL: y x1 x2 #RRGGBB;`
  - `VERTICAL: x y1 y2 #RRGGBB;`
  - `FILLOUT: x1 y1 x2 y2 #RRGGBB;`
  - `PAINT-ALL: #RRGGBB;`

Comportamiento relevante
- Cuando varias instrucciones pintan la misma celda, el color de la última instrucción válida prevalece.
- La GUI dibuja la cuadrícula por encima de los colores para mantener la malla visible.
- Si hay errores léxicos el parser no intentará ejecutar (diseño actual). Errores sintácticos/semánticos se recogen y muestran.

Archivos de documentación
- Manual de usuario: `docs/Manual_Usuario.md`
- Manual técnico/desarrollador: `docs/Manual_Tecnico.md`

Soporte / mejoras sugeridas
- Caso de uso: añadir exportación de reportes a HTML/PDF, vista previa de coordenadas al pasar el cursor, y tests adicionales de recuperación.

Autor: implementación para la práctica PixelLang (Lenguajes Formales y de Programación)
