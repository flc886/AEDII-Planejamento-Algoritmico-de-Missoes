import heapq
from grafos.deslocamentos import ResultadoCaminho, reconstruir_caminho, INFINITO

# Funcionalidade adicional - Opcao B: busca A*


def a_estrela(grafo, origem, destino, heuristica, atributo="custo"):
    # heuristica(v) -> estimativa do custo de v ate o destino
    for v in (origem, destino):
        if not grafo.existe_vertice(v):
            raise KeyError(f"Vertice inexistente: {v}")

    g = {origem: 0}
    anterior = {origem: None}
    fechado = set()
    heap = [(heuristica(origem), 0, origem)]        # (f, g, vertice)
    relaxacoes = 0

    while heap:
        _, custo, u = heapq.heappop(heap)
        if u in fechado:
            continue
        fechado.add(u)
        if u == destino:
            break
        for v, aresta in grafo.vizinhos(u):
            novo = custo + aresta.peso(atributo)
            if v not in fechado and novo < g.get(v, INFINITO):
                g[v], anterior[v] = novo, u
                relaxacoes += 1
                heapq.heappush(heap, (novo + heuristica(v), novo, v))

    if destino not in fechado:
        return ResultadoCaminho(origem, destino, INFINITO, [], [], relaxacoes, len(fechado))
    caminho = reconstruir_caminho(anterior, origem, destino)
    arestas = [grafo.aresta(a, b) for a, b in zip(caminho, caminho[1:])]
    return ResultadoCaminho(origem, destino, g[destino], caminho, arestas, relaxacoes, len(fechado))
