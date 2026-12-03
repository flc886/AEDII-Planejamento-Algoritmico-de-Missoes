from grafos.grafo import Grafo

# =============================================================================
# 5.3 Planejamento de conexoes - Algoritmo de Kruskal (Arvore Geradora Minima)
# -----------------------------------------------------------------------------
# Problema: escolher um conjunto de conexoes que ligue TODAS as bases com o
# MENOR custo total de implantacao. A resposta e uma ARVORE GERADORA MINIMA
# (AGM / MST): uma arvore (conexa e sem ciclos) que passa por todos os V
# vertices usando exatamente V - 1 arestas, com soma de pesos minima.
# Ciclos sao desperdicio: se a e b ja estao ligados, uma conexao extra entre
# eles so aumenta o custo.
#
# Algoritmo de Kruskal (slides "Arvores Geradoras Minimas"), estrategia gulosa:
#   1. Ordena todas as arestas pelo peso, da mais barata para a mais cara;
#   2. Para cada aresta (u, v), nessa ordem:
#        - se u e v estao em grupos DIFERENTES, a aresta entra na arvore e os
#          dois grupos sao unidos;
#        - se ja estao no MESMO grupo, a aresta fecharia um ciclo: descartada;
#   3. Para quando a arvore tiver V - 1 arestas.
#
# Para saber rapidamente se u e v estao no mesmo grupo usamos a estrutura
# UNION-FIND (conjuntos disjuntos):
#   - encontrar(x): devolve o "representante" (raiz) do grupo de x;
#   - unir(x, y): junta os grupos de x e y.
# Com as otimizacoes de COMPRESSAO DE CAMINHO e UNIAO POR POSTO (rank) cada
# operacao custa O(alfa(V)) amortizado, onde alfa e a inversa da funcao de
# Ackermann (na pratica, uma constante <= 4). Ver slides "Analise Amortizada".
#
# Exemplo:      A --1-- B           Ordem: A-B(1), B-C(2), A-C(3), C-D(4)
#               |     / |           A-B: aceita | B-C: aceita
#               3   2   5           A-C: A e C ja no mesmo grupo -> descarta
#               | /     |           C-D: aceita  (B-D(5) nem e necessaria)
#               C --4-- D           AGM = {A-B, B-C, C-D}, custo 7
#
# Complexidade: O(E log E) para ordenar as arestas + O(E alfa(V)) no union-find
#               = O(E log E) = O(E log V).
# Se o grafo nao for conexo, o resultado e uma FLORESTA geradora minima (uma
# arvore por componente) e o relatorio avisa quais bases ficaram isoladas.
# =============================================================================


class UnionFind:
    def __init__(self, elementos):
        self.pai = {x: x for x in elementos}      # cada elemento comeca sozinho
        self.posto = {x: 0 for x in elementos}    # limite superior da altura da arvore
        self.qtdGrupos = len(self.pai)

    def encontrar(self, x):
        # Sobe ate a raiz e, na volta, faz todos os nos do caminho apontarem
        # direto para ela (compressao de caminho). Versao iterativa.
        raiz = x
        while self.pai[raiz] != raiz:
            raiz = self.pai[raiz]
        while self.pai[x] != raiz:
            proximo = self.pai[x]
            self.pai[x] = raiz
            x = proximo
        return raiz

    def unir(self, x, y):
        # Devolve False se ja estavam no mesmo grupo (a aresta formaria ciclo).
        rx, ry = self.encontrar(x), self.encontrar(y)
        if rx == ry:
            return False
        # Uniao por posto: a arvore mais baixa fica embaixo da mais alta, o que
        # mantem as arvores rasas.
        if self.posto[rx] < self.posto[ry]:
            rx, ry = ry, rx
        self.pai[ry] = rx
        if self.posto[rx] == self.posto[ry]:
            self.posto[rx] += 1
        self.qtdGrupos -= 1
        return True


class ResultadoConexoes:
    def __init__(self, arestas, custo_total, descartadas, grupos, atributo):
        self.arestas = arestas              # conexoes escolhidas
        self.custo_total = custo_total
        self.descartadas = descartadas      # arestas analisadas que formariam ciclo
        self.grupos = grupos                # 1 = tudo conectado; > 1 = floresta
        self.atributo = atributo            # atributo da aresta usado como peso

    @property
    def conecta_tudo(self):
        return self.grupos == 1


def kruskal(grafo, atributo="custo"):
    if grafo.direcionado:
        raise ValueError("Kruskal se aplica a grafos nao direcionados.")

    # Passo 1: ordena as arestas pelo peso. O desempate pelos ids deixa o
    # resultado deterministico quando ha pesos iguais.
    arestas = sorted(grafo.arestas(),
                     key=lambda a: (a.peso(atributo), str(a.origem), str(a.destino)))

    uf = UnionFind(grafo.lista_vertices())
    escolhidas = []
    custo = 0
    descartadas = 0
    limite = grafo.qtd_vertices() - 1

    # Passo 2: tenta cada aresta, da mais barata para a mais cara
    for a in arestas:
        if len(escolhidas) == limite:
            break                           # passo 3: arvore completa
        if uf.unir(a.origem, a.destino):
            escolhidas.append(a)            # liga dois grupos diferentes
            custo += a.peso(atributo)
        else:
            descartadas += 1                # mesmo grupo: formaria ciclo

    return ResultadoConexoes(escolhidas, custo, descartadas, uf.qtdGrupos, atributo)


def arvore_como_grafo(grafo, resultado):
    # Monta um Grafo so com as conexoes escolhidas (mesma representacao),
    # para ser analisado pelo 5.5 ou usado por outros algoritmos.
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
