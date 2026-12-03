# =============================================================================
# Grafo (representacao comum do modulo de grafos - topico 5.6)
# -----------------------------------------------------------------------------
# Um grafo G = (V, E) e formado por um conjunto de VERTICES (os elementos do
# universo: planetas, luas, bases, atividades...) e um conjunto de ARESTAS (as
# relacoes entre eles: rotas, enlaces de comunicacao, dependencias...).
#
# Representacao escolhida: LISTA DE ADJACENCIA (slides "Grafos").
#   - Para cada vertice guardamos um dicionario {vizinho: Aresta};
#   - Percorrer os vizinhos de v custa O(grau(v)), e nao O(V) como na matriz;
#   - A memoria usada e O(V + E), adequada para redes esparsas como a nossa
#     (cada corpo celeste se liga a poucos outros);
#   - Usar um dicionario (e nao uma lista) permite testar se a aresta (u, v)
#     existe em O(1) em media, que era a vantagem da matriz de adjacencia.
#
# Exemplo (grafo nao direcionado e ponderado):
#
#       Terra ---3.9--- Lua            adj["terre"] = {"lune": a1, "mars": a2}
#         |                            adj["lune"]  = {"terre": a1}
#        5.9                           adj["mars"]  = {"terre": a2}
#         |
#       Marte
#
# Em um grafo NAO DIRECIONADO a mesma aresta (o mesmo objeto Aresta) e
# guardada nos dois sentidos: adj[u][v] e adj[v][u]. Em um grafo DIRECIONADO
# ela so aparece em adj[u][v] (u -> v).
#
# Cada aresta carrega TODAS as caracteristicas usadas pelos algoritmos do
# modulo, para que todos trabalhem sobre a mesma estrutura:
#   - custo      -> combustivel (t) para percorrer a rota (Dijkstra e Kruskal);
#   - distancia  -> distancia em km (estimativa de tempo de viagem);
#   - capacidade -> unidades de carga/dados por ciclo (Ford-Fulkerson).
# Cada vertice pode guardar o objeto de dominio (ex.: um CorpoCeleste) e
# atributos extras, como a "posicao" (distancia ao Sol em km), que sera usada
# como base da heuristica do A* (funcionalidade adicional do grupo).
# =============================================================================


class Aresta:
    # Relacao entre dois vertices, com os atributos usados pelos algoritmos.
    def __init__(self, origem, destino, custo=1.0, distancia=0.0, capacidade=0, **extras):
        self.origem = origem            # id do vertice de saida
        self.destino = destino          # id do vertice de chegada
        self.custo = custo              # peso usado nos caminhos minimos e na AGM
        self.distancia = distancia      # distancia fisica (km)
        self.capacidade = capacidade    # capacidade usada no fluxo maximo
        self.extras = extras            # outros atributos que o grupo quiser guardar

    def peso(self, atributo="custo"):
        # Permite que os algoritmos escolham qual atributo usar como peso
        # (ex.: Dijkstra por "custo" ou por "distancia").
        if atributo in ("custo", "distancia", "capacidade"):
            return getattr(self, atributo)
        return self.extras[atributo]

    def outro_extremo(self, vertice):
        # Em grafos nao direcionados a aresta e compartilhada pelos dois lados:
        # dado um extremo, devolve o outro.
        return self.destino if vertice == self.origem else self.origem

    def __repr__(self):
        return (f"Aresta({self.origem} -> {self.destino}, custo={self.custo}, "
                f"capacidade={self.capacidade})")


class Grafo:
    def __init__(self, direcionado=False):
        self.direcionado = direcionado
        self.vertices = {}      # {id: {"rotulo": str, "objeto": ..., outros atributos}}
        self.adj = {}           # lista de adjacencia: {id: {id_vizinho: Aresta}}
        self.qtdArestas = 0     # cada aresta conta uma vez, mesmo se nao direcionada

    # =========================================================================
    # Vertices
    # =========================================================================

    def adicionar_vertice(self, id_vertice, rotulo=None, objeto=None, **atributos):
        # O(1). Se o vertice ja existir, apenas atualiza seus dados (assim a
        # funcao pode ser chamada varias vezes sem duplicar o vertice).
        if id_vertice not in self.vertices:
            self.adj[id_vertice] = {}
            self.vertices[id_vertice] = {}
        dados = self.vertices[id_vertice]
        dados["rotulo"] = rotulo if rotulo is not None else str(id_vertice)
        dados["objeto"] = objeto
        dados.update(atributos)

    def remover_vertice(self, id_vertice):
        # Remove o vertice e todas as arestas ligadas a ele: O(V + E) no pior
        # caso, pois em grafo direcionado precisamos procurar arestas que
        # CHEGAM nele a partir de qualquer outro vertice.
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
        # Ordem de insercao (dicionarios do Python preservam essa ordem), o que
        # deixa os resultados dos algoritmos reprodutiveis.
        return list(self.vertices)

    def rotulo(self, id_vertice):
        # Nome legivel para mostrar nos resultados (ex.: "Marte" em vez de "mars").
        return self.vertices[id_vertice]["rotulo"]

    def dado(self, id_vertice, chave, padrao=None):
        # Atributo extra de um vertice (ex.: "posicao", "duracao").
        return self.vertices[id_vertice].get(chave, padrao)

    def qtd_vertices(self):
        return len(self.vertices)

    # =========================================================================
    # Arestas
    # =========================================================================

    def adicionar_aresta(self, u, v, custo=1.0, distancia=0.0, capacidade=0, **extras):
        # O(1). Cria os vertices se ainda nao existirem. Se a aresta ja existir,
        # ela e substituida (nao trabalhamos com arestas paralelas).
        if u == v:
            raise ValueError("Lacos (aresta de um vertice para ele mesmo) nao sao permitidos.")
        for vertice in (u, v):
            if vertice not in self.vertices:
                self.adicionar_vertice(vertice)

        nova = v not in self.adj[u]
        aresta = Aresta(u, v, custo, distancia, capacidade, **extras)
        self.adj[u][v] = aresta
        if not self.direcionado:
            self.adj[v][u] = aresta     # mesmo objeto nos dois sentidos
        if nova:
            self.qtdArestas += 1
        return aresta

    def remover_aresta(self, u, v):
        # O(1)
        if u in self.adj and v in self.adj[u]:
            del self.adj[u][v]
            if not self.direcionado:
                del self.adj[v][u]
            self.qtdArestas -= 1

    def aresta(self, u, v):
        # Devolve a aresta u -> v (ou u -- v), ou None se nao existir. O(1).
        return self.adj.get(u, {}).get(v)

    def vizinhos(self, id_vertice):
        # Pares (vizinho, aresta) que saem do vertice: O(grau(v)).
        return self.adj[id_vertice].items()

    def arestas(self):
        # Lista de arestas sem repeticao: O(V + E).
        # No grafo nao direcionado cada aresta aparece duas vezes na lista de
        # adjacencia; o conjunto "vistas" garante que ela entre so uma vez.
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

    # =========================================================================
    # Graus
    # =========================================================================

    def grau(self, id_vertice):
        # Nao direcionado: numero de arestas ligadas ao vertice.
        # Direcionado: grau de SAIDA (arestas que partem do vertice).
        return len(self.adj[id_vertice])

    def graus_entrada(self):
        # Grau de entrada de todos os vertices (arestas que CHEGAM em cada um):
        # O(V + E). E a informacao usada pelo algoritmo de Kahn (topico 5.2).
        graus = {v: 0 for v in self.vertices}
        for u in self.adj:
            for v in self.adj[u]:
                graus[v] += 1
        return graus

    # =========================================================================
    # Utilitarios
    # =========================================================================

    def copiar(self):
        # Copia independente (arestas novas), para simular cenarios sem alterar
        # a rede original (ex.: "e se a base de Jupiter ficar fora do ar?").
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
