import heapq

# =============================================================================
# 5.1 Planejamento de deslocamentos - Algoritmo de Dijkstra
# -----------------------------------------------------------------------------
# Problema: dado um ponto de origem e um destino, encontrar o percurso de
# MENOR CUSTO TOTAL (soma dos pesos das arestas). No nosso modelo o peso
# padrao e o combustivel gasto em cada rota (atributo "custo" da aresta).
#
# Ideia do algoritmo (slides "Caminhos Minimos"):
#   - dist[v] guarda o menor custo CONHECIDO ate agora da origem ate v
#     (comeca em infinito, exceto dist[origem] = 0);
#   - A cada passo retiramos da FILA DE PRIORIDADE (min-heap) o vertice ainda
#     nao fechado com a menor distancia. Essa distancia e definitiva: como os
#     pesos nao sao negativos, nenhum outro caminho pode ficar mais barato
#     (escolha gulosa irreversivel, por isso o vertice e "fechado");
#   - Em seguida RELAXAMOS as arestas que saem dele:
#         se dist[u] + peso(u, v) < dist[v]:
#             dist[v] = dist[u] + peso(u, v)
#             anterior[v] = u          (lembra por onde chegamos em v)
#   - O caminho e reconstruido no final seguindo anterior[] do destino ate a
#     origem e invertendo a lista.
#
# Exemplo:
#        A --1-- B --1-- C            Caminho direto A -> C custa 5,
#         \_____________/             mas A -> B -> C custa 2.
#                5
#
# Complexidade com min-heap: O((V + E) log V).
# Limitacao: nao funciona com pesos negativos (Dijkstra fecharia um vertice
# cedo demais). No nosso modelo combustivel nunca e negativo, e o codigo
# verifica isso antes de rodar.
#
# Observacao sobre o heap: o heapq do Python nao tem "diminuir chave". Quando
# dist[v] melhora, inserimos (nova_dist, v) de novo; a entrada antiga fica
# no heap e e ignorada quando sair (v ja estara fechado). Isso e chamado de
# "remocao preguicosa" e nao muda a complexidade assintotica.
# =============================================================================

INFINITO = float("inf")


class ResultadoCaminho:
    # Resultado de uma consulta origem -> destino.
    def __init__(self, origem, destino, custo, caminho, arestas, relaxacoes, fechados):
        self.origem = origem
        self.destino = destino
        self.custo = custo                  # custo total (INFINITO se nao ha caminho)
        self.caminho = caminho              # lista de ids [origem, ..., destino] ou [] se nao ha
        self.arestas = arestas              # arestas usadas, na ordem do percurso
        self.relaxacoes = relaxacoes        # metrica: quantas vezes dist[] melhorou
        self.fechados = fechados            # metrica: vertices fechados ate achar o destino

    @property
    def encontrado(self):
        return bool(self.caminho)

    def distancia_total(self):
        # Soma das distancias fisicas (km) das rotas usadas.
        return sum(a.distancia for a in self.arestas)


def dijkstra(grafo, origem, atributo="custo", destino=None):
    # Calcula o menor custo da origem ate todos os vertices alcancaveis.
    # Se "destino" for informado, para assim que ele for fechado (a distancia
    # dele ja e definitiva, nao precisamos continuar).
    # Devolve (dist, anterior, relaxacoes, fechados).
    if not grafo.existe_vertice(origem):
        raise KeyError(f"Vertice de origem inexistente: {origem}")

    # Dijkstra exige pesos nao negativos (verificacao O(E)).
    for a in grafo.arestas():
        if a.peso(atributo) < 0:
            raise ValueError(f"Peso negativo em {a}: Dijkstra nao se aplica.")

    dist = {v: INFINITO for v in grafo.lista_vertices()}
    anterior = {v: None for v in grafo.lista_vertices()}
    fechado = set()
    dist[origem] = 0
    heap = [(0, origem)]          # fila de prioridade: (distancia, vertice)
    relaxacoes = 0

    while heap:
        d, u = heapq.heappop(heap)          # vertice aberto de menor distancia: O(log V)
        if u in fechado:
            continue                        # entrada antiga (remocao preguicosa)
        fechado.add(u)
        if u == destino:
            break                           # distancia ao destino ja e definitiva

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
    # Segue os ponteiros "anterior" do destino ate a origem: O(V).
    caminho = []
    atual = destino
    while atual is not None:
        caminho.append(atual)
        if atual == origem:
            break
        atual = anterior[atual]
    caminho.reverse()
    # Se a cadeia nao chegou na origem, o destino nao e alcancavel.
    return caminho if caminho and caminho[0] == origem else []


def menor_caminho(grafo, origem, destino, atributo="custo"):
    # Interface principal do 5.1: menor percurso entre dois pontos.
    if not grafo.existe_vertice(destino):
        raise KeyError(f"Vertice de destino inexistente: {destino}")

    dist, anterior, relaxacoes, fechados = dijkstra(grafo, origem, atributo, destino)
    if dist[destino] == INFINITO:
        # Nao existe percurso: os dois pontos estao em componentes diferentes.
        return ResultadoCaminho(origem, destino, INFINITO, [], [], relaxacoes, fechados)

    caminho = reconstruir_caminho(anterior, origem, destino)
    arestas = [grafo.aresta(caminho[i], caminho[i + 1]) for i in range(len(caminho) - 1)]
    return ResultadoCaminho(origem, destino, dist[destino], caminho, arestas, relaxacoes, fechados)


def imprimir_percurso(grafo, resultado, unidade="t de combustível", algoritmo="Dijkstra"):
    # Apresenta o resultado no contexto da missao.
    nome_o, nome_d = grafo.rotulo(resultado.origem), grafo.rotulo(resultado.destino)
    print(f"\n--- Percurso de menor custo: {nome_o} -> {nome_d} ---")
    if not resultado.encontrado:
        print(f"Não existe rota entre {nome_o} e {nome_d} na rede atual.")
        return

    print(f"  {'Trecho':<32}{'Custo':>8}{'Acumulado':>11}")
    acumulado = 0
    for i in range(len(resultado.caminho) - 1):
        # Em grafo nao direcionado a aresta pode estar guardada "ao contrario"
        # (origem/destino trocados), por isso o sentido vem do caminho.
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
