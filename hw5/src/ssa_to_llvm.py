from string import ascii_letters, digits

from bril import Function, Program
from cfg import CFG, TERMINATORS


TYPES = {'int': 'i64', 'bool': 'i1', None: 'void'}
COMPARISONS = {'eq': 'eq', 'lt': 'slt', 'le': 'sle', 'gt': 'sgt', 'ge': 'sge'}
IDENTIFIER_CHARACTERS = (ascii_letters + digits + '._').encode('ascii')
RUNTIME = r'''@.int_format = private constant [5 x i8] c"%lld\00"
@.bool_format = private constant [3 x i8] c"%s\00"
@.true = private constant [5 x i8] c"true\00"
@.false = private constant [6 x i8] c"false\00"

declare i32 @printf(ptr, ...)
declare i32 @putchar(i32)
declare i64 @strtoll(ptr, ptr, i32)
declare i32 @strcmp(ptr, ptr)'''


def llvm_type(bril_type) -> str:
    if not isinstance(bril_type, (str, type(None))) or bril_type not in TYPES:
        raise ValueError(f'Unsupported Bril type: {bril_type!r}')
    return TYPES[bril_type]


def symbol(prefix: str, name: str) -> str:
    encoded = name.encode('utf-8')
    if all(byte in IDENTIFIER_CHARACTERS for byte in encoded):
        return prefix + name
    escaped = ''.join(chr(byte) if byte in IDENTIFIER_CHARACTERS else
                      f'\\{byte:02X}' for byte in encoded)
    return f'"{prefix}{escaped}"'


def local(name: str) -> str:
    return '%' + symbol('v.', name)


def label(name: str) -> str:
    return symbol('block.', name)


def global_name(name: str) -> str:
    return '@' + symbol('bril.', name)


class FunctionEmitter:
    def __init__(self, function: Function, functions: dict[str, Function]):
        self.function = function
        self.functions = functions
        self.cfg = CFG(function)
        self.lines: list[str] = []
        self.next_temp = 0
        self.types = {arg['name']: llvm_type(arg['type']) for arg in function.args}
        for block in self.cfg.get_blocks():
            for instr in block.instructions:
                dest = getattr(instr, 'dest', None)
                if dest is not None:
                    self.types[dest] = llvm_type(instr.type)

    def emit(self, line: str):
        self.lines.append('  ' + line)

    def temp(self, value: str) -> str:
        name = f'%temp.{self.next_temp}'
        self.next_temp += 1
        self.emit(f'{name} = {value}')
        return name

    def translate(self) -> str:
        args = ', '.join(f"{llvm_type(arg['type'])} {local(arg['name'])}"
                         for arg in self.function.args)
        return_type = llvm_type(self.function.type)
        self.lines.append(
            f'define {return_type} {global_name(self.function.name)}({args}) {{'
        )
        for block in self.cfg.get_blocks():
            self.lines.append(label(block.label) + ':')
            for instr in block.instructions:
                if instr.op == 'phi':
                    self.emit_phi(instr, block)
            for instr in block.instructions:
                if instr.op != 'phi':
                    self.emit_instruction(instr)
            if not block.instructions or block.instructions[-1].op not in TERMINATORS:
                self.emit('ret void' if return_type == 'void' else 'unreachable')
        self.lines.append('}')
        return '\n'.join(self.lines)

    def emit_phi(self, instr, block):
        inputs = dict(zip(instr.labels, instr.args))
        pairs = []
        for predecessor in sorted(block.predecessors, key=lambda item: item.label):
            name = inputs.get(predecessor.label)
            value = local(name) if name in self.types else 'undef'
            pairs.append(f'[ {value}, %{label(predecessor.label)} ]')
        value_type = self.types[instr.dest]
        if pairs:
            self.emit(f'{local(instr.dest)} = phi {value_type} ' + ', '.join(pairs))
        else:
            raise ValueError(f'Phi without a predecessor in {block.label}')

    def emit_instruction(self, instr):
        op = instr.op
        names = getattr(instr, 'args', [])
        args = [local(name) for name in names]
        dest = getattr(instr, 'dest', None)
        output = f'{local(dest)} = ' if dest is not None else ''

        if op == 'const':
            if self.types[dest] == 'i1':
                value = 'true' if instr.value else 'false'
                self.emit(f'{output}or i1 false, {value}')
            else:
                value = (int(instr.value) + 2**63) % 2**64 - 2**63
                self.emit(f'{output}add i64 0, {value}')
        elif op in {'add', 'sub', 'mul', 'and', 'or'}:
            self.emit(f'{output}{op} {self.types[dest]} {args[0]}, {args[1]}')
        elif op == 'div':
            # Bril wraps INT64_MIN / -1. LLVM sdiv overflows on that input.
            minimum = self.temp(f'icmp eq i64 {args[0]}, -9223372036854775808')
            negative_one = self.temp(f'icmp eq i64 {args[1]}, -1')
            wraps = self.temp(f'and i1 {minimum}, {negative_one}')
            divisor = self.temp(f'select i1 {wraps}, i64 1, i64 {args[1]}')
            self.emit(f'{output}sdiv i64 {args[0]}, {divisor}')
        elif op in COMPARISONS:
            self.emit(f'{output}icmp {COMPARISONS[op]} i64 {args[0]}, {args[1]}')
        elif op == 'not':
            self.emit(f'{output}xor i1 {args[0]}, true')
        elif op == 'id':
            operation = 'or i1 false' if self.types[dest] == 'i1' else 'add i64 0'
            self.emit(f'{output}{operation}, {args[0]}')
        elif op == 'jmp':
            self.emit(f'br label %{label(instr.labels[0])}')
        elif op == 'br':
            yes, no = (label(target) for target in instr.labels)
            self.emit(f'br i1 {args[0]}, label %{yes}, label %{no}')
        elif op == 'call':
            function = self.functions[instr.funcs[0]]
            return_type = llvm_type(function.type)
            operands = ', '.join(f'{self.types[name]} {arg}'
                                 for name, arg in zip(names, args))
            self.emit(f'{output}call {return_type} {global_name(function.name)}'
                      f'({operands})')
        elif op == 'ret':
            operand = f'{self.types[names[0]]} {args[0]}' if args else 'void'
            self.emit(f'ret {operand}')
        elif op == 'print':
            self.emit_print(names, args)
        elif op != 'nop':
            raise ValueError(f'Unsupported Bril instruction: {op}')

    def emit_print(self, names, args):
        for index, (name, arg) in enumerate(zip(names, args)):
            if index:
                self.emit('call i32 @putchar(i32 32)')
            if self.types[name] == 'i1':
                text = self.temp(f'select i1 {arg}, ptr @.true, ptr @.false')
                self.emit(f'call i32 (ptr, ...) @printf(ptr @.bool_format, ptr {text})')
            else:
                self.emit(f'call i32 (ptr, ...) @printf(ptr @.int_format, i64 {arg})')
        self.emit('call i32 @putchar(i32 10)')


def main_wrapper(function: Function) -> str:
    lines = [
        'define i32 @main(i32 %argc, ptr %argv) {',
        'entry:',
        f'  %arity_ok = icmp eq i32 %argc, {len(function.args) + 1}',
        '  br i1 %arity_ok, label %run, label %bad_args',
        'bad_args:',
        '  ret i32 1',
        'run:',
    ]
    operands = []
    for index, arg in enumerate(function.args, start=1):
        value_type = llvm_type(arg['type'])
        lines.append(f'  %slot.{index} = getelementptr ptr, ptr %argv, i64 {index}')
        lines.append(f'  %text.{index} = load ptr, ptr %slot.{index}')
        if value_type == 'i64':
            lines.append(
                f'  %arg.{index} = call i64 @strtoll(ptr %text.{index}, ptr null, i32 10)'
            )
        else:
            lines.append(f'  %cmp.{index} = call i32 @strcmp(ptr %text.{index}, ptr @.true)')
            lines.append(f'  %arg.{index} = icmp eq i32 %cmp.{index}, 0')
        operands.append(f'{value_type} %arg.{index}')
    lines.append(f'  call {llvm_type(function.type)} {global_name(function.name)}'
                 f'({", ".join(operands)})')
    lines.extend(['  ret i32 0', '}'])
    return '\n'.join(lines)


def bril_to_llvm(program: Program) -> str:
    """Translate a Bril SSA program into textual LLVM IR."""
    functions = {function.name: function for function in program.functions}
    sections = [RUNTIME]
    sections.extend(FunctionEmitter(function, functions).translate()
                    for function in program.functions)
    if 'main' in functions:
        sections.append(main_wrapper(functions['main']))
    return '\n\n'.join(sections)
