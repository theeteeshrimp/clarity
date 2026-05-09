#!/usr/bin/env python3
"""
Clarity Programming Language — Interpreter
Version 0.1

A language designed to be easy for LLMs to parse and generate,
while remaining readable for humans.
"""

from __future__ import annotations
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Optional
from enum import Enum, auto

# ============================================================
# TOKENS
# ============================================================

class TokenType(Enum):
    # Literals
    INT_LIT = auto()
    FLOAT_LIT = auto()
    STRING_LIT = auto()
    BOOL_LIT = auto()
    NIL_LIT = auto()
    IDENT = auto()

    # Keywords
    FN = auto()
    LET = auto()
    MUT = auto()
    IF = auto()
    ELSE = auto()
    ELSE_IF = auto()
    MATCH = auto()
    CASE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    RETURN = auto()
    STRUCT = auto()
    TRAIT = auto()
    IMPL = auto()
    FOR_KW = auto()      # 'for' keyword (disambiguated from FOR token)
    ENUM = auto()
    IMPORT = auto()
    EXPORT = auto()
    MODULE = auto()
    TRUE = auto()
    FALSE = auto()
    SOME = auto()
    NONE_KW = auto()     # 'None' keyword
    OK = auto()
    ERR = auto()
    END = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    AS = auto()
    SELF = auto()
    SPAWN = auto()
    AWAIT = auto()
    CHANNEL = auto()
    TYPE_OF = auto()

    # Operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    STAR_STAR = auto()
    EQ = auto()
    NOT_EQ = auto()
    LT = auto()
    GT = auto()
    LTE = auto()
    GTE = auto()
    ASSIGN = auto()
    PIPE = auto()       # |>
    QUESTION = auto()   # ?
    DOT = auto()
    COMMA = auto()
    COLON = auto()
    SEMICOLON = auto()
    ARROW = auto()      # ->
    FAT_ARROW = auto()  # =>
    DOUBLE_PLUS = auto() # ++
    PIPE_CHAR = auto()  # |
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    DOT_DOT = auto()    # ..

    # Special
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()
    COMMENT = auto()


KEYWORDS = {
    'fn': TokenType.FN,
    'let': TokenType.LET,
    'mut': TokenType.MUT,
    'if': TokenType.IF,
    'else': TokenType.ELSE,
    'else if': TokenType.ELSE_IF,
    'match': TokenType.MATCH,
    'case': TokenType.CASE,
    'while': TokenType.WHILE,
    'for': TokenType.FOR,
    'in': TokenType.IN,
    'return': TokenType.RETURN,
    'struct': TokenType.STRUCT,
    'trait': TokenType.TRAIT,
    'impl': TokenType.IMPL,
    'enum': TokenType.ENUM,
    'import': TokenType.IMPORT,
    'export': TokenType.EXPORT,
    'module': TokenType.MODULE,
    'true': TokenType.TRUE,
    'false': TokenType.FALSE,
    'Some': TokenType.SOME,
    'None': TokenType.NONE_KW,
    'Ok': TokenType.OK,
    'Err': TokenType.ERR,
    'end': TokenType.END,
    'and': TokenType.AND,
    'or': TokenType.OR,
    'not': TokenType.NOT,
    'as': TokenType.AS,
    'self': TokenType.SELF,
    'spawn': TokenType.SPAWN,
    'await': TokenType.AWAIT,
    'channel': TokenType.CHANNEL,
    'type_of': TokenType.TYPE_OF,
}


@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    col: int

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, {self.line}:{self.col})"


# ============================================================
# LEXER
# ============================================================

class LexerError(Exception):
    def __init__(self, message, line, col):
        super().__init__(f"Lexer error at {line}:{col}: {message}")
        self.line = line
        self.col = col


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: list[Token] = []
        self.indent_stack = [0]

    def peek(self, offset=0) -> str:
        pos = self.pos + offset
        if pos >= len(self.source):
            return '\0'
        return self.source[pos]

    def advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def match(self, expected: str) -> bool:
        if self.peek() == expected:
            self.advance()
            return True
        return False

    def skip_whitespace(self):
        while self.pos < len(self.source) and self.source[self.pos] in (' ', '\t', '\r'):
            self.advance()

    def read_string(self) -> str:
        quote = self.advance()  # consume opening quote
        result = []
        while self.pos < len(self.source) and self.peek() != quote:
            if self.peek() == '\\':
                self.advance()
                ch = self.advance()
                escape_map = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', "'": "'", '\\': '\\', '{': '{', '}': '}'}
                result.append(escape_map.get(ch, ch))
            elif self.peek() == '{':
                # String interpolation — we handle at a higher level
                # For now, just include the brace
                result.append(self.advance())
            else:
                result.append(self.advance())
        if self.pos >= len(self.source):
            raise LexerError("Unterminated string", self.line, self.col)
        self.advance()  # consume closing quote
        return ''.join(result)

    def read_number(self) -> Token:
        start_line, start_col = self.line, self.col
        num_str = []
        is_float = False
        while self.pos < len(self.source) and (self.source[self.pos].isdigit() or self.source[self.pos] == '.'):
            if self.source[self.pos] == '.':
                if is_float:
                    break
                # Check if this is a range operator '..'
                if self.pos + 1 < len(self.source) and self.source[self.pos + 1] == '.':
                    break
                is_float = True
            num_str.append(self.advance())
        val = ''.join(num_str)
        if is_float:
            return Token(TokenType.FLOAT_LIT, float(val), start_line, start_col)
        else:
            return Token(TokenType.INT_LIT, int(val), start_line, start_col)

    def read_identifier(self) -> str:
        result = []
        while self.pos < len(self.source) and (self.source[self.pos].isalnum() or self.source[self.pos] == '_'):
            result.append(self.advance())
        return ''.join(result)

    def handle_indentation(self):
        """Handle indentation-based block structure."""
        # Count spaces/tabs at start of line
        indent = 0
        while self.pos < len(self.source) and self.source[self.pos] in (' ', '\t'):
            indent += 1
            self.advance()

        # Skip empty lines and comment-only lines
        if self.pos < len(self.source) and self.source[self.pos] in ('\n', '#', '\0'):
            return

        current_indent = self.indent_stack[-1]

        if indent > current_indent:
            self.indent_stack.append(indent)
            self.tokens.append(Token(TokenType.INDENT, indent, self.line, self.col))
        elif indent < current_indent:
            while self.indent_stack[-1] > indent:
                self.indent_stack.pop()
                self.tokens.append(Token(TokenType.DEDENT, indent, self.line, self.col))
            if self.indent_stack[-1] != indent:
                raise LexerError(f"Inconsistent indentation at {self.line}:{self.col}", self.line, self.col)

    def tokenize(self) -> list[Token]:
        # Handle indentation on first line
        self.handle_indentation()

        while self.pos < len(self.source):
            ch = self.peek()
            start_line, start_col = self.line, self.col

            # Whitespace (non-newline)
            if ch in (' ', '\t', '\r'):
                self.skip_whitespace()
                continue

            # Newline
            if ch == '\n':
                self.advance()
                self.tokens.append(Token(TokenType.NEWLINE, '\\n', start_line, start_col))
                # Handle indentation after newline
                self.handle_indentation()
                continue

            # Comments
            if ch == '#':
                while self.pos < len(self.source) and self.peek() != '\n':
                    self.advance()
                continue

            # Strings
            if ch in ('"', "'"):
                self.tokens.append(Token(TokenType.STRING_LIT, self.read_string(), start_line, start_col))
                continue

            # Numbers
            if ch.isdigit():
                self.tokens.append(self.read_number())
                continue

            # Identifiers and keywords
            if ch.isalpha() or ch == '_':
                ident = self.read_identifier()
                # Check for 'else if' special case
                if ident == 'else' and self.peek() == ' ' and self.source[self.pos:self.pos+2] == 'if':
                    self.advance()  # space
                    self.advance()  # i
                    self.advance()  # f
                    self.tokens.append(Token(TokenType.ELSE_IF, 'else if', start_line, start_col))
                    continue
                token_type = KEYWORDS.get(ident, TokenType.IDENT)
                value = {'true': True, 'false': False}.get(ident, ident)
                self.tokens.append(Token(token_type, value, start_line, start_col))
                continue

            # Two-character operators
            two_char = self.source[self.pos:self.pos+2]
            two_char_map = {
                '**': TokenType.STAR_STAR,
                '==': TokenType.EQ,
                '!=': TokenType.NOT_EQ,
                '<=': TokenType.LTE,
                '>=': TokenType.GTE,
                '->': TokenType.ARROW,
                '=>': TokenType.FAT_ARROW,
                '++': TokenType.DOUBLE_PLUS,
                '..': TokenType.DOT_DOT,
                '|>': TokenType.PIPE,
            }
            if two_char in two_char_map:
                self.advance()
                self.advance()
                self.tokens.append(Token(two_char_map[two_char], two_char, start_line, start_col))
                continue

            # Single-character operators
            single_char_map = {
                '+': TokenType.PLUS,
                '-': TokenType.MINUS,
                '*': TokenType.STAR,
                '/': TokenType.SLASH,
                '%': TokenType.PERCENT,
                '=': TokenType.ASSIGN,
                '<': TokenType.LT,
                '>': TokenType.GT,
                '?': TokenType.QUESTION,
                '.': TokenType.DOT,
                ',': TokenType.COMMA,
                ':': TokenType.COLON,
                ';': TokenType.SEMICOLON,
                '|': TokenType.PIPE_CHAR,
                '(': TokenType.LPAREN,
                ')': TokenType.RPAREN,
                '[': TokenType.LBRACKET,
                ']': TokenType.RBRACKET,
                '{': TokenType.LBRACE,
                '}': TokenType.RBRACE,
            }
            if ch in single_char_map:
                self.advance()
                self.tokens.append(Token(single_char_map[ch], ch, start_line, start_col))
                continue

            raise LexerError(f"Unexpected character: {ch!r}", start_line, start_col)

        # Add final dedents
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, 0, self.line, self.col))

        self.tokens.append(Token(TokenType.EOF, None, self.line, self.col))
        return self.tokens


# ============================================================
# AST NODES
# ============================================================

@dataclass
class IntLiteral:
    value: int
    line: int = 0

@dataclass
class FloatLiteral:
    value: float
    line: int = 0

@dataclass
class StringLiteral:
    value: str
    line: int = 0

@dataclass
class BoolLiteral:
    value: bool
    line: int = 0

@dataclass
class NilLiteral:
    line: int = 0

@dataclass
class Identifier:
    name: str
    line: int = 0

@dataclass
class BinaryOp:
    op: str
    left: Any
    right: Any
    line: int = 0

@dataclass
class UnaryOp:
    op: str
    operand: Any
    line: int = 0

@dataclass
class LetDecl:
    name: str
    type_annotation: Optional[str]
    value: Any
    is_mutable: bool
    line: int = 0

@dataclass
class Assignment:
    name: str
    value: Any
    line: int = 0

@dataclass
class FnDecl:
    name: str
    params: list[tuple[str, Optional[str]]]
    return_type: Optional[str]
    body: list[Any]
    is_exported: bool = False
    line: int = 0

@dataclass
class FnCall:
    func: Any
    args: list[Any]
    line: int = 0

@dataclass
class Return:
    value: Any
    line: int = 0

@dataclass
class IfExpr:
    condition: Any
    then_body: list[Any]
    else_ifs: list[tuple[Any, list[Any]]]
    else_body: Optional[list[Any]]
    line: int = 0

@dataclass
class MatchExpr:
    value: Any
    cases: list[tuple[Any, Any]]  # (pattern, body)
    line: int = 0

@dataclass
class WhileLoop:
    condition: Any
    body: list[Any]
    line: int = 0

@dataclass
class ForLoop:
    var_name: str
    iterable: Any
    body: list[Any]
    line: int = 0

@dataclass
class StructDecl:
    name: str
    fields: list[tuple[str, str]]
    line: int = 0

@dataclass
class StructLiteral:
    name: str
    fields: dict[str, Any]
    line: int = 0

@dataclass
class FieldAccess:
    obj: Any
    field: str
    line: int = 0

@dataclass
class EnumDecl:
    name: str
    variants: list[tuple[str, Optional[list[tuple[str, str]]]]]
    line: int = 0

@dataclass
class EnumVariant:
    enum_name: str
    variant_name: str
    fields: dict[str, Any]
    line: int = 0

@dataclass
class ListLiteral:
    elements: list[Any]
    line: int = 0

@dataclass
class MapLiteral:
    pairs: list[tuple[Any, Any]]
    line: int = 0

@dataclass
class IndexAccess:
    obj: Any
    index: Any
    line: int = 0

@dataclass
class PipeExpr:
    value: Any
    func: Any
    line: int = 0

@dataclass
class QuestionMarkExpr:
    value: Any
    line: int = 0

@dataclass
class Program:
    statements: list[Any]


# ============================================================
# PARSER
# ============================================================

class ParseError(Exception):
    def __init__(self, message, token=None):
        if token:
            super().__init__(f"Parse error at {token.line}:{token.col}: {message}")
        else:
            super().__init__(f"Parse error: {message}")


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0) -> Token:
        pos = self.pos + offset
        if pos >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[pos]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, token_type: TokenType) -> Token:
        tok = self.peek()
        if tok.type != token_type:
            raise ParseError(f"Expected {token_type}, got {tok.type} ({tok.value!r})", tok)
        return self.advance()

    def match(self, *token_types) -> Optional[Token]:
        if self.peek().type in token_types:
            return self.advance()
        return None

    def skip_newlines(self):
        while self.peek().type == TokenType.NEWLINE:
            self.advance()

    def at(self, *token_types) -> bool:
        return self.peek().type in token_types

    # ---- Entry ----

    def parse(self) -> Program:
        stmts = []
        self.skip_newlines()
        while self.peek().type != TokenType.EOF:
            stmt = self.parse_statement()
            if stmt:
                stmts.append(stmt)
            self.skip_newlines()
        return Program(stmts)

    def parse_statement(self) -> Any:
        tok = self.peek()

        if tok.type == TokenType.LET:
            return self.parse_let()
        elif tok.type == TokenType.FN:
            return self.parse_fn()
        elif tok.type == TokenType.IF:
            return self.parse_if()
        elif tok.type == TokenType.MATCH:
            return self.parse_match()
        elif tok.type == TokenType.WHILE:
            return self.parse_while()
        elif tok.type == TokenType.FOR:
            return self.parse_for()
        elif tok.type == TokenType.RETURN:
            return self.parse_return()
        elif tok.type == TokenType.STRUCT:
            return self.parse_struct()
        elif tok.type == TokenType.ENUM:
            return self.parse_enum()
        elif tok.type == TokenType.IMPORT:
            return self.parse_import()
        elif tok.type == TokenType.IDENT:
            # Could be assignment or expression statement
            return self.parse_ident_statement()
        else:
            return self.parse_expression()

    def parse_let(self) -> LetDecl:
        tok = self.expect(TokenType.LET)
        name_tok = self.expect(TokenType.IDENT)
        name = name_tok.value

        type_annotation = None
        if self.match(TokenType.COLON):
            type_tok = self.advance()
            type_annotation = type_tok.value

        self.expect(TokenType.ASSIGN)
        value = self.parse_expression()
        return LetDecl(name, type_annotation, value, False, tok.line)

    def parse_fn(self) -> FnDecl:
        tok = self.expect(TokenType.FN)
        name_tok = self.expect(TokenType.IDENT)
        name = name_tok.value

        self.expect(TokenType.LPAREN)
        params = self.parse_params()
        self.expect(TokenType.RPAREN)

        return_type = None
        if self.match(TokenType.ARROW):
            return_type = self.parse_type()

        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        body = []
        while not self.at(TokenType.END, TokenType.DEDENT, TokenType.EOF):
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
            self.skip_newlines()

        self.match(TokenType.DEDENT)
        self.match(TokenType.END)

        return FnDecl(name, params, return_type, body, line=tok.line)

    def parse_params(self) -> list:
        params = []
        if self.peek().type == TokenType.RPAREN:
            return params
        while True:
            name = self.expect(TokenType.IDENT).value
            type_annotation = None
            if self.match(TokenType.COLON):
                type_annotation = self.parse_type()
            params.append((name, type_annotation))
            if not self.match(TokenType.COMMA):
                break
        return params

    def parse_type(self) -> str:
        """Parse a type expression."""
        tok = self.peek()
        if tok.type == TokenType.IDENT:
            self.advance()
            type_name = tok.value
            # Check for generic params
            if self.match(TokenType.LT):
                generics = [self.parse_type()]
                while self.match(TokenType.COMMA):
                    generics.append(self.parse_type())
                self.expect(TokenType.GT)
                type_name += "<" + ", ".join(generics) + ">"
            return type_name
        elif tok.type == TokenType.LPAREN:
            self.advance()
            types = [self.parse_type()]
            while self.match(TokenType.COMMA):
                types.append(self.parse_type())
            self.expect(TokenType.RPAREN)
            if self.match(TokenType.ARROW):
                ret = self.parse_type()
                return "(" + ", ".join(types) + ") -> " + ret
            return "(" + ", ".join(types) + ")"
        else:
            raise ParseError(f"Expected type, got {tok.type}", tok)

    def parse_if(self) -> IfExpr:
        tok = self.expect(TokenType.IF)
        condition = self.parse_expression()
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        then_body = []
        while not self.at(TokenType.ELSE_IF, TokenType.ELSE, TokenType.END, TokenType.DEDENT, TokenType.EOF):
            stmt = self.parse_statement()
            if stmt:
                then_body.append(stmt)
            self.skip_newlines()

        else_ifs = []
        while self.at(TokenType.ELSE_IF):
            self.advance()
            elif_cond = self.parse_expression()
            self.expect(TokenType.COLON)
            self.skip_newlines()
            # Handle potential indent
            if self.at(TokenType.INDENT):
                self.advance()
            self.skip_newlines()
            elif_body = []
            while not self.at(TokenType.ELSE_IF, TokenType.ELSE, TokenType.END, TokenType.DEDENT, TokenType.EOF):
                stmt = self.parse_statement()
                if stmt:
                    elif_body.append(stmt)
                self.skip_newlines()
            else_ifs.append((elif_cond, elif_body))

        else_body = None
        if self.match(TokenType.ELSE):
            self.expect(TokenType.COLON)
            self.skip_newlines()
            if self.at(TokenType.INDENT):
                self.advance()
            self.skip_newlines()
            else_body = []
            while not self.at(TokenType.END, TokenType.DEDENT, TokenType.EOF):
                stmt = self.parse_statement()
                if stmt:
                    else_body.append(stmt)
                self.skip_newlines()

        self.match(TokenType.DEDENT)
        self.match(TokenType.END)

        return IfExpr(condition, then_body, else_ifs, else_body, tok.line)

    def parse_match(self) -> MatchExpr:
        tok = self.expect(TokenType.MATCH)
        value = self.parse_expression()
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        cases = []
        while self.at(TokenType.CASE):
            self.advance()
            pattern = self.parse_pattern()
            self.expect(TokenType.COLON)
            self.skip_newlines()
            if self.at(TokenType.INDENT):
                self.advance()
            self.skip_newlines()
            body = self.parse_expression()
            if self.at(TokenType.DEDENT):
                self.advance()
            self.skip_newlines()
            cases.append((pattern, body))

        self.skip_newlines()
        self.match(TokenType.END)
        self.skip_newlines()
        self.match(TokenType.DEDENT)

        return MatchExpr(value, cases, tok.line)

    def parse_pattern(self) -> Any:
        """Parse a match pattern."""
        if self.at(TokenType.SOME):
            self.advance()
            self.expect(TokenType.LPAREN)
            inner = self.expect(TokenType.IDENT).value
            self.expect(TokenType.RPAREN)
            return ('Some', inner)
        elif self.at(TokenType.NONE_KW):
            self.advance()
            return ('None',)
        elif self.at(TokenType.OK):
            self.advance()
            self.expect(TokenType.LPAREN)
            inner = self.expect(TokenType.IDENT).value
            self.expect(TokenType.RPAREN)
            return ('Ok', inner)
        elif self.at(TokenType.ERR):
            self.advance()
            self.expect(TokenType.LPAREN)
            inner = self.expect(TokenType.IDENT).value
            self.expect(TokenType.RPAREN)
            return ('Err', inner)
        elif self.at(TokenType.IDENT):
            name = self.advance().value
            if self.match(TokenType.LBRACE):
                # Struct-like pattern: Circle { radius }
                fields = []
                while not self.at(TokenType.RBRACE):
                    field_name = self.expect(TokenType.IDENT).value
                    fields.append(field_name)
                    self.match(TokenType.COMMA)
                self.expect(TokenType.RBRACE)
                return ('Variant', name, fields)
            elif self.match(TokenType.IF):
                # Guard: case n if n < 10:
                guard = self.parse_expression()
                return ('Guard', name, guard)
            elif self.at(TokenType.LBRACE):
                # Enum variant pattern: Circle { radius }
                self.advance()
                fields = []
                while not self.at(TokenType.RBRACE):
                    field_name = self.expect(TokenType.IDENT).value
                    fields.append(field_name)
                    self.match(TokenType.COMMA)
                self.expect(TokenType.RBRACE)
                return ('Variant', name, fields)
            else:
                return ('Binding', name)
        elif self.at(TokenType.INT_LIT):
            val = self.advance().value
            return ('Literal', val)
        else:
            raise ParseError(f"Unexpected pattern: {self.peek().type}", self.peek())

    def parse_match_expr(self) -> MatchExpr:
        """Parse match as an expression (can be used inside return, let, etc.)."""
        tok = self.expect(TokenType.MATCH)
        value = self.parse_expression()
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        cases = []
        while self.at(TokenType.CASE):
            self.advance()
            pattern = self.parse_pattern()
            self.expect(TokenType.COLON)
            self.skip_newlines()
            if self.at(TokenType.INDENT):
                self.advance()
            self.skip_newlines()
            body = self.parse_expression()
            if self.at(TokenType.DEDENT):
                self.advance()
            self.skip_newlines()
            cases.append((pattern, body))

        self.skip_newlines()
        self.match(TokenType.END)
        self.skip_newlines()
        self.match(TokenType.DEDENT)

        return MatchExpr(value, cases, tok.line)

    def parse_while(self) -> WhileLoop:
        tok = self.expect(TokenType.WHILE)
        condition = self.parse_expression()
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        body = []
        while not self.at(TokenType.END, TokenType.DEDENT, TokenType.EOF):
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
            self.skip_newlines()

        self.match(TokenType.DEDENT)
        self.match(TokenType.END)

        return WhileLoop(condition, body, tok.line)

    def parse_for(self) -> ForLoop:
        tok = self.expect(TokenType.FOR)
        var_name = self.expect(TokenType.IDENT).value
        self.expect(TokenType.IN)
        start = self.parse_expression()
        # Handle range operator: for i in 0..10:
        if self.match(TokenType.DOT_DOT):
            end = self.parse_expression()
            iterable = FnCall(Identifier('range', tok.line), [start, end], tok.line)
        else:
            iterable = start
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        body = []
        while not self.at(TokenType.END, TokenType.DEDENT, TokenType.EOF):
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
            self.skip_newlines()

        self.match(TokenType.DEDENT)
        self.match(TokenType.END)

        return ForLoop(var_name, iterable, body, tok.line)

    def parse_return(self) -> Return:
        tok = self.expect(TokenType.RETURN)
        value = self.parse_expression()
        return Return(value, tok.line)

    def parse_struct(self) -> StructDecl:
        tok = self.expect(TokenType.STRUCT)
        name = self.expect(TokenType.IDENT).value
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        fields = []
        while not self.at(TokenType.END, TokenType.DEDENT, TokenType.EOF):
            field_name = self.expect(TokenType.IDENT).value
            self.expect(TokenType.COLON)
            field_type = self.parse_type()
            fields.append((field_name, field_type))
            self.skip_newlines()

        self.match(TokenType.DEDENT)
        self.match(TokenType.END)

        return StructDecl(name, fields, tok.line)

    def parse_enum(self) -> EnumDecl:
        tok = self.expect(TokenType.ENUM)
        name = self.expect(TokenType.IDENT).value
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        self.skip_newlines()

        variants = []
        while not self.at(TokenType.END, TokenType.DEDENT, TokenType.EOF):
            variant_name = self.expect(TokenType.IDENT).value
            fields = None
            if self.match(TokenType.LBRACE):
                fields = []
                while not self.at(TokenType.RBRACE):
                    fn = self.expect(TokenType.IDENT).value
                    self.expect(TokenType.COLON)
                    ft = self.parse_type()
                    fields.append((fn, ft))
                    self.match(TokenType.COMMA)
                self.expect(TokenType.RBRACE)
            variants.append((variant_name, fields))
            self.skip_newlines()

        self.match(TokenType.DEDENT)
        self.match(TokenType.END)

        return EnumDecl(name, variants, tok.line)

    def parse_import(self):
        self.expect(TokenType.IMPORT)
        module = self.expect(TokenType.IDENT).value
        return ('import', module)

    def parse_ident_statement(self):
        """Handle statements that start with an identifier (assignment or expression)."""
        name = self.expect(TokenType.IDENT).value
        if self.match(TokenType.ASSIGN):
            value = self.parse_expression()
            return Assignment(name, value, 0)
        else:
            # It's a function call or other expression starting with ident
            expr = Identifier(name)
            # Check for call
            if self.at(TokenType.LPAREN):
                expr = self.parse_call_tail(expr)
            # Check for field access
            while self.at(TokenType.DOT):
                self.advance()
                field = self.expect(TokenType.IDENT).value
                expr = FieldAccess(expr, field, 0)
                if self.at(TokenType.LPAREN):
                    expr = self.parse_call_tail(expr)
            return expr

    # ---- Expressions ----

    def parse_expression(self) -> Any:
        return self.parse_pipe()

    def parse_pipe(self) -> Any:
        left = self.parse_or()
        while self.match(TokenType.PIPE):
            right = self.parse_or()
            if isinstance(right, FnCall):
                right.args.insert(0, left)
                left = right
            else:
                left = PipeExpr(left, right, 0)
        return left

    def parse_or(self) -> Any:
        left = self.parse_and()
        while self.match(TokenType.OR):
            right = self.parse_and()
            left = BinaryOp('or', left, right, 0)
        return left

    def parse_and(self) -> Any:
        left = self.parse_comparison()
        while self.match(TokenType.AND):
            right = self.parse_comparison()
            left = BinaryOp('and', left, right, 0)
        return left

    def parse_comparison(self) -> Any:
        left = self.parse_addition()
        comp_ops = {
            TokenType.EQ: '==', TokenType.NOT_EQ: '!=',
            TokenType.LT: '<', TokenType.GT: '>',
            TokenType.LTE: '<=', TokenType.GTE: '>=',
        }
        while self.peek().type in comp_ops:
            op = comp_ops[self.advance().type]
            right = self.parse_addition()
            left = BinaryOp(op, left, right, 0)
        return left

    def parse_addition(self) -> Any:
        left = self.parse_multiplication()
        while self.at(TokenType.PLUS, TokenType.DOUBLE_PLUS, TokenType.MINUS):
            tok = self.advance()
            op = '++' if tok.type == TokenType.DOUBLE_PLUS else tok.value
            right = self.parse_multiplication()
            left = BinaryOp(op, left, right, 0)
        return left

    def parse_multiplication(self) -> Any:
        left = self.parse_power()
        while self.at(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self.advance().value
            right = self.parse_power()
            left = BinaryOp(op, left, right, 0)
        return left

    def parse_power(self) -> Any:
        base = self.parse_unary()
        if self.match(TokenType.STAR_STAR):
            exp = self.parse_power()  # right-associative
            return BinaryOp('**', base, exp, 0)
        return base

    def parse_unary(self) -> Any:
        if self.match(TokenType.MINUS):
            return UnaryOp('-', self.parse_unary(), 0)
        if self.match(TokenType.NOT):
            return UnaryOp('not', self.parse_unary(), 0)
        return self.parse_postfix()

    def parse_postfix(self) -> Any:
        expr = self.parse_primary()
        while True:
            if self.at(TokenType.QUESTION):
                self.advance()
                expr = QuestionMarkExpr(expr, 0)
            elif self.at(TokenType.DOT):
                self.advance()
                field = self.expect(TokenType.IDENT).value
                # Check for enum variant construction: EnumName.VariantName { fields }
                if self.at(TokenType.LBRACE):
                    self.advance()
                    fields = {}
                    while not self.at(TokenType.RBRACE):
                        fname = self.expect(TokenType.IDENT).value
                        self.expect(TokenType.COLON)
                        fval = self.parse_expression()
                        fields[fname] = fval
                        self.match(TokenType.COMMA)
                    self.expect(TokenType.RBRACE)
                    # Get the enum name from the expression
                    enum_name = ''
                    if isinstance(expr, Identifier):
                        enum_name = expr.name
                    expr = EnumVariant(enum_name, field, fields, 0)
                else:
                    expr = FieldAccess(expr, field, 0)
            elif self.at(TokenType.LBRACKET):
                self.advance()
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET)
                expr = IndexAccess(expr, index, 0)
            elif self.at(TokenType.LPAREN):
                expr = self.parse_call_tail(expr)
            else:
                break
        return expr

    def parse_call_tail(self, func) -> FnCall:
        self.expect(TokenType.LPAREN)
        args = []
        if not self.at(TokenType.RPAREN):
            args.append(self.parse_expression())
            while self.match(TokenType.COMMA):
                args.append(self.parse_expression())
        self.expect(TokenType.RPAREN)
        return FnCall(func, args, 0)

    def parse_primary(self) -> Any:
        tok = self.peek()

        if tok.type == TokenType.INT_LIT:
            self.advance()
            return IntLiteral(tok.value, tok.line)

        if tok.type == TokenType.FLOAT_LIT:
            self.advance()
            return FloatLiteral(tok.value, tok.line)

        if tok.type == TokenType.STRING_LIT:
            self.advance()
            return StringLiteral(tok.value, tok.line)

        if tok.type == TokenType.TRUE:
            self.advance()
            return BoolLiteral(True, tok.line)

        if tok.type == TokenType.FALSE:
            self.advance()
            return BoolLiteral(False, tok.line)

        if tok.type == TokenType.NIL_LIT or tok.type == TokenType.NONE_KW:
            self.advance()
            return NilLiteral(tok.line)

        if tok.type == TokenType.IDENT:
            self.advance()
            return Identifier(tok.value, tok.line)

        if tok.type == TokenType.MATCH:
            return self.parse_match_expr()

        if tok.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return expr

        if tok.type == TokenType.LBRACKET:
            return self.parse_list()

        if tok.type == TokenType.LBRACE:
            return self.parse_map_or_struct_literal()

        if tok.type == TokenType.SOME:
            self.advance()
            self.expect(TokenType.LPAREN)
            inner = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return FnCall(Identifier('Some'), [inner], tok.line)

        if tok.type == TokenType.OK:
            self.advance()
            self.expect(TokenType.LPAREN)
            inner = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return FnCall(Identifier('Ok'), [inner], tok.line)

        if tok.type == TokenType.ERR:
            self.advance()
            self.expect(TokenType.LPAREN)
            inner = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return FnCall(Identifier('Err'), [inner], tok.line)

        raise ParseError(f"Unexpected token: {tok.type} ({tok.value!r})", tok)

    def parse_list(self) -> ListLiteral:
        tok = self.expect(TokenType.LBRACKET)
        elements = []
        if not self.at(TokenType.RBRACKET):
            elements.append(self.parse_expression())
            while self.match(TokenType.COMMA):
                elements.append(self.parse_expression())
        self.expect(TokenType.RBRACKET)
        return ListLiteral(elements, tok.line)

    def parse_map_or_struct_literal(self):
        self.expect(TokenType.LBRACE)
        # Peek to determine if this is a map or struct literal
        # Map: { "key" => value }
        # Struct: { field: value }
        # For now, treat as map if we see =>, else struct-like
        # Simple heuristic: if first token is string and second is =>, it's a map
        if self.peek().type in (TokenType.STRING_LIT, TokenType.INT_LIT):
            first = self.advance()
            if self.at(TokenType.FAT_ARROW):
                self.advance()
                val = self.parse_expression()
                pairs = [(first.value, val)]
                while self.match(TokenType.COMMA):
                    key = self.advance()
                    self.expect(TokenType.FAT_ARROW)
                    val = self.parse_expression()
                    pairs.append((key.value, val))
                self.expect(TokenType.RBRACE)
                return MapLiteral(pairs, 0)
            # Not a map, put it back conceptually — this is a simplification
            # For now, just handle map case
        # Default: treat remaining as map-like or empty
        self.expect(TokenType.RBRACE)
        return MapLiteral([], 0)


# ============================================================
# VALUES (Runtime)
# ============================================================

@dataclass
class CLValue:
    """Base class for Clarity runtime values."""
    pass

@dataclass
class CLInt(CLValue):
    value: int

@dataclass
class CLFloat(CLValue):
    value: float

@dataclass
class CLString(CLValue):
    value: str

@dataclass
class CLBool(CLValue):
    value: bool

@dataclass
class CLNil(CLValue):
    pass

@dataclass
class CLList(CLValue):
    elements: list[CLValue]

@dataclass
class CLMap(CLValue):
    pairs: dict[Any, CLValue]

@dataclass
class CLOptionSome(CLValue):
    value: CLValue

@dataclass
class CLOptionNone(CLValue):
    pass

@dataclass
class CLOk(CLValue):
    value: CLValue

@dataclass
class CLErr(CLValue):
    value: CLValue

@dataclass
class CLStruct(CLValue):
    type_name: str
    fields: dict[str, CLValue]

@dataclass
class CLEnumVariant(CLValue):
    enum_name: str
    variant_name: str
    fields: dict[str, CLValue]

@dataclass
class CLFunction(CLValue):
    name: str
    params: list[str]
    body: list[Any]
    closure: 'Environment'
    return_type: Optional[str] = None

@dataclass
class CLBuiltinFn(CLValue):
    name: str
    func: Any
    param_count: int = -1  # -1 = variadic

@dataclass
class CLVoid(CLValue):
    """Represents no return value."""
    pass


# ============================================================
# ENVIRONMENT
# ============================================================

class Environment:
    def __init__(self, parent: Optional['Environment'] = None):
        self.variables: dict[str, CLValue] = {}
        self.parent = parent
        self.structs: dict[str, StructDecl] = {}
        self.enums: dict[str, EnumDecl] = {}
        self.functions: dict[str, CLFunction] = {}

    def define(self, name: str, value: CLValue):
        self.variables[name] = value

    def get(self, name: str) -> CLValue:
        if name in self.variables:
            return self.variables[name]
        if self.parent:
            return self.parent.get(name)
        raise NameError(f"Undefined variable: {name}")

    def set(self, name: str, value: CLValue):
        if name in self.variables:
            self.variables[name] = value
            return
        if self.parent:
            self.parent.set(name, value)
            return
        raise NameError(f"Undefined variable: {name}")

    def has(self, name: str) -> bool:
        if name in self.variables:
            return True
        if self.parent:
            return self.parent.has(name)
        return False


# ============================================================
# INTERPRETER
# ============================================================

class ReturnException(Exception):
    def __init__(self, value):
        self.value = value


class Interpreter:
    def __init__(self):
        self.global_env = Environment()
        self.env = self.global_env
        self.output: list[str] = []
        self._setup_builtins()

    def _setup_builtins(self):
        self.global_env.define('print', CLBuiltinFn('print', self._builtin_print, -1))
        self.global_env.define('println', CLBuiltinFn('println', self._builtin_println, -1))
        self.global_env.define('to_string', CLBuiltinFn('to_string', self._builtin_to_string, 1))
        self.global_env.define('to_int', CLBuiltinFn('to_int', self._builtin_to_int, 1))
        self.global_env.define('to_float', CLBuiltinFn('to_float', self._builtin_to_float, 1))
        self.global_env.define('len', CLBuiltinFn('len', self._builtin_len, 1))
        self.global_env.define('range', CLBuiltinFn('range', self._builtin_range, 2))
        self.global_env.define('type_of', CLBuiltinFn('type_of', self._builtin_type_of, 1))
        self.global_env.define('Some', CLBuiltinFn('Some', self._builtin_some, 1))
        self.global_env.define('None', CLOptionNone())
        self.global_env.define('Ok', CLBuiltinFn('Ok', self._builtin_ok, 1))
        self.global_env.define('Err', CLBuiltinFn('Err', self._builtin_err, 1))

    def _builtin_print(self, args):
        vals = [self._to_python_str(a) for a in args]
        out = ' '.join(vals)
        self.output.append(out)
        print(out)
        return CLVoid()

    def _builtin_println(self, args):
        vals = [self._to_python_str(a) for a in args]
        out = ' '.join(vals)
        self.output.append(out + '\n')
        print(out)
        return CLVoid()

    def _builtin_to_string(self, args):
        return CLString(self._to_python_str(args[0]))

    def _builtin_to_int(self, args):
        val = args[0]
        if isinstance(val, CLInt):
            return val
        if isinstance(val, CLString):
            try:
                return CLInt(int(val.value))
            except ValueError:
                return CLErr(CLString(f"Cannot convert '{val.value}' to Int"))
        if isinstance(val, CLFloat):
            return CLInt(int(val.value))
        return CLErr(CLString(f"Cannot convert to Int"))

    def _builtin_to_float(self, args):
        val = args[0]
        if isinstance(val, CLFloat):
            return val
        if isinstance(val, CLString):
            try:
                return CLFloat(float(val.value))
            except ValueError:
                return CLErr(CLString(f"Cannot convert '{val.value}' to Float"))
        if isinstance(val, CLInt):
            return CLFloat(float(val.value))
        return CLErr(CLString(f"Cannot convert to Float"))

    def _builtin_len(self, args):
        val = args[0]
        if isinstance(val, CLList):
            return CLInt(len(val.elements))
        if isinstance(val, CLString):
            return CLInt(len(val.value))
        if isinstance(val, CLMap):
            return CLInt(len(val.pairs))
        return CLErr(CLString(f"len() not supported for {self._type_name(val)}"))

    def _builtin_range(self, args):
        start = args[0].value if isinstance(args[0], CLInt) else 0
        end = args[1].value if isinstance(args[1], CLInt) else 0
        return CLList([CLInt(i) for i in range(start, end)])

    def _builtin_type_of(self, args):
        return CLString(self._type_name(args[0]))

    def _builtin_some(self, args):
        return CLOptionSome(args[0])

    def _builtin_ok(self, args):
        return CLOk(args[0])

    def _builtin_err(self, args):
        return CLErr(args[0])

    def _type_name(self, val):
        if isinstance(val, CLInt): return "Int"
        if isinstance(val, CLFloat): return "Float"
        if isinstance(val, CLString): return "String"
        if isinstance(val, CLBool): return "Bool"
        if isinstance(val, CLNil): return "Nil"
        if isinstance(val, CLList): return "List"
        if isinstance(val, CLMap): return "Map"
        if isinstance(val, CLOptionSome): return "Some"
        if isinstance(val, CLOptionNone): return "None"
        if isinstance(val, CLOk): return "Ok"
        if isinstance(val, CLErr): return "Err"
        if isinstance(val, CLStruct): return val.type_name
        if isinstance(val, CLFunction): return "Function"
        if isinstance(val, CLBuiltinFn): return "Builtin"
        if isinstance(val, CLVoid): return "Void"
        return "Unknown"

    def _to_python_str(self, val):
        if isinstance(val, CLString):
            return val.value
        if isinstance(val, CLInt):
            return str(val.value)
        if isinstance(val, CLFloat):
            return str(val.value)
        if isinstance(val, CLBool):
            return "true" if val.value else "false"
        if isinstance(val, CLNil):
            return "nil"
        if isinstance(val, CLOptionNone):
            return "None"
        if isinstance(val, CLOptionSome):
            return f"Some({self._to_python_str(val.value)})"
        if isinstance(val, CLOk):
            return f"Ok({self._to_python_str(val.value)})"
        if isinstance(val, CLErr):
            return f"Err({self._to_python_str(val.value)})"
        if isinstance(val, CLList):
            items = ', '.join(self._to_python_str(e) for e in val.elements)
            return f"[{items}]"
        if isinstance(val, CLMap):
            items = ', '.join(f"{k} => {self._to_python_str(v)}" for k, v in val.pairs.items())
            return f"{{{items}}}"
        if isinstance(val, CLStruct):
            fields = ', '.join(f"{k}: {self._to_python_str(v)}" for k, v in val.fields.items())
            return f"{val.type_name} {{{fields}}}"
        if isinstance(val, CLFunction):
            return f"<fn {val.name}>"
        if isinstance(val, CLVoid):
            return ""
        return str(val)

    # ---- Interpretation ----

    def interpret(self, program: Program):
        result = None
        for stmt in program.statements:
            result = self.execute(stmt)
        return result

    def execute(self, node) -> CLValue:
        if isinstance(node, LetDecl):
            value = self.evaluate(node.value)
            self.env.define(node.name, value)
            return CLVoid()

        if isinstance(node, Assignment):
            value = self.evaluate(node.value)
            self.env.set(node.name, value)
            return CLVoid()

        if isinstance(node, FnDecl):
            func = CLFunction(node.name, [p[0] for p in node.params], node.body, self.env, node.return_type)
            self.env.define(node.name, func)
            return CLVoid()

        if isinstance(node, Return):
            value = self.evaluate(node.value)
            raise ReturnException(value)

        if isinstance(node, StructDecl):
            self.env.structs[node.name] = node
            return CLVoid()

        if isinstance(node, EnumDecl):
            self.env.enums[node.name] = node
            return CLVoid()

        if isinstance(node, tuple) and node[0] == 'import':
            # Simplified import — just a placeholder
            return CLVoid()

        return self.evaluate(node)

    def evaluate(self, node) -> CLValue:
        if isinstance(node, IntLiteral):
            return CLInt(node.value)

        if isinstance(node, FloatLiteral):
            return CLFloat(node.value)

        if isinstance(node, StringLiteral):
            return CLString(node.value)

        if isinstance(node, BoolLiteral):
            return CLBool(node.value)

        if isinstance(node, NilLiteral):
            return CLNil()

        if isinstance(node, Identifier):
            return self.env.get(node.name)

        if isinstance(node, ListLiteral):
            elements = [self.evaluate(e) for e in node.elements]
            return CLList(elements)

        if isinstance(node, MapLiteral):
            pairs = {}
            for k, v in node.pairs:
                pairs[k] = self.evaluate(v)
            return CLMap(pairs)

        if isinstance(node, BinaryOp):
            return self.eval_binary_op(node)

        if isinstance(node, UnaryOp):
            return self.eval_unary_op(node)

        if isinstance(node, FnCall):
            return self.eval_call(node)

        if isinstance(node, FieldAccess):
            obj = self.evaluate(node.obj)
            if isinstance(obj, CLStruct):
                return obj.fields.get(node.field, CLNil())
            if isinstance(obj, CLMap):
                return obj.pairs.get(node.field, CLNil())
            raise TypeError(f"Cannot access field '{node.field}' on {self._type_name(obj)}")

        if isinstance(node, IndexAccess):
            obj = self.evaluate(node.obj)
            index = self.evaluate(node.index)
            if isinstance(obj, CLList):
                return obj.elements[index.value]
            if isinstance(obj, CLMap):
                return obj.pairs.get(index.value, CLNil())
            if isinstance(obj, CLString):
                return CLString(obj.value[index.value])
            raise TypeError(f"Cannot index {self._type_name(obj)}")

        if isinstance(node, IfExpr):
            return self.eval_if(node)

        if isinstance(node, MatchExpr):
            return self.eval_match(node)

        if isinstance(node, WhileLoop):
            return self.eval_while(node)

        if isinstance(node, ForLoop):
            return self.eval_for(node)

        if isinstance(node, PipeExpr):
            val = self.evaluate(node.value)
            if isinstance(node.func, FnCall):
                node.func.args.insert(0, val)
                return self.eval_call(node.func)
            func = self.evaluate(node.func)
            return self.call_function(func, [val])

        if isinstance(node, QuestionMarkExpr):
            val = self.evaluate(node.value)
            if isinstance(val, CLErr):
                raise ReturnException(val)
            return val

        if isinstance(node, EnumVariant):
            evaluated_fields = {k: self.evaluate(v) for k, v in node.fields.items()}
            return CLEnumVariant(node.enum_name, node.variant_name, evaluated_fields)

        if isinstance(node, StructLiteral):
            fields = {k: self.evaluate(v) for k, v in node.fields.items()}
            return CLStruct(node.name, fields)

        raise RuntimeError(f"Cannot evaluate node: {type(node).__name__}")

    def eval_binary_op(self, node: BinaryOp) -> CLValue:
        left = self.evaluate(node.left)
        right = self.evaluate(node.right)

        # Arithmetic
        if node.op == '+':
            if isinstance(left, CLInt) and isinstance(right, CLInt):
                return CLInt(left.value + right.value)
            if isinstance(left, CLFloat) or isinstance(right, CLFloat):
                return CLFloat(self._num_val(left) + self._num_val(right))
            raise TypeError(f"Cannot add {self._type_name(left)} and {self._type_name(right)}")

        if node.op == '-':
            if isinstance(left, CLInt) and isinstance(right, CLInt):
                return CLInt(left.value - right.value)
            return CLFloat(self._num_val(left) - self._num_val(right))

        if node.op == '*':
            if isinstance(left, CLInt) and isinstance(right, CLInt):
                return CLInt(left.value * right.value)
            return CLFloat(self._num_val(left) * self._num_val(right))

        if node.op == '/':
            if isinstance(left, CLInt) and isinstance(right, CLInt):
                if right.value == 0:
                    return CLErr(CLString("Division by zero"))
                return CLInt(left.value // right.value)
            return CLFloat(self._num_val(left) / self._num_val(right))

        if node.op == '%':
            return CLInt(left.value % right.value)

        if node.op == '**':
            return CLFloat(self._num_val(left) ** self._num_val(right))

        # String concatenation
        if node.op == '++':
            return CLString(self._to_python_str(left) + self._to_python_str(right))

        # Comparison
        if node.op == '==':
            return CLBool(left.value == right.value)
        if node.op == '!=':
            return CLBool(left.value != right.value)
        if node.op == '<':
            return CLBool(self._num_val(left) < self._num_val(right))
        if node.op == '>':
            return CLBool(self._num_val(left) > self._num_val(right))
        if node.op == '<=':
            return CLBool(self._num_val(left) <= self._num_val(right))
        if node.op == '>=':
            return CLBool(self._num_val(left) >= self._num_val(right))

        # Logical
        if node.op == 'and':
            return CLBool(self._is_truthy(left) and self._is_truthy(right))
        if node.op == 'or':
            return CLBool(self._is_truthy(left) or self._is_truthy(right))

        raise RuntimeError(f"Unknown operator: {node.op}")

    def eval_unary_op(self, node: UnaryOp) -> CLValue:
        operand = self.evaluate(node.operand)
        if node.op == '-':
            if isinstance(operand, CLInt):
                return CLInt(-operand.value)
            if isinstance(operand, CLFloat):
                return CLFloat(-operand.value)
        if node.op == 'not':
            return CLBool(not self._is_truthy(operand))
        raise RuntimeError(f"Unknown unary operator: {node.op}")

    def eval_call(self, node: FnCall) -> CLValue:
        # Evaluate function
        if isinstance(node.func, Identifier):
            func_name = node.func.name
            try:
                func = self.env.get(func_name)
            except NameError:
                raise NameError(f"Undefined function: {func_name}")
        elif isinstance(node.func, FieldAccess):
            obj = self.evaluate(node.func.obj)
            func_name = node.func.field
            # Method call on struct
            if isinstance(obj, CLStruct) and func_name in obj.fields:
                func = obj.fields[func_name]
            else:
                raise NameError(f"Method '{func_name}' not found on {self._type_name(obj)}")
        else:
            func = self.evaluate(node.func)

        args = [self.evaluate(a) for a in node.args]
        return self.call_function(func, args)

    def call_function(self, func: CLValue, args: list[CLValue]) -> CLValue:
        if isinstance(func, CLBuiltinFn):
            return func.func(args)

        if isinstance(func, CLFunction):
            # Create new environment
            local_env = Environment(parent=func.closure)
            for i, param_name in enumerate(func.params):
                if i < len(args):
                    local_env.define(param_name, args[i])
                else:
                    local_env.define(param_name, CLNil())

            prev_env = self.env
            self.env = local_env
            try:
                result = CLVoid()
                for stmt in func.body:
                    result = self.execute(stmt)
                return result
            except ReturnException as ret:
                return ret.value
            finally:
                self.env = prev_env

        raise TypeError(f"Cannot call {self._type_name(func)}")

    def eval_if(self, node: IfExpr) -> CLValue:
        condition = self.evaluate(node.condition)
        if self._is_truthy(condition):
            return self.execute_block(node.then_body)

        for elif_cond, elif_body in node.else_ifs:
            if self._is_truthy(self.evaluate(elif_cond)):
                return self.execute_block(elif_body)

        if node.else_body:
            return self.execute_block(node.else_body)

        return CLVoid()

    def eval_match(self, node: MatchExpr) -> CLValue:
        value = self.evaluate(node.value)
        for pattern, body in node.cases:
            result = self.match_pattern(pattern, value, body)
            if result is not None:
                return result
        return CLVoid()

    def match_pattern(self, pattern, value, body):
        if isinstance(pattern, tuple):
            ptype = pattern[0]

            if ptype == 'Literal':
                if isinstance(value, CLInt) and value.value == pattern[1]:
                    return self.evaluate(body)
                return None

            if ptype == 'Binding':
                # Binds the value to a name
                local_env = Environment(parent=self.env)
                local_env.define(pattern[1], value)
                prev = self.env
                self.env = local_env
                try:
                    return self.evaluate(body)
                finally:
                    self.env = prev

            if ptype == 'Some':
                if isinstance(value, CLOptionSome):
                    local_env = Environment(parent=self.env)
                    local_env.define(pattern[1], value.value)
                    prev = self.env
                    self.env = local_env
                    try:
                        return self.evaluate(body)
                    finally:
                        self.env = prev
                return None

            if ptype == 'None':
                if isinstance(value, CLOptionNone):
                    return self.evaluate(body)
                return None

            if ptype == 'Ok':
                if isinstance(value, CLOk):
                    local_env = Environment(parent=self.env)
                    local_env.define(pattern[1], value.value)
                    prev = self.env
                    self.env = local_env
                    try:
                        return self.evaluate(body)
                    finally:
                        self.env = prev
                return None

            if ptype == 'Err':
                if isinstance(value, CLErr):
                    local_env = Environment(parent=self.env)
                    local_env.define(pattern[1], value.value)
                    prev = self.env
                    self.env = local_env
                    try:
                        return self.evaluate(body)
                    finally:
                        self.env = prev
                return None

            if ptype == 'Guard':
                # case name if condition:
                local_env = Environment(parent=self.env)
                local_env.define(pattern[1], value)
                prev = self.env
                self.env = local_env
                try:
                    if self._is_truthy(self.evaluate(pattern[2])):
                        return self.evaluate(body)
                finally:
                    self.env = prev
                return None

            if ptype == 'Variant':
                # case VariantName { field1, field2 }:
                if isinstance(value, CLEnumVariant) and value.variant_name == pattern[1]:
                    local_env = Environment(parent=self.env)
                    for field_name in pattern[2]:
                        if field_name in value.fields:
                            local_env.define(field_name, value.fields[field_name])
                    prev = self.env
                    self.env = local_env
                    try:
                        return self.evaluate(body)
                    finally:
                        self.env = prev
                return None

        return None

    def eval_while(self, node: WhileLoop) -> CLValue:
        result = CLVoid()
        max_iterations = 100000
        iterations = 0
        while self._is_truthy(self.evaluate(node.condition)):
            iterations += 1
            if iterations > max_iterations:
                raise RuntimeError("Infinite loop detected (exceeded 100000 iterations)")
            result = self.execute_block(node.body)
        return result

    def eval_for(self, node: ForLoop) -> CLValue:
        result = CLVoid()
        iterable = self.evaluate(node.iterable)
        if isinstance(iterable, CLList):
            for item in iterable.elements:
                local_env = Environment(parent=self.env)
                local_env.define(node.var_name, item)
                prev = self.env
                self.env = local_env
                try:
                    for stmt in node.body:
                        self.execute(stmt)
                finally:
                    self.env = prev
        elif isinstance(iterable, CLString):
            for ch in iterable.value:
                local_env = Environment(parent=self.env)
                local_env.define(node.var_name, CLString(ch))
                prev = self.env
                self.env = local_env
                try:
                    for stmt in node.body:
                        self.execute(stmt)
                finally:
                    self.env = prev
        return result

    def execute_block(self, stmts: list) -> CLValue:
        result = CLVoid()
        for stmt in stmts:
            result = self.execute(stmt)
        return result

    def _num_val(self, val):
        if isinstance(val, CLInt):
            return val.value
        if isinstance(val, CLFloat):
            return val.value
        return 0

    def _is_truthy(self, val) -> bool:
        if isinstance(val, CLBool):
            return val.value
        if isinstance(val, CLNil):
            return False
        if isinstance(val, CLOptionNone):
            return False
        if isinstance(val, CLInt):
            return val.value != 0
        if isinstance(val, CLString):
            return len(val.value) > 0
        return True


# ============================================================
# REPL / RUNNER
# ============================================================

def run_file(filename: str):
    with open(filename, 'r') as f:
        source = f.read()
    run(source)


def run(source: str):
    lexer = Lexer(source)
    tokens = lexer.tokenize()

    parser = Parser(tokens)
    ast = parser.parse()

    interpreter = Interpreter()
    result = interpreter.interpret(ast)

    # Auto-call main() if it exists
    if interpreter.global_env.has('main'):
        main_fn = interpreter.global_env.get('main')
        interpreter.call_function(main_fn, [])

    return result


def repl():
    print("Clarity v0.1 — Type 'exit' to quit")
    print("─" * 40)
    interpreter = Interpreter()
    while True:
        try:
            line = input("clarity> ")
            if line.strip() == 'exit':
                break
            if not line.strip():
                continue

            lexer = Lexer(line)
            tokens = lexer.tokenize()
            parser = Parser(tokens)
            ast = parser.parse()
            result = interpreter.interpret(ast)
            if not isinstance(result, CLVoid):
                print(interpreter._to_python_str(result))
        except KeyboardInterrupt:
            print("\nUse 'exit' to quit")
        except Exception as e:
            print(f"Error: {e}")


if __name__ == '__main__':
    if len(sys.argv) > 1:
        run_file(sys.argv[1])
    else:
        repl()
