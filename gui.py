import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from PIL import Image, ImageTk, ImageDraw
from lexer import Lexer
from interpreter import PixelLangInterpreter


class PixelLangGUI:
    def __init__(self, root):
        self.root = root
        root.title("PixelLang - Analizador Léxico y Pintor")
        root.geometry("1200x700")

        # Área de código fuente
        code_frame = tk.LabelFrame(root, text="Código PixelLang", padx=5, pady=5)
        code_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.code_text = scrolledtext.ScrolledText(code_frame, width=50, height=40, font=("Courier", 10))
        self.code_text.pack(fill=tk.BOTH, expand=True)

        button_frame = tk.Frame(code_frame)
        button_frame.pack(fill=tk.X, pady=5)
        tk.Button(button_frame, text="Cargar archivo", command=self.load_file).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="Analizar", command=self.analyze).pack(side=tk.LEFT, padx=2)
        tk.Button(button_frame, text="Limpiar", command=self.clear_all).pack(side=tk.LEFT, padx=2)

        # Panel de reportes y visualización
        right_frame = tk.Frame(root)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Visualización del tablero
        board_frame = tk.LabelFrame(right_frame, text="Tablero Pixel Art", padx=5, pady=5)
        board_frame.pack(fill=tk.BOTH, expand=True)

        self.board_canvas = tk.Canvas(board_frame, bg="white", width=400, height=400)
        self.board_canvas.pack(fill=tk.BOTH, expand=True)

        # Botones de reportes
        report_frame = tk.Frame(right_frame)
        report_frame.pack(fill=tk.X, pady=5)
        tk.Button(report_frame, text="Ver Tokens", command=self.show_token_report).pack(side=tk.LEFT, padx=2)
        tk.Button(report_frame, text="Ver Errores", command=self.show_error_report).pack(side=tk.LEFT, padx=2)
        tk.Button(report_frame, text="Ver Colores", command=self.show_colors_report).pack(side=tk.LEFT, padx=2)
        tk.Button(report_frame, text="Ver Tablero", command=self.show_board_report).pack(side=tk.LEFT, padx=2)
        tk.Button(report_frame, text="Ver Coordenadas", command=self.show_coordinates_report).pack(side=tk.LEFT, padx=2)
        tk.Button(report_frame, text="Exportar Imagen", command=self.export_image).pack(side=tk.LEFT, padx=2)

        self.interpreter = None
        self.board_image = None

        # Ejemplo inicial
        self.load_example()

    def load_example(self):
        example = """PixelLang {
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
}"""
        self.code_text.delete(1.0, tk.END)
        self.code_text.insert(tk.END, example)

    def load_file(self):
        filepath = filedialog.askopenfilename(filetypes=[("PixelLang files", "*.pxl"), ("All files", "*.*")])
        if filepath:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            self.code_text.delete(1.0, tk.END)
            self.code_text.insert(tk.END, content)

    def analyze(self):
        code = self.code_text.get(1.0, tk.END)
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        errors = lexer.errors

        self.interpreter = PixelLangInterpreter(tokens, errors)
        self.interpreter.parse()
        self.interpreter.execute()

        # Actualizar visualización
        self.draw_board()

        if not errors and not self.interpreter.semantic_errors:
            messagebox.showinfo("Análisis", "Análisis completado sin errores.")
        else:
            msg = f"Errores léxicos: {len(errors)}\nErrores semánticos: {len(self.interpreter.semantic_errors)}"
            messagebox.showwarning("Análisis con errores", msg)

    def draw_board(self):
        """Dibuja el tablero en el canvas"""
        if not self.interpreter or not self.interpreter.board:
            self.board_canvas.delete("all")
            self.board_canvas.create_text(200, 200, text="Tablero no generado\n(ejecutar análisis primero)")
            return

        board = self.interpreter.board
        cols, rows = board.cols, board.rows
        canvas_width = self.board_canvas.winfo_width()
        canvas_height = self.board_canvas.winfo_height()
        if canvas_width <= 1:
            canvas_width = 400
            canvas_height = 400
        cell_w = canvas_width / cols
        cell_h = canvas_height / rows

        # Dibujar celdas (fondo/colores) primero
        self.board_canvas.delete("all")
        for y in range(rows):
            for x in range(cols):
                color = board.grid[y][x]
                fill = color if color else "#EEEEEE"
                x0 = x * cell_w
                y0 = y * cell_h
                x1 = x0 + cell_w
                y1 = y0 + cell_h
                # Sin outline aquí; dibujaremos la cuadrícula encima
                self.board_canvas.create_rectangle(x0, y0, x1, y1, fill=fill, width=0)

        # Dibujar líneas de la cuadrícula encima
        for i in range(cols + 1):
            x = i * cell_w
            self.board_canvas.create_line(x, 0, x, rows * cell_h, fill="gray")
        for j in range(rows + 1):
            y = j * cell_h
            self.board_canvas.create_line(0, y, cols * cell_w, y, fill="gray")

        # Guardar imagen para exportación
        self.board_image = self.render_board_image(cell_w, cell_h)

    def render_board_image(self, cell_w, cell_h):
        """Crea una imagen PIL del tablero actual"""
        if not self.interpreter or not self.interpreter.board:
            return None
        board = self.interpreter.board
        cols, rows = board.cols, board.rows
        img_width = int(cols * cell_w)
        img_height = int(rows * cell_h)
        img = Image.new("RGB", (img_width, img_height), color="white")
        draw = ImageDraw.Draw(img)
        # Dibujar celdas primero
        for y in range(rows):
            for x in range(cols):
                color = board.grid[y][x]
                fill = color if color else "#EEEEEE"
                x0 = int(x * cell_w)
                y0 = int(y * cell_h)
                x1 = int(x0 + cell_w)
                y1 = int(y0 + cell_h)
                draw.rectangle([x0, y0, x1, y1], fill=fill)

        # Dibujar líneas de la cuadrícula encima
        for i in range(cols + 1):
            x = int(i * cell_w)
            draw.line([(x, 0), (x, img_height)], fill="gray")
        for j in range(rows + 1):
            y = int(j * cell_h)
            draw.line([(0, y), (img_width, y)], fill="gray")
        return img

    def export_image(self):
        if not self.interpreter or not self.interpreter.board:
            messagebox.showerror("Error", "No hay tablero generado. Ejecute Analizar primero.")
            return
        if not self.board_image:
            messagebox.showerror("Error", "No se pudo generar la imagen.")
            return
        name = self.interpreter.image_name
        if not name:
            name = "output"
        filepath = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"{name}.png",
                                                filetypes=[("PNG files", "*.png")])
        if filepath:
            self.board_image.save(filepath)
            messagebox.showinfo("Exportar", f"Imagen guardada en {filepath}")

    def clear_all(self):
        self.code_text.delete(1.0, tk.END)
        self.interpreter = None
        self.board_canvas.delete("all")
        self.board_canvas.create_text(200, 200, text="Esperando código...")

    def show_token_report(self):
        if not self.interpreter:
            messagebox.showinfo("Reporte", "Ejecute Análisis primero.")
            return
        self.show_report_window("Reporte de Tokens", self.interpreter.get_token_report())

    def show_error_report(self):
        if not self.interpreter:
            messagebox.showinfo("Reporte", "Ejecute Análisis primero.")
            return
        self.show_report_window("Reporte de Errores", self.interpreter.get_error_report())

    def show_colors_report(self):
        if not self.interpreter:
            messagebox.showinfo("Reporte", "Ejecute Análisis primero.")
            return
        self.show_report_window("Reporte de Colores", self.interpreter.get_colors_report())

    def show_board_report(self):
        if not self.interpreter:
            messagebox.showinfo("Reporte", "Ejecute Análisis primero.")
            return
        self.show_report_window("Reporte del Tablero", self.interpreter.get_board_report())

    def show_coordinates_report(self):
        if not self.interpreter:
            messagebox.showinfo("Reporte", "Ejecute Análisis primero.")
            return
        self.show_report_window("Reporte de Coordenadas Pintadas", self.interpreter.get_coordinates_report())

    def show_report_window(self, title, content):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("700x500")
        text_area = scrolledtext.ScrolledText(win, wrap=tk.WORD, font=("Courier", 10))
        text_area.pack(fill=tk.BOTH, expand=True)
        text_area.insert(tk.END, content)
        text_area.config(state=tk.DISABLED)


def main():
    root = tk.Tk()
    app = PixelLangGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()