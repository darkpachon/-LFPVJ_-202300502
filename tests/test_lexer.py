import unittest
from lexer import Lexer, TokenType


class TestLexer(unittest.TestCase):
    def test_tokenize_example(self):
        example = '''PixelLang {
    config {
        BOARD: columns 10 rows 8;
        NAME: "artepixel";
    }
    paint {
        PIXEL: 3 4 #FF0000;
        HORIZONTAL: 3 2 7 #80BCE8;
        VERTICAL: 5 1 6 #FFD966;
        FILLOUT: 2 2 6 6 #CCCCCC;
        PAINT-ALL: #FFD966;
    }
}'''
        lx = Lexer(example)
        tokens = lx.tokenize()
        # No deben existir errores léxicos en el ejemplo
        self.assertEqual(len(lx.errors), 0)

        types = [t.type for t in tokens if t.type != TokenType.EOF]
        self.assertIn(TokenType.PIXELLANG, types)
        self.assertIn(TokenType.CONFIG, types)
        self.assertIn(TokenType.BOARD, types)
        self.assertIn(TokenType.NAME, types)
        self.assertIn(TokenType.PIXEL, types)
        self.assertIn(TokenType.COLOR, types)

    def test_unclosed_string_and_invalid_color(self):
        text = 'PixelLang { config { BOARD: columns 1 rows 1; NAME: "noend; } paint { PIXEL: 0 0 #12G; } }'
        lx = Lexer(text)
        tokens = lx.tokenize()
        # Debe registrar al menos un error léxico (cadena no cerrada o color inválido)
        self.assertTrue(len(lx.errors) >= 1)
        messages = "|".join(e.message for e in lx.errors)
        self.assertTrue('Cadena no cerrada' in messages or 'Formato de color inválido' in messages)


if __name__ == '__main__':
    unittest.main()
