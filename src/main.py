from dotenv import load_dotenv

from aquisicao.carregador import Carregador
from aquisicao.armazenamento import Armazenamento
from aquisicao.mapeador import Mapeador
from estruturas.HashTable import TabelaHash
from estruturas.B_Tree import ArvoreB
from estruturas.Trie import Trie
from servicos.consultas import Consultas
from guloso.planejamento_guloso import montar_destinos, planejar_missao
from grafos.integracao import montar_rede_exploracao, demonstrar_modulo_grafos, dias_de_viagem
from grafos.deslocamentos import menor_caminho, imprimir_percurso
from grafos.atividades import montar_atividades_missao, ordenar_atividades, imprimir_ordenacao
from grafos.conexoes import kruskal, imprimir_conexoes, arvore_como_grafo
from grafos.transferencia import ford_fulkerson, imprimir_fluxo
from grafos.analise import imprimir_analise, eh_arvore
from grafos.integracao import heuristica_custo
from grafos.a_estrela import a_estrela
from otimizacao.mochila_pd import montar_grupos, mochila_pd, guloso_por_sistema, imprimir_solucao

LIMITE_LISTAGEM = 30          # evita despejar centenas de linhas no terminal
COMBUSTIVEL_PADRAO = 100      # toneladas
ORCAMENTO_PADRAO = 5000       # US$ milhoes
COMB_PD_PADRAO, ORC_PD_PADRAO = 30, 1000   # cenario em que a PD supera o guloso
ORDEM_ARVORE_B = 5            # paginas com 2 a 4 chaves
ORIGEM_PADRAO = "terre"       # base de lancamento da rede de exploracao
DESTINO_PADRAO = "titan"


class Sistema:
    # Agrupa tudo o que as opcoes do menu usam, montado uma unica vez no inicio:
    # os dados, as tres estruturas de dados, as consultas e a rede (grafo).
    def __init__(self, corpos):
        self.corpos = corpos

        # Estruturas de dados (todas guardam o mesmo objeto CorpoCeleste)
        self.tabela = TabelaHash()                  # id -> corpo
        self.trie = Trie()                          # nome -> corpo
        self.arvore = ArvoreB(ORDEM_ARVORE_B)       # (gravidade, id) -> corpo
        Consultas.indexar(corpos, self.tabela, self.trie, self.arvore)
        self.consultas = Consultas(self.tabela, self.trie, self.arvore)

        # Guloso da Parte 1 (usa a Hash para achar o planeta-mae das luas)
        self.destinos = montar_destinos(corpos, self.tabela.buscar)
        # Opcoes da PD agrupadas por sistema planetario (secao 4)
        self.grupos = montar_grupos(corpos, self.tabela.buscar)

        # Rede de exploracao (topico 5): uma unica representacao, montada a
        # partir da Tabela Hash e usada por todas as opcoes de grafos.
        self.rede = montar_rede_exploracao(self.tabela.buscar)


def carregar_corpos():
    # tenta buscar na API; se falhar, usa o ultimo json salvo em dados/
    try:
        return Carregador().carregar_corpos()
    except Exception as erro:
        print(f"Falha na API ({erro}). Usando dados salvos localmente.")
        dados = Armazenamento.carregar()
        if dados is None:
            raise SystemExit("Nenhum dado local encontrado em dados/corpos_celestes.json")
        return Mapeador.mapear_corpos(dados)


# ---------- entrada e saida ----------

def ler_texto(prompt):
    return input(prompt).strip()

def ler_numero(prompt, padrao=None):
    # aceita virgula decimal; Enter usa o valor padrao (se houver)
    while True:
        texto = ler_texto(prompt).replace(",", ".")
        if texto == "" and padrao is not None:
            return padrao
        try:
            return float(texto)
        except ValueError:
            print("Valor inválido. Digite um número.")


def valor(v, unidade=""):
    return "n/d" if v is None else f"{v}{unidade}"


def detalhar(corpo):
    ao_redor = corpo.ao_redor_de["planet"] if corpo.ao_redor_de else None
    qtd_luas = len(corpo.luas) if corpo.luas else 0
    print(f"  Nome:              {corpo.nome_ingles} ({corpo.nome})")
    print(f"  Id:                {corpo.id}")
    print(f"  Tipo:              {corpo.tipo}")
    print(f"  Orbita ao redor de:{' ' + valor(ao_redor)}")
    print(f"  Semieixo maior:    {valor(corpo.semieixo_maior, ' km')}")
    print(f"  Gravidade:         {valor(corpo.gravidade, ' m/s²')}")
    print(f"  Raio médio:        {valor(corpo.raio_medio, ' km')}")
    print(f"  Temperatura média: {valor(corpo.temperatura_media, ' K')}")
    print(f"  Luas:              {qtd_luas}")


def mostrar_lista(corpos, detalhe=None):
    # detalhe(corpo) -> texto extra opcional mostrado ao lado de cada corpo
    if not corpos:
        print("Nenhum resultado.")
        return
    for corpo in corpos[:LIMITE_LISTAGEM]:
        extra = f" - {detalhe(corpo)}" if detalhe else ""
        print(f"  {corpo}{extra}")
    if len(corpos) > LIMITE_LISTAGEM:
        print(f"  ... e mais {len(corpos) - LIMITE_LISTAGEM}")
    print(f"Total: {len(corpos)}")


def mostrar_vertices(rede):
    # Lista os pontos da rede (id e nome) para o usuario escolher origem/destino.
    pontos = [f"{v} ({rede.rotulo(v)})" for v in rede.lista_vertices()]
    print("Pontos da rede: " + ", ".join(pontos))


def ler_vertice(rede, prompt, padrao):
    # Aceita o id ("titan") ou o nome em portugues ("Titã"), sem diferenciar
    # maiusculas/minusculas. Enter usa o padrao. Repete ate receber um ponto valido.
    while True:
        texto = ler_texto(f"{prompt} [Enter = {padrao}]: ").lower() or padrao
        if rede.existe_vertice(texto):
            return texto
        for v in rede.lista_vertices():
            if rede.rotulo(v).lower() == texto:
                return v
        print(f"'{texto}' não é um ponto da rede. Use um dos ids listados acima.")


def gravidade(corpo):
    return f"Gravidade: {corpo.gravidade} m/s²"


# ---------- Opções do menu ----------

# Opção 1 - Tabela Hash
def opcao_consultar(sis):
    # os ids da API sao minusculos (ex.: "terre", "lune")
    identificador = ler_texto("Id do corpo (ex.: mars, terre): ").lower()
    corpo = sis.consultas.buscar_por_id(identificador)
    if corpo is None:
        print("Corpo não encontrado.")
    else:
        detalhar(corpo)

# Opção 2
def opcao_pesquisar_nome(sis):
    nome = ler_texto("Nome (ou parte dele): ")
    if not nome:
        print("Digite ao menos uma letra.")
        return
    mostrar_lista(sis.consultas.buscar_por_nome(nome))

# Opção 3
def opcao_filtrar_tipo(sis):
    tipos = sorted({c.tipo for c in sis.consultas.listar_todos() if c.tipo})
    print("Tipos disponíveis: " + ", ".join(tipos))
    tipo = ler_texto("Tipo: ")
    mostrar_lista(sis.consultas.filtrar_por_tipo(tipo))

# Opção 4 - Arvore B (intervalo aberto em cima)
def opcao_filtrar_gravidade(sis):
    minima = ler_numero("Gravidade mínima em m/s² (ex.: 5): ")
    # A Arvore B devolve em ordem crescente; invertemos para mostrar os maiores primeiro
    resultado = sis.consultas.filtrar_por_gravidade(minima)
    resultado.reverse()
    mostrar_lista(resultado, gravidade)

# Opção 5
def opcao_luas(sis):
    identificador = ler_texto("Id do planeta (ex.: mars, jupiter): ").lower()
    if sis.consultas.buscar_por_id(identificador) is None:
        print("Planeta não encontrado.")
        return
    luas = sis.consultas.luas_de(identificador)
    if not luas:
        print("Nenhuma lua registrada para esse corpo.")
        return
    mostrar_lista(luas)

# Opção 6
def opcao_missao(sis):
    combustivel = ler_numero(
        f"Combustível máximo em t [Enter = {COMBUSTIVEL_PADRAO}]: ", COMBUSTIVEL_PADRAO)
    orcamento = ler_numero(
        f"Orçamento máximo em US$ mi [Enter = {ORCAMENTO_PADRAO}]: ", ORCAMENTO_PADRAO)
    if combustivel <= 0 or orcamento <= 0:
        print("Os recursos devem ser positivos.")
        return
    planejar_missao(sis.destinos, combustivel, orcamento)

# Opção 7
def opcao_metricas_hash(sis):
    sis.tabela.imprimir_metricas()

# Opção 8 - Trie
def opcao_prefixo(sis):
    prefixo = ler_texto("Início do nome (ex.: mar, sat): ")
    if not prefixo:
        print("Digite ao menos uma letra.")
        return
    sugestoes = sis.consultas.autocompletar(prefixo, limite=10)
    if sugestoes:
        print("Sugestões: " + ", ".join(sugestoes))
    mostrar_lista(sis.consultas.buscar_por_prefixo(prefixo))
    print(f"(Trie percorreu {sis.trie.qtdNosVisitadosUltima} nós de {sis.trie.qtdNos})")

# Opção 9 - Arvore B (intervalo fechado)
def opcao_faixa_gravidade(sis):
    minima = ler_numero("Gravidade mínima em m/s²: ")
    maxima = ler_numero("Gravidade máxima em m/s²: ")
    if minima > maxima:
        print("A mínima deve ser menor ou igual à máxima.")
        return
    mostrar_lista(sis.consultas.filtrar_por_faixa_gravidade(minima, maxima), gravidade)

# Opção 10
def opcao_metricas_trie(sis):
    sis.trie.imprimir_metricas()

# Opção 11
def opcao_metricas_arvore(sis):
    sis.arvore.imprimir_metricas()

# Opção 12 - 5.1 Planejamento de deslocamentos (Dijkstra)
def opcao_rota(sis):
    mostrar_vertices(sis.rede)
    origem = ler_vertice(sis.rede, "Origem", ORIGEM_PADRAO)
    destino = ler_vertice(sis.rede, "Destino", DESTINO_PADRAO)
    if origem == destino:
        print("Origem e destino são o mesmo ponto: custo 0.")
        return
    imprimir_percurso(sis.rede, menor_caminho(sis.rede, origem, destino))

# Opção 13 - 5.2 Organização de atividades (ordenação topológica)
def opcao_atividades(sis):
    mostrar_vertices(sis.rede)
    destino = ler_vertice(sis.rede, "Destino da missão", DESTINO_PADRAO)
    # A duracao do cruzeiro vem da rota de menor custo partindo da Terra (5.1)
    rota = menor_caminho(sis.rede, ORIGEM_PADRAO, destino) if destino != ORIGEM_PADRAO else None
    dias = dias_de_viagem(rota) if rota and rota.encontrado else 1
    nome = sis.rede.rotulo(destino)

    atividades = montar_atividades_missao(nome, dias)
    imprimir_ordenacao(atividades, ordenar_atividades(atividades))

    if ler_texto("Simular dependência circular (erro de planejamento)? [s/N]: ").lower() == "s":
        conflito = montar_atividades_missao(nome, dias, com_conflito=True)
        print("\n[Cenário com erro: 'Testar sistemas' passa a exigir a 'Coleta de amostras']")
        imprimir_ordenacao(conflito, ordenar_atividades(conflito))

# Opção 14 - 5.3 Planejamento de conexões (Kruskal)
def opcao_conexoes(sis):
    agm = kruskal(sis.rede, atributo="implantacao")
    imprimir_conexoes(sis.rede, agm, unidade="mi US$")
    arvore = arvore_como_grafo(sis.rede, agm)
    print(f"A infraestrutura escolhida é uma árvore? {'sim' if eh_arvore(arvore) else 'não'}")

# Opção 15 - 5.4 Transferência de recursos (Ford-Fulkerson)
def opcao_fluxo(sis):
    mostrar_vertices(sis.rede)
    origem = ler_vertice(sis.rede, "Origem dos recursos", ORIGEM_PADRAO)
    destino = ler_vertice(sis.rede, "Destino dos recursos", DESTINO_PADRAO)
    if origem == destino:
        print("Origem e destino devem ser diferentes.")
        return
    imprimir_fluxo(sis.rede, ford_fulkerson(sis.rede, origem, destino))

# Opção 16 - 5.5 Análise das relações
def opcao_analise(sis):
    mostrar_vertices(sis.rede)
    origem = ler_vertice(sis.rede, "Ponto de referência", ORIGEM_PADRAO)
    imprimir_analise(sis.rede, origem)

# Opção 17 - 5.6 Demonstração integrada de todo o módulo de grafos
def opcao_demo_grafos(sis):
    mostrar_vertices(sis.rede)
    origem = ler_vertice(sis.rede, "Origem", ORIGEM_PADRAO)
    destino = ler_vertice(sis.rede, "Destino", DESTINO_PADRAO)
    if origem == destino:
        print("Origem e destino devem ser diferentes.")
        return
    demonstrar_modulo_grafos(sis.tabela.buscar, origem, destino)


# Opção 18 - 4. Otimização de recursos (programação dinâmica)
def opcao_mochila(sis):
    combustivel = ler_numero(f"Combustível máximo em t [Enter = {COMB_PD_PADRAO}]: ", COMB_PD_PADRAO)
    orcamento = ler_numero(f"Orçamento máximo em US$ mi [Enter = {ORC_PD_PADRAO}]: ", ORC_PD_PADRAO)
    total, sel = mochila_pd(sis.grupos, combustivel, orcamento)
    imprimir_solucao("Programação dinâmica (ótimo, 1 sonda por sistema)", total, sel, combustivel, orcamento)
    g_total, g_sel = guloso_por_sistema(sis.grupos, combustivel, orcamento)
    imprimir_solucao("Guloso com a mesma regra (comparação)", g_total, g_sel, combustivel, orcamento)
    if total > g_total:
        print(f"A PD ganhou {total - g_total} pontos: o guloso não volta atrás nas escolhas.")

# Opção 19 - 6. Funcionalidade adicional: A* comparado com Dijkstra
def opcao_a_estrela(sis):
    mostrar_vertices(sis.rede)
    origem = ler_vertice(sis.rede, "Origem", ORIGEM_PADRAO)
    destino = ler_vertice(sis.rede, "Destino", DESTINO_PADRAO)
    if origem == destino:
        print("Origem e destino são o mesmo ponto: custo 0.")
        return
    resultado = a_estrela(sis.rede, origem, destino, lambda v: heuristica_custo(sis.rede, v, destino))
    imprimir_percurso(sis.rede, resultado, algoritmo="A*")
    dijk = menor_caminho(sis.rede, origem, destino)
    print(f"A* fechou {resultado.fechados} vértices; Dijkstra fechou {dijk.fechados} "
          f"para o mesmo custo ({dijk.custo:.2f}).")


# Tabela do menu: (tecla, descricao, funcao). Para incluir uma funcionalidade
# nova (ex.: mochila por programacao dinamica ou A*), basta criar a funcao
# opcao_xxx(sis) e acrescentar uma linha aqui; o menu e o laco se ajustam sozinhos.
OPCOES = [
    ("1",  "Consultar corpo por id (Tabela Hash)", opcao_consultar),
    ("2",  "Pesquisar por trecho do nome", opcao_pesquisar_nome),
    ("3",  "Filtrar por tipo", opcao_filtrar_tipo),
    ("4",  "Filtrar por gravidade mínima (Árvore B)", opcao_filtrar_gravidade),
    ("5",  "Luas de um planeta", opcao_luas),
    ("6",  "Planejar missão (guloso)", opcao_missao),
    ("7",  "Métricas da Tabela Hash", opcao_metricas_hash),
    ("8",  "Buscar por início do nome / autocompletar (Trie)", opcao_prefixo),
    ("9",  "Filtrar por faixa de gravidade (Árvore B)", opcao_faixa_gravidade),
    ("10", "Métricas da Trie", opcao_metricas_trie),
    ("11", "Métricas da Árvore B", opcao_metricas_arvore),
    ("12", "Rota de menor combustível (5.1)", opcao_rota),
    ("13", "Sequência de atividades da missão (5.2)", opcao_atividades),
    ("14", "Rede de comunicação de custo mínimo (5.3)", opcao_conexoes),
    ("15", "Transferência máxima de recursos (5.4)", opcao_fluxo),
    ("16", "Análise da rede (5.5)", opcao_analise),
    ("17", "Demonstração completa da rede (5.6)", opcao_demo_grafos),
    ("18", "Otimizar missão (programação dinâmica)", opcao_mochila),
    ("19", "Rota com A* x Dijkstra (funcionalidade adicional)", opcao_a_estrela),
]


def montar_menu():
    linhas = ["", "===== Crônicas do Espaço ====="]
    linhas += [f"{tecla:>2}) {descricao}" for tecla, descricao, _ in OPCOES]
    linhas.append(" 0) Sair")
    return "\n".join(linhas)


def main():
    load_dotenv()  # le a chave da API do arquivo .env

    # 1. Aquisição
    corpos = carregar_corpos()
    print(f"Corpos carregados: {len(corpos)}")

    # 2. Estruturas de dados, consultas e rede de exploração
    sis = Sistema(corpos)

    print("\n=== Métricas da Tabela Hash ===")
    sis.tabela.imprimir_metricas()
    print(f"Trie: {sis.trie.qtdElementos} nomes | "
          f"Árvore B: {sis.arvore.qtdElementos} corpos, altura {sis.arvore.altura()}")
    print(f"Rede de exploração: {sis.rede}")

    # 3. Menu interativo
    menu = montar_menu()
    acoes = {tecla: funcao for tecla, _, funcao in OPCOES}
    while True:
        print(menu)
        try:
            escolha = ler_texto("Opção: ")
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando.")
            break

        if escolha == "0":
            print("Encerrando.")
            break

        print()
        acao = acoes.get(escolha)
        if acao is None:
            print("Opção inválida.")
            continue
        try:
            acao(sis)
        except (EOFError, KeyboardInterrupt):
            print("\nOperação cancelada.")
        except (KeyError, ValueError) as erro:
            # Entradas que os algoritmos rejeitam (ponto inexistente, origem = destino...)
            print(f"Não foi possível concluir a operação: {erro}")


if __name__ == "__main__":
    main()
