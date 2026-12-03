from collections import deque

# =============================================================================
# 5.5 Analise das relacoes (estrutura da rede)
# -----------------------------------------------------------------------------
# Conjunto de analises feitas com BUSCAS em grafos (BFS e DFS, slides "Grafos"
# e "Deteccao de Ciclos e Ordem Topologica"):
#
#   1. GRAUS: quantas conexoes cada elemento tem. Vertices de grau alto sao
#      os "hubs" da rede (ex.: Jupiter, ligado a varias luas e planetas). Uma
#      falha em um hub afeta muitas rotas.
#
#   2. CONECTIVIDADE (BFS): um grafo e CONEXO se existe caminho entre
#      qualquer par de vertices. Cada BFS a partir de um vertice ainda nao
#      visitado descobre um COMPONENTE CONEXO inteiro. Se a rede tiver mais de
#      um componente, existem destinos inalcancaveis a partir da Terra.
#
#   3. CICLOS (DFS):
#      - Nao direcionado: DFS com verificacao de pais. Se a busca encontra um
#        vizinho ja visitado que NAO e o pai do vertice atual, ha um ciclo.
#        Na rede de rotas, um ciclo significa ROTA ALTERNATIVA (redundancia).
#      - Direcionado: DFS com a regra das 3 cores:
#            BRANCO = nao visitado
#            CINZA  = visitado, ainda na pilha de recursao
#            PRETO  = finalizado
#        Encontrar um vizinho CINZA significa voltar para um vertice do caminho
#        atual: ha um ciclo. Em dependencias de atividades (5.2) um ciclo e
#        um bloqueio (nenhuma atividade do ciclo consegue comecar).
#
#   4. VERTICES CRITICOS (pontos de falha unica): vertices cuja remocao
#      desconecta a rede. Testamos removendo um vertice por vez e contando os
#      componentes com BFS: O(V * (V + E)), aceitavel para a rede da missao
#      (algumas dezenas de vertices).
#
#   5. ARVORE: um grafo nao direcionado e uma arvore se e conexo e sem ciclos
#      (equivalente: conexo e com V - 1 arestas). Serve para conferir que a
#      infraestrutura do 5.3 (Kruskal) e de fato uma arvore geradora.
#
# BFS e DFS visitam cada vertice e cada aresta uma vez: O(V + E).
# =============================================================================

BRANCO, CINZA, PRETO = 0, 1, 2


# =============================================================================
# Graus
# =============================================================================

def graus(grafo):
    # {vertice: grau}. Em grafo direcionado e o grau de SAIDA. O(V).
    return {v: grafo.grau(v) for v in grafo.lista_vertices()}


def hubs(grafo, quantidade=5):
    # Vertices com mais conexoes (ordenados por grau, depois por nome).
    g = graus(grafo)
    return sorted(g.items(), key=lambda par: (-par[1], grafo.rotulo(par[0])))[:quantidade]


def densidade(grafo):
    # Fracao das arestas possiveis que existem. Nao direcionado: E / (V(V-1)/2).
    v, e = grafo.qtd_vertices(), grafo.qtd_arestas()
    if v < 2:
        return 0.0
    maximo = v * (v - 1) if grafo.direcionado else v * (v - 1) / 2
    return e / maximo


# =============================================================================
# Conectividade (BFS)
# =============================================================================

def bfs(grafo, origem, ignorar=None):
    # Busca em largura a partir de "origem". Devolve {vertice: saltos}, ou seja,
    # quantas arestas separam cada vertice alcancado da origem.
    # "ignorar" e um vertice tratado como removido (usado nos vertices criticos).
    # Em grafo direcionado segue apenas o sentido das arestas.
    nivel = {origem: 0}
    fila = deque([origem])
    while fila:
        u = fila.popleft()                  # FIFO: explora nivel por nivel
        for v, _ in grafo.vizinhos(u):
            if v != ignorar and v not in nivel:
                nivel[v] = nivel[u] + 1
                fila.append(v)
    return nivel


def componentes_conexos(grafo, ignorar=None):
    # Lista de componentes (cada um e uma lista de vertices). Para grafos
    # nao direcionados. Cada BFS descobre um componente inteiro: O(V + E).
    visitados = set()
    componentes = []
    for v in grafo.lista_vertices():
        if v == ignorar or v in visitados:
            continue
        componente = list(bfs(grafo, v, ignorar))
        visitados.update(componente)
        componentes.append(componente)
    return componentes


def eh_conexo(grafo):
    return grafo.qtd_vertices() > 0 and len(componentes_conexos(grafo)) == 1


def vertices_criticos(grafo):
    # Pontos de falha unica: vertices cuja remocao aumenta o numero de
    # componentes. Para cada um, informa quantos vertices ficariam isolados
    # da parte principal da rede.
    base = len(componentes_conexos(grafo))
    criticos = []
    for v in grafo.lista_vertices():
        comps = componentes_conexos(grafo, ignorar=v)
        if len(comps) > base:
            # vertices fora do maior componente = os que perdem o acesso
            maior = max(len(c) for c in comps)
            isolados = sum(len(c) for c in comps) - maior
            criticos.append((v, isolados))
    criticos.sort(key=lambda par: (-par[1], grafo.rotulo(par[0])))
    return criticos


# =============================================================================
# Ciclos (DFS)
# =============================================================================

def _ciclo_direcionado(pai, inicio, fim):
    # A aresta fim -> inicio fecha o ciclo; o resto do ciclo e o caminho da
    # DFS de "inicio" ate "fim", reconstruido seguindo os pais de tras pra frente.
    ciclo = [fim]
    while ciclo[-1] != inicio:
        ciclo.append(pai[ciclo[-1]])
    ciclo.reverse()             # inicio ... fim
    ciclo.append(inicio)        # fim -> inicio fecha o ciclo
    return ciclo


def detectar_ciclo_nao_direcionado(grafo):
    # DFS com verificacao de pais (versao iterativa, com pilha explicita, para
    # nao depender do limite de recursao do Python). Devolve a lista de
    # vertices de um ciclo [v1, v2, ..., v1] ou None se o grafo e aciclico.
    pai = {}
    for raiz in grafo.lista_vertices():
        if raiz in pai:
            continue
        pai[raiz] = None
        pilha = [raiz]
        while pilha:
            u = pilha.pop()
            for v, _ in grafo.vizinhos(u):
                if v not in pai:
                    pai[v] = u              # primeira visita: u e o pai de v
                    pilha.append(v)
                elif v != pai[u] and pai.get(v) != u:
                    # v ja visitado e nao e o pai de u (nem filho direto de
                    # u ainda na pilha): achamos um ciclo.
                    return _ciclo_por_ancestral(pai, u, v)
    return None


def _ciclo_por_ancestral(pai, u, v):
    # Ciclo formado pela aresta (u, v) + caminhos de u e v ate o ancestral
    # comum na arvore da DFS.
    ancestrais_u = []
    x = u
    while x is not None:
        ancestrais_u.append(x)
        x = pai[x]
    caminho_v = []
    x = v
    while x not in ancestrais_u:
        caminho_v.append(x)
        x = pai[x]
    comum = x
    ciclo = ancestrais_u[:ancestrais_u.index(comum) + 1]     # u ... comum
    ciclo.reverse()                                            # comum ... u
    ciclo += caminho_v                                         # ... v ...
    ciclo.append(comum)                                        # fecha o ciclo
    return ciclo


def detectar_ciclo_direcionado(grafo):
    # DFS com 3 cores. Devolve um ciclo [v1, ..., v1] ou None se for um DAG.
    # Versao recursiva (igual aos slides): a pilha de recursao do Python e a
    # "pilha" que guarda os vertices CINZA. Suficiente para as redes da missao.
    cor = {v: BRANCO for v in grafo.lista_vertices()}
    pai = {}

    def visitar(u):
        cor[u] = CINZA                      # entrou na pilha de recursao
        for v, _ in grafo.vizinhos(u):
            if cor[v] == CINZA:
                # v esta no caminho atual: aresta de retorno -> ciclo
                return _ciclo_direcionado(pai, v, u)
            if cor[v] == BRANCO:
                pai[v] = u
                ciclo = visitar(v)
                if ciclo:
                    return ciclo
        cor[u] = PRETO                      # saiu da pilha: finalizado
        return None

    for v in grafo.lista_vertices():
        if cor[v] == BRANCO:
            pai[v] = None
            ciclo = visitar(v)
            if ciclo:
                return ciclo
    return None


def eh_arvore(grafo):
    # Conexo e sem ciclos (equivale a conexo com V - 1 arestas).
    return (eh_conexo(grafo)
            and grafo.qtd_arestas() == grafo.qtd_vertices() - 1
            and detectar_ciclo_nao_direcionado(grafo) is None)


# =============================================================================
# Relatorio
# =============================================================================

def analisar_rede(grafo, origem=None):
    # Junta todas as analises em um dicionario (usado pelo relatorio e pelos testes).
    resultado = {
        "vertices": grafo.qtd_vertices(),
        "arestas": grafo.qtd_arestas(),
        "grau_medio": (sum(graus(grafo).values()) / grafo.qtd_vertices()) if grafo.qtd_vertices() else 0,
        "densidade": densidade(grafo),
        "hubs": hubs(grafo),
        "folhas": [v for v, g in graus(grafo).items() if g == 1],
    }
    if grafo.direcionado:
        resultado["ciclo"] = detectar_ciclo_direcionado(grafo)
    else:
        resultado["componentes"] = componentes_conexos(grafo)
        resultado["ciclo"] = detectar_ciclo_nao_direcionado(grafo)
        resultado["criticos"] = vertices_criticos(grafo)
    if origem is not None:
        resultado["saltos"] = bfs(grafo, origem)
    return resultado


def imprimir_analise(grafo, origem=None):
    r = analisar_rede(grafo, origem)
    nome = grafo.rotulo
    print("\n--- Análise da rede de exploração ---")
    print(f"Elementos: {r['vertices']} | Conexões: {r['arestas']} | "
          f"Grau médio: {r['grau_medio']:.2f} | Densidade: {r['densidade']:.3f}")

    print("Hubs (mais conexões): " +
          ", ".join(f"{nome(v)} ({g})" for v, g in r["hubs"]))
    print(f"Elementos com uma única conexão: {len(r['folhas'])} "
          f"({', '.join(nome(v) for v in r['folhas'][:8])}{'...' if len(r['folhas']) > 8 else ''})")

    if not grafo.direcionado:
        comps = r["componentes"]
        if len(comps) == 1:
            print("Conectividade: rede CONEXA (todo elemento alcança todos os outros).")
        else:
            print(f"Conectividade: {len(comps)} componentes isolados:")
            for c in comps:
                print("   - " + ", ".join(nome(v) for v in c))

    if r["ciclo"]:
        print("Ciclo encontrado: " + " -> ".join(nome(v) for v in r["ciclo"]))
        if not grafo.direcionado:
            print("   (existem rotas alternativas: a perda de uma conexão desse ciclo não isola ninguém)")
    else:
        print("Nenhum ciclo: a rede é acíclica.")

    if not grafo.direcionado:
        if r["criticos"]:
            print("Pontos de falha única (se ficarem fora do ar, isolam parte da rede):")
            for v, isolados in r["criticos"]:
                print(f"   - {nome(v)}: isola {isolados} elemento(s)")
        else:
            print("Nenhum ponto de falha única: a rede tolera a perda de qualquer elemento.")

    if origem is not None:
        saltos = r["saltos"]
        alcancados = len(saltos) - 1
        mais_longe = max(saltos.values()) if saltos else 0
        print(f"A partir de {nome(origem)}: {alcancados} elementos alcançáveis; "
              f"o mais distante está a {mais_longe} salto(s) "
              f"({', '.join(nome(v) for v, s in saltos.items() if s == mais_longe)}).")
    return r
