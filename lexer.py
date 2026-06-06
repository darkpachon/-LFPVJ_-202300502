import re
from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional


class TokenType(Enum):
    # Palabras reservadas
    PIXELLANG = auto()
    CONFIG = auto()
    PAINT = auto()
    BOARD = auto()
    NAME = auto()
    PIXEL = auto()
    HORIZONTAL = auto()
    VERTICAL = auto()
    FILLOUT = auto()
    PAINT_ALL = auto()
    COLUMNS = auto()
    ROWS = auto()

    # Símbolos
    LBRACE = auto()   # {
    RBRACE = auto()   # }
    COLON = auto()    # :
    SEMICOLON = auto() # ;

    # Literales
    NUMBER = auto()
    STRING = auto()
    COLOR = auto()

    # Error
    ERROR = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    lexeme: str
    line: int
    column: int

    def __repr__(self):
        return f"Token({self.type.name}, '{self.lexeme}', {self.line}, {self.column})"


@dataclass
class LexicalError:
    message: str
    line: int
    column: int
    character: str = ""

    def __repr__(self):
        return f"Error Léxico [{self.line},{self.column}]: {self.message}"


class Lexer:
    """Analizador léxico manual carácter por carácter"""

    def __init__(self, text: str):
        self.text = text
        self.length = len(text)
        self.pos = 0
        self.line = 1
        self.column = 1
        self.errors: List[LexicalError] = []

    def peek(self) -> Optional[str]:
        """Devuelve el siguiente carácter sin avanzar"""
        if self.pos >= self.length:
            return None
        return self.text[self.pos]

    def advance(self) -> Optional[str]:
        """Avanza un carácter y devuelve el anterior"""
        if self.pos >= self.length:
            return None
        ch = self.text[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def skip_whitespace_and_comments(self):
        """Salta espacios, tabs, newlines. No hay comentarios en PixelLang."""
        while self.pos < self.length:
            ch = self.peek()
            if ch in (' ', '\t', '\n', '\r'):
                self.advance()
            else:
                break

    def read_number(self) -> Token:
        """Lee un número entero"""
        start_col = self.column
        start_line = self.line
        num_str = ""
        while self.pos < self.length:
            ch = self.peek()
            if ch.isdigit():
                num_str += self.advance()
            else:
                break
        return Token(TokenType.NUMBER, num_str, start_line, start_col)

    def read_identifier_or_keyword(self) -> Token:
        """Lee un identificador o palabra reservada (permite letras, dígitos, guiones)"""
        start_col = self.column
        start_line = self.line
        ident = ""
        while self.pos < self.length:
            ch = self.peek()
            if ch.isalnum() or ch == '-':
                ident += self.advance()
            else:
                break

        # Mapeo de palabras reservadas
        keywords = {
            "PixelLang": TokenType.PIXELLANG,
            "config": TokenType.CONFIG,
            "paint": TokenType.PAINT,
            "BOARD": TokenType.BOARD,
            "NAME": TokenType.NAME,
            "PIXEL": TokenType.PIXEL,
            "HORIZONTAL": TokenType.HORIZONTAL,
            "VERTICAL": TokenType.VERTICAL,
            "FILLOUT": TokenType.FILLOUT,
            "PAINT-ALL": TokenType.PAINT_ALL,
            "columns": TokenType.COLUMNS,
            "rows": TokenType.ROWS,
        }

        token_type = keywords.get(ident, TokenType.ERROR)
        if token_type == TokenType.ERROR:
            # No es palabra reservada, pero en PixelLang no hay identificadores libres
            self.errors.append(LexicalError(
                f"Identificador no válido: '{ident}'",
                start_line, start_col, ident
            ))
            return Token(TokenType.ERROR, ident, start_line, start_col)
        return Token(token_type, ident, start_line, start_col)

    def read_string(self) -> Token:
        """Lee una cadena entre comillas dobles"""
        start_col = self.column
        start_line = self.line
        self.advance()  # consume comilla inicial
        string_value = ""
        while self.pos < self.length:
            ch = self.peek()
            if ch == '"':
                self.advance()  # consume comilla final
                return Token(TokenType.STRING, string_value, start_line, start_col)
            elif ch == '\n':
                self.errors.append(LexicalError(
                    "Cadena no cerrada (salto de línea inesperado)",
                    start_line, start_col, ""
                ))
                return Token(TokenType.ERROR, string_value, start_line, start_col)
            else:
                string_value += self.advance()
        self.errors.append(LexicalError(
            "Cadena no cerrada al final del archivo",
            start_line, start_col, ""
        ))
        return Token(TokenType.ERROR, string_value, start_line, start_col)

    def read_color(self) -> Token:
        """Lee un color en formato #RRGGBB"""
        start_col = self.column
        start_line = self.line
        self.advance()  # consume #
        hex_str = ""
        for _ in range(6):
            ch = self.peek()
            if ch and ch.isalnum():
                hex_str += self.advance()
            else:
                break
        if len(hex_str) == 6 and re.fullmatch(r'[0-9A-Fa-f]{6}', hex_str):
            return Token(TokenType.COLOR, f"#{hex_str}", start_line, start_col)
        else:
            self.errors.append(LexicalError(
                f"Formato de color inválido: #{hex_str} (se esperaban 6 dígitos hexadecimales)",
                start_line, start_col, f"#{hex_str}"
            ))
            return Token(TokenType.ERROR, f"#{hex_str}", start_line, start_col)

    def get_next_token(self) -> Token:
        """Devuelve el siguiente token del flujo"""
        while self.pos < self.length:
            self.skip_whitespace_and_comments()
            if self.pos >= self.length:
                break

            ch = self.peek()
            start_line = self.line
            start_col = self.column

            if ch.isdigit():
                return self.read_number()
            elif ch.isalpha() or ch == '-':
                return self.read_identifier_or_keyword()
            elif ch == '"':
                return self.read_string()
            elif ch == '#':
                return self.read_color()
            else:
                # Símbolos
                self.advance()
                if ch == '{':
                    return Token(TokenType.LBRACE, "{", start_line, start_col)
                elif ch == '}':
                    return Token(TokenType.RBRACE, "}", start_line, start_col)
                elif ch == ':':
                    return Token(TokenType.COLON, ":", start_line, start_col)
                elif ch == ';':
                    return Token(TokenType.SEMICOLON, ";", start_line, start_col)
                else:
                    # Carácter no válido
                    self.errors.append(LexicalError(
                        f"Carácter no permitido: '{ch}'",
                        start_line, start_col, ch
                    ))
                    return Token(TokenType.ERROR, ch, start_line, start_col)

        return Token(TokenType.EOF, "", self.line, self.column)

    def tokenize(self) -> List[Token]:
        """Genera todos los tokens hasta EOF"""
        tokens = []
        while True:
            token = self.get_next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens