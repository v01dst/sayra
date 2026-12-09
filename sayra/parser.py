"""Recursive-descent parser for Sayra. Produces dataclass AST nodes."""

from dataclasses import dataclass, field

from .lexer import Lexer, SayraSyntaxError


@dataclass
class Literal:
    value: object
    line: int = 0


@dataclass
class Name:
    name: str
    line: int = 0


@dataclass
class ListLit:
    items: list
    line: int = 0


@dataclass
class Index:
    obj: object
    index: object
    line: int = 0


@dataclass
class Call:
    fn: object
    args: list
    line: int = 0


@dataclass
class Unary:
    op: str
    expr: object
    line: int = 0


@dataclass
class Binary:
    op: str
    left: object
    right: object
    line: int = 0


@dataclass
class Let:
    name: str
    expr: object
    line: int = 0


@dataclass
class Assign:
    name: str
    expr: object
    line: int = 0


@dataclass
class ExprStmt:
    expr: object
    line: int = 0


@dataclass
class Print:
    expr: object
    line: int = 0


@dataclass
class If:
    cond: object
    then_body: list
    else_body: list = field(default_factory=list)
    line: int = 0


@dataclass
class While:
    cond: object
    body: list
    line: int = 0


@dataclass
class For:
    var: str
    iterable: object
    body: list
    line: int = 0


@dataclass
class FnDef:
    name: str
    params: list
    body: list
    line: int = 0


@dataclass
class Return:
    expr: object = None
    line: int = 0


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    @classmethod
    def parse_source(cls, source):
        return cls(Lexer(source).tokenize()).parse_program()

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.type != "EOF":
            self.pos += 1
        return tok

    def check(self, *types):
        return self.peek().type in types

    def match(self, *types):
        if self.check(*types):
            return self.advance()
        return None

    def expect(self, type_, what=None):
        if not self.check(type_):
            tok = self.peek()
            raise SayraSyntaxError(
                f"expected {what or type_!r} but found {tok.type!r}", tok.line, tok.col)
        return self.advance()

    def skip_semis(self):
        while self.match(";"):
            pass

    def parse_program(self):
        stmts = []
        while not self.check("EOF"):
            self.skip_semis()
            if self.check("EOF"):
                break
            stmts.append(self.parse_statement())
            self.skip_semis()
        return stmts

    def parse_block(self):
        self.expect("{", "'{'")
        stmts = []
        while not self.check("}"):
            if self.check("EOF"):
                tok = self.peek()
                raise SayraSyntaxError("unterminated block", tok.line, tok.col)
            self.skip_semis()
            if self.check("}"):
                break
            stmts.append(self.parse_statement())
            self.skip_semis()
        self.expect("}")
        return stmts

    def parse_statement(self):
        tok = self.peek()
        if tok.type == "LET":
            self.advance()
            name = self.expect("IDENT", "a variable name").value
            self.expect("=", "'='")
            return Let(name, self.parse_expression(), tok.line)
        if tok.type == "PRINT":
            self.advance()
            return Print(self.parse_expression(), tok.line)
        if tok.type == "IF":
            self.advance()
            cond = self.parse_expression()
            then_body = self.parse_block()
            else_body = []
            if self.match("ELSE"):
                else_body = self.parse_block()
            return If(cond, then_body, else_body, tok.line)
        if tok.type == "WHILE":
            self.advance()
            cond = self.parse_expression()
            return While(cond, self.parse_block(), tok.line)
        if tok.type == "FOR":
            self.advance()
            var = self.expect("IDENT", "a loop variable").value
            self.expect("IN", "'in'")
            iterable = self.parse_expression()
            return For(var, iterable, self.parse_block(), tok.line)
        if tok.type == "FN":
            self.advance()
            name = self.expect("IDENT", "a function name").value
            self.expect("(", "'('")
            params = []
            if not self.check(")"):
                while True:
                    params.append(self.expect("IDENT", "a parameter name").value)
                    if not self.match(","):
                        break
            self.expect(")")
            return FnDef(name, params, self.parse_block(), tok.line)
        if tok.type == "RETURN":
            self.advance()
            if self.check(";", "}", "EOF"):
                return Return(None, tok.line)
            return Return(self.parse_expression(), tok.line)
        expr = self.parse_expression()
        if self.match("="):
            if not isinstance(expr, Name):
                raise SayraSyntaxError("can only assign to a name", tok.line, tok.col)
            return Assign(expr.name, self.parse_expression(), tok.line)
        return ExprStmt(expr, tok.line)

    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check("||"):
            op = self.advance()
            left = Binary("||", left, self.parse_and(), op.line)
        return left

    def parse_and(self):
        left = self.parse_equality()
        while self.check("&&"):
            op = self.advance()
            left = Binary("&&", left, self.parse_equality(), op.line)
        return left

    def parse_equality(self):
        left = self.parse_comparison()
        while self.check("==", "!="):
            op = self.advance()
            left = Binary(op.type, left, self.parse_comparison(), op.line)
        return left

    def parse_comparison(self):
        left = self.parse_term()
        while self.check("<", "<=", ">", ">="):
            op = self.advance()
            left = Binary(op.type, left, self.parse_term(), op.line)
        return left

    def parse_term(self):
        left = self.parse_factor()
        while self.check("+", "-"):
            op = self.advance()
            left = Binary(op.type, left, self.parse_factor(), op.line)
        return left

    def parse_factor(self):
        left = self.parse_unary()
        while self.check("*", "/", "%"):
            op = self.advance()
            left = Binary(op.type, left, self.parse_unary(), op.line)
        return left

    def parse_unary(self):
        if self.check("-", "!"):
            op = self.advance()
            return Unary(op.type, self.parse_unary(), op.line)
        return self.parse_postfix()

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            if self.check("["):
                tok = self.advance()
                index = self.parse_expression()
                self.expect("]", "']'")
                expr = Index(expr, index, tok.line)
            elif self.check("("):
                tok = self.advance()
                args = []
                if not self.check(")"):
                    while True:
                        args.append(self.parse_expression())
                        if not self.match(","):
                            break
                self.expect(")")
                expr = Call(expr, args, tok.line)
            else:
                return expr

    def parse_primary(self):
        tok = self.peek()
        if tok.type == "NUMBER":
            self.advance()
            return Literal(tok.value, tok.line)
        if tok.type == "STRING":
            self.advance()
            return Literal(tok.value, tok.line)
        if tok.type == "TRUE":
            self.advance()
            return Literal(True, tok.line)
        if tok.type == "FALSE":
            self.advance()
            return Literal(False, tok.line)
        if tok.type == "IDENT":
            self.advance()
            return Name(tok.value, tok.line)
        if tok.type == "(":
            self.advance()
            expr = self.parse_expression()
            self.expect(")", "')'")
            return expr
        if tok.type == "[":
            self.advance()
            items = []
            if not self.check("]"):
                while True:
                    items.append(self.parse_expression())
                    if not self.match(","):
                        break
            self.expect("]")
            return ListLit(items, tok.line)
        raise SayraSyntaxError(f"unexpected token {tok.type!r}", tok.line, tok.col)
