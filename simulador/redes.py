"""
Creación de las redes (topologías iniciales) sobre las que se desarrolla la simulación.

Cada tipo de red es una subclase de `Red` registrada en el diccionario `REDES`.
Además de construir el grafo, cada red define la geometría de sus nodos
(coordenadas y distancia), que usan Compass Routing y la restricción de
longitud de los enlaces dinámicos.

Las clases reciben un objeto con sus parámetros como atributos (el módulo
`configuracion` desde los scripts de experimentos, o la geometría de un
`parametros.Parametros` desde ejecutar.py), por lo que no dependen de ninguno.

Para agregar un nuevo tipo de red:
  1. Crear una subclase de `Red` definiendo CLAVE, PARAMETROS, nombre(),
     construir(), longitud_maxima() y _calcular_coordenadas().
  2. Registrarla en `REDES` (al final de este archivo).
  3. Agregar sus parámetros en configuracion.py. formacion.py los copia a
     parametros.json de cada corrida usando PARAMETROS.
"""

import math
import networkx as nx


class Red:
    """Clase base para todos los tipos de red."""

    CLAVE = None   # Identificador de la red: se usa en configuracion.RED y en parametros.json (p.e. "malla")
    PARAMETROS = ()  # Nombres de los parámetros de configuracion.py que definen la red (p.e. ("ROWS", "COLUMNS"))
    ADMITE_COMPASS = True   # Compass Routing solo está definido en geometrías planas

    def __init__(self, cfg):
        self.cfg = cfg
        self._coordenadas = {}  # Caché de coordenadas {nodeId: (x, y)}

    #---Métodos que debe implementar cada red---

    def nombre(self):
        """Nombre de la red usado en el directorio de resultados."""
        raise NotImplementedError

    def construir(self):
        """Regresa un grafo NetworkX con nodos etiquetados de 1 a N."""
        raise NotImplementedError

    def longitud_maxima(self):
        """Longitud máxima de un enlace dinámico (antes de dividir entre LONG_ENLACE)."""
        raise NotImplementedError

    def _calcular_coordenadas(self, nodeId):
        """Regresa las coordenadas (x, y) del nodo en el plano."""
        raise NotImplementedError

    #---Métodos comunes---

    def coordenadas(self, nodeId):
        """Coordenadas (x, y) del nodo (con caché)."""
        if nodeId not in self._coordenadas:
            self._coordenadas[nodeId] = self._calcular_coordenadas(nodeId)
        return self._coordenadas[nodeId]

    def distancia(self, node1, node2):
        """Distancia euclidiana entre dos nodos."""
        n1 = self.coordenadas(node1)
        n2 = self.coordenadas(node2)
        return math.sqrt(math.pow(n2[0] - n1[0], 2) + math.pow(n2[1] - n1[1], 2))

    @staticmethod
    def _etiquetar(grafo):
        """Etiqueta los nodos con enteros a partir de 1, en orden."""
        return nx.convert_node_labels_to_integers(grafo, first_label=1, ordering="sorted")


#---MALLA----------------------------

class Malla(Red):
    CLAVE = "malla"
    PARAMETROS = ("ROWS", "COLUMNS")

    def nombre(self):
        return f"malla{self.cfg.ROWS}x{self.cfg.COLUMNS}"

    def construir(self):
        grafo = nx.grid_2d_graph(self.cfg.ROWS, self.cfg.COLUMNS, periodic=False)
        return self._etiquetar(grafo)

    def longitud_maxima(self):
        # Longitud de la diagonal principal de la malla
        n1 = [0, 0]
        n2 = [self.cfg.ROWS - 1, self.cfg.COLUMNS - 1]
        return math.sqrt(math.pow(n2[0] - n1[0], 2) + math.pow(n2[1] - n1[1], 2))

    def _calcular_coordenadas(self, nodeId):
        x = (nodeId - 1) % self.cfg.COLUMNS
        y = (nodeId - 1) // self.cfg.COLUMNS
        return (x, y)


#---ANILLO----------------------------

class Anillo(Red):
    CLAVE = "anillo"
    PARAMETROS = ("NODOS_ANILLO",)
    RADIO = 10               # Radio del anillo en unidades
    DIAMETRO = 2 * RADIO

    def nombre(self):
        return f"anillo{self.cfg.NODOS_ANILLO}"

    def construir(self):
        grafo = nx.circulant_graph(self.cfg.NODOS_ANILLO, [1])
        return self._etiquetar(grafo)

    def longitud_maxima(self):
        return self.DIAMETRO

    def _calcular_coordenadas(self, nodeId):
        #transformación de coordenadas polares a rectangulares:
        angulo = math.radians((360 / self.cfg.NODOS_ANILLO) * nodeId)
        x = self.RADIO * math.cos(angulo)
        y = self.RADIO * math.sin(angulo)
        return (x, y)


#---ESFERA---------------------------
class Esfera(Red):
    CLAVE = "esfera"
    PARAMETROS = ("NODOS_ESFERA",)
    RADIO = 1 #Esfera unitaria
    K_VECINOS = 4 #Enlaces estaticos
    ADMITE_COMPASS = False  # Compass no está definido sobre la esfera

    def __init__(self, cfg):
        super().__init__(cfg)
        self._puntos = self._fibonacci_sphere(cfg.NODOS_ESFERA)

    def nombre(self):
        return f"esfera{self.cfg.NODOS_ESFERA}"

    @staticmethod
    def _fibonacci_sphere(n_nodos):
        puntos = []
        phi = math.pi * (3 - math.sqrt(5))   # ángulo dorado
        for i in range(n_nodos):
            y = 1 - (i / (n_nodos - 1)) * 2
            radio = math.sqrt(max(0.0, 1 - y * y))
            theta = phi * i
            puntos.append((math.cos(theta) * radio, y, math.sin(theta) * radio))
        return puntos

    def construir(self):
        n = self.cfg.NODOS_ESFERA
        grafo = nx.Graph()
        grafo.add_nodes_from(range(1, n + 1))
        for i in range(1, n + 1):
            distancias = [(self.distancia(i, j), j) for j in range(1, n + 1) if j != i]
            distancias.sort()
            for _, j in distancias[:self.K_VECINOS]:
                grafo.add_edge(i, j)
        return grafo

    def longitud_maxima(self):
        return self.RADIO * math.pi   # distancia entre puntos antipodales

    def _calcular_coordenadas(self, nodeId):
        return self._puntos[nodeId - 1]   # (x, y, z)

    def distancia(self, node1, node2):
        """Distancia geodésica (Haversine) entre dos nodos."""
        p1 = self.coordenadas(node1)
        p2 = self.coordenadas(node2)
        lat1, lon1 = math.asin(max(-1, min(1, p1[1]))), math.atan2(p1[2], p1[0])
        lat2, lon2 = math.asin(max(-1, min(1, p2[1]))), math.atan2(p2[2], p2[0])
        a = (math.sin((lat2 - lat1) / 2) ** 2
             + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
        return self.RADIO * 2 * math.asin(min(1, math.sqrt(a)))

#---REGISTRO DE REDES------------------

# Agregar aquí las nuevas redes
REDES = {cls.CLAVE: cls for cls in (Malla, Anillo, Esfera)}


def obtener_red(clave, cfg):
    """Regresa una instancia de la red indicada por su clave (p.e. "malla").

    Lanza ValueError si el tipo de red no existe.
    """
    cls = REDES.get(clave)
    if cls is None:
        raise ValueError(f"Tipo de red desconocido: {clave}. Disponibles: {list(REDES)}")
    return cls(cfg)
