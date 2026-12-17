"""
Figuras y archivos para Gephi de la red final de una corrida (los de
3creaImagenesPNG.py y 4creaGEXF.py). analizar.py los hace solo para las corridas
indicadas con --figuras:

  img_graph_test_<c>.png        la red final, con los nodos en sus coordenadas,
                                coloreados y escalados por su grado
  distGradoshist_test_<c>.png   distribución de grados de la red final
  graph_test_<c>.gexf           la red final con las coordenadas x, y de cada nodo
                                (para el geoLayout de Gephi)

Las coordenadas se leen de nodos.csv. En la malla el eje y se invierte para que
el nodo 1 quede arriba a la izquierda, como antes.
"""

import matplotlib
matplotlib.use("Agg")   # solo se guardan archivos; no se abren ventanas
import matplotlib.pyplot as plt
import networkx as nx
from mpl_toolkits.axes_grid1 import make_axes_locatable
from mpl_toolkits.mplot3d.art3d import Line3DCollection

from .lectura import Corrida

def escala_automatica(nodos):
    """Tamaño de los nodos por unidad de grado: 20 para redes de ~64 nodos, 1 para ~2500."""
    return 20 if nodos <= 200 else (5 if nodos <= 1000 else 1)


def _posiciones(corrida):
    coords = corrida.coordenadas()
    if coords is None:
        return nx.spring_layout(corrida.base, seed=0), False
    if corrida.parametros.get("red") == "malla":
        ymax = max(y for _, y in coords.values())
        coords = {v: (x, ymax - y) for v, (x, y) in coords.items()}
            
    return coords, True


def _entero_si_puede(v):
    return int(v) if float(v).is_integer() else v


def figuras_corrida(carpeta, escala=None):
    corrida = Corrida(carpeta)
    escala = escala or escala_automatica(corrida.nodos)
    redes = [(ck, Gk) for ck, Gk, _ in corrida.redes()]
    c, G = redes[-1]   # la red final
    pos, geometria = _posiciones(corrida)
    es3d = len(next(iter(pos.values()))) == 3
    malla = corrida.parametros.get("red") == "malla"
    color = [float(G.degree(v)) for v in G]
    tam = [float(G.degree(v)) * escala for v in G]
    # Red final
    if not es3d:
        if malla:
            posicion = {v: (x * 10, y * 10) for v, (x, y) in pos.items()}
            fig = plt.figure(figsize=(10.5, 11), dpi=200)
        else:
            posicion = pos
            fig = plt.figure(figsize=(30, 30), dpi=200)
        ax = plt.subplot()
        ax.axis("off")
        nodos = nx.draw_networkx_nodes(G, posicion, node_color=color, alpha=0.9, node_size=tam,cmap="rainbow", linewidths=0.3, ax=ax)
        nx.draw_networkx_edges(G, posicion, alpha=0.4, width=0.4, edge_color="#585d5f", ax=ax)
        nodos.set_edgecolor("#686868")
        xs = [x for x, _ in posicion.values()]
        ys = [y for _, y in posicion.values()]
        margen = 5.0 if malla else 0.5
        ax.set_xlim(min(xs) - margen, max(xs) + margen)
        ax.set_ylim(min(ys) - margen, max(ys) + margen)
        cax = make_axes_locatable(ax).append_axes("right", size="3%", pad=0.1)
        clb = plt.colorbar(nodos, cax=cax)
        clb.set_label("Grado", size=12)
        clb.ax.tick_params(labelsize=12)
        plt.savefig(carpeta / f"img_graph_test_{c}.png", dpi=50)
        plt.close(fig)

    else:
        fig = plt.figure(figsize=(50, 25))
        nodos = list(G)
        x = [pos[v][0] for v in nodos]
        y = [pos[v][1] for v in nodos]
        z = [pos[v][2] for v in nodos]
        aristas = [(pos[u], pos[v]) for u, v in G.edges()]
        # Tamaño: los nodos de poco grado quedan chicos y los hubs destacan mucho
        gmax = max(color)
        tam3d = [4 + 600 * (g / gmax) ** 3 for g in color]
        for k, azim in enumerate((20, 200), start=1):
            ax = fig.add_subplot(1, 2, k, projection="3d")
            ax.add_collection3d(Line3DCollection(aristas, colors="#585d5f", linewidths=0.4, alpha=0.25))
            puntos = ax.scatter(x, y, z, s=tam3d, c=color, cmap="rainbow", alpha=0.9,
                                edgecolors="#686868", linewidths=0.3, depthshade=False)
            ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(-1, 1)
            ax.set_box_aspect((1, 1, 1), zoom=1.2)
            ax.view_init(elev=20, azim=azim)
            ax.axis("off")
        fig.subplots_adjust(left=0.0, right=0.92, bottom=0.0, top=1.0, wspace=-0.1)
        clb = fig.colorbar(puntos, ax=fig.axes, shrink=0.6, pad=0.02)
        clb.ax.tick_params(labelsize=24)
        clb.set_label("Grado", size=20)
        plt.savefig(carpeta / f"img_graph_test_{c}.png", dpi=200, bbox_inches="tight", pad_inches=0.1)
        plt.close(fig)

    kmax = max(len(nx.degree_histogram(Gk)) for _, Gk in redes) - 1
    fmax = max(h / corrida.nodos for _, Gk in redes for h in nx.degree_histogram(Gk))

    # Distribución de grados de cada ciclo
    for ck, Gk in redes:
        hist = nx.degree_histogram(Gk)
        fig = plt.figure()
        plt.plot(range(len(hist)), [h / corrida.nodos for h in hist])
        plt.xlim(0, kmax)
        plt.ylim(0, fmax * 1.05)
        plt.ylabel("Frecuencia")
        plt.xlabel("Grado")
        plt.title("Distribucion de grados")
        plt.savefig(carpeta / f"distGradoshist_test_{ck}.png", dpi=200)
        plt.close(fig)
    # GEXF con coordenadas
    H = nx.Graph()
    H.add_nodes_from(sorted(G.nodes()))
    H.add_edges_from(sorted(tuple(sorted(e)) for e in G.edges()))
    if geometria:
        nx.set_node_attributes(H, {v: _entero_si_puede(p[0]) for v, p in pos.items()}, "x")
        nx.set_node_attributes(H, {v: _entero_si_puede(p[1]) for v, p in pos.items()}, "y")
    nx.write_gexf(H, carpeta / f"graph_test_{c}.gexf")
