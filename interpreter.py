from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
from lexer import Token, TokenType, LexicalError


class ParseError(Exception):
    pass


@dataclass
class Instruction:
    type: str
    params: List[Any]
    line: int
    column: int
    color: Optional[str] = None


class PixelBoard:
    def __init__(self, cols: int, rows: int):
        self.cols = cols
        self.rows = rows
        self.grid = [[None for _ in range(cols)] for _ in range(rows)]  # color string or None
        self.origin = [[None for _ in range(cols)] for _ in range(rows)]  # instruction desc

    def set_pixel(self, x: int, y: int, color: str, origin_desc: str) -> bool:
        if 0 <= x < self.cols and 0 <= y < self.rows:
            self.grid[y][x] = color
            self.origin[y][x] = origin_desc
            return True
        return False

    def paint_all(self, color: str, origin_desc: str):
        for y in range(self.rows):
            for x in range(self.cols):
                self.grid[y][x] = color
                self.origin[y][x] = origin_desc

    def get_painted_cells(self) -> List[Tuple[int, int, str, str]]:
        cells = []
        for y in range(self.rows):
            for x in range(self.cols):
                if self.grid[y][x] is not None:
                    cells.append((x, y, self.grid[y][x], self.origin[y][x]))
        return cells

    def count_painted(self) -> int:
        return sum(1 for row in self.grid for cell in row if cell is not None)


class PixelLangInterpreter:
    def __init__(self, tokens: List[Token], lexical_errors: List[LexicalError]):
        self.tokens = tokens
        self.lexical_errors = lexical_errors
        self.pos = 0
        self.board: Optional[PixelBoard] = None
        self.image_name: str = "output"
        self.instructions: List[Instruction] = []
        self.semantic_errors: List[str] = []
        self.color_usage: Dict[str, Dict[str, int]] = {}  # color -> {"invocations": n, "cells_affected": n}

    def current_token(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TokenType.EOF, "", 0, 0)

    def consume(self, expected_type: TokenType, expected_lexeme: Optional[str] = None) -> Token:
        token = self.current_token()
        if token.type != expected_type:
            raise ParseError(f"Se esperaba {expected_type.name}, encontró {token.type.name} ({token.lexeme}) en [{token.line},{token.column}]")
        if expected_lexeme is not None and token.lexeme != expected_lexeme:
            raise ParseError(f"Se esperaba '{expected_lexeme}', encontró '{token.lexeme}' en [{token.line},{token.column}]")
        self.pos += 1
        return token

    def match(self, *types) -> bool:
        if self.pos < len(self.tokens) and self.current_token().type in types:
            return True
        return False

    def parse(self):
        """Parseo completo del programa"""
        if self.lexical_errors:
            return  # No parsear si hay errores léxicos
        # Intentar parseo y recuperar de errores sintácticos cuando sea posible
        try:
            self.consume(TokenType.PIXELLANG, "PixelLang")
            self.consume(TokenType.LBRACE, "{")
        except ParseError as e:
            self.semantic_errors.append(str(e))
            # intentar sincronizar hasta el inicio de bloques esperados
            self.synchronize({TokenType.CONFIG, TokenType.PAINT, TokenType.RBRACE, TokenType.EOF})

        # Bloque config (intentar y recuperar)
        try:
            self.consume(TokenType.CONFIG, "config")
            self.consume(TokenType.LBRACE, "{")
            try:
                self.parse_config()
            except ParseError as e:
                self.semantic_errors.append(str(e))
                self.synchronize()
            try:
                self.consume(TokenType.RBRACE, "}")
            except ParseError as e:
                self.semantic_errors.append(str(e))
                self.synchronize({TokenType.PAINT, TokenType.RBRACE, TokenType.EOF})
        except ParseError as e:
            self.semantic_errors.append(str(e))
            self.synchronize({TokenType.PAINT, TokenType.RBRACE, TokenType.EOF})

        # Bloque paint (intentar y recuperar)
        try:
            self.consume(TokenType.PAINT, "paint")
            self.consume(TokenType.LBRACE, "{")
            self.parse_paint_instructions()
            try:
                self.consume(TokenType.RBRACE, "}")
            except ParseError as e:
                self.semantic_errors.append(str(e))
                self.synchronize({TokenType.RBRACE, TokenType.EOF})
        except ParseError as e:
            self.semantic_errors.append(str(e))
            self.synchronize({TokenType.RBRACE, TokenType.EOF})

        # Finalmente intentar cerrar el bloque principal
        try:
            self.consume(TokenType.RBRACE, "}")
        except ParseError as e:
            self.semantic_errors.append(str(e))
            # ya no hay mucho que hacer

    def parse_config(self):
        """Parse BOARD y NAME dentro de config"""
        # BOARD: columns N rows M ;
        self.consume(TokenType.BOARD, "BOARD")
        self.consume(TokenType.COLON, ":")
        self.consume(TokenType.COLUMNS, "columns")
        cols_token = self.consume(TokenType.NUMBER)
        cols = int(cols_token.lexeme)
        self.consume(TokenType.ROWS, "rows")
        rows_token = self.consume(TokenType.NUMBER)
        rows = int(rows_token.lexeme)
        self.consume(TokenType.SEMICOLON, ";")

        # NAME: "nombre" ;
        self.consume(TokenType.NAME, "NAME")
        self.consume(TokenType.COLON, ":")
        name_token = self.consume(TokenType.STRING)
        self.image_name = name_token.lexeme
        self.consume(TokenType.SEMICOLON, ";")

        self.board = PixelBoard(cols, rows)

    def parse_paint_instructions(self):
        """Parsea 0 o más instrucciones de pintado"""
        while not self.match(TokenType.RBRACE) and not self.match(TokenType.EOF):
            try:
                inst = self.parse_one_instruction()
                if inst:
                    self.instructions.append(inst)
            except ParseError as e:
                # registrar y sincronizar para continuar con la siguiente instrucción
                self.semantic_errors.append(str(e))
                self.synchronize()

    def parse_one_instruction(self) -> Optional[Instruction]:
        token = self.current_token()
        if token.type == TokenType.RBRACE:
            return None

        line, col = token.line, token.column
        if token.type == TokenType.PIXEL:
            self.consume(TokenType.PIXEL, "PIXEL")
            self.consume(TokenType.COLON, ":")
            x_tok = self.consume(TokenType.NUMBER)
            y_tok = self.consume(TokenType.NUMBER)
            color_tok = self.consume(TokenType.COLOR)
            self.consume(TokenType.SEMICOLON, ";")
            x, y = int(x_tok.lexeme), int(y_tok.lexeme)
            color = color_tok.lexeme
            return Instruction("PIXEL", [x, y, color], line, col, color)

        elif token.type == TokenType.HORIZONTAL:
            self.consume(TokenType.HORIZONTAL, "HORIZONTAL")
            self.consume(TokenType.COLON, ":")
            y_tok = self.consume(TokenType.NUMBER)
            x1_tok = self.consume(TokenType.NUMBER)
            x2_tok = self.consume(TokenType.NUMBER)
            color_tok = self.consume(TokenType.COLOR)
            self.consume(TokenType.SEMICOLON, ";")
            y, x1, x2 = int(y_tok.lexeme), int(x1_tok.lexeme), int(x2_tok.lexeme)
            color = color_tok.lexeme
            return Instruction("HORIZONTAL", [y, x1, x2, color], line, col, color)

        elif token.type == TokenType.VERTICAL:
            self.consume(TokenType.VERTICAL, "VERTICAL")
            self.consume(TokenType.COLON, ":")
            x_tok = self.consume(TokenType.NUMBER)
            y1_tok = self.consume(TokenType.NUMBER)
            y2_tok = self.consume(TokenType.NUMBER)
            color_tok = self.consume(TokenType.COLOR)
            self.consume(TokenType.SEMICOLON, ";")
            x, y1, y2 = int(x_tok.lexeme), int(y1_tok.lexeme), int(y2_tok.lexeme)
            color = color_tok.lexeme
            return Instruction("VERTICAL", [x, y1, y2, color], line, col, color)

        elif token.type == TokenType.FILLOUT:
            self.consume(TokenType.FILLOUT, "FILLOUT")
            self.consume(TokenType.COLON, ":")
            x1_tok = self.consume(TokenType.NUMBER)
            y1_tok = self.consume(TokenType.NUMBER)
            x2_tok = self.consume(TokenType.NUMBER)
            y2_tok = self.consume(TokenType.NUMBER)
            color_tok = self.consume(TokenType.COLOR)
            self.consume(TokenType.SEMICOLON, ";")
            x1, y1, x2, y2 = int(x1_tok.lexeme), int(y1_tok.lexeme), int(x2_tok.lexeme), int(y2_tok.lexeme)
            color = color_tok.lexeme
            return Instruction("FILLOUT", [x1, y1, x2, y2, color], line, col, color)

        elif token.type == TokenType.PAINT_ALL:
            self.consume(TokenType.PAINT_ALL, "PAINT-ALL")
            self.consume(TokenType.COLON, ":")
            color_tok = self.consume(TokenType.COLOR)
            self.consume(TokenType.SEMICOLON, ";")
            color = color_tok.lexeme
            return Instruction("PAINT-ALL", [color], line, col, color)

        else:
            # Token inesperado, intentar recuperar
            raise ParseError(f"Instrucción no reconocida: {token.lexeme} en [{token.line},{token.column}]")

    def synchronize(self, stop_types=None):
        """Avanza tokens hasta encontrar un punto de resíncronización.
        Por defecto busca `;`, `}` o EOF y también palabras reservadas de instrucciones
        (PIXEL, HORIZONTAL, VERTICAL, FILLOUT, PAINT-ALL, BOARD, NAME, CONFIG, PAINT).
        Si encuentra `;` lo consume para posicionarse después. Si encuentra una palabra
        reservada de instrucción, deja el cursor en ella para que el parseador la procese.
        """
        if stop_types is None:
            stop_types = {
                TokenType.SEMICOLON,
                TokenType.RBRACE,
                TokenType.EOF,
                TokenType.PIXEL,
                TokenType.HORIZONTAL,
                TokenType.VERTICAL,
                TokenType.FILLOUT,
                TokenType.PAINT_ALL,
                TokenType.BOARD,
                TokenType.NAME,
                TokenType.COLUMNS,
                TokenType.ROWS,
                TokenType.COLON,
                TokenType.CONFIG,
                TokenType.PAINT,
            }
        # avanzar hasta encontrar uno de los stop_types
        while self.pos < len(self.tokens):
            t = self.current_token()
            if t.type in stop_types:
                # consumir un punto y coma para dejar la posición después
                if t.type == TokenType.SEMICOLON:
                    self.pos += 1
                return
            self.pos += 1

    def execute(self):
        """Ejecuta las instrucciones sobre el tablero"""
        if self.lexical_errors or self.semantic_errors or not self.board:
            return

        self.color_usage = {}

        def record_color_usage(color: str, cells_count: int):
            if color not in self.color_usage:
                self.color_usage[color] = {"invocations": 0, "cells_affected": 0}
            self.color_usage[color]["invocations"] += 1
            self.color_usage[color]["cells_affected"] += cells_count

        for inst in self.instructions:
            origin_desc = f"{inst.type} (línea {inst.line})"
            if inst.type == "PIXEL":
                x, y, color = inst.params
                if self.board.set_pixel(x, y, color, origin_desc):
                    record_color_usage(color, 1)
                else:
                    self.semantic_errors.append(f"PIXEL fuera de rango: ({x},{y}) en línea {inst.line}")

            elif inst.type == "HORIZONTAL":
                y, x1, x2, color = inst.params
                painted = 0
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    if self.board.set_pixel(x, y, color, origin_desc):
                        painted += 1
                record_color_usage(color, painted)

            elif inst.type == "VERTICAL":
                x, y1, y2, color = inst.params
                painted = 0
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    if self.board.set_pixel(x, y, color, origin_desc):
                        painted += 1
                record_color_usage(color, painted)

            elif inst.type == "FILLOUT":
                x1, y1, x2, y2, color = inst.params
                painted = 0
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    for y in range(min(y1, y2), max(y1, y2) + 1):
                        if self.board.set_pixel(x, y, color, origin_desc):
                            painted += 1
                record_color_usage(color, painted)

            elif inst.type == "PAINT-ALL":
                color = inst.params[0]
                self.board.paint_all(color, origin_desc)
                record_color_usage(color, self.board.cols * self.board.rows)

    def get_token_report(self) -> str:
        """Genera el reporte de tokens"""
        lines = ["===== REPORTE DE TOKENS =====", ""]
        lines.append(f"{'#':<4} {'LEXEMA':<20} {'TOKEN':<20} {'FILA':<6} {'COL':<6}")
        lines.append("-" * 60)
        for i, tok in enumerate(self.tokens):
            if tok.type == TokenType.EOF:
                continue
            lines.append(f"{i+1:<4} {tok.lexeme:<20} {tok.type.name:<20} {tok.line:<6} {tok.column:<6}")
        return "\n".join(lines)

    def get_error_report(self) -> str:
        """Reporte de errores léxicos + semánticos"""
        lines = ["===== REPORTE DE ERRORES =====", ""]
        if not self.lexical_errors and not self.semantic_errors:
            lines.append("No se detectaron errores.")
        else:
            if self.lexical_errors:
                lines.append("--- ERRORES LÉXICOS ---")
                for err in self.lexical_errors:
                    lines.append(f"[{err.line},{err.column}] {err.message}")
            if self.semantic_errors:
                lines.append("--- ERRORES SEMÁNTICOS ---")
                for err in self.semantic_errors:
                    lines.append(f"{err}")
        return "\n".join(lines)

    def get_colors_report(self) -> str:
        """Reporte de colores utilizados"""
        lines = ["===== REPORTE DE COLORES =====", ""]
        if not self.color_usage:
            lines.append("No se utilizaron colores.")
        else:
            # Recalcular celdas afectadas según el estado final del tablero
            final_counts = {}
            if self.board:
                for row in self.board.grid:
                    for c in row:
                        if c:
                            final_counts[c] = final_counts.get(c, 0) + 1

            lines.append(f"{'COLOR':<10} {'VECES INVOCADO':<18} {'CELDAS AFECTADAS':<18}")
            lines.append("-" * 60)
            all_colors = set(list(self.color_usage.keys()) + list(final_counts.keys()))
            for color in sorted(all_colors):
                inv = self.color_usage.get(color, {}).get('invocations', 0)
                cells = final_counts.get(color, 0)
                lines.append(f"{color:<10} {inv:<18} {cells:<18}")
        return "\n".join(lines)

    def get_board_report(self) -> str:
        """Reporte del tablero generado"""
        lines = ["===== REPORTE DEL TABLERO =====", ""]
        if not self.board:
            lines.append("Tablero no generado (errores previos).")
            return "\n".join(lines)
        total_cells = self.board.cols * self.board.rows
        painted = self.board.count_painted()
        empty = total_cells - painted
        used_colors = set(c for row in self.board.grid for c in row if c)
        lines.append(f"Dimensiones: {self.board.cols} columnas x {self.board.rows} filas")
        lines.append(f"Nombre de imagen: {self.image_name}.png")
        lines.append(f"Total de celdas: {total_cells}")
        lines.append(f"Celdas pintadas: {painted}")
        lines.append(f"Celdas vacías: {empty}")
        lines.append(f"Colores utilizados: {', '.join(sorted(used_colors)) if used_colors else 'Ninguno'}")
        return "\n".join(lines)

    def get_coordinates_report(self) -> str:
        """Reporte de coordenadas pintadas con instrucción de origen"""
        lines = ["===== REPORTE DE COORDENADAS PINTADAS =====", ""]
        if not self.board:
            lines.append("Tablero no generado.")
            return "\n".join(lines)
        cells = self.board.get_painted_cells()
        if not cells:
            lines.append("No hay celdas pintadas.")
        else:
            lines.append(f"{'X':<4} {'Y':<4} {'COLOR':<10} {'INSTRUCCIÓN DE ORIGEN'}")
            lines.append("-" * 50)
            for x, y, color, origin in cells:
                lines.append(f"{x:<4} {y:<4} {color:<10} {origin}")
        return "\n".join(lines)