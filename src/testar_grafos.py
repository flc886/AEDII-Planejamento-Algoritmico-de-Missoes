# Testes do modulo de grafos (topico 5). Executar a partir de src/:
#     python testar_grafos.py
# Cada teste usa um grafo pequeno com resposta conhecida (exemplos classicos
# dos slides / do livro do Cormen) e, no final, a rede real do Sistema Solar.

from grafos.grafo import Grafo
from grafos.deslocamentos import menor_caminho, INFINITO
from grafos.atividades import (nova_rede_atividades, adicionar_atividade, adicionar_dependencia,
                               ordenar_atividades, calcular_cronograma, montar_atividades_missao)
from grafos.conexoes import kruskal, arvore_como_grafo, UnionFind
from grafos.transferencia import ford_fulkerson
from grafos.analise import (componentes_conexos, detectar_ciclo_nao_direcionado,
                            detectar_ciclo_direcionado, vertices_criticos, eh_arvore, bfs)
from grafos.integracao import montar_rede_exploracao, heuristica_custo
from grafos.deslocamentos import dijkstra

from aquisicao.armazenamento import Armazenamento
from aquisicao.mapeador import Mapeador
from estruturas.HashTable import TabelaHash


def ciclo_valido(grafo, ciclo):
    # O ciclo comeca e termina no mesmo vertice e cada passo e uma aresta real.
    return (ciclo[0] == ciclo[-1] and len(ciclo) >= 3
            and all(grafo.aresta(u, v) for u, v in zip(ciclo, ciclo[1:])))


# =============================================================================
# 5.6 - Representacao
# =============================================================================

def testar_grafo():
    g = Grafo()
    g.adicionar_aresta("a", "b", custo=2)
    g.adicionar_aresta("b", "c", custo=3)
    assert g.qtd_vertices() == 3 and g.qtd_arestas() == 2
    assert g.aresta("b", "a") is g.aresta("a", "b")         # nao direcionado: mesmo objeto
    assert len(g.arestas()) == 2                             # sem repeticao
    g.adicionar_aresta("a", "b", custo=5)                    # substitui, nao duplica
    assert g.qtd_arestas() == 2 and g.aresta("a", "b").custo == 5
    g.remover_vertice("b")
    assert g.qtd_arestas() == 0 and not g.existe_vertice("b")

    d = Grafo(direcionado=True)
    d.adicionar_aresta("x", "y")
    assert d.aresta("y", "x") is None and d.graus_entrada() == {"x": 0, "y": 1}
    d.remover_vertice("y")
    assert d.qtd_arestas() == 0
    print("Grafo (representação comum) .......... OK")


# =============================================================================
# 5.1 - Dijkstra
# =============================================================================

def testar_dijkstra():
    # Exemplo classico (Cormen): distancias esperadas a partir de s
    g = Grafo(direcionado=True)
    for u, v, w in [("s", "t", 10), ("s", "y", 5), ("t", "x", 1), ("t", "y", 2),
                    ("y", "t", 3), ("y", "x", 9), ("y", "z", 2), ("z", "s", 7),
                    ("z", "x", 6), ("x", "z", 4)]:
        g.adicionar_aresta(u, v, custo=w)
    esperado = {"s": 0, "t": 8, "x": 9, "y": 5, "z": 7}
    for v, custo in esperado.items():
        assert menor_caminho(g, "s", v).custo == custo, v
    r = menor_caminho(g, "s", "x")
    assert r.caminho == ["s", "y", "t", "x"]

    # Caminho direto caro x caminho indireto barato
    h = Grafo()
    h.adicionar_aresta("A", "C", custo=5)
    h.adicionar_aresta("A", "B", custo=1)
    h.adicionar_aresta("B", "C", custo=1)
    assert menor_caminho(h, "A", "C").caminho == ["A", "B", "C"]

    # Sem caminho (vertice isolado) e origem == destino
    h.adicionar_vertice("isolado")
    sem = menor_caminho(h, "A", "isolado")
    assert not sem.encontrado and sem.custo == INFINITO
    assert menor_caminho(h, "A", "A").caminho == ["A"]

    # Peso negativo e vertice inexistente sao rejeitados
    h.adicionar_aresta("C", "D", custo=-1)
    for chamada in (lambda: menor_caminho(h, "A", "D"), lambda: menor_caminho(h, "A", "Z")):
        try:
            chamada()
            assert False, "deveria ter lancado erro"
        except (ValueError, KeyError):
            pass
    print("5.1 Dijkstra ........................... OK")


# =============================================================================
# 5.2 - Ordenacao topologica (Kahn)
# =============================================================================

def ordem_respeita(grafo, ordem):
    posicao = {v: i for i, v in enumerate(ordem)}
    return all(posicao[a.origem] < posicao[a.destino] for a in grafo.arestas())


def testar_topologica():
    g = nova_rede_atividades()
    for atv, dur in [("a", 3), ("b", 2), ("c", 4), ("d", 1)]:
        adicionar_atividade(g, atv, atv.upper(), dur)
    for u, v in [("a", "c"), ("b", "c"), ("c", "d")]:
        adicionar_dependencia(g, u, v)
    r = ordenar_atividades(g)
    assert r.valida and len(r.ordem) == 4 and ordem_respeita(g, r.ordem)
    inicio, fim, total, critico = calcular_cronograma(g, r.ordem)
    assert inicio["c"] == 3 and total == 8 and critico == ["a", "c", "d"]

    # Ciclo: d -> a fecha a -> c -> d -> a
    adicionar_dependencia(g, "d", "a")
    r = ordenar_atividades(g)
    assert not r.valida and set(r.bloqueadas) == {"a", "c", "d"}
    assert r.ordem == ["b"] and ciclo_valido(g, r.ciclo)

    # Rede da missao: valida sem conflito e bloqueada com conflito
    missao = montar_atividades_missao("Marte", 200)
    r = ordenar_atividades(missao)
    assert r.valida and ordem_respeita(missao, r.ordem)
    conflito = ordenar_atividades(montar_atividades_missao("Marte", 200, com_conflito=True))
    assert not conflito.valida and "testes" in conflito.ciclo
    print("5.2 Ordenação topológica (Kahn) ........ OK")


# =============================================================================
# 5.3 - Kruskal
# =============================================================================

def testar_kruskal():
    uf = UnionFind(range(5))
    assert uf.unir(0, 1) and uf.unir(1, 2) and not uf.unir(0, 2)
    assert uf.encontrar(2) == uf.encontrar(0) and uf.qtdGrupos == 3

    # Exemplo classico (Cormen): AGM de peso 37
    g = Grafo()
    for u, v, w in [("a", "b", 4), ("a", "h", 8), ("b", "c", 8), ("b", "h", 11),
                    ("c", "d", 7), ("c", "f", 4), ("c", "i", 2), ("d", "e", 9),
                    ("d", "f", 14), ("e", "f", 10), ("f", "g", 2), ("g", "h", 1),
                    ("g", "i", 6), ("h", "i", 7)]:
        g.adicionar_aresta(u, v, custo=w)
    r = kruskal(g)
    assert r.custo_total == 37 and len(r.arestas) == 8 and r.conecta_tudo
    assert eh_arvore(arvore_como_grafo(g, r))

    # Grafo desconexo: floresta com 2 arvores
    g.adicionar_aresta("x", "y", custo=1)
    r = kruskal(g)
    assert r.grupos == 2 and r.custo_total == 38 and len(r.arestas) == 9
    print("5.3 Kruskal + Union-Find ............... OK")


# =============================================================================
# 5.4 - Ford-Fulkerson
# =============================================================================

def testar_ford_fulkerson():
    # Exemplo classico (Cormen): fluxo maximo 23
    g = Grafo(direcionado=True)
    for u, v, c in [("s", "v1", 16), ("s", "v2", 13), ("v1", "v3", 12), ("v2", "v1", 4),
                    ("v2", "v4", 14), ("v3", "v2", 9), ("v3", "t", 20), ("v4", "v3", 7),
                    ("v4", "t", 4)]:
        g.adicionar_aresta(u, v, capacidade=c)
    r = ford_fulkerson(g, "s", "t")
    assert r.valor == 23 and r.capacidade_corte() == 23
    assert "s" in r.lado_fonte and "t" not in r.lado_fonte

    # Conservacao de fluxo: o que entra em cada vertice interno sai dele
    for v in ["v1", "v2", "v3", "v4"]:
        entra = sum(f for (a, b), f in r.fluxos.items() if b == v)
        sai = sum(f for (a, b), f in r.fluxos.items() if a == v)
        assert entra == sai, v
    # Nenhuma aresta passa da capacidade
    assert all(f <= g.aresta(u, v).capacidade for (u, v), f in r.fluxos.items())

    # Nao direcionado e sem caminho
    h = Grafo()
    h.adicionar_aresta("s", "a", capacidade=10)
    h.adicionar_aresta("a", "t", capacidade=5)
    h.adicionar_aresta("s", "b", capacidade=5)
    h.adicionar_aresta("b", "t", capacidade=10)
    assert ford_fulkerson(h, "s", "t").valor == 10
    h.adicionar_vertice("isolado")
    assert ford_fulkerson(h, "s", "isolado").valor == 0
    print("5.4 Ford-Fulkerson + corte mínimo ...... OK")


# =============================================================================
# 5.5 - Analise
# =============================================================================

def testar_analise():
    # Caminho a - b - c: sem ciclo, b e ponto critico
    g = Grafo()
    g.adicionar_aresta("a", "b")
    g.adicionar_aresta("b", "c")
    assert detectar_ciclo_nao_direcionado(g) is None and eh_arvore(g)
    assert vertices_criticos(g) == [("b", 1)]
    assert bfs(g, "a") == {"a": 0, "b": 1, "c": 2}

    # Fechando o triangulo: ciclo e nenhum ponto critico
    g.adicionar_aresta("c", "a")
    ciclo = detectar_ciclo_nao_direcionado(g)
    assert ciclo_valido(g, ciclo) and not eh_arvore(g) and vertices_criticos(g) == []

    # Dois componentes
    g.adicionar_aresta("x", "y")
    assert len(componentes_conexos(g)) == 2

    # Direcionado: a -> b -> c nao tem ciclo; c -> a cria
    d = Grafo(direcionado=True)
    d.adicionar_aresta("a", "b")
    d.adicionar_aresta("b", "c")
    d.adicionar_aresta("a", "c")
    assert detectar_ciclo_direcionado(d) is None
    d.adicionar_aresta("c", "a")
    assert ciclo_valido(d, detectar_ciclo_direcionado(d))
    print("5.5 Análise (BFS/DFS, ciclos) .......... OK")


# =============================================================================
# 5.6 - Integracao com os dados reais
# =============================================================================

def testar_rede_real():
    tabela = TabelaHash()
    for corpo in Mapeador.mapear_corpos(Armazenamento.carregar()):
        tabela.inserir(corpo.id, corpo)
    rede = montar_rede_exploracao(tabela.buscar)
    assert rede.qtd_vertices() >= 20 and len(componentes_conexos(rede)) == 1

    # 5.1: o caminho achado existe na rede e o custo bate com a soma das arestas
    r = menor_caminho(rede, "terre", "titan")
    assert r.encontrado and all(rede.aresta(u, v) for u, v in zip(r.caminho, r.caminho[1:]))
    assert abs(sum(a.custo for a in r.arestas) - r.custo) < 1e-9

    # Preparacao para o A*: a heuristica nunca superestima o custo real
    dist, _, _, _ = dijkstra(rede, "titan")
    assert all(heuristica_custo(rede, v, "titan") <= dist[v] + 1e-9 for v in rede.lista_vertices())

    # 5.3: a infraestrutura e uma arvore que cobre todas as bases
    agm = kruskal(rede, atributo="implantacao")
    assert agm.conecta_tudo and eh_arvore(arvore_como_grafo(rede, agm))

    # 5.4: fluxo maximo = capacidade do corte minimo
    f = ford_fulkerson(rede, "terre", "titan")
    assert f.valor > 0 and f.valor == f.capacidade_corte()

    # Sem Saturno, Tita fica inalcancavel (tratamento de "sem percurso")
    sem_saturno = rede.copiar()
    sem_saturno.remover_vertice("saturne")
    assert not menor_caminho(sem_saturno, "terre", "titan").encontrado
    assert rede.existe_vertice("saturne")                    # copia nao altera a original
    print("5.6 Integração com dados reais ......... OK")


if __name__ == "__main__":
    testar_grafo()
    testar_dijkstra()
    testar_topologica()
    testar_kruskal()
    testar_ford_fulkerson()
    testar_analise()
    testar_rede_real()
    print("\nTodos os testes do módulo de grafos passaram.")
