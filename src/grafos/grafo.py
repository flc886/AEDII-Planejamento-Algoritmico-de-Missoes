# Grafo usado por todo o modulo de grafos (5.6).
# Representado por lista de adjacencia: adj[u] = {vizinho: Aresta}.
# Memoria O(V + E), bom para a nossa rede que e esparsa, e testar se (u, v)
# existe fica O(1) por causa do dicionario.
#
#       Terra ---3.9--- Lua            adj["terre"] = {"lune": a1, "mars": a2}
#         |                            adj["lune"]  = {"terre": a1}
#        5.9                           adj["mars"]  = {"terre": a2}
#         |
#       Marte
#
# No nao direcionado o mesmo objeto Aresta fica em adj[u][v] e adj[v][u].
# Cada aresta tem custo (combustivel), distancia (km) e capacidade (fluxo).


class Aresta:
    def __init__(self, origem, destino, custo=1.0, distancia=0.0, capacidade=0, **extras):
        self.origem = origem
        self.destino = destino
        self.custo = custo              # combustivel (t)
        self.distancia = distancia      # km
        self.capacidade = capacidade    # usado no fluxo maximo
        self.extras = extras

    def peso(self, atributo="custo"):
        # deixa o algoritmo escolher qual atributo usar como peso
        if atributo in ("custo", "distancia", "capacidade"):
            return getattr(self, atributo)
        return self.extras[atributo]

    def outro_extremo(self, vertice):
        return self.destino if vertice == self.origem else self.origem

    def __repr__(self):
        return (f"Aresta({self.origem} -> {self.destino}, custo={self.custo}, "
                f"capacidade={self.capacidade})")


class Grafo:
    def __init__(self, direcionado=False):
        self.direcionado = direcionado
        self.vertices = {}      # id -> {"rotulo", "objeto", ...}
        self.adj = {}           # id -> {vizinho: Aresta}
        self.qtdArestas = 0

    # ---------- Vertices ----------

    def adicionar_vertice(self, id_vertice, rotulo=None, objeto=None, **atributos):
        # se ja existir, so atualiza os dados
        if id_vertice not in self.vertices:
            self.adj[id_vertice] = {}
            self.vertices[id_vertice] = {}
        dados = self.vertices[id_vertice]
        dados["rotulo"] = rotulo if rotulo is not None else str(id_vertice)
        dados["objeto"] = objeto
        dados.update(atributos)

    def remover_vertice(self, id_vertice):
        # O(V + E): no direcionado tem que procurar as arestas que chegam nele
        if id_vertice not in self.vertices:
            return
        for vizinho in list(self.adj[id_vertice]):
            self.remover_aresta(id_vertice, vizinho)
        if self.direcionado:
            for u in self.adj:
                if id_vertice in self.adj[u]:
                    self.remover_aresta(u, id_vertice)
        del self.adj[id_vertice]
        del self.vertices[id_vertice]

    def existe_vertice(self, id_vertice):
        return id_vertice in self.vertices

    def lista_vertices(self):
        return list(self.vertices)

    def rotulo(self, id_vertice):
        # nome para mostrar (ex.: "Marte" em vez de "mars")
        return self.vertices[id_vertice]["rotulo"]

    def dado(self, id_vertice, chave, padrao=None):
        return self.vertices[id_vertice].get(chave, padrao)

    def qtd_vertices(self):
        return len(self.vertices)

    # ---------- Arestas ----------

    def adicionar_aresta(self, u, v, custo=1.0, distancia=0.0, capacidade=0, **extras):
        # Cria os vertices se precisar. Aresta repetida e substituida.
        if u == v:
            raise ValueError("Lacos (aresta de um vertice para ele mesmo) nao sao permitidos.")
        for vertice in (u, v):
            if vertice not in self.vertices:
                self.adicionar_vertice(vertice)

        nova = v not in self.adj[u]
        aresta = Aresta(u, v, custo, distancia, capacidade, **extras)
        self.adj[u][v] = aresta
        if not self.direcionado:
            self.adj[v][u] = aresta
        if nova:
            self.qtdArestas += 1
        return aresta

    def remover_aresta(self, u, v):
        if u in self.adj and v in self.adj[u]:
            del self.adj[u][v]
            if not self.direcionado:
                del self.adj[v][u]
            self.qtdArestas -= 1

    def aresta(self, u, v):
        return self.adj.get(u, {}).get(v)

    def vizinhos(self, id_vertice):
        return self.adj[id_vertice].items()

    def arestas(self):
        # no nao direcionado cada aresta aparece 2x na adjacencia, "vistas" evita repetir
        lista = []
        vistas = set()
        for u in self.adj:
            for aresta in self.adj[u].values():
                if id(aresta) not in vistas:
                    vistas.add(id(aresta))
                    lista.append(aresta)
        return lista

    def qtd_arestas(self):
        return self.qtdArestas

    # ---------- Graus ----------

    def grau(self, id_vertice):
        # no direcionado e o grau de saida
        return len(self.adj[id_vertice])

    def graus_entrada(self):
        # usado pelo Kahn (5.2)
        graus = {v: 0 for v in self.vertices}
        for u in self.adj:
            for v in self.adj[u]:
                graus[v] += 1
        return graus

    def copiar(self):
        # copia para simular cenarios sem mexer na rede original
        copia = Grafo(self.direcionado)
        for v, dados in self.vertices.items():
            copia.adicionar_vertice(v, **dados)
        for a in self.arestas():
            copia.adicionar_aresta(a.origem, a.destino, a.custo, a.distancia,
                                   a.capacidade, **a.extras)
        return copia

    def __str__(self):
        tipo = "direcionado" if self.direcionado else "nao direcionado"
        return f"Grafo {tipo}: {self.qtd_vertices()} vertices, {self.qtd_arestas()} arestas"
