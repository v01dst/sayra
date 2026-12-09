"""Tree-walking interpreter for Sayra."""

from .lexer import Lexer
from .parser import (
    Parser, Literal, Name, ListLit, Index, Call, Unary, Binary,
    Let, Assign, ExprStmt, Print, If, While, For, FnDef, Return,
)


class SayraRuntimeError(Exception):
    def __init__(self, message, line=0):
        super().__init__(f"{message} (line {line})" if line else message)
        self.line = line


class _ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Environment:
    def __init__(self, parent=None):
        self.values = {}
        self.parent = parent

    def define(self, name, value):
        self.values[name] = value

    def get(self, name, line=0):
        env = self
        while env is not None:
            if name in env.values:
                return env.values[name]
            env = env.parent
        raise SayraRuntimeError(f"undefined variable {name!r}", line)

    def assign(self, name, value, line=0):
        env = self
        while env is not None:
            if name in env.values:
                env.values[name] = value
                return
            env = env.parent
        raise SayraRuntimeError(f"undefined variable {name!r}", line)


class SayraFunction:
    def __init__(self, decl, closure):
        self.decl = decl
        self.closure = closure

    def __repr__(self):
        return f"<fn {self.decl.name}>"


class Builtin:
    def __init__(self, name, fn):
        self.name = name
        self.fn = fn

    def __repr__(self):
        return f"<builtin {self.name}>"


def is_truthy(value):
    return not (value is None or value is False or value == 0 or value == "" or value == [])


def sayra_str(value):
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, list):
        return "[" + ", ".join(sayra_str(v) for v in value) + "]"
    return str(value)


def type_name(value):
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, (SayraFunction, Builtin)):
        return "function"
    return "null"


class Interpreter:
    def __init__(self, output=None, input_fn=None, max_iterations=1_000_000):
        self.output = output if output is not None else []
        self.input_fn = input_fn if input_fn is not None else input
        self.max_iterations = max_iterations
        self.globals = Environment()
        self._install_builtins()

    def _install_builtins(self):
        g = self.globals

        def need(args, counts, name, line):
            if len(args) not in counts:
                raise SayraRuntimeError(
                    f"{name}() takes {' or '.join(str(c) for c in counts)} argument(s), got {len(args)}", line)

        def b_len(args, line):
            need(args, (1,), "len", line)
            if not isinstance(args[0], (str, list)):
                raise SayraRuntimeError("len() expects a string or list", line)
            return len(args[0])

        def b_str(args, line):
            need(args, (1,), "str", line)
            return sayra_str(args[0])

        def b_int(args, line):
            need(args, (1,), "int", line)
            try:
                return int(float(args[0])) if isinstance(args[0], str) else int(args[0])
            except (ValueError, TypeError):
                raise SayraRuntimeError(f"int() cannot convert {args[0]!r}", line)

        def b_type(args, line):
            need(args, (1,), "type", line)
            return type_name(args[0])

        def b_push(args, line):
            need(args, (2,), "push", line)
            if not isinstance(args[0], list):
                raise SayraRuntimeError("push() expects a list as first argument", line)
            args[0].append(args[1])
            return args[0]

        def b_range(args, line):
            need(args, (1, 2), "range", line)
            for a in args:
                if not isinstance(a, int) or isinstance(a, bool):
                    raise SayraRuntimeError("range() expects integers", line)
            return list(range(*args))

        def b_input(args, line):
            need(args, (0, 1), "input", line)
            prompt = sayra_str(args[0]) if args else ""
            return self.input_fn(prompt)

        for name, fn in [("len", b_len), ("str", b_str), ("int", b_int),
                         ("type", b_type), ("push", b_push), ("range", b_range),
                         ("input", b_input)]:
            g.define(name, Builtin(name, fn))

    def run_source(self, source):
        stmts = Parser(Lexer(source).tokenize()).parse_program()
        self.execute_block(stmts, self.globals)
        return self.output

    def execute_block(self, stmts, env):
        for stmt in stmts:
            self.execute(stmt, env)

    def execute(self, stmt, env):
        if isinstance(stmt, Let):
            env.define(stmt.name, self.evaluate(stmt.expr, env))
        elif isinstance(stmt, Assign):
            env.assign(stmt.name, self.evaluate(stmt.expr, env), stmt.line)
        elif isinstance(stmt, ExprStmt):
            self.evaluate(stmt.expr, env)
        elif isinstance(stmt, Print):
            self.output.append(sayra_str(self.evaluate(stmt.expr, env)))
        elif isinstance(stmt, If):
            if is_truthy(self.evaluate(stmt.cond, env)):
                self.execute_block(stmt.then_body, Environment(env))
            elif stmt.else_body:
                self.execute_block(stmt.else_body, Environment(env))
        elif isinstance(stmt, While):
            iterations = 0
            while is_truthy(self.evaluate(stmt.cond, env)):
                iterations += 1
                if iterations > self.max_iterations:
                    raise SayraRuntimeError("while loop iteration limit exceeded", stmt.line)
                self.execute_block(stmt.body, Environment(env))
        elif isinstance(stmt, For):
            iterable = self.evaluate(stmt.iterable, env)
            if isinstance(iterable, str):
                items = list(iterable)
            elif isinstance(iterable, list):
                items = iterable
            else:
                raise SayraRuntimeError("for loop expects a list or string", stmt.line)
            for item in items:
                loop_env = Environment(env)
                loop_env.define(stmt.var, item)
                self.execute_block(stmt.body, loop_env)
        elif isinstance(stmt, FnDef):
            env.define(stmt.name, SayraFunction(stmt, env))
        elif isinstance(stmt, Return):
            value = self.evaluate(stmt.expr, env) if stmt.expr is not None else None
            raise _ReturnSignal(value)
        else:
            raise SayraRuntimeError(f"unknown statement {stmt!r}", getattr(stmt, "line", 0))

    def evaluate(self, expr, env):
        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Name):
            return env.get(expr.name, expr.line)
        if isinstance(expr, ListLit):
            return [self.evaluate(item, env) for item in expr.items]
        if isinstance(expr, Index):
            obj = self.evaluate(expr.obj, env)
            idx = self.evaluate(expr.index, env)
            return self.index(obj, idx, expr.line)
        if isinstance(expr, Unary):
            val = self.evaluate(expr.expr, env)
            if expr.op == "-":
                if not isinstance(val, (int, float)) or isinstance(val, bool):
                    raise SayraRuntimeError("unary - expects a number", expr.line)
                return -val
            return not is_truthy(val)
        if isinstance(expr, Binary):
            return self.binary(expr, env)
        if isinstance(expr, Call):
            fn = self.evaluate(expr.fn, env)
            args = [self.evaluate(a, env) for a in expr.args]
            return self.call(fn, args, expr.line)
        raise SayraRuntimeError(f"unknown expression {expr!r}", getattr(expr, "line", 0))

    def index(self, obj, idx, line):
        if isinstance(obj, (list, str)):
            if not isinstance(idx, int) or isinstance(idx, bool):
                raise SayraRuntimeError("index must be a number", line)
            try:
                return obj[idx]
            except IndexError:
                raise SayraRuntimeError("index out of range", line)
        raise SayraRuntimeError(f"cannot index a {type_name(obj)}", line)

    def binary(self, expr, env):
        op = expr.op
        if op == "&&":
            left = self.evaluate(expr.left, env)
            return self.evaluate(expr.right, env) if is_truthy(left) else left
        if op == "||":
            left = self.evaluate(expr.left, env)
            return left if is_truthy(left) else self.evaluate(expr.right, env)
        left = self.evaluate(expr.left, env)
        right = self.evaluate(expr.right, env)
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return sayra_str(left) + sayra_str(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            return self.arith(left, right, op, expr.line)
        if op in ("-", "*", "/", "%"):
            return self.arith(left, right, op, expr.line)
        if op in ("<", "<=", ">", ">="):
            if (isinstance(left, (int, float)) and isinstance(right, (int, float))
                    and not isinstance(left, bool) and not isinstance(right, bool)) \
                    or (isinstance(left, str) and isinstance(right, str)):
                return {"<": left < right, "<=": left <= right,
                        ">": left > right, ">=": left >= right}[op]
            raise SayraRuntimeError(f"cannot compare {type_name(left)} with {type_name(right)}", expr.line)
        raise SayraRuntimeError(f"unknown operator {op!r}", expr.line)

    def numbers(self, left, right, op, line):
        ok = (isinstance(left, (int, float)) and isinstance(right, (int, float))
              and not isinstance(left, bool) and not isinstance(right, bool))
        if not ok:
            raise SayraRuntimeError(
                f"operator {op} expects numbers, got {type_name(left)} and {type_name(right)}", line)
        return left

    def arith(self, left, right, op, line):
        self.numbers(left, right, op, line)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise SayraRuntimeError("division by zero", line)
            return left / right
        if right == 0:
            raise SayraRuntimeError("modulo by zero", line)
        return left % right

    def call(self, fn, args, line):
        if isinstance(fn, Builtin):
            return fn.fn(args, line)
        if isinstance(fn, SayraFunction):
            decl = fn.decl
            if len(args) != len(decl.params):
                raise SayraRuntimeError(
                    f"{decl.name}() expects {len(decl.params)} argument(s), got {len(args)}", line)
            env = Environment(fn.closure)
            for param, arg in zip(decl.params, args):
                env.define(param, arg)
            try:
                self.execute_block(decl.body, env)
            except _ReturnSignal as ret:
                return ret.value
            return None
        raise SayraRuntimeError(f"cannot call a {type_name(fn)}", line)


def run(source, output=None, input_fn=None):
    """Run Sayra source and return the list of printed lines."""
    interp = Interpreter(output=output, input_fn=input_fn)
    interp.run_source(source)
    return interp.output
