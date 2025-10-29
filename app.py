import streamlit as st
import sympy as sp
from sympy import SympifyError
import numpy as np
import math
from collections import deque

st.set_page_config(page_title="Scientific Calculator", layout="centered")

# --- Helper: allowed names for sympify (safe-ish) ---
allowed_funcs = {
    # Sympy math functions
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "exp": sp.exp,
    "log": sp.log,   # natural log by default, sympy.log(x,10) for base 10
    "ln": sp.log,
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
    "factorial": sp.factorial,
    "binomial": sp.binomial,  # combinations nCk -> binomial(n,k)
    "pi": sp.pi,
    "E": sp.E,
    "e": sp.E,
    "i": sp.I,  # imaginary unit
    "I": sp.I,
    # convenience wrappers
    "deg": lambda x: x * sp.pi / 180,
    "rad": lambda x: x,
}

# Add common constants and numpy access for numeric arrays if needed
allowed_names = {**allowed_funcs}

# Session state for history
if "history" not in st.session_state:
    st.session_state.history = deque(maxlen=30)

st.title("🔬 Scientific Calculator — Streamlit")

col1, col2 = st.columns([3, 1])
with col1:
    expr = st.text_input("Enter expression", value="2+2", placeholder="e.g. sin(pi/4) + log(10) or 3! or binomial(5,2)")
with col2:
    angle_mode = st.selectbox("Angle mode", ("radians", "degrees"))

st.markdown("**Quick buttons**")
btn_cols = st.columns(6)
buttons = [
    ("π", "pi"), ("e", "E"), ("sin()", "sin({})"),
    ("cos()", "cos({})"), ("tan()", "tan({})"), ("sqrt()", "sqrt({})"),
]
for c, (label, val) in zip(btn_cols, buttons):
    if c.button(label):
        if "{}" in val:
            # put a template function call at cursor: append to input
            expr = (expr + " " + val.format("")).strip()
        else:
            expr = (expr + " " + val).strip()
        st.experimental_rerun()

st.write("---")

# Buttons for evaluate / clear / common functions
col_eval, col_clear = st.columns([1, 1])
with col_eval:
    evaluate = st.button("Evaluate ▶️")
with col_clear:
    clear = st.button("Clear")

if clear:
    expr = ""
    st.experimental_rerun()

def preprocess_input(e: str, angle_mode: str) -> str:
    """Prepare expression for sympy evaluation."""
    e = e.strip()
    # Allow factorial shorthand like 5! -> factorial(5)
    # We'll replace occurrences of number! with factorial(number)
    # naive replace: handle integers and expressions in parentheses
    # Replace 'n!' patterns (e.g., 5!, (3+2)!) using a small loop
    i = 0
    new = ""
    while i < len(e):
        if e[i] == '!':
            # find previous token (number, ) or name)
            # walk left to grab token
            j = i - 1
            if j >= 0 and e[j] == ')':
                # find matching '('
                depth = 1
                j -= 1
                while j >= 0 and depth:
                    if e[j] == ')':
                        depth += 1
                    elif e[j] == '(':
                        depth -= 1
                    j -= 1
                token = e[j+1:i]
                new = new[:len(new) - len(token)]
                new += f"factorial({token})"
                i += 1
                continue
            else:
                # number or name
                j = i - 1
                while j >= 0 and (e[j].isalnum() or e[j] in "._"):
                    j -= 1
                token = e[j+1:i]
                new = new[:len(new) - len(token)]
                new += f"factorial({token})"
                i += 1
                continue
        else:
            new += e[i]
            i += 1
    # If degrees requested, wrap trig function arguments to convert degrees->radians
    if angle_mode == "degrees":
        # replace sin(x) with sin(rad(x))? We'll wrap numeric-looking function arguments.
        # Simpler approach: provide helper function deg(x) that converts degrees to radians.
        # User can write sin(deg(30)) OR we auto-replace sin( with sin(deg(
        # We'll auto-insert deg( after trig function names when followed by '('
        for fn in ["sin", "cos", "tan", "asin", "acos", "atan", "sinh", "cosh", "tanh"]:
            new = new.replace(f"{fn}(", f"{fn}(deg(")
            # but need to close the extra paren later; sympy tolerates nested parentheses but we added one extra '(' per trig; 
            # we must ensure closing ) count is balanced — wrapping inside is fine because we didn't change closings.
    return new

def safe_eval(expression: str):
    """Safely parse with sympy and return numeric result (if possible)."""
    if not expression or expression.strip() == "":
        return ""
    processed = preprocess_input(expression, angle_mode)
    try:
        # parse expression using sympy.sympify with allowed names
        parsed = sp.sympify(processed, locals=allowed_names)
        # If parsed is an expression with symbolic parts, try numeric evaluation
        # Use high precision numeric evaluation
        numeric = sp.N(parsed, 15)
        return numeric
    except SympifyError as e:
        return f"Sympy parse error: {e}"
    except Exception as e:
        return f"Error: {e}"

if evaluate:
    result = safe_eval(expr)
    st.write("**Expression:**", f"`{expr}`")
    st.write("**Processed (internal):**", f"`{preprocess_input(expr, angle_mode)}`")
    st.write("**Result:**")
    if isinstance(result, (str,)):
        st.error(result)
    else:
        # format result: rational -> pretty, floating -> show as float and exact if available
        try:
            # if result is integer-like show as int
            if result.is_Integer:
                st.success(int(result))
            else:
                # show exact & decimal
                st.success(str(result))
                # Also show float approximate
                approx = float(sp.N(result.evalf()))
                st.info(f"Approx: {approx}")
        except Exception:
            st.success(result)

    # Save into history
    try:
        st.session_state.history.appendleft((expr, str(result)))
    except Exception:
        pass

st.write("---")
st.subheader("History")
if st.session_state.history:
    for i, (e, r) in enumerate(st.session_state.history):
        st.write(f"{i+1}. `{e}`  →  **{r}**")
    if st.button("Clear history"):
        st.session_state.history.clear()
else:
    st.write("_No history yet._")

st.write("---")
st.subheader("Examples / Tips")
st.markdown(
    """
- Basic math: `2+3*4`, `(3+2)/5`
- Trig: `sin(pi/4)`, `cos(deg(60))` (or set Angle mode to degrees and write `sin(60)`)
- Log: `log(100)` is ln(100). For base 10 use `log(100,10)` or `log(100,10)`
- Factorial: `5!` or `factorial(5)`
- Combinations: `binomial(5,2)` (or `binomial(n,k)`)
- Complex: `1+2*I` or `sqrt(-1)` returns `I`
- Use `pi`, `E` for constants
"""
)

st.caption("Built with Streamlit + SymPy. Expressions are parsed by SymPy's sympify (safer than raw eval).")
