import unittest
from lexer import Lexer
from interpreter import PixelLangInterpreter


class TestInterpreter(unittest.TestCase):
    def test_full_example_generates_board(self):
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
        interp = PixelLangInterpreter(tokens, lx.errors)
        interp.parse()
        interp.execute()

        self.assertEqual(len(interp.lexical_errors), 0)
        self.assertEqual(len(interp.semantic_errors), 0)
        self.assertIsNotNone(interp.board)
        self.assertEqual(interp.board.cols, 10)
        self.assertEqual(interp.board.rows, 8)
        # PAINT-ALL es la última instrucción -> todas las celdas deben estar pintadas
        self.assertEqual(interp.board.count_painted(), 10 * 8)
        self.assertEqual(interp.image_name, 'artepixel')

    def test_pixel_out_of_range_reports_semantic_error(self):
        prog = 'PixelLang { config { BOARD: columns 5 rows 5; NAME: "x"; } paint { PIXEL: 6 0 #FF0000; } }'
        lx = Lexer(prog)
        tokens = lx.tokenize()
        interp = PixelLangInterpreter(tokens, lx.errors)
        interp.parse()
        interp.execute()

        self.assertTrue(len(interp.semantic_errors) >= 1)
        # No se deben haber pintado celdas válidas
        self.assertEqual(interp.board.count_painted(), 0)


if __name__ == '__main__':
    unittest.main()
