#controller.py
import tkinter as tk
from tkinter import filedialog, messagebox
from lexical_analyzer import LexicalAnalyzer
from syntactic_analyzer import SyntacticAnalyzer
from semantic_analyzer import SemanticAnalyzer
from keywords import KEYWORDS, DELIMITERS

class AnalyzerController:
    def __init__(self, root):
        self.root = root
        self.lex = LexicalAnalyzer()
        self.synt = SyntacticAnalyzer()
        self.sem = SemanticAnalyzer()
        self.tokens = []
        self.error_tags = {}
        self.current_error_highlight = None
        self.root.log_text.tag_configure("error_tag", foreground="red")
        self.root.src_text.tag_configure("error_highlight", background="#ffcccc")
        self.root.log_text.bind("<Enter>", self.on_log_enter)
        self.root.log_text.bind("<Leave>", self.on_log_leave)
        self.root.log_text.bind("<Button-1>", self.on_error_click)

    def on_log_enter(self, event):
        index = self.root.log_text.index(f"@{event.x},{event.y}")
        tags = self.root.log_text.tag_names(index)
        error_tag = None
        for tag in tags:
            if tag.startswith("error_"):
                error_tag = tag
                break
        if error_tag:
            pos = self.error_tags.get(error_tag)
            if pos is not None and self.current_error_highlight != pos:
                self.highlight_error_in_source(pos)
                self.current_error_highlight = pos

    def on_log_leave(self, event):
        if self.current_error_highlight is not None:
            self.root.src_text.tag_remove("error_highlight", "1.0", tk.END)
            self.current_error_highlight = None

    def highlight_error_in_source(self, pos):
        self.root.src_text.tag_remove("error_highlight", "1.0", tk.END)
        try:
            insert_index = f"1.0 + {pos} chars linestart"
            line_num = int(self.root.src_text.index(insert_index).split('.')[0])
            self.root.src_text.tag_add("error_highlight", f"{line_num}.0", f"{int(line_num) + 1}.0")
            self.root.src_text.see(insert_index)
        except tk.TclError:
            pass

    def on_error_click(self, event):
        index = self.root.log_text.index(f"@{event.x},{event.y}")
        tags = self.root.log_text.tag_names(index)
        error_tag = None
        for tag in tags:
            if tag.startswith("error_"):
                error_tag = tag
                break
        if error_tag:
            pos = self.error_tags.get(error_tag)
            if pos is not None:
                self.highlight_error_in_source(pos)

    def open_file(self):
        filename = filedialog.askopenfilename(
            title="Открыть файл",
            filetypes=[("Текстовые файлы", "*.txt"), ("Все файлы", "*.*")],
        )
        if filename:
            with open(filename, "r", encoding="utf-8") as f:
                self.root.src_text.delete("1.0", tk.END)
                self.root.src_text.insert("1.0", f.read())

    def save_file_as(self):
        filename = filedialog.asksaveasfilename(
            title="Сохранить файл как",
            defaultextension=".txt",
            filetypes=[("Текстовые файлы", "*.txt"), ("Все файлы", "*.*")],
        )
        if filename:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(self.root.src_text.get("1.0", tk.END))

    def paste_from_clipboard(self):
        try:
            text = self.root.clipboard_get()
            self.root.src_text.delete("1.0", tk.END)
            self.root.src_text.insert("1.0", text)
        except:
            pass

    def run_analysis(self):
        program_str = self.root.src_text.get("1.0", tk.END)
        self.root.log_text.delete("1.0", tk.END)
        self.all_errors = []

        # Лексика
        tokens_raw = self.lex.analyze(program_str)
        lex_success = not self.lex.errors
        if not lex_success:
            for msg, pos in self.lex.errors:
                self.all_errors.append((msg, pos))
            self.root.log_text.insert(tk.END, "Лексический анализ: не успешен.\n")
        else:
            self.root.log_text.insert(tk.END, "Лексический анализ: успешен.\n")

        if self.lex.comments:
            for start, end, text in self.lex.comments:
                self.root.log_text.insert(tk.END, f"Найден комментарий от позиции {start} до {end}: {text}\n")

        self.tokens = []
        for token, start, end in tokens_raw:
            if token in KEYWORDS:
                table_id = 0
                idx = KEYWORDS.index(token)
            elif token in DELIMITERS:
                table_id = 1
                idx = DELIMITERS.index(token)
            elif token in self.lex.identifiers:
                table_id = 2
                idx = self.lex.identifiers.index(token)
            elif token in self.lex.constants:
                table_id = 3
                idx = self.lex.constants.index(token)
            else:
                continue
            self.tokens.append((table_id, idx, start, end))

        self.root.analysis_list.delete(0, tk.END)
        for t_id, idx, _, _ in self.tokens:
            self.root.analysis_list.insert(tk.END, f"[{t_id}, {idx + 1}]")

        self.root.tables[0].delete(*self.root.tables[0].get_children())
        for i, kw in enumerate(KEYWORDS):
            self.root.tables[0].insert("", tk.END, values=(i + 1, kw))
        self.root.tables[1].delete(*self.root.tables[1].get_children())
        for i, dl in enumerate(DELIMITERS):
            self.root.tables[1].insert("", tk.END, values=(i + 1, dl))
        self.root.tables[2].delete(*self.root.tables[2].get_children())
        for i, id in enumerate(self.lex.identifiers):
            self.root.tables[2].insert("", tk.END, values=(i + 1, id))
        self.root.tables[3].delete(*self.root.tables[3].get_children())
        for i, const in enumerate(self.lex.constants):
            self.root.tables[3].insert("", tk.END, values=(i + 1, const))

        if not lex_success:
            self.root.log_text.insert(tk.END, "Синтаксический и семантический анализ пропущены из-за лексических ошибок.\n")
            self._display_errors()
            return

        synt_success = self.synt.check_program(program_str)
        if not synt_success:
            for msg, pos in self.synt.errors:
                self.all_errors.append((msg, pos))
            self.root.log_text.insert(tk.END, "Синтаксический анализ: не успешен.\n")
            self.root.log_text.insert(tk.END, "Семантический анализ пропущен из-за синтаксических ошибок.\n")
            self._display_errors()
            return
        else:
            self.root.log_text.insert(tk.END, "Синтаксический анализ: успешен.\n")

        number_with_type = {}
        for bin_const in self.synt.constants:
            if bin_const in ["true", "false"]:
                number_with_type[bin_const] = "&"
            elif bin_const in self.lex.binary_to_original:
                orig = self.lex.binary_to_original[bin_const]
                if '.' in orig or 'e' in orig.lower() or 'E' in orig:
                    number_with_type[bin_const] = "@"
                else:
                    number_with_type[bin_const] = "#"
            else:
                number_with_type[bin_const] = "#"

        sem_success = self.sem.start_semantic_analyzer(
            self.synt._initialized_variables,
            number_with_type,
            self.synt.operations_assignments,
            self.synt.expressions
        )
        if not sem_success:
            for msg in self.sem.errors:
                self.all_errors.append((msg, None))
            self.root.log_text.insert(tk.END, "Семантический анализ: не успешен.\n")
        else:
            self.root.log_text.insert(tk.END, "Семантический анализ: успешен.\n")

        self._display_errors()

    def _display_errors(self):
        self.error_tags = {}
        error_index = 0
        for msg, pos in self.all_errors:
            start = self.root.log_text.index(tk.END)
            self.root.log_text.insert(tk.END, str(msg) + "\n")
            end = self.root.log_text.index(tk.END)
            tag = f"error_{error_index}"
            self.root.log_text.tag_add(tag, start, end)
            self.root.log_text.tag_add("error_tag", start, end)
            self.error_tags[tag] = pos
            error_index += 1
        self.root.log_text.see(tk.END)

    def clear_all(self):
        self.root.src_text.delete("1.0", tk.END)
        self.root.analysis_list.delete(0, tk.END)
        for tree in self.root.tables:
            tree.delete(*tree.get_children())
        self.root.log_text.delete("1.0", tk.END)
        self.root.src_text.tag_remove("token_highlight", "1.0", tk.END)
        self.root.src_text.tag_remove("error_highlight", "1.0", tk.END)
        self.error_tags = {}
        self.current_error_highlight = None
        self.tokens = []
        self.lex.__init__()
        self.synt.__init__()
        self.sem.__init__()

    def on_text_click(self, event):
        if not self.tokens:
            return
        index = self.root.src_text.index(f"@{event.x},{event.y}")
        count_result = self.root.src_text.count("1.0", index, "chars")
        if count_result is None:
            self.root.src_text.tag_remove("token_highlight", "1.0", tk.END)
            self.root.analysis_list.selection_clear(0, tk.END)
            for t in self.root.tables:
                t.selection_remove(t.selection())
            return
        offset = int(count_result[0])
        pos = None
        for i, (t_id, idx, start, end) in enumerate(self.tokens):
            if start <= offset < end:
                pos = i
                break
        if pos is None:
            self.root.src_text.tag_remove("token_highlight", "1.0", tk.END)
            self.root.analysis_list.selection_clear(0, tk.END)
            for t in self.root.tables:
                t.selection_remove(t.selection())
            return
        self.root.analysis_list.selection_clear(0, tk.END)
        self.root.analysis_list.selection_set(pos)
        self.root.analysis_list.see(pos)
        self.on_token_select(None)

    def on_token_select(self, event):
        if not self.tokens:
            return
        sel = self.root.analysis_list.curselection()
        if not sel:
            self.root.src_text.tag_remove("token_highlight", "1.0", tk.END)
            return
        pos = sel[0]
        if pos >= len(self.tokens):
            return
        t_id, idx, start, end = self.tokens[pos]
        self.root.src_text.tag_remove("token_highlight", "1.0", tk.END)
        start_index = f"1.0+{start}c"
        end_index = f"1.0+{end}c"
        self.root.src_text.tag_add("token_highlight", start_index, end_index)
        self.root.src_text.see(start_index)

    def on_table_row_select(self, tree, table_index):
        if not self.tokens:
            return
        selection = tree.selection()
        if not selection:
            return
        item_id = selection[0]
        values = tree.item(item_id, "values")
        if not values:
            return
        try:
            idx = int(values[0]) - 1
        except:
            return
        for t in self.root.tables:
            if t is not tree:
                t.selection_remove(t.selection())
        list_positions = []
        spans = []
        for pos, (t_id, tok_idx, s, e) in enumerate(self.tokens):
            if t_id == table_index and tok_idx == idx:
                list_positions.append(pos)
                spans.append((s, e))
        self.root.analysis_list.selection_clear(0, tk.END)
        for p in list_positions:
            self.root.analysis_list.selection_set(p)
        if list_positions:
            self.root.analysis_list.see(list_positions[0])
        self.root.src_text.tag_remove("token_highlight", "1.0", tk.END)
        first_start = None
        for s, e in spans:
            start_index = f"1.0+{s}c"
            end_index = f"1.0+{e}c"
            self.root.src_text.tag_add("token_highlight", start_index, end_index)
            if first_start is None:
                first_start = s
        if first_start is not None:
            self.root.src_text.see(f"1.0+{first_start}c")


class DummyForm:
    def catch_error(self, msg):
        print(f"Error: {msg}")