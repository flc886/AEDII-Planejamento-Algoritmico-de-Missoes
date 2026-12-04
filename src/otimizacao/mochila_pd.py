import math
from guloso.planejamento_guloso import calcular_custo, calcular_beneficio

# =============================================================================
# Otimizacao de recursos - Programacao dinamica (mochila 0/1 por grupos)
# -----------------------------------------------------------------------------
# Escolher os destinos que maximizam o beneficio cientifico com dois recursos
# limitados (combustivel e orcamento) e uma restricao de combinacao:
# no maximo UMA sonda por sistema planetario (planeta + suas luas), para nao
# mandar missoes redundantes ao mesmo sistema.
#
# Custo e beneficio de cada destino vem das mesmas funcoes do guloso (Parte 1).
# Os custos sao arredondados PARA CIMA numa grade de PASSOS_COMB x PASSOS_ORC
# unidades: toda solucao da PD cabe nos limites reais, e o tempo nao depende
# do tamanho dos limites digitados.
#
# Recorrencia (bottom-up), processando um sistema g por vez:
#   dp_g[c][o] = max( dp_{g-1}[c][o],                         nao manda sonda
#                     dp_{g-1}[c - wc_k][o - wo_k] + b_k )     manda a opcao k
# Complexidade: O(K * C * O) tempo (K = opcoes) e O(G * C * O) de memoria
# para guardar as escolhas e reconstruir a solucao (G = sistemas).
# =============================================================================

PASSOS_COMB = 1000
PASSOS_ORC = 1000


class Opcao:
    def __init__(self, nome, sistema, combustivel, orcamento, beneficio):
        self.nome, self.sistema = nome, sistema
        self.combustivel, self.orcamento, self.beneficio = combustivel, orcamento, beneficio


def montar_grupos(corpos, buscar_corpo):
    # Agrupa os destinos por sistema; a Hash acha o planeta-mae das luas.
    grupos = {}
    for corpo in corpos:
        if corpo.id in ("terre", "soleil"):
            continue
        comb, orc = calcular_custo(corpo, buscar_corpo)
        sistema = corpo.ao_redor_de["planet"] if corpo.ao_redor_de else corpo.id
        nome = corpo.nome_ingles or corpo.nome or corpo.id
        grupos.setdefault(sistema, []).append(
            Opcao(nome, sistema, comb, orc, calcular_beneficio(corpo)))
    return [_nao_dominadas(ops) for ops in grupos.values()]


def _nao_dominadas(opcoes):
    # Dentro de um sistema so uma opcao entra, entao uma opcao que custa mais
    # nos dois recursos e nao rende mais nunca seria escolhida: e descartada.
    restantes = []
    for p in sorted(opcoes, key=lambda p: (p.combustivel, p.orcamento, -p.beneficio)):
        if not any(q.orcamento <= p.orcamento and q.beneficio >= p.beneficio for q in restantes):
            restantes.append(p)
    return restantes


def _unidades(valor, unidade):
    return math.ceil(valor / unidade - 1e-9)


def mochila_pd(grupos, comb_max, orc_max):
    # Devolve (beneficio_total, selecionados).
    if comb_max <= 0 or orc_max <= 0:
        raise ValueError("Os recursos devem ser positivos.")
    uc, uo = comb_max / PASSOS_COMB, orc_max / PASSOS_ORC
    C, O = PASSOS_COMB, PASSOS_ORC

    dp = [[0] * (O + 1) for _ in range(C + 1)]
    escolhas = []
    for opcoes in grupos:
        novo = [linha[:] for linha in dp]
        esc = [bytearray(O + 1) for _ in range(C + 1)]        # 0 = nenhuma, k = opcao k
        for k, op in enumerate(opcoes, 1):
            wc, wo, b = _unidades(op.combustivel, uc), _unidades(op.orcamento, uo), op.beneficio
            for c in range(wc, C + 1):
                base, linha, e = dp[c - wc], novo[c], esc[c]
                for o in range(wo, O + 1):
                    if base[o - wo] + b > linha[o]:
                        linha[o], e[o] = base[o - wo] + b, k
        dp = novo
        escolhas.append(esc)

    # Reconstrucao: volta pelos sistemas vendo qual opcao foi escolhida em (c, o)
    c, o, selecionados = C, O, []
    for opcoes, esc in zip(reversed(grupos), reversed(escolhas)):
        k = esc[c][o]
        if k:
            op = opcoes[k - 1]
            selecionados.append(op)
            c -= _unidades(op.combustivel, uc)
            o -= _unidades(op.orcamento, uo)
    return dp[C][O], selecionados[::-1]


def guloso_por_sistema(grupos, comb_max, orc_max):
    # Mesmo criterio do guloso da Parte 1 (beneficio / custo normalizado),
    # respeitando a regra de uma sonda por sistema, para comparar com a PD.
    opcoes = [op for ops in grupos for op in ops]
    opcoes.sort(key=lambda d: d.beneficio / (d.combustivel / comb_max + d.orcamento / orc_max),
                reverse=True)
    comb = orc = 0
    usados, selecionados = set(), []
    for op in opcoes:
        if op.sistema not in usados and comb + op.combustivel <= comb_max and orc + op.orcamento <= orc_max:
            selecionados.append(op)
            usados.add(op.sistema)
            comb, orc = comb + op.combustivel, orc + op.orcamento
    return sum(op.beneficio for op in selecionados), selecionados


def imprimir_solucao(titulo, total, selecionados, comb_max, orc_max):
    print(f"\n--- {titulo} ---")
    if not selecionados:
        print("Nenhum destino cabe nos limites informados.")
        return
    for op in sorted(selecionados, key=lambda op: -op.beneficio):
        print(f"  {op.nome:<24}{op.beneficio:>5} pts {op.combustivel:>8.2f} t {op.orcamento:>8.0f} mi")
    comb = sum(op.combustivel for op in selecionados)
    orc = sum(op.orcamento for op in selecionados)
    print(f"Destinos: {len(selecionados)} | Benefício: {total} | "
          f"Combustível: {comb:.2f}/{comb_max:g} t | Orçamento: {orc:.0f}/{orc_max:g} mi")
