import tkinter as tk
from tkinter import ttk
from controller import AnalyzerController

class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Анализатор программы")
        self.geometry("1200x650")
        self.minsize(900, 500)
        self.configure(bg="#f7cba5")
        self._create_widgets()
        self.controller = AnalyzerController(self)
        self._wire_events()

    def _create_widgets(self):
        self.menubar = tk.Menu(self)
        self.file_menu = tk.Menu(self.menubar, tearoff=0)
        self.config(menu=self.menubar)

        self.main = ttk.Frame(self, padding=5)
        self.main.pack(fill=tk.BOTH, expand=True)

        self.left_frame = ttk.Frame(self.main)
        self.right_frame = ttk.Frame(self.main)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        self.lbl_src = ttk.Label(self.left_frame, text="Исходный текст программы")
        self.lbl_src.pack(anchor="w")

        self.src_frame = ttk.Frame(self.left_frame)
        self.src_frame.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        self.src_text = tk.Text(self.src_frame, wrap=tk.NONE)
        self.src_y = ttk.Scrollbar(self.src_frame, orient=tk.VERTICAL, command=self.src_text.yview)
        self.src_x = ttk.Scrollbar(self.src_frame, orient=tk.HORIZONTAL, command=self.src_text.xview)
        self.src_text.configure(yscrollcommand=self.src_y.set, xscrollcommand=self.src_x.set)
        self.src_text.tag_configure("token_highlight", background="yellow")
        self.src_text.grid(row=0, column=0, sticky="nsew")
        self.src_y.grid(row=0, column=1, sticky="ns")
        self.src_x.grid(row=1, column=0, sticky="ew")
        self.src_frame.rowconfigure(0, weight=1)
        self.src_frame.columnconfigure(0, weight=1)

        self.top_right = ttk.Frame(self.right_frame)
        self.bottom_right = ttk.Frame(self.right_frame)
        self.top_right.pack(fill=tk.BOTH, expand=True)
        self.bottom_right.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        self.anal_frame = ttk.Frame(self.top_right)
        self.tables_frame = ttk.Frame(self.top_right)
        self.anal_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self.tables_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lbl_res = ttk.Label(self.anal_frame, text="Результаты анализа")
        self.lbl_res.pack(anchor="w")

        list_frame = ttk.Frame(self.anal_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        self.analysis_list = tk.Listbox(list_frame, selectmode="browse")
        self.anal_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.analysis_list.yview)
        self.analysis_list.configure(yscrollcommand=self.anal_scroll.set)
        self.analysis_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=(2, 0))
        self.anal_scroll.pack(side=tk.LEFT, fill=tk.Y)

        table_defs = [
            ("Ключевые слова (0)", ("№", "Ключевые слова")),
            ("Разделители (1)", ("№", "Разделитель")),
            ("Идентификаторы (2)", ("№", "Идентификатор")),
            ("Константы (3)", ("№", "Константа")),
        ]
        self.tables = []
        for idx, (title, columns) in enumerate(table_defs):
            frame = ttk.Frame(self.tables_frame, relief=tk.GROOVE, borderwidth=1, padding=2)
            r = idx // 2
            c = idx % 2
            frame.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
            label = ttk.Label(frame, text=title)
            label.pack(anchor="w")
            tree = ttk.Treeview(frame, columns=columns, show="headings", height=6, selectmode="browse")
            for col in columns:
                tree.heading(col, text=col)
                width = 40 if col == "№" else 110
                tree.column(col, width=width, anchor="center")
            scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=scroll.set)
            tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scroll.pack(side=tk.LEFT, fill=tk.Y)
            self.tables.append(tree)

        self.tables_frame.rowconfigure(0, weight=1)
        self.tables_frame.rowconfigure(1, weight=1)
        self.tables_frame.columnconfigure(0, weight=1)
        self.tables_frame.columnconfigure(1, weight=1)

        self.lbl_log = ttk.Label(self.bottom_right, text="Результаты анализа")
        self.lbl_log.pack(anchor="w")

        self.log_frame = ttk.Frame(self.bottom_right)
        self.log_frame.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        self.log_text = tk.Text(self.log_frame, wrap=tk.WORD, height=6)
        self.log_scroll = ttk.Scrollbar(self.log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=self.log_scroll.set)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        self.log_scroll.grid(row=0, column=1, sticky="ns")
        self.log_frame.rowconfigure(0, weight=1)
        self.log_frame.columnconfigure(0, weight=1)

    def _wire_events(self):
        self.file_menu.add_command(label="Открыть...", command=self.controller.open_file)
        self.file_menu.add_command(label="Сохранить как...", command=self.controller.save_file_as)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Выход", command=self.quit)
        self.menubar.add_cascade(label="Файл", menu=self.file_menu)
        self.menubar.add_command(label="Провести анализ кода", command=self.controller.run_analysis)
        self.menubar.add_command(label="Удалить", command=self.controller.clear_all)

        self.src_menu = tk.Menu(self, tearoff=0)
        self.src_menu.add_command(label="Вставить из буфера", command=self.controller.paste_from_clipboard)
        self.src_text.bind("<Button-3>", self._show_src_menu)
        self.src_text.bind("<Button-1>", self.controller.on_text_click)
        self.analysis_list.bind("<<ListboxSelect>>", self.controller.on_token_select)

        for table_index, tree in enumerate(self.tables):
            tree.bind("<<TreeviewSelect>>", lambda e, t=tree, idx=table_index: self.controller.on_table_row_select(t, idx))

    def _show_src_menu(self, event):
        try:
            self.src_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.src_menu.grab_release()