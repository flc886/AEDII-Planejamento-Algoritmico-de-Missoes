from estruturas.Interfaces import EstruturaIndice

# Tabela Hash com encadeamento externo.
# Cada posicao do vetor e o inicio de uma lista; chaves que caem no mesmo
# endereco (colisao) vao para o inicio da lista. Quando o fator de carga
# passa de 0.75 o vetor dobra de tamanho (rehashing).
#
# Exemplo com M = 5, "marte" e "terra" colidindo no endereco 2:
#       [0] -> None
#       [1] -> "venus" -> None
#       [2] -> "terra" -> "marte" -> None
#       [3] -> None
#       [4] -> "lua" -> None


class NoExterno:
    def __init__(self, chave, objeto):
        self.chave = chave
        self.objeto = objeto        # ex.: um CorpoCeleste
        self.proximo = None


class TabelaHash(EstruturaIndice):
    LIMITE_CARGA = 0.75

    def __init__(self, tamanho=53):
        # tamanho primo espalha melhor as chaves

        if tamanho <= 0:
            raise ValueError("O tamanho inicial deve ser maior que zero.")
        self.tamanho = tamanho
        self.tabela = [None] * tamanho
        self.fatorCarga = 0

        # Metricas
        self.colisoes = 0
        self.qtdElementos = 0
        self.qtdRehashings = 0
        self.qtdInsercoes = 0
        self.custoRehashing = 0     # nos movidos em todos os rehashings

    def _hash(self, string: str, tamanho=None):
        # Hash polinomial (base 31) pelo metodo de Horner, igual ao hashCode
        # do Java. A ordem dos caracteres importa ("amor" != "roma").
        # tamanho e usado no rehashing para calcular o endereco no vetor novo.
        hashCode = 0
        if tamanho is None:
            tamanho = self.tamanho

        for char in string:
            hashCode = (hashCode * 31 + ord(char))

        return hashCode % tamanho

    def _rehashing(self):
        # Dobra o vetor e reposiciona todas as chaves. Custa O(n), mas como o
        # tamanho dobra, o custo amortizado por insercao fica O(1).
        novoTamanho = self.tamanho * 2
        novaTabela = [None] * novoTamanho

        for endereco in range(self.tamanho):
            nodo = self.tabela[endereco]
            while nodo is not None:
                # reaproveita o proprio no, so muda o ponteiro
                proximo = nodo.proximo
                indice = self._hash(nodo.chave, novoTamanho)
                nodo.proximo = novaTabela[indice]
                novaTabela[indice] = nodo
                self.custoRehashing += 1
                nodo = proximo

        self.tabela = novaTabela
        self.tamanho = novoTamanho
        self.fatorCarga = self.qtdElementos / self.tamanho
        self.qtdRehashings += 1

    def inserir(self, chave, objeto):
        # Se a chave ja existe so atualiza o objeto; senao insere no inicio da lista.
        indice = self._hash(chave)

        atual = self.tabela[indice]
        while atual is not None:
            if atual.chave == chave:
                atual.objeto = objeto
                return
            atual = atual.proximo

        novo = NoExterno(chave, objeto)
        if self.tabela[indice] is not None:
            self.colisoes += 1
        novo.proximo = self.tabela[indice]
        self.tabela[indice] = novo

        self.qtdElementos += 1
        self.qtdInsercoes += 1
        self.fatorCarga = self.qtdElementos / self.tamanho

        if self.fatorCarga >= self.LIMITE_CARGA:
            self._rehashing()

    def buscar(self, chave):
        atual = self.tabela[self._hash(chave)]

        while atual is not None:
            if atual.chave == chave:
                return atual.objeto

            atual = atual.proximo

        return None

    def remover(self, chave):
        # Guarda o anterior para religar a lista. O vetor nao diminui.
        indice = self._hash(chave)
        atual = self.tabela[indice]
        anterior = None

        while atual is not None:
            if atual.chave == chave:
                if anterior is None:
                    # Se for a cabeça da lista
                    self.tabela[indice] = atual.proximo
                else:
                    # Se for no meio ou fim
                    anterior.proximo = atual.proximo

                atual.proximo = None
                self.qtdElementos -= 1
                self.fatorCarga = self.qtdElementos / self.tamanho

                return atual.objeto

            anterior = atual
            atual = atual.proximo

        return None

    def listar(self):
        # A ordem segue os enderecos, nao e alfabetica.
        lista = []
        for endereco in self.tabela:
            nodo = endereco
            while nodo is not None:
                lista.append(nodo.objeto)
                nodo = nodo.proximo

        return lista

    def imprimir_metricas(self):
        print(f"Elementos: {self.qtdElementos}")
        print(f"Capacidade: {self.tamanho}")
        print(f"Colisões: {self.colisoes}")
        print(f"Fator de carga: {self.fatorCarga:.3f}")
        print(f"Rehashings: {self.qtdRehashings}")
