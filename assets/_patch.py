"""Small idempotent CSS patch helper (newline-agnostic)."""
import io, re, sys

p = "styles.css"
s = io.open(p, encoding="utf-8", newline="").read()
s = s.replace("\r\n", "\n")

def sub(old, new):
    global s
    if old not in s:
        print("MISS:", old.splitlines()[0][:60])
        return
    s = s.replace(old, new)

# Map plate: constrain width, keep the hairline frame
sub(""".corridor__plate {
  position: relative;
  margin-top: clamp(2rem, 4vw, 3rem);""",
""".corridor__plate {
  position: relative;
  max-width: 1120px;
  margin: clamp(2rem, 4vw, 3rem) auto 0;""")

# Lake + ocean must share the page ground, so the coast is defined by land only
sub(".map-water path { fill: #060C18; }", ".map-water path { fill: var(--ink); }")

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched", p)
