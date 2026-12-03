from estruturas.Interfaces import EstruturaIndice

# =============================================================================
# Tabela Hash (com encadeamento externo)
# -----------------------------------------------------------------------------
# Estrutura que guarda pares (chave, objeto) em um vetor de tamanho M. A
# posicao de cada chave e calculada por uma funcao hash, que transforma a
# chave (uma string) em um indice entre 0 e M - 1. Regras:
#   - Cada posicao do vetor (chamada de "endereco" ou "balde") guarda o
#     inicio de uma lista encadeada;
#   - Quando duas chaves diferentes caem no mesmo endereco ocorre uma
#     COLISAO: a nova chave e simplesmente colocada no inicio da lista
#     daquele endereco (encadeamento externo);
#   - Fator de carga = quantidade de elementos / tamanho do vetor. Ele indica
#     o tamanho medio de cada lista;
#   - Quando o fator de carga passa do limite (0.75), o vetor e dobrado e
#     todas as chaves sao redistribuidas (REHASHING).
#
# Exemplo com M = 5, em que "marte" e "terra" colidem no endereco 2:
#       [0] -> None
#       [1] -> "venus" -> None
#       [2] -> "terra" -> "marte" -> None
#       [3] -> None
#       [4] -> "lua" -> None
#
# Mantendo o fator de carga baixo, as listas ficam curtas e busca, insercao e
# remocao custam O(1) em media (O(n) no pior caso, se tudo colidir).
# Diferente da Arvore B e da Trie, a tabela hash NAO mantem as chaves em
# ordem, por isso so oferece as operacoes basicas de indice.
# =============================================================================


class NoExterno:
    # No de lista encadeada alocado dinamicamente (fora do array).
    def __init__(self, chave, objeto):
        self.chave = chave          # chave usada no calculo do hash (ex.: nome)
        self.objeto = objeto        # objeto associado (ex.: um CorpoCeleste)
        self.proximo = None         # proximo no da lista do mesmo endereco


class TabelaHash(EstruturaIndice):
    LIMITE_CARGA = 0.75         # fator de carga maximo antes de fazer rehashing
    
    def __init__(self, tamanho=53):
        # O tamanho inicial padrao e um numero primo (53): primos espalham
        # melhor as chaves no "% tamanho" da funcao hash.
        
        if tamanho <= 0:
            raise ValueError("O tamanho inicial deve ser maior que zero.")
        self.tamanho = tamanho                  # M: quantidade de enderecos do vetor
        self.tabela = [None] * tamanho          # cada posicao e o inicio de uma lista (vazia = None)
        self.fatorCarga = 0                     # qtdElementos / tamanho

        # Metricas de instrumentacao
        self.colisoes = 0           # insercoes que caíram em endereco ja ocupado
        self.qtdElementos = 0       # chaves armazenadas no momento
        self.qtdRehashings = 0      # quantas vezes o vetor foi redimensionado
        self.qtdInsercoes = 0       # insercoes de chaves novas
        self.custoRehashing = 0     # total de nos movidos em todos os rehashings
        
    # =========================================================================
    # Funcao hash
    # =========================================================================

    def _hash(self, string: str, tamanho=None):
        # Hash polinomial (o mesmo metodo usado pelo hashCode de String em Java):
        # para a chave c0 c1 ... c(n-1), calcula
        #       c0 * 31^(n-1) + c1 * 31^(n-2) + ... + c(n-1)
        # usando o metodo de Horner (multiplica o acumulado por 31 e soma o
        # proximo caractere). Assim a ORDEM dos caracteres importa: "amor" e
        # "roma" geram valores diferentes, o que nao aconteceria somando so
        # os codigos dos caracteres. O 31 e primo, o que ajuda a espalhar.
        #
        # O parametro tamanho permite calcular o endereco para um vetor
        # diferente do atual (usado no rehashing, com o vetor novo).
        hashCode = 0
        if tamanho is None:
            tamanho = self.tamanho
        
        for char in string:
            hashCode = (hashCode * 31 + ord(char))      # ord() = codigo Unicode do caractere
            
        # O resto da divisao transforma o numero (que pode ser enorme) em um
        # indice valido do vetor, entre 0 e tamanho - 1.
        return hashCode % tamanho
        
    # =========================================================================
    # Redimensionamento (rehashing)
    # =========================================================================

    def _rehashing(self):
        # Dobra o tamanho do vetor e reinsere todas as chaves. E necessario
        # recalcular o endereco de cada chave, porque o hash depende do
        # tamanho ("% tamanho"): uma chave no endereco 7 de um vetor de 53
        # pode ir para outro endereco no vetor de 106.
        # Custa O(n), mas acontece raramente: como o tamanho dobra a cada vez,
        # o custo amortizado por insercao continua O(1).
        novoTamanho = self.tamanho * 2
        novaTabela = [None] * novoTamanho
        
        for endereco in range(self.tamanho):
            nodo = self.tabela[endereco]
            while nodo is not None:
                # Percorre a lista do endereço reposicionando os nodos
                # Os nos sao reaproveitados (nao se cria NoExterno novo): cada
                # um e apenas religado no inicio da lista do novo endereco.
                proximo = nodo.proximo                  # guarda o resto da lista antes de mudar o ponteiro
                indice = self._hash(nodo.chave, novoTamanho)
                nodo.proximo = novaTabela[indice]       # insere no inicio da lista nova
                novaTabela[indice] = nodo
                self.custoRehashing += 1
                nodo = proximo
                    
        # Troca o vetor antigo pelo novo e atualiza o fator de carga
        # (que cai pela metade, pois o tamanho dobrou).
        self.tabela = novaTabela
        self.tamanho = novoTamanho
        self.fatorCarga = self.qtdElementos / self.tamanho
        self.qtdRehashings += 1

    # =========================================================================
    # Insercao
    # =========================================================================

    def inserir(self, chave, objeto):
        # Calcula o endereco e percorre a lista dele:
        #   - se a chave ja existe, apenas atualiza o objeto (sem duplicar);
        #   - senao, cria um no novo no inicio da lista.
        # Inserir no inicio custa O(1), sem precisar ir ate o fim da lista.
        indice = self._hash(chave)
          
        # Procura a chave na lista do endereco
        atual = self.tabela[indice]
        while atual is not None:
            if atual.chave == chave:
                atual.objeto = objeto           # chave repetida: so substitui o objeto
                return
            atual = atual.proximo

        # Chave nova: se o endereco ja tinha algum no, houve colisao
        novo = NoExterno(chave, objeto)
        if self.tabela[indice] is not None:
            self.colisoes += 1
        novo.proximo = self.tabela[indice]      # o novo no aponta para o antigo primeiro
        self.tabela[indice] = novo              # e passa a ser o inicio da lista

        self.qtdElementos += 1
        self.qtdInsercoes += 1
        self.fatorCarga = self.qtdElementos / self.tamanho

        # Listas longas deixariam as operacoes lentas: ao passar do limite,
        # aumenta o vetor para espalhar as chaves.
        if self.fatorCarga >= self.LIMITE_CARGA:
            self._rehashing()
            
    # =========================================================================
    # Busca
    # =========================================================================

    def buscar(self, chave):
        # Vai direto ao endereco da chave e percorre so a lista daquele
        # endereco. Devolve o objeto associado, ou None se nao existir.
        atual = self.tabela[self._hash(chave)]
        
        while atual is not None:
            if atual.chave == chave:
                return atual.objeto
            
            atual = atual.proximo
            
        return None
        
    # =========================================================================
    # Remocao
    # =========================================================================

    def remover(self, chave):
        # Procura a chave na lista do seu endereco guardando tambem o no
        # ANTERIOR, pois para tirar um no da lista encadeada e preciso fazer
        # o anterior apontar para o proximo dele.
        # Devolve o objeto removido, ou None se a chave nao existir.
        # Obs.: o vetor nunca diminui (nao ha rehashing na remocao).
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
                
                atual.proximo = None            # desliga o no removido da lista
                self.qtdElementos -= 1
                self.fatorCarga = self.qtdElementos / self.tamanho
            
                return atual.objeto
        
            anterior = atual
            atual = atual.proximo
        
        return None
    
    # =========================================================================
    # Listagem e metricas
    # =========================================================================

    def listar(self):
        # Percorre todos os enderecos e todas as listas, juntando os objetos.
        # A ordem do resultado segue os enderecos do vetor, ou seja, NAO e
        # alfabetica (para isso, usar a Arvore B ou a Trie).
        lista = []
        for endereco in self.tabela:
            nodo = endereco
            while nodo is not None:
                lista.append(nodo.objeto)
                nodo = nodo.proximo
        
        return lista

    def imprimir_metricas(self):
        # Mostra os contadores usados na analise de desempenho da estrutura.
        print(f"Elementos: {self.qtdElementos}")
        print(f"Capacidade: {self.tamanho}")
        print(f"Colisões: {self.colisoes}")
        print(f"Fator de carga: {self.fatorCarga:.3f}")
        print(f"Rehashings: {self.qtdRehashings}")
