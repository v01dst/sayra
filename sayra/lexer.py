"""Lexer for the Sayra programming language (.sy files)."""

from dataclasses import dataclass


KEYWORDS = {
    "let", "print", "if", "else", "while", "fn", "return", "true", "false", "for", "in",
}

SINGLE = {
    "=", "<", ">", "+", "-", "*", "/", "%", "(", ")", "{", "}", "[", "]", ",", ";",
}
DOUBLE = {"==", "!=", "<=", ">=", "&&", "||"}


class SayraSyntaxError(Exception):
    def __init__(self, message, line, col):
        super().__init__(f"{message} (line {line}, col {col})")
        self.line = line
        self.col = col


@dataclass
class Token:
    type: str
    value: object
    line: int
    col: int

    def __repr__(self):
        return f"Token({self.type}, {self.value!r})"


class Lexer:
    def __init__(self, source):
        self.src = source
        self.i = 0
        self.line = 1
        self.col = 1

    def error(self, message):
        raise SayraSyntaxError(message, self.line, self.col)

    def peek(self, offset=0):
        j = self.i + offset
        return self.src[j] if j < len(self.src) else ""

    def advance(self):
        ch = self.peek()
        self.i += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokenize(self):
        tokens = []
        while True:
            tok = self.next_token()
            tokens.append(tok)
            if tok.type == "EOF":
                return tokens

    def next_token(self):
        while self.peek() and self.peek().isspace():
            self.advance()
        line, col = self.line, self.col
        ch = self.peek()
        if ch == "":
            return Token("EOF", None, line, col)
        if ch == "#":
            while self.peek() and self.peek() != "\n":
                self.advance()
            return self.next_token()
        if ch.isalpha() or ch == "_":
            start = self.i
            while self.peek().isalnum() or self.peek() == "_":
                self.advance()
            word = self.src[start:self.i]
            if word in KEYWORDS:
                return Token(word.upper(), word, line, col)
            return Token("IDENT", word, line, col)
        if ch.isdigit():
            start = self.i
            seen_dot = False
            while self.peek().isdigit() or (self.peek() == "." and not seen_dot):
                if self.peek() == ".":
                    seen_dot = True
                self.advance()
            text = self.src[start:self.i]
            value = float(text) if seen_dot else int(text)
            return Token("NUMBER", value, line, col)
        if ch == '"':
            return Token("STRING", self.read_string(line, col), line, col)
        two = ch + self.peek(1)
        if two in DOUBLE:
            self.advance()
            self.advance()
            return Token(two, two, line, col)
        if ch == "!":
            self.advance()
            return Token("!", "!", line, col)
        if ch in SINGLE:
            self.advance()
            return Token(ch, ch, line, col)
        self.error(f"unexpected character {ch!r}")

    def read_string(self, line, col):
        self.advance()
        out = []
        escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
        while True:
            ch = self.peek()
            if ch == "":
                raise SayraSyntaxError("unterminated string", line, col)
            if ch == '"':
                self.advance()
                return "".join(out)
            if ch == "\\":
                self.advance()
                esc = self.advance()
                out.append(escapes.get(esc, esc))
            else:
                out.append(self.advance())
