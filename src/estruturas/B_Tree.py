from estruturas.Interfaces import IndiceOrdenado

# =============================================================================
# Arvore B
# -----------------------------------------------------------------------------
# Arvore de busca balanceada em que cada no (chamado de "pagina") guarda
# varias chaves ordenadas. Regras para uma arvore de ordem M:
#   - Cada pagina tem no maximo M - 1 chaves e M filhos;
#   - Toda pagina, exceto a raiz, tem no minimo teto(M/2) - 1 chaves;
#   - Uma pagina interna com k chaves tem exatamente k + 1 filhos;
#   - Todas as folhas ficam no mesmo nivel (a arvore e sempre balanceada).
#
# Organizacao das chaves dentro de uma pagina com chaves [A, B]:
#       filhos[0]  -> chaves menores que A
#       filhos[1]  -> chaves entre A e B
#       filhos[2]  -> chaves maiores que B
#
# Como a altura é O(log n), busca, insercao e remocao custam O(log n).
# Cada chave e guardada junto com o objeto associado (ex.: um CorpoCeleste),
# por isso a arvore pode ser usada como indice, igual a Tabela Hash.
# =============================================================================


class No:
    # Pagina da arvore B.
    def __init__(self, folha=True):
        self.chaves = []        # chaves em ordem crescente
        self.objetos = []       # objetos[i] é o objeto associado a chaves[i]
        self.filhos = []        # ponteiros para as paginas de baixo (vazio se folha)
        self.folha = folha      # True se a pagina nao tem filhos


class ArvoreB(IndiceOrdenado):
    def __init__(self, ordem=3):
        if ordem < 3:
            raise ValueError("A ordem mínima de uma árvore B é 3")
        self.ordem = ordem
        self.maxChaves = ordem - 1                  # M - 1
        self.minChaves = (ordem + 1) // 2 - 1       # teto(M/2) - 1 (nao vale para a raiz)
        self.raiz = No()                            # arvore vazia: raiz e uma folha sem chaves

        # Metricas de instrumentacao
        self.qtdElementos = 0       # chaves armazenadas no momento
        self.qtdInsercoes = 0       # insercoes de chaves novas
        self.qtdRemocoes = 0        # remocoes bem-sucedidas
        self.qtdSplits = 0          # divisoes de paginas cheias (insercao)
        self.qtdMerges = 0          # fusoes de paginas (remocao)
        self.qtdEmprestimos = 0     # chaves emprestadas de irmaos (remocao)

    # =========================================================================
    # Busca
    # =========================================================================

    def _posicao(self, no, chave):
        # Percorre as chaves da pagina ate achar a primeira que seja >= chave.
        # O indice devolvido serve para duas coisas:
        #   - se no.chaves[i] == chave, a chave esta nesta pagina;
        #   - caso contrario, filhos[i] e a subarvore onde a chave deveria estar.
        i = 0
        while i < len(no.chaves) and chave > no.chaves[i]:
            i += 1
        return i

    def _buscar_no(self, chave, no=None):
        # Devolve (pagina, indice) onde a chave esta, ou None se nao existir.
        if no is None:
            no = self.raiz                          # a busca sempre comeca pela raiz
        i = self._posicao(no, chave)
        if i < len(no.chaves) and chave == no.chaves[i]:
            return (no, i)                          # encontrada nesta pagina
        if no.folha:
            return None                             # chegou na folha sem encontrar
        return self._buscar_no(chave, no.filhos[i]) # desce para o filho certo

    def buscar(self, chave):
        # Desce da raiz ate a folha comparando as chaves de cada pagina: O(log n).
        # Devolve o objeto associado, ou None se a chave nao existir.
        resultado = self._buscar_no(chave)
        if resultado is None:
            return None
        no, i = resultado
        return no.objetos[i]

    # =========================================================================
    # Insercao
    # Passo 1: achar a folha onde a chave deve entrar.
    # Passo 2: inserir a chave na folha, mantendo a ordem.
    # Passo 3: se a pagina ficou com M chaves (overflow), dividir (split) e
    #          empurrar a chave mediana para o pai. Isso pode se repetir ate a
    #          raiz; se a raiz dividir, a arvore cresce um nivel.
    # =========================================================================

    def inserir(self, chave, objeto):
        # Chave repetida: apenas atualiza o objeto.
        resultado = self._buscar_no(chave)
        if resultado is not None:
            no, i = resultado
            no.objetos[i] = objeto
            return

        resultado = self._inserir(self.raiz, chave, objeto)

        # Se a propria raiz sofreu split, cria uma nova raiz com a mediana.
        # E o unico jeito de a arvore B ganhar altura: ela cresce "para cima".
        if resultado is not None:
            mediana, objeto_mediana, direito = resultado
            nova_raiz = No(folha=False)
            nova_raiz.chaves = [mediana]
            nova_raiz.objetos = [objeto_mediana]
            nova_raiz.filhos = [self.raiz, direito]     # raiz antiga fica a esquerda
            self.raiz = nova_raiz

        self.qtdElementos += 1
        self.qtdInsercoes += 1

    def _inserir(self, no, chave, objeto):
        # Insere recursivamente na subarvore de "no".
        # Devolve None se "no" nao estourou, ou (mediana, objeto, novo_no_direito)
        # se ele precisou ser dividido; nesse caso quem chamou (o pai) recebe a mediana.

        # Passo 1: achar a posicao
        i = self._posicao(no, chave)

        # Passo 2: inserir na folha, ou descer e tratar split do filho
        if no.folha:
            no.chaves.insert(i, chave)
            no.objetos.insert(i, objeto)
        else:
            resultado = self._inserir(no.filhos[i], chave, objeto)
            if resultado is not None:
                # O filho i foi dividido: a mediana sobe para esta pagina na
                # posicao i e a nova pagina da direita vira o filho i + 1.
                mediana, objeto_mediana, direito = resultado
                no.chaves.insert(i, mediana)
                no.objetos.insert(i, objeto_mediana)
                no.filhos.insert(i + 1, direito)

        # Passo 3: overflow (ficou com M chaves)
        if len(no.chaves) > self.maxChaves:
            return self._split(no)
        return None

    def _split(self, no):
        # Divide uma pagina com M chaves:
        #   [ esquerda | mediana | direita ]
        # A pagina original fica com a metade esquerda, uma pagina nova recebe a
        # metade direita e a mediana e devolvida para ser inserida no pai.
        meio = len(no.chaves) // 2
        mediana = no.chaves[meio]
        objeto_mediana = no.objetos[meio]

        direito = No(folha=no.folha)
        direito.chaves = no.chaves[meio + 1:]
        direito.objetos = no.objetos[meio + 1:]
        no.chaves = no.chaves[:meio]
        no.objetos = no.objetos[:meio]

        # Em pagina interna os filhos tambem sao repartidos:
        # os meio + 1 primeiros ficam a esquerda, o restante vai para a direita.
        if not no.folha:
            direito.filhos = no.filhos[meio + 1:]
            no.filhos = no.filhos[:meio + 1]

        self.qtdSplits += 1                                 # instrumentacao
        return mediana, objeto_mediana, direito             # mediana sobe para o pai

    # =========================================================================
    # Remocao
    # Caso 1: a chave esta em uma folha -> basta retira-la.
    # Caso 2: a chave esta em uma pagina interna -> substitui pelo predecessor
    #         ou sucessor in order, ou mescla os dois filhos.
    # Caso 3: se alguma pagina ficar abaixo do minimo (underflow), pega uma
    #         chave emprestada de um irmao; se nao der, mescla com o irmao e
    #         a chave separadora do pai. Se a raiz esvaziar, a altura diminui.
    #
    # A correcao do underflow e feita de baixo para cima: cada chamada recursiva
    # remove na subarvore e, ao voltar, o pai verifica se o filho ficou com
    # chaves de menos (_corrigir_underflow).
    # =========================================================================

    def remover(self, chave):
        # Remove a chave e devolve o objeto associado, ou None se nao existir.
        if self._buscar_no(chave) is None:
            return None

        objeto = self._remover(self.raiz, chave)

        # Caso 3: a raiz ficou vazia apos um merge, a arvore diminui de altura
        # (o unico filho que sobrou vira a nova raiz).
        if len(self.raiz.chaves) == 0 and not self.raiz.folha:
            self.raiz = self.raiz.filhos[0]

        self.qtdElementos -= 1
        self.qtdRemocoes += 1
        return objeto

    def _remover(self, no, chave):
        # Remove a chave da subarvore de "no" e devolve o objeto associado.
        # Quem chama corrige o underflow do filho visitado (correcao de baixo para cima).
        i = self._posicao(no, chave)
        achou = i < len(no.chaves) and no.chaves[i] == chave

        # Caso 1: chave em folha, basta retirar
        # (se a folha ficar com poucas chaves, o pai corrige ao voltar da recursao)
        if no.folha:
            no.chaves.pop(i)
            return no.objetos.pop(i)

        if achou:
            # Caso 2: a chave esta nesta pagina interna. Ela nao pode
            # simplesmente sumir, pois separa os filhos i e i + 1.
            objeto = no.objetos[i]
            esquerdo, direito = no.filhos[i], no.filhos[i + 1]

            # Caso 2.1: filho esquerdo tem chaves de sobra, usa o predecessor in order
            # (a maior chave da subarvore esquerda ocupa o lugar da removida)
            if len(esquerdo.chaves) > self.minChaves:
                chave_pred, objeto_pred = self._maior(esquerdo)
                no.chaves[i], no.objetos[i] = chave_pred, objeto_pred
                self._remover(esquerdo, chave_pred)     # tira o predecessor da folha
                self._corrigir_underflow(no, i)

            # Caso 2.2: filho direito tem chaves de sobra, usa o sucessor in order
            # (a menor chave da subarvore direita ocupa o lugar da removida)
            elif len(direito.chaves) > self.minChaves:
                chave_suc, objeto_suc = self._menor(direito)
                no.chaves[i], no.objetos[i] = chave_suc, objeto_suc
                self._remover(direito, chave_suc)       # tira o sucessor da folha
                self._corrigir_underflow(no, i + 1)

            # Caso 2.3: os dois filhos estao no minimo e sao folhas: mescla e remove
            # (a chave desce para a pagina mesclada e e retirada de la)
            elif esquerdo.folha:
                self._merge(no, i)
                self._remover(esquerdo, chave)
                self._corrigir_underflow(no, i)

            # Filhos internos no minimo: mesclar agora poderia estourar M-1 chaves
            # (ordem impar), entao usa o predecessor e deixa o underflow ser
            # corrigido na volta (empresta ou mescla nos niveis de baixo).
            else:
                chave_pred, objeto_pred = self._maior(esquerdo)
                no.chaves[i], no.objetos[i] = chave_pred, objeto_pred
                self._remover(esquerdo, chave_pred)
                self._corrigir_underflow(no, i)
            return objeto

        # A chave nao esta neste no: desce pelo filho certo e corrige ao voltar
        objeto = self._remover(no.filhos[i], chave)
        self._corrigir_underflow(no, i)
        return objeto

    def _maior(self, no):
        # Predecessor in order: chave mais a direita da subarvore
        # (desce sempre pelo ultimo filho ate a folha).
        while not no.folha:
            no = no.filhos[-1]
        return no.chaves[-1], no.objetos[-1]

    def _menor(self, no):
        # Sucessor in order: chave mais a esquerda da subarvore
        # (desce sempre pelo primeiro filho ate a folha).
        while not no.folha:
            no = no.filhos[0]
        return no.chaves[0], no.objetos[0]

    def _corrigir_underflow(self, pai, i):
        # Se o filho i ficou abaixo do minimo: empresta do irmao esquerdo,
        # senao do direito; se nenhum puder emprestar, mescla com um deles.
        filho = pai.filhos[i]
        if len(filho.chaves) >= self.minChaves:
            return                                      # ainda respeita o minimo

        # Caso 1.2a: irmao esquerdo tem chave de sobra
        if i > 0 and len(pai.filhos[i - 1].chaves) > self.minChaves:
            self._emprestar_esquerda(pai, i)
        # Caso 1.2b: irmao direito tem chave de sobra
        elif i < len(pai.filhos) - 1 and len(pai.filhos[i + 1].chaves) > self.minChaves:
            self._emprestar_direita(pai, i)
        # Caso 3: nenhum irmao pode emprestar, mescla com o esquerdo (se existir)...
        elif i > 0:
            self._merge(pai, i - 1)
        # ...ou com o direito, quando o filho e o primeiro da pagina
        else:
            self._merge(pai, i)

    def _emprestar_esquerda(self, pai, i):
        # Rotacao para a direita:
        #   - a chave separadora do pai desce para o inicio do filho;
        #   - a maior chave do irmao esquerdo sobe para o lugar dela no pai;
        #   - se forem paginas internas, o ultimo filho do irmao passa para o filho.
        filho, irmao = pai.filhos[i], pai.filhos[i - 1]
        filho.chaves.insert(0, pai.chaves[i - 1])
        filho.objetos.insert(0, pai.objetos[i - 1])
        pai.chaves[i - 1] = irmao.chaves.pop()
        pai.objetos[i - 1] = irmao.objetos.pop()
        if not irmao.folha:
            filho.filhos.insert(0, irmao.filhos.pop())
        self.qtdEmprestimos += 1

    def _emprestar_direita(self, pai, i):
        # Rotacao para a esquerda (espelho de _emprestar_esquerda):
        #   - a chave separadora do pai desce para o fim do filho;
        #   - a menor chave do irmao direito sobe para o lugar dela no pai;
        #   - se forem paginas internas, o primeiro filho do irmao passa para o filho.
        filho, irmao = pai.filhos[i], pai.filhos[i + 1]
        filho.chaves.append(pai.chaves[i])
        filho.objetos.append(pai.objetos[i])
        pai.chaves[i] = irmao.chaves.pop(0)
        pai.objetos[i] = irmao.objetos.pop(0)
        if not irmao.folha:
            filho.filhos.append(irmao.filhos.pop(0))
        self.qtdEmprestimos += 1

    def _merge(self, pai, i):
        # Junta filhos[i] + chave separadora do pai + filhos[i+1] em um unico no:
        #   [esquerdo] chave_pai [direito]  ->  [esquerdo + chave_pai + direito]
        # O pai perde uma chave e um filho (a pagina da direita deixa de existir).
        esquerdo, direito = pai.filhos[i], pai.filhos[i + 1]
        esquerdo.chaves.append(pai.chaves.pop(i))
        esquerdo.objetos.append(pai.objetos.pop(i))
        esquerdo.chaves.extend(direito.chaves)
        esquerdo.objetos.extend(direito.objetos)
        esquerdo.filhos.extend(direito.filhos)
        pai.filhos.pop(i + 1)
        self.qtdMerges += 1

    # =========================================================================
    # Listagem e busca por intervalo
    # =========================================================================

    def listar(self):
        # Percurso in order: devolve os objetos ordenados pela chave. O(n).
        lista = []
        self._listar(self.raiz, lista)
        return lista

    def _listar(self, no, lista):
        # Para cada chave: visita primeiro a subarvore a esquerda dela,
        # depois a propria chave; no fim, visita o ultimo filho (maiores chaves).
        for i in range(len(no.chaves)):
            if not no.folha:
                self._listar(no.filhos[i], lista)
            lista.append(no.objetos[i])
        if not no.folha:
            self._listar(no.filhos[-1], lista)

    def buscar_por_intervalo(self, minimo, maximo):
        # Objetos com minimo <= chave <= maximo, em ordem crescente.
        # So visita as subarvores que podem conter chaves do intervalo: O(log n + k),
        # onde k e a quantidade de resultados.
        lista = []
        if minimo <= maximo:                        # intervalo invertido: lista vazia
            self._buscar_por_intervalo(self.raiz, minimo, maximo, lista)
        return lista

    def _buscar_por_intervalo(self, no, minimo, maximo, lista):
        # Mesmo percurso in order de _listar, mas com podas:
        #   - so desce em filhos[i] se puder haver chaves >= minimo a esquerda de chaves[i];
        #   - para assim que encontra uma chave > maximo.
        for i in range(len(no.chaves)):
            chave = no.chaves[i]
            if not no.folha and minimo < chave:
                self._buscar_por_intervalo(no.filhos[i], minimo, maximo, lista)
            if chave > maximo:
                return                      # o resto deste no (e seus filhos) passa do maximo
            if chave >= minimo:
                lista.append(no.objetos[i])
        if not no.folha:
            self._buscar_por_intervalo(no.filhos[-1], minimo, maximo, lista)

    # =========================================================================
    # Metricas e depuracao
    # =========================================================================

    def altura(self):
        # Como todas as folhas estao no mesmo nivel, basta descer pelo primeiro filho.
        h, no = 1, self.raiz
        while not no.folha:
            no = no.filhos[0]
            h += 1
        return h

    def _contar_nos(self, no):
        # Quantidade de paginas da subarvore (a propria pagina + as dos filhos).
        return 1 + sum(self._contar_nos(f) for f in no.filhos)

    def imprimir_metricas(self):
        print(f"Elementos: {self.qtdElementos}")
        print(f"Ordem: {self.ordem} (chaves por página: {self.minChaves} a {self.maxChaves})")
        print(f"Altura: {self.altura()}")
        print(f"Páginas: {self._contar_nos(self.raiz)}")
        print(f"Splits: {self.qtdSplits}")
        print(f"Merges: {self.qtdMerges}")
        print(f"Empréstimos: {self.qtdEmprestimos}")
        print(f"Inserções: {self.qtdInsercoes}")
        print(f"Remoções: {self.qtdRemocoes}")

    def exibir(self, no=None, nivel=0):
        # Imprime a arvore de lado, uma pagina por linha, indentada pelo nivel.
        if no is None:
            no = self.raiz
        print("    " * nivel + str(no.chaves))
        for f in no.filhos:
            self.exibir(f, nivel + 1)
