from estruturas.Interfaces import IndicePrefixo

# =============================================================================
# Trie (arvore de prefixos / arvore digital)
# -----------------------------------------------------------------------------
# Arvore em que cada aresta representa um caractere da chave. A chave nao fica
# guardada inteira em nenhum no: ela e determinada pelo CAMINHO da raiz ate o
# no. Regras:
#   - A raiz representa a cadeia vazia;
#   - Descer um nivel corresponde a avancar um caractere na chave;
#   - Todos os descendentes de um no compartilham o mesmo prefixo;
#   - Um no marcado com fim_palavra = True indica que o caminho ate ele forma
#     uma chave completa, e e nele que fica o objeto associado.
#
# Exemplo com as chaves "marte", "mercurio" e "mar":
#                  (raiz)
#                    m
#                 a     e
#                 r*    r
#                 t     c
#                 e*    u ...
#   ("*" marca os nos com fim_palavra = True)
#
# Os filhos de cada no ficam em um dicionario {caractere: no}. Assim o no so
# guarda os caracteres que realmente aparecem (em vez de um vetor com uma
# posicao para cada letra do alfabeto), o que permite chaves com acentos
# ("júpiter") sem gastar memoria com posicoes vazias.
#
# Seja m o tamanho da chave: busca, insercao e remocao custam O(m),
# independentemente de quantas chaves existem na arvore.
# Cada chave e guardada junto com o objeto associado (ex.: um CorpoCeleste),
# por isso a Trie pode ser usada como indice, igual a Tabela Hash e a Arvore B.
# =============================================================================


class NoTrie:
    # No da Trie: representa um caractere / um prefixo.
    def __init__(self):
        self.filhos = {}            # {caractere: NoTrie} -> proximos caracteres possiveis
        self.fim_palavra = False    # True se o caminho ate aqui forma uma chave completa
        self.objeto = None          # objeto associado (so tem valor se fim_palavra)


class Trie(IndicePrefixo):
    def __init__(self):
        self.raiz = NoTrie()        # arvore vazia: so a raiz (cadeia vazia)

        # Metricas de instrumentacao
        self.qtdElementos = 0           # chaves armazenadas no momento
        self.qtdNos = 1                 # nos existentes (contando a raiz)
        self.qtdInsercoes = 0           # insercoes de chaves novas
        self.qtdRemocoes = 0            # remocoes bem-sucedidas
        self.qtdNosCriados = 0          # nos criados ao longo das insercoes (crescimento)
        self.qtdNosRemovidos = 0        # nos podados ao longo das remocoes
        self.qtdBuscas = 0              # buscas exatas realizadas
        self.qtdBuscasPrefixo = 0       # buscas por prefixo realizadas
        self.qtdNosVisitados = 0        # total de nos percorridos em buscas e prefixos
        self.qtdNosVisitadosUltima = 0  # nos percorridos na ultima busca / prefixo

    # =========================================================================
    # Auxiliares
    # =========================================================================

    def _normalizar(self, chave):
        # Ignora maiusculas/minusculas e espacos nas pontas: "Marte", "marte"
        # e " MARTE " levam ao mesmo caminho da arvore.
        if not isinstance(chave, str):
            raise TypeError("A chave da Trie deve ser uma string.")
        return chave.strip().lower()

    def _descer(self, texto):
        # Percorre a arvore seguindo os caracteres de "texto", a partir da raiz.
        # Devolve (no_final, nos_visitados); no_final e None se algum caractere
        # nao existir (o prefixo nao esta na arvore e a busca e interrompida).
        no = self.raiz
        visitados = 1                           # a raiz conta como visitada
        for caractere in texto:
            if caractere not in no.filhos:
                return None, visitados          # caminho interrompido
            no = no.filhos[caractere]           # avanca um caractere = desce um nivel
            visitados += 1
        return no, visitados

    def _registrar_visitas(self, visitados):
        # Atualiza as metricas de nos percorridos.
        self.qtdNosVisitadosUltima = visitados
        self.qtdNosVisitados += visitados

    # =========================================================================
    # Insercao
    # Para cada caractere da chave:
    #   - se o caractere ja existe como filho do no atual, apenas desce;
    #   - senao, cria um novo no para ele e desce.
    # No ultimo no, marca fim_palavra e guarda o objeto.
    # Prefixos em comum (ex.: "mar" em "marte") reaproveitam os nos existentes.
    # =========================================================================

    def inserir(self, chave, objeto):
        chave = self._normalizar(chave)
        if chave == "":
            raise ValueError("A chave não pode ser vazia.")

        no = self.raiz
        for caractere in chave:
            if caractere not in no.filhos:
                no.filhos[caractere] = NoTrie()     # crescimento dinamico da arvore
                self.qtdNos += 1
                self.qtdNosCriados += 1
            no = no.filhos[caractere]

        # Chave repetida: apenas atualiza o objeto (igual a Hash e a Arvore B).
        if no.fim_palavra:
            no.objeto = objeto
            return

        no.fim_palavra = True
        no.objeto = objeto
        self.qtdElementos += 1
        self.qtdInsercoes += 1

    # =========================================================================
    # Busca
    # Desce caractere por caractere. Se faltar algum caractere no caminho, a
    # chave nao existe. Se o caminho existir mas o ultimo no nao estiver
    # marcado com fim_palavra, a chave e apenas prefixo de outra (ex.: "mar"
    # quando so "marte" foi inserida) e tambem nao conta como encontrada.
    # =========================================================================

    def buscar(self, chave):
        # Devolve o objeto associado, ou None se a chave nao existir. O(m).
        no, visitados = self._descer(self._normalizar(chave))
        self.qtdBuscas += 1
        self._registrar_visitas(visitados)

        if no is None or not no.fim_palavra:
            return None
        return no.objeto

    # =========================================================================
    # Remocao
    # Passo 1: descer ate o no da chave; se nao existir, nada a fazer.
    # Passo 2: desmarcar fim_palavra e apagar o objeto.
    # Passo 3: subir de volta podando os nos que ficaram inuteis (sem filhos e
    #          que nao terminam outra chave). Para no primeiro no que tem
    #          outros filhos ou que termina outra chave, ou ao chegar na raiz.
    #
    # Exemplo: com "mar" e "marte", remover "marte" poda o "e" e o "t", mas
    # para no "r" porque ele termina a chave "mar".
    # =========================================================================

    def remover(self, chave):
        # Remove a chave e devolve o objeto associado, ou None se nao existir.
        chave = self._normalizar(chave)

        # Passo 1: guarda o caminho (pai, caractere) para poder subir depois,
        # ja que os nos nao tem ponteiro para o pai.
        caminho = []
        no = self.raiz
        for caractere in chave:
            if caractere not in no.filhos:
                return None                     # chave nao esta na arvore
            caminho.append((no, caractere))
            no = no.filhos[caractere]

        if not no.fim_palavra:
            return None                         # e so prefixo de outra chave

        # Passo 2: a chave deixa de existir
        objeto = no.objeto
        no.fim_palavra = False
        no.objeto = None

        # Passo 3: sobe podando os nos sem filhos que nao terminam outra chave
        while caminho:
            pai, caractere = caminho.pop()
            filho = pai.filhos[caractere]
            if filho.filhos or filho.fim_palavra:
                break                           # no ainda e usado por outra chave
            del pai.filhos[caractere]
            self.qtdNos -= 1
            self.qtdNosRemovidos += 1

        self.qtdElementos -= 1
        self.qtdRemocoes += 1
        return objeto

    # =========================================================================
    # Listagem e busca por prefixo
    # =========================================================================

    def _coletar(self, no, prefixo, resultado, apenas_chaves=False):
        # Percurso em profundidade (pre-ordem) a partir de "no", visitando os
        # filhos em ordem alfabetica. "prefixo" e a chave formada ate "no".
        # Devolve quantos nos foram visitados na subarvore.
        visitados = 1
        if no.fim_palavra:
            resultado.append(prefixo if apenas_chaves else no.objeto)
        for caractere in sorted(no.filhos):
            visitados += self._coletar(no.filhos[caractere], prefixo + caractere,
                                       resultado, apenas_chaves)
        return visitados

    def listar(self):
        # Devolve todos os objetos em ordem alfabetica da chave. O(total de nos).
        lista = []
        self._coletar(self.raiz, "", lista)
        return lista

    def listar_chaves(self):
        # Devolve todas as chaves (ja normalizadas) em ordem alfabetica.
        chaves = []
        self._coletar(self.raiz, "", chaves, apenas_chaves=True)
        return chaves

    def buscar_por_prefixo(self, prefixo):
        # Objetos cujas chaves comecam com "prefixo", em ordem alfabetica.
        # Passo 1: desce ate o no do prefixo, O(p) onde p e o tamanho do prefixo;
        # Passo 2: coleta todas as chaves da subarvore desse no, O(k) onde k e a
        #          quantidade de nos da subarvore.
        # Prefixo vazio devolve todos os objetos.
        return self._buscar_prefixo(prefixo, apenas_chaves=False)

    def autocompletar(self, prefixo, limite=None):
        # Sugestoes de chaves completas que comecam com "prefixo" (ex.: "ma" ->
        # ["marte"]). "limite" restringe a quantidade de sugestoes devolvidas.
        chaves = self._buscar_prefixo(prefixo, apenas_chaves=True)
        if limite is not None:
            chaves = chaves[:limite]
        return chaves

    def _buscar_prefixo(self, prefixo, apenas_chaves):
        prefixo = self._normalizar(prefixo)
        self.qtdBuscasPrefixo += 1

        # Passo 1: desce ate o no que representa o prefixo
        no, visitados = self._descer(prefixo)
        resultado = []

        # Passo 2: todos os descendentes desse no compartilham o prefixo
        if no is not None:
            # -1 porque o no do prefixo ja foi contado na descida
            visitados += self._coletar(no, prefixo, resultado, apenas_chaves) - 1

        self._registrar_visitas(visitados)
        return resultado

    def contem_prefixo(self, prefixo):
        # True se alguma chave comeca com "prefixo" (algoritmo "e membro" do prefixo).
        no, visitados = self._descer(self._normalizar(prefixo))
        self._registrar_visitas(visitados)
        return no is not None

    # =========================================================================
    # Metricas e depuracao
    # =========================================================================

    def altura(self):
        # Quantidade de niveis abaixo da raiz = tamanho da maior chave.
        return self._altura(self.raiz)

    def _altura(self, no):
        if not no.filhos:
            return 0
        return 1 + max(self._altura(f) for f in no.filhos.values())

    def imprimir_metricas(self):
        print(f"Elementos: {self.qtdElementos}")
        print(f"Nós: {self.qtdNos}")
        print(f"Altura: {self.altura()}")
        print(f"Inserções: {self.qtdInsercoes}")
        print(f"Remoções: {self.qtdRemocoes}")
        print(f"Nós criados: {self.qtdNosCriados}")
        print(f"Nós removidos: {self.qtdNosRemovidos}")
        print(f"Buscas: {self.qtdBuscas}")
        print(f"Buscas por prefixo: {self.qtdBuscasPrefixo}")
        print(f"Nós visitados (última operação): {self.qtdNosVisitadosUltima}")
        print(f"Nós visitados (total): {self.qtdNosVisitados}")

    def exibir(self, no=None, nivel=0):
        # Imprime a arvore de lado, um caractere por linha, indentado pelo nivel.
        # O "*" marca os nos que terminam uma chave.
        if no is None:
            no = self.raiz
            print("(raiz)")
        for caractere in sorted(no.filhos):
            filho = no.filhos[caractere]
            print("    " * (nivel + 1) + caractere + ("*" if filho.fim_palavra else ""))
            self.exibir(filho, nivel + 1)
