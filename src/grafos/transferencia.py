# 5.4 Transferencia de recursos - Ford-Fulkerson com DFS.
# Procura caminhos aumentantes no grafo residual ate nao ter mais.
# No final, os vertices alcancaveis da fonte no residual dao o corte minimo
# (as conexoes gargalo). No grafo nao direcionado cada conexao vale nos dois
# sentidos. O(E * f*), por isso as capacidades sao inteiras.


class ResultadoFluxo:
    def __init__(self, fonte, sumidouro, valor, fluxos, caminhos, lado_fonte, corte):
        self.fonte = fonte
        self.sumidouro = sumidouro
        self.valor = valor                  # fluxo maximo
        self.fluxos = fluxos                # (u, v) -> fluxo
        self.caminhos = caminhos            # [(caminho, gargalo)]
        self.lado_fonte = lado_fonte
        self.corte = corte                  # [(u, v, capacidade)]

    def capacidade_corte(self):
        return sum(c for _, _, c in self.corte)


def _montar_residual(grafo):
    # residual[u][v] = capacidade que ainda sobra
    residual = {v: {} for v in grafo.lista_vertices()}
    for a in grafo.arestas():
        if a.capacidade < 0:
            raise ValueError(f"Capacidade negativa em {a}")
        u, v = a.origem, a.destino
        residual[u][v] = residual[u].get(v, 0) + a.capacidade
        # reversa: 0 no direcionado, capacidade cheia no nao direcionado
        residual[v][u] = residual[v].get(u, 0) + (0 if grafo.direcionado else a.capacidade)
    return residual


def _dfs_caminho(residual, u, sumidouro, visitados, caminho):
    visitados.add(u)
    caminho.append(u)
    if u == sumidouro:
        return True
    for v, cap in residual[u].items():
        if cap > 0 and v not in visitados:
            if _dfs_caminho(residual, v, sumidouro, visitados, caminho):
                return True
    caminho.pop()
    return False


def ford_fulkerson(grafo, fonte, sumidouro):
    for v in (fonte, sumidouro):
        if not grafo.existe_vertice(v):
            raise KeyError(f"Vertice inexistente: {v}")
    if fonte == sumidouro:
        raise ValueError("Fonte e sumidouro devem ser diferentes.")

    residual = _montar_residual(grafo)
    original = {u: dict(vs) for u, vs in residual.items()}
    valor = 0
    caminhos = []

    while True:
        caminho = []
        if not _dfs_caminho(residual, fonte, sumidouro, set(), caminho):
            break

        pares = list(zip(caminho, caminho[1:]))
        gargalo = min(residual[u][v] for u, v in pares)

        for u, v in pares:
            residual[u][v] -= gargalo
            residual[v][u] += gargalo
        valor += gargalo
        caminhos.append((caminho, gargalo))

    fluxos = {}
    for u in residual:
        for v in residual[u]:
            enviado = original[u][v] - residual[u][v]
            if enviado > 0:
                fluxos[(u, v)] = enviado

    # corte minimo: o que ainda e alcancavel a partir da fonte
    lado_fonte = set()
    _dfs_caminho(residual, fonte, None, lado_fonte, [])
    corte = []
    for a in grafo.arestas():
        for u, v in ((a.origem, a.destino), (a.destino, a.origem)):
            if grafo.direcionado and u != a.origem:
                continue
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
