from collections import deque

from grafos.grafo import Grafo
from grafos.analise import detectar_ciclo_direcionado

# =============================================================================
# 5.2 Organizacao de atividades - Ordenacao Topologica (Algoritmo de Kahn)
# -----------------------------------------------------------------------------
# As atividades da missao formam um GRAFO DIRECIONADO: a aresta u -> v
# significa "u precisa terminar antes de v comecar" (u e pre-requisito de v).
#
# Uma ORDEM TOPOLOGICA e uma sequencia de todos os vertices em que, para toda
# aresta u -> v, u aparece antes de v. Ela so existe se o grafo NAO tiver
# ciclos (DAG). Um ciclo e uma dependencia circular: cada atividade do ciclo
# espera outra do proprio ciclo, e nenhuma consegue comecar (bloqueio).
#
# Algoritmo de Kahn (slides "Deteccao de Ciclos e Ordem Topologica"):
#   1. Calcula o grau de entrada de cada vertice (quantos pre-requisitos ele tem);
#   2. Coloca na FILA todos os vertices com grau de entrada 0 (podem comecar ja);
#   3. Enquanto a fila nao estiver vazia: remove u, coloca u na ordem final e
#      "conclui" u, diminuindo o grau de entrada de cada sucessor. Quem chegar
#      a 0 entra na fila;
#   4. Se a ordem final tiver MENOS que V vertices, sobrou alguem que nunca
#      chegou a grau 0: o grafo tem pelo menos um ciclo.
#
# Exemplo:   Montar sonda -> Testar -> Lancar        Kahn: [Montar, Rota, Testar, Lancar]
#            Calcular rota ----------^               (Montar e Rota comecam com grau 0)
#
# Escolhemos Kahn (e nao a DFS com pilha de resultado) porque ele diz
# diretamente QUAIS atividades ficaram bloqueadas. Para mostrar o ciclo
# exato que causa o bloqueio usamos a DFS de 3 cores do topico 5.5.
#
# Complexidade: O(V + E) (cada vertice entra uma vez na fila e cada aresta e
# percorrida uma vez).
#
# Com a ordem em maos calculamos tambem o CRONOGRAMA: o inicio mais cedo de
# cada atividade e o maior termino entre seus pre-requisitos. Percorrer na
# ordem topologica garante que os pre-requisitos ja foram calculados. A
# sequencia de atividades que define a duracao total e o CAMINHO CRITICO:
# atrasar qualquer uma delas atrasa a missao inteira.
# =============================================================================


class ResultadoOrdenacao:
    def __init__(self, ordem, bloqueadas, ciclo):
        self.ordem = ordem              # sequencia valida (completa so se valida=True)
        self.bloqueadas = bloqueadas    # atividades que nunca puderam comecar
        self.ciclo = ciclo              # um ciclo que causa o bloqueio (ou None)

    @property
    def valida(self):
        return not self.bloqueadas


def nova_rede_atividades():
    # As atividades usam a MESMA classe Grafo das rotas, agora direcionada.
    return Grafo(direcionado=True)


def adicionar_atividade(grafo, id_atividade, descricao, duracao):
    # duracao em dias, guardada como atributo do vertice
    grafo.adicionar_vertice(id_atividade, rotulo=descricao, duracao=duracao)


def adicionar_dependencia(grafo, antes, depois):
    # "antes" precisa terminar para "depois" comecar (aresta antes -> depois)
    for atividade in (antes, depois):
        if not grafo.existe_vertice(atividade):
            raise KeyError(f"Atividade inexistente: {atividade}")
    grafo.adicionar_aresta(antes, depois)


def ordenar_atividades(grafo):
    # Algoritmo de Kahn.
    grau_entrada = grafo.graus_entrada()                    # passo 1: O(V + E)
    fila = deque(v for v in grafo.lista_vertices() if grau_entrada[v] == 0)   # passo 2
    ordem = []

    while fila:                                             # passo 3
        u = fila.popleft()
        ordem.append(u)
        for v, _ in grafo.vizinhos(u):
            grau_entrada[v] -= 1        # u concluida: v tem um pre-requisito a menos
            if grau_entrada[v] == 0:
                fila.append(v)

    # passo 4: quem nunca chegou a grau 0 esta em um ciclo ou depende de um
    bloqueadas = [v for v in grafo.lista_vertices() if grau_entrada[v] > 0]
    ciclo = detectar_ciclo_direcionado(grafo) if bloqueadas else None
    return ResultadoOrdenacao(ordem, bloqueadas, ciclo)


def calcular_cronograma(grafo, ordem):
    # Inicio mais cedo de cada atividade e caminho critico (so para DAGs).
    # Programacao sobre a ordem topologica: O(V + E).
    inicio = {v: 0 for v in ordem}
    critico_anterior = {v: None for v in ordem}     # pre-requisito que "segura" v
    for u in ordem:
        fim_u = inicio[u] + grafo.dado(u, "duracao", 0)
        for v, _ in grafo.vizinhos(u):
            if fim_u > inicio[v]:
                inicio[v] = fim_u
                critico_anterior[v] = u

    fim = {v: inicio[v] + grafo.dado(v, "duracao", 0) for v in ordem}
    duracao_total = max(fim.values(), default=0)

    # Caminho critico: parte da atividade que termina por ultimo e volta pelos
    # pre-requisitos que determinaram cada inicio.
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


# =============================================================================
# Atividades da missao (dados de exemplo do dominio)
# =============================================================================

def montar_atividades_missao(nome_destino="destino", dias_viagem=180, com_conflito=False):
    # Rede de atividades de uma missao da Terra ate o destino escolhido.
    # As etapas de planejamento usam as outras funcionalidades do sistema
    # (guloso/programacao dinamica, 5.1 e 5.3), mostrando a integracao.
    # dias_viagem pode vir do percurso calculado no 5.1.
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
        # Erro de planejamento: exigir os dados da coleta para testar a sonda.
        # Testes -> ... -> Coleta -> Testes forma uma dependencia circular.
        adicionar_dependencia(g, "coleta", "testes")
    return g
