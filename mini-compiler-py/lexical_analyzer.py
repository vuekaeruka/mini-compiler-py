from keywords import KEYWORDS, DELIMITERS
import struct

class LexicalAnalyzer:
    def __init__(self):
        self.identifiers = []
        self.constants = []
        self.errors = []
        self.comments = []
        self.binary_to_original = {}

    def analyze(self, program_text):
        self.identifiers = []
        self.constants = []
        self.errors = []
        self.comments = []
        self.binary_to_original = {}
        tokens = []
        i = 0
        n = len(program_text)
        while i < n:
            if program_text[i:i+2] == '/*':
                comment_start = i
                i += 2
                comment_text = ''
                while i < n:
                    if program_text[i:i+2] == '*/':
                        i += 2
                        self.comments.append((comment_start, i, comment_text.strip()))
                        break
                    comment_text += program_text[i]
                    i += 1
                else:
                    self.errors.append(("Незакрытый многострочный комментарий", comment_start))
                continue

            if program_text[i].isspace():
                i += 1
                continue

            if program_text[i] in ['#', '@', '&']:
                tokens.append((program_text[i], i, i+1))
                i += 1
                continue

            if program_text[i].isalpha():
                j = i
                while j < n and (program_text[j].isalnum() or program_text[j] == '_'):
                    j += 1
                word = program_text[i:j]
                tokens.append((word, i, j))
                reserved_words = KEYWORDS + [d for d in DELIMITERS if d.isalpha()]
                if word not in reserved_words:
                    if word not in self.identifiers:
                        self.identifiers.append(word)
                    if word in ['true', 'false'] and word not in self.constants:
                        self.constants.append(word)
                i = j
                continue

            if (program_text[i].isdigit() or
                (program_text[i] == '.' and i+1 < n and program_text[i+1].isdigit()) or
                (program_text[i] in ['-', '+'] and i+1 < n and
                 (program_text[i+1].isdigit() or (program_text[i+1] == '.' and i+2 < n and program_text[i+2].isdigit())))):
                start = i
                j = i
                dot_seen = False
                exp_seen = False
                has_digits_before_dot = False
                has_digits_after_dot = False
                has_digits_in_exponent = False
                suffix_d = False
                suffix_fn = False

                if j < n and program_text[j] in ['+', '-']:
                    j += 1

                while j < n and program_text[j].isdigit():
                    has_digits_before_dot = True
                    j += 1

                if j < n and program_text[j] == '.':
                    dot_seen = True
                    j += 1
                    while j < n and program_text[j].isdigit():
                        has_digits_after_dot = True
                        j += 1

                if j < n and program_text[j].lower() == 'e':
                    exp_seen = True
                    j += 1
                    if j < n and program_text[j] in ['+', '-']:
                        j += 1
                    while j < n and program_text[j].isdigit():
                        has_digits_in_exponent = True
                        j += 1

                if j < n and program_text[j] == 'd':
                    suffix_d = True
                    j += 1
                elif j < n and program_text[j:j+2].lower() == 'fn':
                    suffix_fn = True
                    j += 2

                error_added = False
                if exp_seen and not has_digits_in_exponent:
                    self.errors.append(("Ошибка формата числа с экспонентой", start))
                    error_added = True
                elif j < n and (program_text[j].isalpha() or program_text[j] == '_'):
                    self.errors.append(("Ошибка формата вещественного числа", start))
                    error_added = True
                    while j < n and (program_text[j].isalnum() or program_text[j] == '_'):
                        j += 1
                elif dot_seen and not has_digits_after_dot and not exp_seen:
                    self.errors.append(("Ошибка формата десятичного числа", start))
                    error_added = True

                if not error_added:
                    num_str = program_text[start:j]
                    if suffix_d:
                        try:
                            int_val = int(num_str[:-1])
                            bin_rep = bin(int_val)
                            tokens.append((bin_rep, start, j))
                            if bin_rep not in self.constants:
                                self.constants.append(bin_rep)
                                self.binary_to_original[bin_rep] = num_str
                        except ValueError:
                            self.errors.append(("Ошибка преобразования числа с суффиксом d", start))
                    elif suffix_fn:
                        try:
                            float_val = float(num_str[:-2])
                            packed = struct.pack('>f', float_val)
                            int_val = struct.unpack('>I', packed)[0]
                            bin_rep = bin(int_val)
                            tokens.append((bin_rep, start, j))
                            if bin_rep not in self.constants:
                                self.constants.append(bin_rep)
                                self.binary_to_original[bin_rep] = num_str
                        except ValueError:
                            self.errors.append(("Ошибка преобразования числа с суффиксом Fn", start))
                    else:
                        if dot_seen or exp_seen or '.' in num_str or 'e' in num_str.lower():
                            try:
                                float_val = float(num_str)
                                packed = struct.pack('>f', float_val)
                                int_val = struct.unpack('>I', packed)[0]
                                bin_rep = bin(int_val)
                                tokens.append((bin_rep, start, j))
                                if bin_rep not in self.constants:
                                    self.constants.append(bin_rep)
                                    self.binary_to_original[bin_rep] = num_str
                            except ValueError:
                                self.errors.append(("Ошибка преобразования вещественного числа", start))
                        else:
                            try:
                                int_val = int(num_str)
                                bin_rep = bin(int_val)
                                tokens.append((bin_rep, start, j))
                                if bin_rep not in self.constants:
                                    self.constants.append(bin_rep)
                                    self.binary_to_original[bin_rep] = num_str
                            except ValueError:
                                self.errors.append(("Ошибка преобразования целого числа", start))
                i = j
                continue
            if program_text[i:i+2] == ':=':
                tokens.append((':=', i, i+2))
                i += 2
                continue
            if program_text[i] in [d for d in DELIMITERS if len(d) == 1]:
                tokens.append((program_text[i], i, i+1))
                i += 1
                continue
            self.errors.append((f"Неизвестный символ '{program_text[i]}' на позиции {i}", i))
            i += 1
        return tokens

    def check_from_keyboard(self):
        print("Введите программу для лексического анализа (завершите ввод пустой строкой с Enter):")
        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        program_str = ' '.join(lines)
        tokens = self.analyze(program_str)
        if self.errors:
            print("Лексические ошибки найдены:")
            for msg, pos in self.errors:
                print(f"{msg} (позиция: {pos})")
        else:
            print("Лексический анализ успешен. Токены:")
            print(tokens)
            print("Идентификаторы:", self.identifiers)
            print("Константы:", self.constants)
            if self.comments:
                print("Комментарии:")
                for start, end, text in self.comments:
                    print(f"  от {start} до {end}: {text}")