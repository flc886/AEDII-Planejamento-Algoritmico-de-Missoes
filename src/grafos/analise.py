from collections import deque

# 5.5 Analise das relacoes: graus/hubs, componentes conexos (BFS), ciclos
# (DFS; 3 cores no direcionado), pontos de falha unica e teste de arvore.
# BFS e DFS sao O(V + E); os pontos criticos sao O(V * (V + E)), tranquilo
# para a rede da missao que tem poucas dezenas de vertices.

BRANCO, CINZA, PRETO = 0, 1, 2


# ---------- Graus ----------

def graus(grafo):
    return {v: grafo.grau(v) for v in grafo.lista_vertices()}


def hubs(grafo, quantidade=5):
    g = graus(grafo)
    return sorted(g.items(), key=lambda par: (-par[1], grafo.rotulo(par[0])))[:quantidade]


def densidade(grafo):
    # arestas existentes / arestas possiveis
    v, e = grafo.qtd_vertices(), grafo.qtd_arestas()
    if v < 2:
        return 0.0
    maximo = v * (v - 1) if grafo.direcionado else v * (v - 1) / 2
    return e / maximo


# ---------- Conectividade (BFS) ----------

def bfs(grafo, origem, ignorar=None):
    # Retorna {vertice: saltos ate a origem}.
    # "ignorar" faz de conta que o vertice foi removido (vertices criticos).
    nivel = {origem: 0}
    fila = deque([origem])
    while fila:
        u = fila.popleft()
        for v, _ in grafo.vizinhos(u):
            if v != ignorar and v not in nivel:
                nivel[v] = nivel[u] + 1
                fila.append(v)
    return nivel


def componentes_conexos(grafo, ignorar=None):
    # cada BFS acha um componente inteiro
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
    # Vertices que, removidos, aumentam o numero de componentes.
    # Retorna (vertice, quantos ficariam isolados).
    base = len(componentes_conexos(grafo))
    criticos = []
    for v in grafo.lista_vertices():
        comps = componentes_conexos(grafo, ignorar=v)
        if len(comps) > base:
            maior = max(len(c) for c in comps)
            isolados = sum(len(c) for c in comps) - maior
            criticos.append((v, isolados))
    criticos.sort(key=lambda par: (-par[1], grafo.rotulo(par[0])))
    return criticos


# ---------- Ciclos (DFS) ----------

def _ciclo_direcionado(pai, inicio, fim):
    # a aresta fim -> inicio fecha o ciclo; o resto vem dos pais da DFS
    ciclo = [fim]
    while ciclo[-1] != inicio:
        ciclo.append(pai[ciclo[-1]])
    ciclo.reverse()
    ciclo.append(inicio)
    return ciclo


def detectar_ciclo_nao_direcionado(grafo):
    # DFS iterativa verificando o pai. Retorna [v1, ..., v1] ou None.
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
                    pai[v] = u
                    pilha.append(v)
                elif v != pai[u] and pai.get(v) != u:
                    # ja visitado e nao e pai nem filho direto: ciclo
                    return _ciclo_por_ancestral(pai, u, v)
    return None


def _ciclo_por_ancestral(pai, u, v):
    # aresta (u, v) + caminhos de u e v ate o ancestral comum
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
    ciclo = ancestrais_u[:ancestrais_u.index(comum) + 1]
    ciclo.reverse()
    ciclo += caminho_v
    ciclo.append(comum)
    return ciclo


def detectar_ciclo_direcionado(grafo):
    # DFS com 3 cores (branco, cinza, preto). Retorna o ciclo ou None se for DAG.
    cor = {v: BRANCO for v in grafo.lista_vertices()}
    pai = {}

    def visitar(u):
        cor[u] = CINZA
        for v, _ in grafo.vizinhos(u):
            if cor[v] == CINZA:
                # vizinho cinza = aresta de retorno
                return _ciclo_direcionado(pai, v, u)
            if cor[v] == BRANCO:
                pai[v] = u
                ciclo = visitar(v)
                if ciclo:
                    return ciclo
        cor[u] = PRETO
        return None

    for v in grafo.lista_vertices():
        if cor[v] == BRANCO:
            pai[v] = None
            ciclo = visitar(v)
            if ciclo:
                return ciclo
    return None


def eh_arvore(grafo):
    # conexo e sem ciclos
    return (eh_conexo(grafo)
            and grafo.qtd_arestas() == grafo.qtd_vertices() - 1
            and detectar_ciclo_nao_direcionado(grafo) is None)


# ---------- Relatorio ----------

def analisar_rede(grafo, origem=None):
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
