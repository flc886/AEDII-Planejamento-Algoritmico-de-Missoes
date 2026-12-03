from grafos.grafo import Grafo
from grafos.deslocamentos import menor_caminho, imprimir_percurso
from grafos.atividades import montar_atividades_missao, ordenar_atividades, imprimir_ordenacao
from grafos.conexoes import kruskal, imprimir_conexoes, arvore_como_grafo
from grafos.transferencia import ford_fulkerson, imprimir_fluxo
from grafos.analise import imprimir_analise, eh_arvore, componentes_conexos

# =============================================================================
# 5.6 Integracao e analise dos resultados - Rede de Exploracao do Sistema Solar
# -----------------------------------------------------------------------------
# Monta, a partir dos corpos celestes ja carregados pelo sistema (API -> Tabela
# Hash), UMA rede unica que e usada por todos os algoritmos do topico 5:
#
#   VERTICES: Terra (base de lancamento), planetas, planetas anoes, Ceres,
#             Vesta e as principais luas (candidatas a bases/estacoes).
#
#   ARESTAS (nao direcionadas, rotas que podem ser feitas nos dois sentidos):
#     a) Rotas heliocentricas: ordenando os corpos que orbitam o Sol pela
#        distancia ao Sol (semieixo maior), cada um se liga aos 2 seguintes
#        (vizinho imediato e o proximo depois dele). Isso gera rotas
#        alternativas (ex.: Terra -> Jupiter direto ou passando por Marte);
#     b) Planeta <-> lua: cada lua se liga ao planeta que ela orbita;
#     c) Lua <-> lua: luas do mesmo planeta, vizinhas em orbita, se ligam
#        (transferencia direta sem descer ao planeta).
#
#   CRITERIOS DOS ATRIBUTOS (mesma linha do calcular_custo do guloso):
#     distancia  = |semieixo(u) - semieixo(v)| em km. Para planeta-lua e o
#                  semieixo da lua (distancia da lua ao planeta);
#     custo      = combustivel (t) = 1 (manobra) + 3 * distancia_em_UA
#                  + 0.25 * (gravidade(u) + gravidade(v)).
#                  Distancia maior gasta mais; gravidade alta gasta mais para
#                  pousar/decolar (Jupiter e caro, luas pequenas sao baratas);
#     implantacao = custo (mi US$) de instalar um enlace de comunicacao
#                  permanente = 20 (equipamento) + 40 * distancia_em_UA (5.3);
#     capacidade = unidades de carga/dados por ciclo (inteiro) =
#                  max(5, 100 / (1 + distancia_em_UA)). Enlaces longos perdem
#                  sinal e levam menos carga por janela de lancamento (5.4).
#
#   POSICAO (atributo do vertice): distancia ao Sol em km (para luas, a do
#   planeta). A diferenca de posicao entre dois vertices nunca e maior que o
#   caminho entre eles, entao 3 * |posicao(v) - posicao(destino)| / UA nunca
#   superestima o custo restante: e uma heuristica ADMISSIVEL para o A*.
#
# Complexidade da montagem: O(V log V) (ordenacao por distancia ao Sol).
# =============================================================================

A_TERRA = 149_598_023           # 1 UA (distancia Sol-Terra) em km

# Corpos que orbitam o Sol e entram na rede
HELIOCENTRICOS = ["mercure", "venus", "terre", "mars", "vesta", "ceres", "jupiter",
                  "saturne", "uranus", "neptune", "pluton", "haumea", "makemake", "eris"]

# Luas que podem receber bases/estacoes (as maiores de cada sistema)
LUAS = ["lune", "phobos", "deimos", "io", "europe", "ganymede", "callisto",
        "encelade", "rhea", "titan", "titania", "oberon", "triton", "charon"]

# Nomes em portugues para os resultados ficarem claros (a API traz frances/ingles)
NOMES_PT = {
    "mercure": "Mercúrio", "venus": "Vênus", "terre": "Terra", "mars": "Marte",
    "vesta": "Vesta", "ceres": "Ceres", "jupiter": "Júpiter", "saturne": "Saturno",
    "uranus": "Urano", "neptune": "Netuno", "pluton": "Plutão", "haumea": "Haumea",
    "makemake": "Makemake", "eris": "Éris", "lune": "Lua", "phobos": "Fobos",
    "deimos": "Deimos", "io": "Io", "europe": "Europa", "ganymede": "Ganimedes",
    "callisto": "Calisto", "encelade": "Encélado", "rhea": "Reia", "titan": "Titã",
    "titania": "Titânia", "oberon": "Oberon", "triton": "Tritão", "charon": "Caronte",
}

LIGACOES_A_FRENTE = 2           # cada corpo heliocentrico liga aos 2 seguintes


def _atributos_rota(corpo_u, corpo_v, distancia_km):
    ua = distancia_km / A_TERRA
    gravidade = (corpo_u.gravidade or 0) + (corpo_v.gravidade or 0)
    return {
        "distancia": distancia_km,
        "custo": round(1 + 3 * ua + 0.25 * gravidade, 2),
        "capacidade": max(5, round(100 / (1 + ua))),
        "implantacao": round(20 + 40 * ua, 2),
    }


def montar_rede_exploracao(buscar_corpo):
    # buscar_corpo(id) -> CorpoCeleste ou None. No sistema e o buscar da
    # Tabela Hash (mesma ideia do montar_destinos do guloso): cada consulta O(1).
    rede = Grafo(direcionado=False)

    # Vertices heliocentricos, ignorando os que nao vierem da API
    helio = [c for c in (buscar_corpo(i) for i in HELIOCENTRICOS) if c and c.semieixo_maior]
    helio.sort(key=lambda c: c.semieixo_maior)          # ordem de distancia ao Sol
    for c in helio:
        rede.adicionar_vertice(c.id, NOMES_PT.get(c.id, c.nome_ingles), c,
                               posicao=c.semieixo_maior, tipo=c.tipo)

    # a) rotas heliocentricas: cada corpo com os LIGACOES_A_FRENTE seguintes
    for i, u in enumerate(helio):
        for v in helio[i + 1:i + 1 + LIGACOES_A_FRENTE]:
            dist = abs(v.semieixo_maior - u.semieixo_maior)
            rede.adicionar_aresta(u.id, v.id, **_atributos_rota(u, v, dist))

    # b) e c) luas, agrupadas pelo planeta que orbitam
    luas_por_planeta = {}
    for id_lua in LUAS:
        lua = buscar_corpo(id_lua)
        if not lua or not lua.ao_redor_de:
            continue
        planeta = lua.ao_redor_de["planet"]
        if not rede.existe_vertice(planeta):
            continue
        posicao = rede.dado(planeta, "posicao")         # lua "esta" no planeta
        rede.adicionar_vertice(lua.id, NOMES_PT.get(lua.id, lua.nome_ingles), lua,
                               posicao=posicao, tipo=lua.tipo)
        rede.adicionar_aresta(planeta, lua.id,
                              **_atributos_rota(buscar_corpo(planeta), lua, lua.semieixo_maior or 0))
        luas_por_planeta.setdefault(planeta, []).append(lua)

    for planeta, luas in luas_por_planeta.items():
        luas.sort(key=lambda l: l.semieixo_maior or 0)
        for a, b in zip(luas, luas[1:]):
            dist = abs((b.semieixo_maior or 0) - (a.semieixo_maior or 0))
            rede.adicionar_aresta(a.id, b.id, **_atributos_rota(a, b, dist))

    return rede


def heuristica_custo(rede, v, destino):
    # Estimativa (por baixo) do combustivel de v ate o destino, pronta para o A*.
    return 3 * abs(rede.dado(v, "posicao", 0) - rede.dado(destino, "posicao", 0)) / A_TERRA


def dias_de_viagem(resultado, velocidade_km_s=20):
    # Estimativa simplificada da duracao do percurso do 5.1 para o cronograma
    # do 5.2 (distancia percorrida / velocidade media de cruzeiro).
    return max(1, round(resultado.distancia_total() / (velocidade_km_s * 86_400)))


def demonstrar_modulo_grafos(buscar_corpo, origem="terre", destino="titan"):
    # Executa os 5 algoritmos sobre a mesma rede e relaciona os resultados.
    rede = montar_rede_exploracao(buscar_corpo)
    nome = rede.rotulo
    print(f"\n===== Rede de exploração: {rede} =====")

    # 5.1 - Rota de menor combustivel
    rota = menor_caminho(rede, origem, destino)
    imprimir_percurso(rede, rota)

    # 5.2 - Atividades da missao (duracao do cruzeiro vem da rota do 5.1)
    dias = dias_de_viagem(rota) if rota.encontrado else 180
    atividades = montar_atividades_missao(nome(destino), dias)
    imprimir_ordenacao(atividades, ordenar_atividades(atividades))
    conflito = montar_atividades_missao(nome(destino), dias, com_conflito=True)
    print("\n[Cenário com erro de planejamento: 'Testar sistemas' passa a exigir a 'Coleta de amostras']")
    imprimir_ordenacao(conflito, ordenar_atividades(conflito))

    # 5.3 - Infraestrutura de comunicacao de custo minimo
    agm = kruskal(rede, atributo="implantacao")
    imprimir_conexoes(rede, agm, unidade="mi US$")
    arvore = arvore_como_grafo(rede, agm)
    print(f"Verificação (5.5): a infraestrutura escolhida é uma árvore? {'sim' if eh_arvore(arvore) else 'não'}")

    # 5.4 - Transferencia maxima de suprimentos/dados entre origem e destino
    imprimir_fluxo(rede, ford_fulkerson(rede, origem, destino))

    # 5.5 - Estrutura da rede
    imprimir_analise(rede, origem)

    # Cenarios de falha: cada base intermediaria da rota do 5.1 fica fora do
    # ar (removida de uma COPIA da rede) e o Dijkstra replaneja o percurso.
    # Mostra o uso conjunto de 5.1 e 5.5 e o caso "nao existe percurso".
    if rota.encontrado:
        print(f"\n--- Cenários de falha na rota {nome(origem)} -> {nome(destino)} ---")
        for base in rota.caminho[1:-1]:
            falha = rede.copiar()
            falha.remover_vertice(base)
            partes = len(componentes_conexos(falha))
            nova = menor_caminho(falha, origem, destino)
            if nova.encontrado:
                print(f"  Sem {nome(base)}: {' -> '.join(nome(v) for v in nova.caminho)} "
                      f"(custo {nova.custo:.2f} t, +{nova.custo - rota.custo:.2f} t)")
            else:
                print(f"  Sem {nome(base)}: {nome(destino)} fica INALCANÇÁVEL "
                      f"(a rede se divide em {partes} partes)")
    return rede


if __name__ == "__main__":
    # Execucao isolada (a partir de src/):  python -m grafos.integracao
    # Usa a copia local dos dados para nao depender da API.
    from aquisicao.armazenamento import Armazenamento
    from aquisicao.mapeador import Mapeador
    from estruturas.HashTable import TabelaHash

    tabela = TabelaHash()
    for corpo in Mapeador.mapear_corpos(Armazenamento.carregar()):
        tabela.inserir(corpo.id, corpo)
    demonstrar_modulo_grafos(tabela.buscar)
