from grafos.grafo import Grafo
from grafos.deslocamentos import menor_caminho, imprimir_percurso
from grafos.atividades import montar_atividades_missao, ordenar_atividades, imprimir_ordenacao
from grafos.conexoes import kruskal, imprimir_conexoes, arvore_como_grafo
from grafos.transferencia import ford_fulkerson, imprimir_fluxo
from grafos.analise import imprimir_analise, eh_arvore, componentes_conexos

# 5.6 Rede de exploracao montada com os corpos da Tabela Hash. Uma rede so,
# usada por todos os algoritmos do topico 5.
# Vertices: Terra, planetas, planetas anoes, Ceres, Vesta e as maiores luas.
# Arestas (nao direcionadas):
#   - cada corpo que orbita o Sol liga nos 2 seguintes em distancia ao Sol
#   - cada lua liga no seu planeta, e luas vizinhas do mesmo planeta entre si
# Atributos (ua = distancia em UA):
#   custo       = 1 + 3*ua + 0.25*(gravidade(u) + gravidade(v))   [t]
#   implantacao = 20 + 40*ua                                       [mi US$]
#   capacidade  = max(5, 100 / (1 + ua))                           [unid./ciclo]
# "posicao" do vertice = distancia ao Sol (lua usa a do planeta), usada no A*.

A_TERRA = 149_598_023           # 1 UA em km

HELIOCENTRICOS = ["mercure", "venus", "terre", "mars", "vesta", "ceres", "jupiter",
                  "saturne", "uranus", "neptune", "pluton", "haumea", "makemake", "eris"]

# maiores luas de cada sistema
LUAS = ["lune", "phobos", "deimos", "io", "europe", "ganymede", "callisto",
        "encelade", "rhea", "titan", "titania", "oberon", "triton", "charon"]

# a API traz os nomes em frances/ingles
NOMES_PT = {
    "mercure": "Mercúrio", "venus": "Vênus", "terre": "Terra", "mars": "Marte",
    "vesta": "Vesta", "ceres": "Ceres", "jupiter": "Júpiter", "saturne": "Saturno",
    "uranus": "Urano", "neptune": "Netuno", "pluton": "Plutão", "haumea": "Haumea",
    "makemake": "Makemake", "eris": "Éris", "lune": "Lua", "phobos": "Fobos",
    "deimos": "Deimos", "io": "Io", "europe": "Europa", "ganymede": "Ganimedes",
    "callisto": "Calisto", "encelade": "Encélado", "rhea": "Reia", "titan": "Titã",
    "titania": "Titânia", "oberon": "Oberon", "triton": "Tritão", "charon": "Caronte",
}

LIGACOES_A_FRENTE = 2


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
    # buscar_corpo = buscar da Tabela Hash
    rede = Grafo(direcionado=False)

    helio = [c for c in (buscar_corpo(i) for i in HELIOCENTRICOS) if c and c.semieixo_maior]
    helio.sort(key=lambda c: c.semieixo_maior)
    for c in helio:
        rede.adicionar_vertice(c.id, NOMES_PT.get(c.id, c.nome_ingles), c,
                               posicao=c.semieixo_maior, tipo=c.tipo)

    # rotas entre corpos que orbitam o Sol
    for i, u in enumerate(helio):
        for v in helio[i + 1:i + 1 + LIGACOES_A_FRENTE]:
            dist = abs(v.semieixo_maior - u.semieixo_maior)
            rede.adicionar_aresta(u.id, v.id, **_atributos_rota(u, v, dist))

    # luas
    luas_por_planeta = {}
    for id_lua in LUAS:
        lua = buscar_corpo(id_lua)
        if not lua or not lua.ao_redor_de:
            continue
        planeta = lua.ao_redor_de["planet"]
        if not rede.existe_vertice(planeta):
            continue
        posicao = rede.dado(planeta, "posicao")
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
    # nunca superestima o custo real (admissivel)
    return 3 * abs(rede.dado(v, "posicao", 0) - rede.dado(destino, "posicao", 0)) / A_TERRA


def dias_de_viagem(resultado, velocidade_km_s=20):
    # distancia / velocidade media, usado no cronograma do 5.2
    return max(1, round(resultado.distancia_total() / (velocidade_km_s * 86_400)))


def demonstrar_modulo_grafos(buscar_corpo, origem="terre", destino="titan"):
    rede = montar_rede_exploracao(buscar_corpo)
    nome = rede.rotulo
    print(f"\n===== Rede de exploração: {rede} =====")

    # 5.1
    rota = menor_caminho(rede, origem, destino)
    imprimir_percurso(rede, rota)

    # 5.2 (a viagem dura o que a rota do 5.1 da)
    dias = dias_de_viagem(rota) if rota.encontrado else 180
    atividades = montar_atividades_missao(nome(destino), dias)
    imprimir_ordenacao(atividades, ordenar_atividades(atividades))
    conflito = montar_atividades_missao(nome(destino), dias, com_conflito=True)
    print("\n[Cenário com erro de planejamento: 'Testar sistemas' passa a exigir a 'Coleta de amostras']")
    imprimir_ordenacao(conflito, ordenar_atividades(conflito))

    # 5.3
    agm = kruskal(rede, atributo="implantacao")
    imprimir_conexoes(rede, agm, unidade="mi US$")
    arvore = arvore_como_grafo(rede, agm)
    print(f"Verificação (5.5): a infraestrutura escolhida é uma árvore? {'sim' if eh_arvore(arvore) else 'não'}")

    # 5.4
    imprimir_fluxo(rede, ford_fulkerson(rede, origem, destino))

    # 5.5
    imprimir_analise(rede, origem)

    # Cenarios de falha: tira cada base da rota (numa copia) e replaneja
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
    # python -m grafos.integracao (dentro de src/), usa os dados locais
    from aquisicao.armazenamento import Armazenamento
    from aquisicao.mapeador import Mapeador
    from estruturas.HashTable import TabelaHash

    tabela = TabelaHash()
    for corpo in Mapeador.mapear_corpos(Armazenamento.carregar()):
        tabela.inserir(corpo.id, corpo)
    demonstrar_modulo_grafos(tabela.buscar)
