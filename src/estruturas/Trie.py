from estruturas.Interfaces import IndicePrefixo

# Trie (arvore de prefixos). Cada nivel e um caractere da chave e o no
# marcado com fim_palavra guarda o objeto.
#
# Exemplo com "marte", "mercurio" e "mar" (* = fim_palavra):
#                  (raiz)
#                    m
#                 a     e
#                 r*    r
#                 t     c
#                 e*    u ...

class NoTrie:
    def __init__(self):
        self.filhos = {}            # caractere -> NoTrie
        self.fim_palavra = False
        self.objeto = None


class Trie(IndicePrefixo):
    def __init__(self):
        self.raiz = NoTrie()

        # Metricas
        self.qtdElementos = 0
        self.qtdNos = 1                 # conta a raiz
        self.qtdInsercoes = 0
        self.qtdRemocoes = 0
        self.qtdNosCriados = 0
        self.qtdNosRemovidos = 0
        self.qtdBuscas = 0
        self.qtdBuscasPrefixo = 0
        self.qtdNosVisitados = 0        # total em buscas e prefixos
        self.qtdNosVisitadosUltima = 0  # so da ultima operacao

    def _normalizar(self, chave):
        # "Marte", "marte" e " MARTE " viram a mesma chave
        if not isinstance(chave, str):
            raise TypeError("A chave da Trie deve ser uma string.")
        return chave.strip().lower()

    def _descer(self, texto):
        # Segue os caracteres de texto a partir da raiz.
        # Retorna (no_final, nos_visitados); no_final = None se o caminho nao existe.
        no = self.raiz
        visitados = 1
        for caractere in texto:
            if caractere not in no.filhos:
                return None, visitados
            no = no.filhos[caractere]
            visitados += 1
        return no, visitados

    def _registrar_visitas(self, visitados):
        self.qtdNosVisitadosUltima = visitados
        self.qtdNosVisitados += visitados

    def inserir(self, chave, objeto):
        # Cria os nos que faltarem no caminho; prefixos comuns sao reaproveitados.
        chave = self._normalizar(chave)
        if chave == "":
            raise ValueError("A chave não pode ser vazia.")

        no = self.raiz
        for caractere in chave:
            if caractere not in no.filhos:
                no.filhos[caractere] = NoTrie()
                self.qtdNos += 1
                self.qtdNosCriados += 1
            no = no.filhos[caractere]

        # chave repetida: so atualiza o objeto
        if no.fim_palavra:
            no.objeto = objeto
            return

        no.fim_palavra = True
        no.objeto = objeto
        self.qtdElementos += 1
        self.qtdInsercoes += 1

    def buscar(self, chave):
        # O(m). Se o caminho existe mas nao e fim_palavra, e so prefixo de outra chave.
        no, visitados = self._descer(self._normalizar(chave))
        self.qtdBuscas += 1
        self._registrar_visitas(visitados)

        if no is None or not no.fim_palavra:
            return None
        return no.objeto

    def remover(self, chave):
        # Desce guardando o caminho, desmarca a chave e depois sobe podando
        # os nos que ficaram sem filhos e nao terminam outra chave.
        # Ex.: com "mar" e "marte", remover "marte" poda "e" e "t" e para no "r".
        chave = self._normalizar(chave)

        # os nos nao tem ponteiro pro pai, por isso guarda (pai, caractere)
        caminho = []
        no = self.raiz
        for caractere in chave:
            if caractere not in no.filhos:
                return None
            caminho.append((no, caractere))
            no = no.filhos[caractere]

        if not no.fim_palavra:
            return None

        objeto = no.objeto
        no.fim_palavra = False
        no.objeto = None

        while caminho:
            pai, caractere = caminho.pop()
            filho = pai.filhos[caractere]
            if filho.filhos or filho.fim_palavra:
                break
            del pai.filhos[caractere]
            self.qtdNos -= 1
            self.qtdNosRemovidos += 1

        self.qtdElementos -= 1
        self.qtdRemocoes += 1
        return objeto

    def _coletar(self, no, prefixo, resultado, apenas_chaves=False):
        # DFS em pre-ordem com os filhos em ordem alfabetica.
        # Retorna quantos nos foram visitados.
        visitados = 1
        if no.fim_palavra:
            resultado.append(prefixo if apenas_chaves else no.objeto)
        for caractere in sorted(no.filhos):
            visitados += self._coletar(no.filhos[caractere], prefixo + caractere,
                                       resultado, apenas_chaves)
        return visitados

    def listar(self):
        lista = []
        self._coletar(self.raiz, "", lista)
        return lista

    def listar_chaves(self):
        chaves = []
        self._coletar(self.raiz, "", chaves, apenas_chaves=True)
        return chaves

    def buscar_por_prefixo(self, prefixo):
        # Desce ate o prefixo, O(p), e coleta a subarvore, O(k).
        return self._buscar_prefixo(prefixo, apenas_chaves=False)

    def autocompletar(self, prefixo, limite=None):
        # ex.: "ma" -> ["marte"]
        chaves = self._buscar_prefixo(prefixo, apenas_chaves=True)
        if limite is not None:
            chaves = chaves[:limite]
        return chaves

    def _buscar_prefixo(self, prefixo, apenas_chaves):
        prefixo = self._normalizar(prefixo)
        self.qtdBuscasPrefixo += 1

        no, visitados = self._descer(prefixo)
        resultado = []

        if no is not None:
            # -1 porque o no do prefixo ja foi contado na descida
            visitados += self._coletar(no, prefixo, resultado, apenas_chaves) - 1

        self._registrar_visitas(visitados)
        return resultado

    def contem_prefixo(self, prefixo):
        no, visitados = self._descer(self._normalizar(prefixo))
        self._registrar_visitas(visitados)
        return no is not None

    def altura(self):
        # = tamanho da maior chave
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
        # Imprime a arvore de lado; * marca fim de chave.
        if no is None:
            no = self.raiz
            print("(raiz)")
        for caractere in sorted(no.filhos):
            filho = no.filhos[caractere]
            print("    " * (nivel + 1) + caractere + ("*" if filho.fim_palavra else ""))
            self.exibir(filho, nivel + 1)
