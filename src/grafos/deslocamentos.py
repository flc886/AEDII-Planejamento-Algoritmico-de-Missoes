import heapq

# 5.1 Planejamento de deslocamentos - Dijkstra com min-heap.
# Peso padrao = combustivel da rota. O((V + E) log V).
# Nao aceita peso negativo (o codigo confere antes de rodar).
# O heapq nao tem "diminuir chave", entao quando dist[v] melhora o vertice e
# inserido de novo e a entrada velha e ignorada quando sair (ja esta fechado).

INFINITO = float("inf")


class ResultadoCaminho:
    def __init__(self, origem, destino, custo, caminho, arestas, relaxacoes, fechados):
        self.origem = origem
        self.destino = destino
        self.custo = custo                  # INFINITO se nao ha caminho
        self.caminho = caminho              # [] se nao ha caminho
        self.arestas = arestas
        self.relaxacoes = relaxacoes
        self.fechados = fechados

    @property
    def encontrado(self):
        return bool(self.caminho)

    def distancia_total(self):
        return sum(a.distancia for a in self.arestas)


def dijkstra(grafo, origem, atributo="custo", destino=None):
    # Se tiver destino, para quando ele for fechado.
    # Retorna (dist, anterior, relaxacoes, fechados).
    if not grafo.existe_vertice(origem):
        raise KeyError(f"Vertice de origem inexistente: {origem}")

    for a in grafo.arestas():
        if a.peso(atributo) < 0:
            raise ValueError(f"Peso negativo em {a}: Dijkstra nao se aplica.")

    dist = {v: INFINITO for v in grafo.lista_vertices()}
    anterior = {v: None for v in grafo.lista_vertices()}
    fechado = set()
    dist[origem] = 0
    heap = [(0, origem)]          # (distancia, vertice)
    relaxacoes = 0

    while heap:
        d, u = heapq.heappop(heap)
        if u in fechado:
            continue                        # entrada antiga
        fechado.add(u)
        if u == destino:
            break

        for v, aresta in grafo.vizinhos(u):
            if v in fechado:
                continue
            nova = d + aresta.peso(atributo)
            if nova < dist[v]:              # relaxamento
                dist[v] = nova
                anterior[v] = u
                relaxacoes += 1
                heapq.heappush(heap, (nova, v))

    return dist, anterior, relaxacoes, len(fechado)


def reconstruir_caminho(anterior, origem, destino):
    caminho = []
    atual = destino
    while atual is not None:
        caminho.append(atual)
        if atual == origem:
            break
        atual = anterior[atual]
    caminho.reverse()
    return caminho if caminho and caminho[0] == origem else []


def menor_caminho(grafo, origem, destino, atributo="custo"):
    if not grafo.existe_vertice(destino):
        raise KeyError(f"Vertice de destino inexistente: {destino}")

    dist, anterior, relaxacoes, fechados = dijkstra(grafo, origem, atributo, destino)
    if dist[destino] == INFINITO:
        # origem e destino em componentes diferentes
        return ResultadoCaminho(origem, destino, INFINITO, [], [], relaxacoes, fechados)

    caminho = reconstruir_caminho(anterior, origem, destino)
    arestas = [grafo.aresta(caminho[i], caminho[i + 1]) for i in range(len(caminho) - 1)]
    return ResultadoCaminho(origem, destino, dist[destino], caminho, arestas, relaxacoes, fechados)


def imprimir_percurso(grafo, resultado, unidade="t de combustível", algoritmo="Dijkstra"):
    nome_o, nome_d = grafo.rotulo(resultado.origem), grafo.rotulo(resultado.destino)
    print(f"\n--- Percurso de menor custo: {nome_o} -> {nome_d} ---")
    if not resultado.encontrado:
        print(f"Não existe rota entre {nome_o} e {nome_d} na rede atual.")
        return

    print(f"  {'Trecho':<32}{'Custo':>8}{'Acumulado':>11}")
    acumulado = 0
    for i in range(len(resultado.caminho) - 1):
        # o sentido vem do caminho (a aresta pode estar guardada invertida)
        u, v = resultado.caminho[i], resultado.caminho[i + 1]
        a = resultado.arestas[i]
        acumulado += a.custo
        trecho = f"{grafo.rotulo(u)} -> {grafo.rotulo(v)}"
        print(f"  {trecho:<32}{a.custo:>8.2f}{acumulado:>11.2f}")

    print(f"Percurso: {' -> '.join(grafo.rotulo(v) for v in resultado.caminho)}")
    print(f"Custo total: {resultado.custo:.2f} {unidade} | "
          f"Distância: {resultado.distancia_total():,.0f} km | "
          f"Saltos: {len(resultado.arestas)}")
    print(f"({algoritmo} fechou {resultado.fechados} vértices e fez {resultado.relaxacoes} relaxamentos)")
