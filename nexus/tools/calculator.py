"""
Calculator Tool - Safe mathematical expression evaluator.
Uses Python's ast module to prevent code injection.
"""

import ast
import math
import operator
from typing import Union


# Safe operators and functions
SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

SAFE_FUNCTIONS = {
    "abs": abs, "round": round, "min": min, "max": max,
    "sum": sum, "sqrt": math.sqrt, "log": math.log,
    "log2": math.log2, "log10": math.log10,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "ceil": math.ceil, "floor": math.floor,
    "pi": math.pi, "e": math.e, "tau": math.tau,
    "inf": math.inf,
}


class SafeEvaluator(ast.NodeVisitor):
    def visit_Expression(self, node):
        return self.visit(node.body)

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        return SAFE_OPERATORS[op_type](left, right)

    def visit_UnaryOp(self, node):
        operand = self.visit(node.operand)
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported unary operator")
        return SAFE_OPERATORS[op_type](operand)

    def visit_Num(self, node):  # Python 3.7 compat
        return node.n

    def visit_Constant(self, node):
        if isinstance(node.value, (int, float, complex)):
            return node.value
        raise ValueError(f"Unsupported constant type: {type(node.value)}")

    def visit_Call(self, node):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only simple function calls allowed")
        fn_name = node.func.id
        if fn_name not in SAFE_FUNCTIONS:
            raise ValueError(f"Function '{fn_name}' not allowed")
        args = [self.visit(a) for a in node.args]
        return SAFE_FUNCTIONS[fn_name](*args)

    def visit_Name(self, node):
        if node.id in SAFE_FUNCTIONS:
            return SAFE_FUNCTIONS[node.id]
        raise ValueError(f"Unknown name: {node.id}")

    def generic_visit(self, node):
        raise ValueError(f"Unsupported AST node: {type(node).__name__}")


def calculator_tool(expression: str) -> str:
    """
    Safely evaluate a mathematical expression.

    Args:
        expression: Math expression as string (e.g. "2 + 2", "sqrt(16) * pi")

    Returns:
        Result as string
    """
    if not expression or not isinstance(expression, str):
        return "Error: Empty expression"

    # Clean up
    expr = expression.strip()

    try:
        tree = ast.parse(expr, mode="eval")
        evaluator = SafeEvaluator()
        result = evaluator.visit(tree)

        # Format nicely
        if isinstance(result, float):
            if result == int(result) and abs(result) < 1e15:
                return str(int(result))
            return f"{result:.10g}"
        return str(result)
    except ZeroDivisionError:
        return "Error: Division by zero"
    except ValueError as e:
        return f"Error: {e}"
    except Exception as e:
        return f"Error evaluating expression: {e}"
