from lexical_analyzer import LexicalAnalyzer
from keywords import KEYWORDS, DELIMITERS

class SyntacticAnalyzer:
    def __init__(self):
        self._initialized_variables = {}  
        self.operations_assignments = []  
        self.expressions = []             
        self.identifiers = []            
        self.constants = []              
        self.operations = [d for d in DELIMITERS if d.isalpha()] + ["~", ":="]
        self.keywords = KEYWORDS          
        self.delimiters = DELIMITERS      
        self.errors = []                  

    def check_program(self, program_str):
        self.errors = []
        self._initialized_variables = {}
        self.operations_assignments = []
        self.expressions = []
        self.identifiers = []
        self.constants = []

        program_len = len(program_str)

        if not self.bracket_check(program_str):
            self.errors.append(("Нарушена парность скобок", None))
            return False

        lex = LexicalAnalyzer()
        tokens_raw = lex.analyze(program_str)
        tokens = [token for token, _, _ in tokens_raw]

        if lex.errors:
            for msg_pos in lex.errors:
                self.errors.append(msg_pos)
            return False

        self.identifiers = lex.identifiers[:]
        self.constants = lex.constants[:]

        p = 0
        if p >= len(tokens) or tokens[p] != '{':
            bad_pos = 0 if p >= len(tokens_raw) else tokens_raw[p][1]
            self.errors.append(("Программа должна начинаться с '{'", bad_pos))
            return False
        p += 1

        p = self.description(tokens, p, tokens_raw, program_len)
        if p == -1:
            bad_pos = tokens_raw[max(0, p-1)][1] if tokens_raw and p > 0 else 0
            self.errors.append(("Неверное описание переменных в программе", bad_pos))
            return False

        if p < len(tokens) and tokens[p] == '{':
            p += 1
            success, p = self.body(tokens, p, tokens_raw, program_len)
            if not success:
                return False
            if p >= len(tokens) or tokens[p] != '}':
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался '}' для тела программы", bad_pos))
                return False
            p += 1
        else:
            success, p = self.body_no_braces(tokens, p, tokens_raw, program_len)
            if not success:
                return False
            if p >= len(tokens) or tokens[p] != '}':
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался закрывающий '}' для программы", bad_pos))
                return False
            p += 1

        if p != len(tokens):
            bad_pos = program_len
            self.errors.append(("Лишние символы после конца программы", bad_pos))
            return False

        return True

    def description(self, tokens, p, tokens_raw, program_len):
        temp_ind = []
        while p < len(tokens) and tokens[p] == "dim":
            p += 1
            if p >= len(tokens) or tokens[p] not in self.identifiers:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался идентификатор после dim", bad_pos))
                return -1
            temp_ind.append(tokens[p])
            p += 1

            while p < len(tokens) and tokens[p] == ',':
                p += 1
                if p >= len(tokens) or tokens[p] not in self.identifiers:
                    bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                    self.errors.append(("Ожидался идентификатор после ,", bad_pos))
                    return -1
                temp_ind.append(tokens[p])
                p += 1

            if p >= len(tokens) or tokens[p] not in ['#', '@', '&']:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался тип # @ или &", bad_pos))
                return -1
            type_ = tokens[p]
            p += 1

            for ind in temp_ind:
                if ind in self._initialized_variables:
                    self.errors.append((f"Повторная инициализация переменной {ind}", None))
                self._initialized_variables[ind] = type_
            temp_ind = []

            if p >= len(tokens) or tokens[p] != ';':
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался ; после описания", bad_pos))
                return -1
            p += 1

        return p

    def body(self, tokens, p, tokens_raw, program_len):
        success_body = True
        while p < len(tokens) and tokens[p] != '}':
            if p == len(tokens) - 1 and tokens[p] != '}':
                bad_pos = program_len
                self.errors.append(("Программа должна заканчиваться на '}'", bad_pos))
                return False, p

            while p < len(tokens) and tokens[p] == ';':
                p += 1
            if p >= len(tokens) or tokens[p] == '}':
                break

            if tokens[p] in self.identifiers and tokens[p] not in self.keywords:
                if p + 1 < len(tokens) and tokens[p + 1] != ':=':
                    bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                    self.errors.append(("Некорректный ввод оператора", bad_pos))
                    success_body = False
                    start_skip = p
                    while p < len(tokens) and tokens[p] not in (';', '}'):
                        p += 1
                    if p == start_skip and p < len(tokens):
                        p += 1
                    continue

            if tokens[p] not in self.keywords and tokens[p] not in self.identifiers:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Неверный оператор", bad_pos))
                success_body = False
                start_skip = p
                while p < len(tokens) and tokens[p] not in (';', '}'):
                    p += 1
                if p == start_skip and p < len(tokens):
                    p += 1
                continue

            success, new_p = self.check_operator(tokens, p, tokens_raw, program_len)
            if not success:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append((f"Неверный синтаксис оператора у '{tokens[p] if p < len(tokens) else '<EOF>'}'", bad_pos))
                success_body = False
                p += 1
            else:
                p = new_p

        return success_body, p

    def body_no_braces(self, tokens, p, tokens_raw, program_len):
        success_body = True
        while p < len(tokens) and tokens[p] != '}':
            if p == len(tokens) - 1 and tokens[p] != '}':
                bad_pos = program_len
                self.errors.append(("Программа должна заканчиваться на '}'", bad_pos))
                return False, p

            while p < len(tokens) and tokens[p] == ';':
                p += 1
            if p >= len(tokens) or tokens[p] == '}':
                break

            if tokens[p] in self.identifiers and tokens[p] not in self.keywords:
                if p + 1 < len(tokens) and tokens[p + 1] != ':=':
                    bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                    self.errors.append(("Некорректный ввод оператора", bad_pos))
                    success_body = False
                    start_skip = p
                    while p < len(tokens) and tokens[p] not in (';', '}'):
                        p += 1
                    if p == start_skip and p < len(tokens):
                        p += 1
                    continue

            if tokens[p] not in self.keywords and tokens[p] not in self.identifiers:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Неверный оператор", bad_pos))
                success_body = False
                start_skip = p
                while p < len(tokens) and tokens[p] not in (';', '}'):
                    p += 1
                if p == start_skip and p < len(tokens):
                    p += 1
                continue

            success, new_p = self.check_operator(tokens, p, tokens_raw, program_len)
            if not success:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append((f"Неверный синтаксис оператора у '{tokens[p] if p < len(tokens) else '<EOF>'}'", bad_pos))
                success_body = False
                p += 1
            else:
                p = new_p

        return success_body, p

    def check_operator(self, tokens, p, tokens_raw, program_len):
        for func in [self.is_assignment, self.is_for, self.is_if, self.is_while, self.is_writeln, self.is_readln, self.is_compound]:
            success, new_p = func(tokens, p, tokens_raw, program_len)
            if success:
                return True, new_p
        return False, p

    def is_compound(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] != '{':
            return False, p
        p += 1
        while p < len(tokens) and tokens[p] != '}':
            while p < len(tokens) and tokens[p] == ';':
                p += 1
            if p >= len(tokens) or tokens[p] == '}':
                break
            success, p = self.check_operator(tokens, p, tokens_raw, program_len)
            if not success:
                return False, p
        if p >= len(tokens) or tokens[p] != '}':
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидался } в составном операторе", bad_pos))
            return False, p
        p += 1
        return True, p

    def is_if(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] != "if":
            return False, p
        p += 1
        if p >= len(tokens) or tokens[p] != "(":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалась ( после if", bad_pos))
            return False, p
        p += 1
        success, p = self.is_expression(tokens, p, add_expression=True, tokens_raw=tokens_raw, program_len=program_len)
        if not success:
            return False, p
        if p >= len(tokens) or tokens[p] != ")":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалась ) после выражения в if", bad_pos))
            return False, p
        p += 1
        success, p = self.check_operator(tokens, p, tokens_raw, program_len)
        if not success:
            return False, p
        if p < len(tokens) and tokens[p] == "else":
            p += 1
            success, p = self.check_operator(tokens, p, tokens_raw, program_len)
            if not success:
                return False, p
        return True, p

    def is_readln(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] != "readln":
            return False, p
        p += 1
        while p < len(tokens) and tokens[p] != ';':
            if tokens[p] in self.identifiers or tokens[p] == ',':
                p += 1
            else:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался идентификатор или , в readln", bad_pos))
                return False, p
        if p >= len(tokens) or tokens[p] != ';':
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидался ; после readln", bad_pos))
            return False, p
        p += 1
        return True, p

    def is_writeln(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] != "writeln":
            return False, p
        p += 1
        while p < len(tokens) and tokens[p] != ';':
            success, p = self.is_expression(tokens, p, add_expression=True, tokens_raw=tokens_raw, program_len=program_len)
            if not success:
                return False, p
            if p < len(tokens) and tokens[p] == ',':
                p += 1
        if p >= len(tokens) or tokens[p] != ';':
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидался ; после writeln", bad_pos))
            return False, p
        p += 1
        return True, p

    def is_while(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] != "while":
            return False, p
        p += 1
        if p >= len(tokens) or tokens[p] != "(":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалась ( после while", bad_pos))
            return False, p
        p += 1
        success, p = self.is_expression(tokens, p, add_expression=True, tokens_raw=tokens_raw, program_len=program_len)
        if not success:
            return False, p
        if p >= len(tokens) or tokens[p] != ")":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалась ) после выражения в while", bad_pos))
            return False, p
        p += 1
        success, p = self.check_operator(tokens, p, tokens_raw, program_len)
        if not success:
            return False, p
        return True, p

    def is_for(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] != "for":
            return False, p
        p += 1
        var_start = p
        success, p = self.is_assignment(tokens, p, tokens_raw, program_len)
        if not success:
            return False, p
        var_name = tokens[var_start]
        if var_name not in self._initialized_variables:
            self._initialized_variables[var_name] = '#'
        if p >= len(tokens) or tokens[p] != "to":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалось to после присваивания в for", bad_pos))
            return False, p
        p += 1
        success, p = self.is_expression(tokens, p, add_expression=True, tokens_raw=tokens_raw, program_len=program_len)
        if not success:
            return False, p
        if p < len(tokens) and tokens[p] == "step":
            p += 1
            success, p = self.is_expression(tokens, p, add_expression=True, tokens_raw=tokens_raw, program_len=program_len)
            if not success:
                return False, p
        success, p = self.check_operator(tokens, p, tokens_raw, program_len)
        if not success:
            return False, p
        if p >= len(tokens) or tokens[p] != "next":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалось next после тела for", bad_pos))
            return False, p
        p += 1
        return True, p

    def is_assignment(self, tokens, p, tokens_raw, program_len):
        if p >= len(tokens) or tokens[p] not in self.identifiers:
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидался идентификатор в присваивании", bad_pos))
            return False, p
        start_index = p
        p += 1
        if p >= len(tokens) or tokens[p] != ":=":
            bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
            self.errors.append(("Ожидалось := после идентификатора", bad_pos))
            return False, p
        p += 1
        success, p = self.is_expression(tokens, p, tokens_raw=tokens_raw, program_len=program_len)
        if not success:
            return False, p
        self.operations_assignments.append(' '.join(tokens[start_index:p]))
        return True, p

    def is_expression(self, tokens, p, add_expression=False, tokens_raw=None, program_len=None):
        if p >= len(tokens) or (tokens[p] not in self.identifiers and tokens[p] not in self.constants):
            if tokens_raw is not None:
                bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                self.errors.append(("Ожидался идентификатор или константа в выражении", bad_pos))
            return False, p
        start_index = p
        p += 1
        operation = False
        stop_words = [";", ")", "step", "next", "to", "else", ",", "{", "}", "for", "if", "while", "writeln", "readln"]
        while p < len(tokens) and tokens[p] not in stop_words:
            if (tokens[p] in self.identifiers or tokens[p] in self.constants) and operation:
                operation = False
                p += 1
            elif tokens[p] in self.operations and not operation:
                operation = True
                p += 1
            else:
                if tokens_raw is not None:
                    bad_pos = tokens_raw[p][1] if p < len(tokens_raw) else program_len
                    self.errors.append(("Неожиданный токен в выражении", bad_pos))
                return False, p
        if add_expression:
            self.expressions.append(' '.join(tokens[start_index:p]))
        return True, p

    def bracket_check(self, s):
        t = "[{(]})"
        st = []
        i = 0
        in_comment = False
        while i < len(s):
            if in_comment:
                if s[i:i+2] == '*/':
                    in_comment = False
                    i += 2
                    continue
                i += 1
                continue
            if s[i:i+2] == '/*':
                in_comment = True
                i += 2
                continue
            if s[i:i+2] == '//':
                while i < len(s) and s[i] != '\n':
                    i += 1
                continue
            x = s[i]
            f = t.find(x)
            if 0 <= f <= 2:
                st.append(x)
            elif f > 2:
                if not st or st.pop() != t[f - 3]:
                    return False
            i += 1
        return not st and not in_comment