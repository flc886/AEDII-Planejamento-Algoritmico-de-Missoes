from estruturas.Interfaces import IndiceOrdenado

# Arvore B de ordem M
#   Número de chaves em um nó:
#       - Mínimo: teto(M/2) - 1 chaves
#       - Máximo: M - 1 chaves
#   Número de filhos em um nó:
#       - Mínimo: teto(M/2) filhos
#       - Máximo: M filhos
#
# Pagina com chaves [A, B]:
#       filhos[0]  -> chaves menores que A
#       filhos[1]  -> chaves entre A e B
#       filhos[2]  -> chaves maiores que B


class No:
    def __init__(self, folha=True):
        self.chaves = []        # em ordem crescente
        self.objetos = []       # objetos[i] é o objeto de chaves[i]
        self.filhos = []
        self.folha = folha


class ArvoreB(IndiceOrdenado):
    def __init__(self, ordem=3):
        if ordem < 3:
            raise ValueError("A ordem mínima de uma árvore B é 3")
        self.ordem = ordem
        self.maxChaves = ordem - 1
        self.minChaves = (ordem + 1) // 2 - 1       # nao vale para a raiz
        self.raiz = No()

        # Metricas
        self.qtdElementos = 0
        self.qtdInsercoes = 0
        self.qtdRemocoes = 0
        self.qtdSplits = 0
        self.qtdMerges = 0
        self.qtdEmprestimos = 0

    # ---------- Busca ----------

    def _posicao(self, no, chave):
        # Primeiro i com chaves[i] >= chave: ou a chave esta aqui, ou desce em filhos[i].
        i = 0
        while i < len(no.chaves) and chave > no.chaves[i]:
            i += 1
        return i

    def _buscar_no(self, chave, no=None):
        # Retorna (pagina, indice) ou None.
        if no is None:
            no = self.raiz
        i = self._posicao(no, chave)
        if i < len(no.chaves) and chave == no.chaves[i]:
            return (no, i)
        if no.folha:
            return None
        return self._buscar_no(chave, no.filhos[i])

    def buscar(self, chave):
        # O(log n)
        resultado = self._buscar_no(chave)
        if resultado is None:
            return None
        no, i = resultado
        return no.objetos[i]

    # ---------- Insercao ----------
    # Insere na folha; se a pagina passar de M-1 chaves faz split e a mediana
    # sobe pro pai. Se a raiz dividir, a arvore ganha um nivel.

    def inserir(self, chave, objeto):
        # chave repetida: so atualiza o objeto
        resultado = self._buscar_no(chave)
        if resultado is not None:
            no, i = resultado
            no.objetos[i] = objeto
            return

        resultado = self._inserir(self.raiz, chave, objeto)

        # a raiz dividiu: nova raiz com a mediana (arvore cresce pra cima)
        if resultado is not None:
            mediana, objeto_mediana, direito = resultado
            nova_raiz = No(folha=False)
            nova_raiz.chaves = [mediana]
            nova_raiz.objetos = [objeto_mediana]
            nova_raiz.filhos = [self.raiz, direito]
            self.raiz = nova_raiz

        self.qtdElementos += 1
        self.qtdInsercoes += 1

    def _inserir(self, no, chave, objeto):
        # Retorna None ou (mediana, objeto, novo_no_direito) se "no" dividiu.
        i = self._posicao(no, chave)

        if no.folha:
            no.chaves.insert(i, chave)
            no.objetos.insert(i, objeto)
        else:
            resultado = self._inserir(no.filhos[i], chave, objeto)
            if resultado is not None:
                # filho i dividiu: mediana entra aqui e o novo no vira filho i+1
                mediana, objeto_mediana, direito = resultado
                no.chaves.insert(i, mediana)
                no.objetos.insert(i, objeto_mediana)
                no.filhos.insert(i + 1, direito)

        if len(no.chaves) > self.maxChaves:
            return self._split(no)
        return None

    def _split(self, no):
        # [ esquerda | mediana | direita ] -> no fica com a esquerda,
        # um no novo com a direita e a mediana sobe.
        meio = len(no.chaves) // 2
        mediana = no.chaves[meio]
        objeto_mediana = no.objetos[meio]

        direito = No(folha=no.folha)
        direito.chaves = no.chaves[meio + 1:]
        direito.objetos = no.objetos[meio + 1:]
        no.chaves = no.chaves[:meio]
        no.objetos = no.objetos[:meio]

        if not no.folha:
            direito.filhos = no.filhos[meio + 1:]
            no.filhos = no.filhos[:meio + 1]

        self.qtdSplits += 1
        return mediana, objeto_mediana, direito

    # ---------- Remocao ----------
    # Caso 1: chave em folha -> remove direto.
    # Caso 2: chave em pagina interna -> troca pelo predecessor/sucessor ou faz merge.
    # Caso 3: underflow -> empresta de um irmao ou faz merge com ele.
    # O underflow e corrigido pelo pai na volta da recursao.

    def remover(self, chave):
        if self._buscar_no(chave) is None:
            return None

        objeto = self._remover(self.raiz, chave)

        # raiz esvaziou depois de um merge: a altura diminui
        if len(self.raiz.chaves) == 0 and not self.raiz.folha:
            self.raiz = self.raiz.filhos[0]

        self.qtdElementos -= 1
        self.qtdRemocoes += 1
        return objeto

    def _remover(self, no, chave):
        i = self._posicao(no, chave)
        achou = i < len(no.chaves) and no.chaves[i] == chave

        # Caso 1
        if no.folha:
            no.chaves.pop(i)
            return no.objetos.pop(i)

        if achou:
            # Caso 2
            objeto = no.objetos[i]
            esquerdo, direito = no.filhos[i], no.filhos[i + 1]

            # 2.1: esquerdo tem chave sobrando -> predecessor
            if len(esquerdo.chaves) > self.minChaves:
                chave_pred, objeto_pred = self._maior(esquerdo)
                no.chaves[i], no.objetos[i] = chave_pred, objeto_pred
                self._remover(esquerdo, chave_pred)
                self._corrigir_underflow(no, i)

            # 2.2: direito tem chave sobrando -> sucessor
            elif len(direito.chaves) > self.minChaves:
                chave_suc, objeto_suc = self._menor(direito)
                no.chaves[i], no.objetos[i] = chave_suc, objeto_suc
                self._remover(direito, chave_suc)
                self._corrigir_underflow(no, i + 1)

            # 2.3: os dois no minimo e sao folhas -> merge e remove
            elif esquerdo.folha:
                self._merge(no, i)
                self._remover(esquerdo, chave)
                self._corrigir_underflow(no, i)

            # filhos internos no minimo: merge agora podia estourar (ordem impar),
            # entao usa o predecessor e corrige na volta
            else:
                chave_pred, objeto_pred = self._maior(esquerdo)
                no.chaves[i], no.objetos[i] = chave_pred, objeto_pred
                self._remover(esquerdo, chave_pred)
                self._corrigir_underflow(no, i)
            return objeto

        objeto = self._remover(no.filhos[i], chave)
        self._corrigir_underflow(no, i)
        return objeto

    def _maior(self, no):
        # predecessor in order
        while not no.folha:
            no = no.filhos[-1]
        return no.chaves[-1], no.objetos[-1]

    def _menor(self, no):
        # sucessor in order
        while not no.folha:
            no = no.filhos[0]
        return no.chaves[0], no.objetos[0]

    def _corrigir_underflow(self, pai, i):
        filho = pai.filhos[i]
        if len(filho.chaves) >= self.minChaves:
            return

        if i > 0 and len(pai.filhos[i - 1].chaves) > self.minChaves:
            self._emprestar_esquerda(pai, i)
        elif i < len(pai.filhos) - 1 and len(pai.filhos[i + 1].chaves) > self.minChaves:
            self._emprestar_direita(pai, i)
        elif i > 0:
            self._merge(pai, i - 1)
        else:
            self._merge(pai, i)

    def _emprestar_esquerda(self, pai, i):
        # rotacao pra direita: separadora do pai desce, maior do irmao sobe
        filho, irmao = pai.filhos[i], pai.filhos[i - 1]
        filho.chaves.insert(0, pai.chaves[i - 1])
        filho.objetos.insert(0, pai.objetos[i - 1])
        pai.chaves[i - 1] = irmao.chaves.pop()
        pai.objetos[i - 1] = irmao.objetos.pop()
        if not irmao.folha:
            filho.filhos.insert(0, irmao.filhos.pop())
        self.qtdEmprestimos += 1

    def _emprestar_direita(self, pai, i):
        # rotacao pra esquerda (espelho da anterior)
        filho, irmao = pai.filhos[i], pai.filhos[i + 1]
        filho.chaves.append(pai.chaves[i])
        filho.objetos.append(pai.objetos[i])
        pai.chaves[i] = irmao.chaves.pop(0)
        pai.objetos[i] = irmao.objetos.pop(0)
        if not irmao.folha:
            filho.filhos.append(irmao.filhos.pop(0))
        self.qtdEmprestimos += 1

    def _merge(self, pai, i):
        # [esquerdo] chave_pai [direito] -> [esquerdo + chave_pai + direito]
        esquerdo, direito = pai.filhos[i], pai.filhos[i + 1]
        esquerdo.chaves.append(pai.chaves.pop(i))
        esquerdo.objetos.append(pai.objetos.pop(i))
        esquerdo.chaves.extend(direito.chaves)
        esquerdo.objetos.extend(direito.objetos)
        esquerdo.filhos.extend(direito.filhos)
        pai.filhos.pop(i + 1)
        self.qtdMerges += 1

    # ---------- Listagem ----------

    def listar(self):
        # in order -> ordenado pela chave
        lista = []
        self._listar(self.raiz, lista)
        return lista

    def _listar(self, no, lista):
        for i in range(len(no.chaves)):
            if not no.folha:
                self._listar(no.filhos[i], lista)
            lista.append(no.objetos[i])
        if not no.folha:
            self._listar(no.filhos[-1], lista)

    def buscar_por_intervalo(self, minimo, maximo):
        # minimo <= chave <= maximo, O(log n + k)
        lista = []
        if minimo <= maximo:
            self._buscar_por_intervalo(self.raiz, minimo, maximo, lista)
        return lista

    def _buscar_por_intervalo(self, no, minimo, maximo, lista):
        # in order, mas so desce onde pode ter chave do intervalo
        for i in range(len(no.chaves)):
            chave = no.chaves[i]
            if not no.folha and minimo < chave:
                self._buscar_por_intervalo(no.filhos[i], minimo, maximo, lista)
            if chave > maximo:
                return
            if chave >= minimo:
                lista.append(no.objetos[i])
        if not no.folha:
            self._buscar_por_intervalo(no.filhos[-1], minimo, maximo, lista)

    # ---------- Metricas ----------

    def altura(self):
        # todas as folhas estao no mesmo nivel
        h, no = 1, self.raiz
        while not no.folha:
            no = no.filhos[0]
            h += 1
        return h

    def _contar_nos(self, no):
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
        if no is None:
            no = self.raiz
        print("    " * nivel + str(no.chaves))
        for f in no.filhos:
            self.exibir(f, nivel + 1)
