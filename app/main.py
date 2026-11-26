from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime, timezone
from collections import deque
import re
import os

app = FastAPI(title="Calculator API")

# In-memory history: last 20 calculations
history: deque = deque(maxlen=20)

# Serve calculator UI
static_dir = os.path.join(os.path.dirname(__file__), "..", "static", "index.html")


@app.get("/")
def get_index():
    from fastapi.responses import HTMLResponse
    with open(static_dir, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


# ---------- Pydantic models ----------

class TwoNumbers(BaseModel):
    a: float
    b: float

    @field_validator("a", "b")
    @classmethod
    def must_be_finite(cls, v: float) -> float:
        import math
        if not math.isfinite(v):
            raise ValueError("Value must be a finite number")
        return v


class Expression(BaseModel):
    expression: str

    @field_validator("expression")
    @classmethod
    def non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Expression must not be empty")
        return v


class Result(BaseModel):
    result: float


class HistoryEntry(BaseModel):
    timestamp: str
    expression: str
    result: Optional[float] = None
    error: Optional[str] = None


# ---------- helpers ----------

def _record(expression: str, result: float):
    history.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "expression": expression,
        "result": result,
        "error": None,
    })


def _record_error(expression: str, error: str):
    history.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "expression": expression,
        "result": None,
        "error": error,
    })


# ---------- Safe expression parser (no eval) ----------

def _parse_expression(expr: str) -> float:
    """
    Tokenize and evaluate a simple arithmetic expression using recursive
    descent parsing. Supports +, -, *, /, ^ (power), parentheses, and
    unary minus.
    """
    tokens = re.findall(r"\d+\.\d+|\d+|\^|\*|/|\+|-|\(|\)", expr)
    if not tokens:
        raise ValueError("Empty expression")

    pos = [0]  # mutable position counter

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def advance():
        tok = tokens[pos[0]]
        pos[0] += 1
        return tok

    # grammar:
    #   expr       -> term ((+ | -) term)*
    #   term       -> power ((* | /) power)*
    #   power      -> unary (^ unary)*     (right-associative)
    #   unary      -> (-) unary | primary
    #   primary    -> NUMBER | ( expr )

    def parse_expr():
        result = parse_term()
        while peek() in ("+", "-"):
            op = advance()
            rhs = parse_term()
            if op == "+":
                result += rhs
            else:
                result -= rhs
        return result

    def parse_term():
        result = parse_power()
        while peek() in ("*", "/"):
            op = advance()
            rhs = parse_power()
            if op == "*":
                result *= rhs
            else:
                if rhs == 0:
                    raise ValueError("Division by zero")
                result /= rhs
        return result

    def parse_power():
        base = parse_unary()
        if peek() == "^":
            advance()
            exp = parse_power()  # right-associative
            base = base ** exp
        return base

    def parse_unary():
        if peek() == "-":
            advance()
            return -parse_unary()
        return parse_primary()

    def parse_primary():
        tok = peek()
        if tok == "(":
            advance()
            val = parse_expr()
            if peek() != ")":
                raise ValueError("Missing closing parenthesis")
            advance()
            return val
        if tok and re.match(r"^(\d+\.\d+|\d+)$", tok):
            advance()
            return float(tok)
        raise ValueError(f"Unexpected token: {tok}")

    result = parse_expr()
    if pos[0] != len(tokens):
        raise ValueError(f"Unexpected token after parse: {tokens[pos[0]]}")
    return result


# ---------- endpoints ----------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/add")
def add(body: TwoNumbers):
    result = body.a + body.b
    _record(f"{body.a} + {body.b}", result)
    return {"result": result}


@app.post("/subtract")
def subtract(body: TwoNumbers):
    result = body.a - body.b
    _record(f"{body.a} - {body.b}", result)
    return {"result": result}


@app.post("/multiply")
def multiply(body: TwoNumbers):
    result = body.a * body.b
    _record(f"{body.a} * {body.b}", result)
    return {"result": result}


@app.post("/divide")
def divide(body: TwoNumbers):
    if body.b == 0:
        _record_error(f"{body.a} / {body.b}", "Division by zero")
        raise HTTPException(status_code=400, detail="Division by zero")
    result = body.a / body.b
    _record(f"{body.a} / {body.b}", result)
    return {"result": result}


@app.post("/power")
def power(body: TwoNumbers):
    result = body.a ** body.b
    _record(f"{body.a} ^ {body.b}", result)
    return {"result": result}


@app.post("/calculate")
def calculate(body: Expression):
    try:
        result = _parse_expression(body.expression)
        _record(body.expression, result)
        return {"result": result}
    except ValueError as e:
        _record_error(body.expression, str(e))
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/history")
def get_history():
    return list(history)
