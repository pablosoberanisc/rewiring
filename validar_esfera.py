"""Validacion de la esfera Fibonacci. Uso: python3 validar_esfera.py ruta/a/main.py
Extrae fibonacci_sphere, distancia_esfera y distancia_haversine de main.py (las reales)."""
import ast, math, sys, textwrap, itertools

src = open(sys.argv[1]).read()
tree = ast.parse(src)
ns = {"math": math}
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in ("fibonacci_sphere", "distancia_esfera", "distancia_haversine"):
        code = ast.get_source_segment(src, node)
        exec(textwrap.dedent(code), ns)

class M: pass
m = M()
for k in ("fibonacci_sphere", "distancia_esfera", "distancia_haversine"):
    setattr(m, k, ns[k].__get__(m))

N = int(sys.argv[2]) if len(sys.argv) > 2 else 64
P = m.fibonacci_sphere(N)
H, A = m.distancia_haversine, m.distancia_esfera
ok = lambda c: "OK " if c else "FALLA"
tol = 1e-9

print(f"N = {N}")
print(ok(all(abs(math.sqrt(x*x+y*y+z*z)-1) < tol for x, y, z in P)), "todos los puntos estan en la esfera unitaria (|p| = 1)")
print(ok(all(H(p, p) < 1e-7 for p in P)), "d(p, p) = 0")
print(ok(max(abs(H(a, b)-H(b, a)) for a, b in itertools.combinations(P, 2)) < tol), "simetria d(a,b) = d(b,a)")
print(ok(abs(H(P[0], P[-1])-math.pi) < 1e-6), f"polos (nodo 1 y nodo {N}): d = {H(P[0], P[-1]):.6f} (pi = {math.pi:.6f})")
dif = max(abs(H(a, b)-A(a, b)) for a, b in itertools.combinations(P, 2))
print(ok(dif < 1e-6), f"Haversine coincide con arco-coseno del producto punto (dif max = {dif:.2e})")
dmax = max(H(a, b) for a, b in itertools.combinations(P, 2))
print(ok(dmax <= math.pi+1e-9), f"ninguna distancia supera pi (max = {dmax:.6f})")

# Fraccion de pares alcanzables con l_max (nodos distintos)
pares = list(itertools.permutations(range(N), 2))
print("\nFraccion de pares (a,b) con distancia <= l_max")
print("LONG_ENLACE  l_max    esfera(real)  formula (1-cos L)/2")
for le in (1, 2, 4):
    L = math.pi/le
    f = sum(1 for i, j in pares if H(P[i], P[j]) <= L)/len(pares)
    print(f"{le:>6}      {L:.4f}   {f:.3f}         {(1-math.cos(L))/2:.3f}")

# Filtro viejo (coordenadas de malla con ROWS=COLUMNS=R) vs nuevo (Haversine)
R = int(math.sqrt(N))
def grid(i):  # id = i+1, formula de getCoordinates
    return ((i) % R, (i)//R)
print(f"\nFiltro VIEJO (coordenadas de malla {R}x{R}) vs NUEVO (Haversine), l_max = pi/2")
L = math.pi/2
viejo = {(i, j) for i, j in pares if math.dist(grid(i), grid(j)) <= L}
nuevo = {(i, j) for i, j in pares if H(P[i], P[j]) <= L}
print(f"pares que pasan: viejo = {len(viejo)/len(pares):.3f}, nuevo = {len(nuevo)/len(pares):.3f}")
print(f"coinciden en: {len(viejo & nuevo)/len(viejo | nuevo):.3f} (Jaccard); pares del viejo que NO son cercanos en la esfera: {len(viejo-nuevo)/len(viejo):.3f}")