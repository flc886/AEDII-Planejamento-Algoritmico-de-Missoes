from grafos.grafo import Grafo

# 5.3 Planejamento de conexoes - Kruskal (arvore geradora minima).
# Ordena as arestas e aceita cada uma se ligar dois grupos diferentes
# (Union-Find com compressao de caminho e uniao por posto).
# O(E log E). Se o grafo nao for conexo sai uma floresta.
#
#               A --1-- B           A-B(1) aceita, B-C(2) aceita,
#               |     / |           A-C(3) fecharia ciclo -> descarta,
#               3   2   5           C-D(4) aceita. Custo 7.
#               | /     |
#               C --4-- D


class UnionFind:
    def __init__(self, elementos):
        self.pai = {x: x for x in elementos}
        self.posto = {x: 0 for x in elementos}
        self.qtdGrupos = len(self.pai)

    def encontrar(self, x):
        # compressao de caminho
        raiz = x
        while self.pai[raiz] != raiz:
            raiz = self.pai[raiz]
        while self.pai[x] != raiz:
            proximo = self.pai[x]
            self.pai[x] = raiz
            x = proximo
        return raiz

    def unir(self, x, y):
        # False se ja estavam no mesmo grupo (formaria ciclo)
        rx, ry = self.encontrar(x), self.encontrar(y)
        if rx == ry:
            return False
        # uniao por posto
        if self.posto[rx] < self.posto[ry]:
            rx, ry = ry, rx
        self.pai[ry] = rx
        if self.posto[rx] == self.posto[ry]:
            self.posto[rx] += 1
        self.qtdGrupos -= 1
        return True


class ResultadoConexoes:
    def __init__(self, arestas, custo_total, descartadas, grupos, atributo):
        self.arestas = arestas
        self.custo_total = custo_total
        self.descartadas = descartadas      # formariam ciclo
        self.grupos = grupos                # 1 = tudo conectado
        self.atributo = atributo

    @property
    def conecta_tudo(self):
        return self.grupos == 1


def kruskal(grafo, atributo="custo"):
    if grafo.direcionado:
        raise ValueError("Kruskal se aplica a grafos nao direcionados.")

    # desempate pelos ids para o resultado nao variar
    arestas = sorted(grafo.arestas(),
                     key=lambda a: (a.peso(atributo), str(a.origem), str(a.destino)))

    uf = UnionFind(grafo.lista_vertices())
    escolhidas = []
    custo = 0
    descartadas = 0
    limite = grafo.qtd_vertices() - 1

    for a in arestas:
        if len(escolhidas) == limite:
            break
        if uf.unir(a.origem, a.destino):
            escolhidas.append(a)
            custo += a.peso(atributo)
        else:
            descartadas += 1

    return ResultadoConexoes(escolhidas, custo, descartadas, uf.qtdGrupos, atributo)


def arvore_como_grafo(grafo, resultado):
    # Grafo so com as conexoes escolhidas (usado na analise 5.5)
    arvore = Grafo(direcionado=False)
    for v in grafo.lista_vertices():
        arvore.adicionar_vertice(v, **grafo.vertices[v])
    for a in resultado.arestas:
        arvore.adicionar_aresta(a.origem, a.destino, a.custo, a.distancia,
                                a.capacidade, **a.extras)
    return arvore


def imprimir_conexoes(grafo, resultado, unidade=""):
    atributo = resultado.atributo
    print("\n--- Infraestrutura de conexões de custo mínimo (Kruskal) ---")
    print(f"  {'Conexão':<34}{'Custo':>8}")
    for a in resultado.arestas:
        ligacao = f"{grafo.rotulo(a.origem)} -- {grafo.rotulo(a.destino)}"
        print(f"  {ligacao:<34}{a.peso(atributo):>8.2f}")

    custo_todas = sum(a.peso(atributo) for a in grafo.arestas())
    print(f"Conexões selecionadas: {len(resultado.arestas)} de {grafo.qtd_arestas()} possíveis "
          f"({resultado.descartadas} descartadas por formar ciclo)")
    print(f"Custo total: {resultado.custo_total:.2f} {unidade} "
          f"(implantar todas custaria {custo_todas:.2f}; economia de "
          f"{100 * (1 - resultado.custo_total / custo_todas) if custo_todas else 0:.1f}%)")
    if not resultado.conecta_tudo:
        print(f"Atenção: a rede tem {resultado.grupos} partes isoladas; "
              "o resultado é uma floresta (uma árvore por parte).")
