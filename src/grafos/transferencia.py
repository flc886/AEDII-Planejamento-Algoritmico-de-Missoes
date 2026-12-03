# =============================================================================
# 5.4 Transferencia de recursos e comunicacao - Algoritmo de Ford-Fulkerson
# -----------------------------------------------------------------------------
# Problema: cada conexao tem uma CAPACIDADE (quanto de carga/dados passa por
# ela por ciclo). Qual a quantidade MAXIMA que pode sair da FONTE (s) e
# chegar ao SUMIDOURO (t) ao mesmo tempo, sem ultrapassar nenhuma capacidade?
#
# Conceitos (slides "Algoritmos de Fluxo em Grafos"):
#   - Fluxo f(u, v): quanto esta passando de u para v (0 <= f <= capacidade);
#   - Capacidade residual: o que ainda sobra em u -> v = capacidade - fluxo;
#   - Grafo residual: as arestas com capacidade residual > 0, MAIS as arestas
#     reversas v -> u com capacidade igual ao fluxo ja enviado. A aresta
#     reversa permite "desfazer" (devolver) fluxo de uma escolha ruim;
#   - Caminho aumentante: caminho de s ate t no grafo residual. O menor valor
#     residual do caminho e o GARGALO: e quanto ainda da para enviar por ele.
#
# Algoritmo de Ford-Fulkerson:
#   1. Comeca com fluxo 0 em todas as arestas;
#   2. Procura um caminho aumentante (aqui com DFS, como nos slides);
#   3. Envia o gargalo por ele: diminui a capacidade residual no sentido do
#      caminho e aumenta a da aresta reversa;
#   4. Repete ate nao existir mais caminho aumentante. O fluxo total e maximo.
#
# Exemplo:   s --10--> A --5--> t        Caminho s-A-t: gargalo 5
#            s --5---> B --10-> t        Caminho s-B-t: gargalo 5
#                                        Fluxo maximo = 10
#
# CORTE MINIMO: ao final, os vertices alcancaveis a partir de s no grafo
# residual formam o lado S do corte; os demais formam o lado T. As arestas
# originais de S para T estao SATURADAS (fluxo = capacidade) e a soma das
# suas capacidades e igual ao fluxo maximo (teorema fluxo maximo / corte
# minimo). Sao as CONEXOES GARGALO da rede: para transferir mais recursos
# e preciso ampliar exatamente essas conexoes.
#
# Grafo nao direcionado: uma conexao de capacidade c pode ser usada nos dois
# sentidos, entao vira duas arestas residuais (u -> v e v -> u), cada uma com c.
#
# Complexidade: O(E * f*), onde f* e o valor do fluxo maximo (cada caminho
# aumentante custa O(V + E) com DFS e aumenta o fluxo em pelo menos 1 quando
# as capacidades sao inteiras). Por isso usamos capacidades inteiras.
# (Edmonds-Karp e a mesma ideia usando BFS, com O(V * E^2).)
# =============================================================================


class ResultadoFluxo:
    def __init__(self, fonte, sumidouro, valor, fluxos, caminhos, lado_fonte, corte):
        self.fonte = fonte
        self.sumidouro = sumidouro
        self.valor = valor                  # fluxo maximo
        self.fluxos = fluxos                # {(u, v): fluxo enviado de u para v} (> 0)
        self.caminhos = caminhos            # [(caminho, gargalo)] na ordem encontrada
        self.lado_fonte = lado_fonte        # vertices do lado S do corte minimo
        self.corte = corte                  # [(u, v, capacidade)] arestas do corte minimo

    def capacidade_corte(self):
        return sum(c for _, _, c in self.corte)


def _montar_residual(grafo):
    # Grafo residual inicial: {u: {v: capacidade residual}}.
    # Usa somas porque u -> v e v -> u podem ambos existir no grafo original.
    residual = {v: {} for v in grafo.lista_vertices()}
    for a in grafo.arestas():
        if a.capacidade < 0:
            raise ValueError(f"Capacidade negativa em {a}")
        u, v = a.origem, a.destino
        residual[u][v] = residual[u].get(v, 0) + a.capacidade
        # Aresta reversa: no direcionado comeca em 0 (so recebe fluxo devolvido);
        # no nao direcionado a conexao tambem pode ser usada de v para u.
        residual[v][u] = residual[v].get(u, 0) + (0 if grafo.direcionado else a.capacidade)
    return residual


def _dfs_caminho(residual, u, sumidouro, visitados, caminho):
    # Busca em profundidade por um caminho com capacidade residual > 0.
    visitados.add(u)
    caminho.append(u)
    if u == sumidouro:
        return True
    for v, cap in residual[u].items():
        if cap > 0 and v not in visitados:
            if _dfs_caminho(residual, v, sumidouro, visitados, caminho):
                return True
    caminho.pop()                       # beco sem saida: retrocede (backtracking)
    return False


def ford_fulkerson(grafo, fonte, sumidouro):
    for v in (fonte, sumidouro):
        if not grafo.existe_vertice(v):
            raise KeyError(f"Vertice inexistente: {v}")
    if fonte == sumidouro:
        raise ValueError("Fonte e sumidouro devem ser diferentes.")

    residual = _montar_residual(grafo)
    original = {u: dict(vs) for u, vs in residual.items()}    # para calcular os fluxos
    valor = 0
    caminhos = []

    while True:
        caminho = []
        if not _dfs_caminho(residual, fonte, sumidouro, set(), caminho):
            break                                   # passo 4: nao ha mais caminho

        # Gargalo: menor capacidade residual ao longo do caminho
        pares = list(zip(caminho, caminho[1:]))
        gargalo = min(residual[u][v] for u, v in pares)

        # Passo 3: atualiza o grafo residual
        for u, v in pares:
            residual[u][v] -= gargalo               # usa parte da capacidade
            residual[v][u] += gargalo               # permite devolver depois
        valor += gargalo
        caminhos.append((caminho, gargalo))

    # Fluxo liquido de u para v = quanto a capacidade residual u -> v diminuiu.
    fluxos = {}
    for u in residual:
        for v in residual[u]:
            enviado = original[u][v] - residual[u][v]
            if enviado > 0:
                fluxos[(u, v)] = enviado

    # Corte minimo: vertices alcancaveis de s no residual final (busca simples)
    lado_fonte = set()
    _dfs_caminho(residual, fonte, None, lado_fonte, [])
    corte = []
    for a in grafo.arestas():
        for u, v in ((a.origem, a.destino), (a.destino, a.origem)):
            if grafo.direcionado and u != a.origem:
                continue                            # direcionado: so u -> v
            if u in lado_fonte and v not in lado_fonte:
                corte.append((u, v, a.capacidade))

    return ResultadoFluxo(fonte, sumidouro, valor, fluxos, caminhos, lado_fonte, corte)


def imprimir_fluxo(grafo, resultado, unidade="unidades/ciclo"):
    nome = grafo.rotulo
    print(f"\n--- Transferência máxima: {nome(resultado.fonte)} -> "
          f"{nome(resultado.sumidouro)} (Ford-Fulkerson) ---")
    if resultado.valor == 0:
        print("Nenhum recurso pode ser transferido: não há rota com capacidade entre os pontos.")
        return

    print("Caminhos aumentantes encontrados:")
    for caminho, gargalo in resultado.caminhos:
        print(f"  +{gargalo:>4}  " + " -> ".join(nome(v) for v in caminho))

    print(f"Fluxo máximo: {resultado.valor} {unidade}")
    print("Conexões gargalo (corte mínimo, saturadas):")
    for u, v, cap in resultado.corte:
        print(f"  {nome(u)} -> {nome(v)}  (capacidade {cap})")
    print(f"Capacidade do corte: {resultado.capacidade_corte()} = fluxo máximo. "
          "Ampliar essas conexões é o que aumenta a transferência.")
