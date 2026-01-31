from syntactic_analyzer import SyntacticAnalyzer
from keywords import DELIMITERS

class SemanticAnalyzer:
    def __init__(self):
        self._initialized_variables = {}
        self._number_with_type = {}
        self.operations_assignments = []
        self.expressions = []
        self.operations = [d for d in DELIMITERS if d.isalpha()] + ['~', ':=']
        self.errors = []

    def start_semantic_analyzer(self, initialized_variables, number_with_type, operations_assignments, expressions):
        self.errors = []
        self._initialized_variables = initialized_variables
        self._number_with_type = number_with_type
        self.operations_assignments = operations_assignments
        self.expressions = expressions
        success = True
        if not self.check_initialized():
            self.errors.append("Не инициализированная переменная")
            success = False
        if not self.check_div():
            self.errors.append("Нельзя использовать оператор div с вещественными числами")
            success = False
        if not self.check_assignment():
            self.errors.append("Переменной задается не верный тип")
            success = False
        return success

    def check_assignment(self):
        for item in self.operations_assignments:
            item_arr = item.split(' ')
            type_ = ""
            id_ = item_arr[0]
            if id_ in self._initialized_variables:
                type_ = self._initialized_variables[id_]
            else:
                continue
            for i in range(2, len(item_arr)):
                if item_arr[i] in self._number_with_type or item_arr[i] in ["true", "false"]:
                    item_type = '&' if item_arr[i] in ["true", "false"] else self._number_with_type[item_arr[i]]
                    if item_type != type_:
                        return False
                elif item_arr[i] in self._initialized_variables:
                    if self._initialized_variables[item_arr[i]] != type_:
                        return False

        return True

    def check_div(self):
        for item in self.operations_assignments:
            item_arr = item.split(' ')
            for i in range(len(item_arr)):
                if item_arr[i] == "div":
                    left_operand = item_arr[i-1]
                    right_operand = item_arr[i+1]
                    left_value = None
                    right_value = None
                    if left_operand in self._number_with_type:
                        if self._number_with_type[left_operand] != "#":
                            return False
                        try:
                            left_value = int(left_operand, 2)
                        except ValueError:
                            return False
                    elif left_operand in self._initialized_variables:
                        if self._initialized_variables[left_operand] != "#":
                            return False
                        continue
                    else:
                        return False
                    if right_operand in self._number_with_type:
                        if self._number_with_type[right_operand] != "#":
                            return False
                        try:
                            right_value = int(right_operand, 2)
                        except ValueError:
                            return False
                    elif right_operand in self._initialized_variables:
                        if self._initialized_variables[right_operand] != "#":
                            return False
                        continue
                    else:
                        return False
                    if left_value is not None and right_value is not None:
                        if right_value == 0:
                            return False
                        if left_value % right_value != 0:
                            return False
        return True
    
    def check_initialized(self):
        for item in self.operations_assignments:
            item_arr = item.split(' ')
            for i in range(len(item_arr)):
                if item_arr[i] not in self._initialized_variables and item_arr[i] not in self._number_with_type and item_arr[i] not in self.operations and item_arr[i] not in ["true", "false", ":="]:
                    return False
        for item in self.expressions:
            item_arr = item.split(' ')
            for i in range(len(item_arr)):
                if item_arr[i] not in self._initialized_variables and item_arr[i] not in self._number_with_type and item_arr[i] not in self.operations and item_arr[i] not in ["true", "false"]:
                    return False
        return True

if __name__ == "__main__":
    sem = SemanticAnalyzer()
    print("Введите программу для семантического анализа (завершите ввод пустой строкой с Enter):")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    program_str = '\n'.join(lines)
    synt = SyntacticAnalyzer()
    synt_success = synt.check_program(program_str)
    if synt.errors:
        print("Синтаксические или лексические ошибки найдены:")
        for msg, pos in synt.errors:
            pos_str = f" (позиция: {pos})" if pos is not None else ""
            print(f"{msg}{pos_str}")
        print("Семантический анализ невозможен.")
    elif not synt_success:
        print("Синтаксические или лексические ошибки найдены. Семантический анализ невозможен.")
    else:
        number_with_type = {}
        for const in synt.constants:
            if const in ["true", "false"]:
                number_with_type[const] = "&"
            elif '.' in const or 'e' in const.lower():
                number_with_type[const] = "@"
            else:
                number_with_type[const] = "#"
        sem_success = sem.start_semantic_analyzer(synt._initialized_variables, number_with_type, synt.operations_assignments, synt.expressions)
        if sem.errors:
            print("Семантические ошибки найдены:")
            for msg in sem.errors:
                print(msg)
        if sem_success:
            print("Семантический анализ успешен. Программа валидна.")
        else:
            print("Семантические ошибки найдены.")
