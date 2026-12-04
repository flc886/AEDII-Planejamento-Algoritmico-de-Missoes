# Testes da Parte 2: estruturas, programacao dinamica e A*.
# Executar a partir de src/:  python testar_parte2.py   (nao usa a API)
import random

from estruturas.HashTable import TabelaHash
from estruturas.Trie import Trie
from estruturas.B_Tree import ArvoreB
from otimizacao.mochila_pd import Opcao, montar_grupos, mochila_pd, guloso_por_sistema
from grafos.grafo import Grafo
from grafos.deslocamentos import menor_caminho, INFINITO
from grafos.a_estrela import a_estrela
from grafos.integracao import montar_rede_exploracao, heuristica_custo
from aquisicao.armazenamento import Armazenamento
from aquisicao.mapeador import Mapeador


def carregar_dados():
    corpos = Mapeador.mapear_corpos(Armazenamento.carregar())
    tabela = TabelaHash()
    for c in corpos:
        tabela.inserir(c.id, c)
    return corpos, tabela


def testar_estruturas():
    # As tres estruturas contra um dicionario de referencia, com 2000 chaves
    random.seed(1)
    chaves = [f"corpo{n}" for n in random.sample(range(10_000), 2000)]
    for estrutura in (TabelaHash(), Trie(), ArvoreB(5)):
        for i, k in enumerate(chaves):
            estrutura.inserir(k, i)
        assert all(estrutura.buscar(k) == i for i, k in enumerate(chaves))
        assert estrutura.buscar("inexistente") is None
        for k in chaves[:1000]:
            assert estrutura.remover(k) is not None
        assert estrutura.remover("inexistente") is None
        assert all(estrutura.buscar(k) is None for k in chaves[:1000])
        assert sorted(estrutura.listar()) == sorted(range(1000, 2000))

    hash_ = TabelaHash()
    for i in range(200):
        hash_.inserir(f"k{i}", i)
    assert hash_.qtdRehashings > 0 and hash_.fatorCarga < 0.75

    trie = Trie()
    for nome in ["marte", "mercurio", "mar", "saturno"]:
        trie.inserir(nome, nome)
    assert sorted(trie.buscar_por_prefixo("mar")) == ["mar", "marte"]
    assert trie.buscar_por_prefixo("xyz") == []

    arvore = ArvoreB(3)
    for g in range(100):
        arvore.inserir(g, g)
    assert arvore.buscar_por_intervalo(10, 15) == [10, 11, 12, 13, 14, 15]
    assert arvore.buscar_por_intervalo(200, 300) == []
    assert arvore.altura() <= 7                     # log balanceado, nao 100 niveis
    print("Hash, Trie e Árvore B ................. OK")


def testar_pd():
    # Exemplo classico em que o guloso erra: A tem a melhor razao, B + C e o otimo
    grupos = [[Opcao("A", "a", 6, 600, 10)], [Opcao("B", "b", 5, 500, 8)], [Opcao("C", "c", 5, 500, 8)]]
    total, sel = mochila_pd(grupos, 10, 1000)
    assert total == 16 and {o.nome for o in sel} == {"B", "C"}
    assert guloso_por_sistema(grupos, 10, 1000)[0] == 10

    # Restricao de sistema: Marte e Fobos juntos caberiam, mas so um entra
    grupos = [[Opcao("Marte", "mars", 5, 100, 30), Opcao("Fobos", "mars", 3, 100, 20)]]
    total, sel = mochila_pd(grupos, 100, 1000)
    assert total == 30 and len(sel) == 1

    # Sem solucao viavel e entrada invalida
    assert mochila_pd(grupos, 1, 1) == (0, [])
    try:
        mochila_pd(grupos, 0, 100)
        assert False
    except ValueError:
        pass

    # Dados reais: solucao respeita os limites e nunca perde do guloso
    corpos, tabela = carregar_dados()
    grupos = montar_grupos(corpos, tabela.buscar)
    for comb, orc in [(30, 1000), (50, 1500), (100, 5000)]:
        total, sel = mochila_pd(grupos, comb, orc)
        assert sum(o.combustivel for o in sel) <= comb and sum(o.orcamento for o in sel) <= orc
        assert len({o.sistema for o in sel}) == len(sel)
        assert total == sum(o.beneficio for o in sel) >= guloso_por_sistema(grupos, comb, orc)[0]
    assert mochila_pd(grupos, 30, 1000)[0] == 222           # guloso faz 207
    print("Programação dinâmica .................. OK")


def testar_a_estrela():
    g = Grafo()
    for u, v, c in [("a", "b", 1), ("b", "c", 1), ("a", "c", 5), ("c", "d", 1)]:
        g.adicionar_aresta(u, v, custo=c)
    g.adicionar_vertice("x")                                 # isolado
    r = a_estrela(g, "a", "d", lambda v: 0)
    assert r.caminho == ["a", "b", "c", "d"] and r.custo == 3
    assert a_estrela(g, "a", "x", lambda v: 0).custo == INFINITO

    # Rede real: mesmo custo do Dijkstra para todos os pares, abrindo menos vertices
    corpos, tabela = carregar_dados()
    rede = montar_rede_exploracao(tabela.buscar)
    vertices = rede.lista_vertices()
    fechados_a = fechados_d = 0
    for o in vertices:
        for d in vertices:
            if o != d:
                a = a_estrela(rede, o, d, lambda v: heuristica_custo(rede, v, d))
                dj = menor_caminho(rede, o, d)
                assert abs(a.custo - dj.custo) < 1e-9
                fechados_a, fechados_d = fechados_a + a.fechados, fechados_d + dj.fechados
    assert fechados_a < fechados_d
    print(f"A* ................................... OK ({fechados_a} x {fechados_d} vértices fechados)")


if __name__ == "__main__":
    testar_estruturas()
    testar_pd()
    testar_a_estrela()
    print("\nTodos os testes da Parte 2 passaram.")
