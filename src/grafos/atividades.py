from collections import deque

from grafos.grafo import Grafo
from grafos.analise import detectar_ciclo_direcionado

# 5.2 Organizacao de atividades - ordenacao topologica (Kahn).
# Aresta u -> v = "u tem que terminar antes de v comecar".
# Se sobrar atividade com grau de entrada > 0, existe dependencia circular.
# Usamos Kahn porque ele ja diz quais atividades ficaram bloqueadas; o ciclo
# em si e achado com a DFS de 3 cores do 5.5. O(V + E).
# Com a ordem pronta tambem calculamos o cronograma e o caminho critico.


class ResultadoOrdenacao:
    def __init__(self, ordem, bloqueadas, ciclo):
        self.ordem = ordem
        self.bloqueadas = bloqueadas
        self.ciclo = ciclo              # None se nao tem ciclo

    @property
    def valida(self):
        return not self.bloqueadas


def nova_rede_atividades():
    # mesma classe Grafo das rotas, so que direcionada
    return Grafo(direcionado=True)


def adicionar_atividade(grafo, id_atividade, descricao, duracao):
    # duracao em dias
    grafo.adicionar_vertice(id_atividade, rotulo=descricao, duracao=duracao)


def adicionar_dependencia(grafo, antes, depois):
    for atividade in (antes, depois):
        if not grafo.existe_vertice(atividade):
            raise KeyError(f"Atividade inexistente: {atividade}")
    grafo.adicionar_aresta(antes, depois)


def ordenar_atividades(grafo):
    grau_entrada = grafo.graus_entrada()
    fila = deque(v for v in grafo.lista_vertices() if grau_entrada[v] == 0)
    ordem = []

    while fila:
        u = fila.popleft()
        ordem.append(u)
        for v, _ in grafo.vizinhos(u):
            grau_entrada[v] -= 1
            if grau_entrada[v] == 0:
                fila.append(v)

    # quem nao chegou a grau 0 esta num ciclo ou depende de um
    bloqueadas = [v for v in grafo.lista_vertices() if grau_entrada[v] > 0]
    ciclo = detectar_ciclo_direcionado(grafo) if bloqueadas else None
    return ResultadoOrdenacao(ordem, bloqueadas, ciclo)


def calcular_cronograma(grafo, ordem):
    # Inicio mais cedo de cada atividade e caminho critico. O(V + E).
    inicio = {v: 0 for v in ordem}
    critico_anterior = {v: None for v in ordem}
    for u in ordem:
        fim_u = inicio[u] + grafo.dado(u, "duracao", 0)
        for v, _ in grafo.vizinhos(u):
            if fim_u > inicio[v]:
                inicio[v] = fim_u
                critico_anterior[v] = u

    fim = {v: inicio[v] + grafo.dado(v, "duracao", 0) for v in ordem}
    duracao_total = max(fim.values(), default=0)

    # volta da atividade que termina por ultimo
    caminho = []
    atual = max(ordem, key=lambda v: fim[v]) if ordem else None
    while atual is not None:
        caminho.append(atual)
        atual = critico_anterior[atual]
    caminho.reverse()
    return inicio, fim, duracao_total, caminho


def imprimir_ordenacao(grafo, resultado):
    print("\n--- Sequência de execução das atividades ---")
    if not resultado.valida:
        print("As dependências são INCOMPATÍVEIS: não existe sequência válida.")
        print(f"Atividades executáveis antes do bloqueio: {len(resultado.ordem)}")
        print("Atividades bloqueadas: " +
              ", ".join(grafo.rotulo(v) for v in resultado.bloqueadas))
        if resultado.ciclo:
            print("Dependência circular: " +
                  " -> ".join(grafo.rotulo(v) for v in resultado.ciclo))
        return

    inicio, fim, total, critico = calcular_cronograma(grafo, resultado.ordem)
    print(f"  {'#':>2}  {'Atividade':<38}{'Dur.':>5}{'Início':>8}{'Fim':>6}")
    for i, v in enumerate(resultado.ordem, 1):
        marca = " *" if v in critico else ""
        print(f"  {i:>2}  {grafo.rotulo(v):<38}{grafo.dado(v, 'duracao', 0):>5}"
              f"{inicio[v]:>8}{fim[v]:>6}{marca}")
    print(f"Duração mínima da missão: {total} dias (* = caminho crítico)")


def montar_atividades_missao(nome_destino="destino", dias_viagem=180, com_conflito=False):
    # Atividades de uma missao ate o destino; dias_viagem vem da rota do 5.1.
    g = nova_rede_atividades()
    atividades = [
        ("selecao",     "Selecionar destino e carga",           2),
        ("rota",        "Calcular rota de menor custo (5.1)",    1),
        ("rede",        "Planejar rede de comunicação (5.3)",    2),
        ("montagem",    "Montar a sonda",                       30),
        ("testes",      "Testar sistemas da sonda",              7),
        ("antenas",     "Instalar antenas de retransmissão",    10),
        ("abastecer",   "Abastecer combustível",                 3),
        ("lancamento",  "Lançamento da Terra",                   1),
        ("cruzeiro",    f"Viagem até {nome_destino}",   dias_viagem),
        ("orbita",      "Inserção orbital",                      2),
        ("pouso",       "Pouso",                                 1),
        ("coleta",      "Coleta de amostras",                   14),
        ("transmissao", "Transmitir dados para a Terra",         3),
    ]
    for id_atv, descricao, dias in atividades:
        adicionar_atividade(g, id_atv, descricao, dias)

    dependencias = [
        ("selecao", "rota"), ("selecao", "rede"), ("selecao", "montagem"),
        ("montagem", "testes"), ("rota", "abastecer"), ("testes", "abastecer"),
        ("rede", "antenas"), ("abastecer", "lancamento"), ("antenas", "lancamento"),
        ("lancamento", "cruzeiro"), ("cruzeiro", "orbita"), ("orbita", "pouso"),
        ("pouso", "coleta"), ("coleta", "transmissao"), ("antenas", "transmissao"),
    ]
    for antes, depois in dependencias:
        adicionar_dependencia(g, antes, depois)

    if com_conflito:
        # coleta -> testes fecha um ciclo (testes -> ... -> coleta -> testes)
        adicionar_dependencia(g, "coleta", "testes")
    return g
