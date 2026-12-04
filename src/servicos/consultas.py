
# Valor maior que qualquer id (strings): usado como limite superior das chaves
# compostas (gravidade, id) na busca por intervalo da Arvore B.
_ID_MAXIMO = "\U0010ffff"


class Consultas:
    def __init__(self, tabela, trie=None, arvore=None):
        # Cada consulta usa o indice mais adequado, sem conhecer os detalhes
        # internos das estruturas (so as interfaces de estruturas/Interfaces.py):
        #   - tabela (Tabela Hash)  -> busca exata por id ............ O(1)
        #   - trie   (IndicePrefixo) -> busca por prefixo do nome .... O(p + k)
        #   - arvore (IndiceOrdenado) -> busca por faixa de gravidade  O(log n + k)
        # trie e arvore sao opcionais: sem elas, as consultas voltam a varrer
        # a tabela (comportamento da Parte 1).
        self.tabela = tabela
        self.trie = trie
        self.arvore = arvore

    # -------------------------------------------------------------------------
    # Montagem dos indices (chamada uma vez pelo main, apos carregar os dados)
    # -------------------------------------------------------------------------

    @staticmethod
    def chave_nome(corpo):
        # Chave da Trie: nome em ingles; 33 corpos vem sem englishName da API,
        # entao usa o nome original (ou o id) como alternativa.
        return corpo.nome_ingles or corpo.nome or corpo.id

    @staticmethod
    def chave_gravidade(corpo):
        # Chave da Arvore B: (gravidade, id). A gravidade sozinha NAO serve como
        # chave, pois ha valores repetidos (494 dos 554 corpos tem gravidade 0)
        # e a arvore substitui o objeto quando a chave se repete. O id desempata
        # e torna a chave unica, mantendo a ordem por gravidade.
        return (corpo.gravidade, corpo.id)

    @staticmethod
    def indexar(corpos, tabela, trie=None, arvore=None):
        # Insere cada corpo em todas as estruturas recebidas. O(n) na Hash,
        # O(n * m) na Trie (m = tamanho do nome) e O(n log n) na Arvore B.
        for corpo in corpos:
            tabela.inserir(corpo.id, corpo)
            if trie is not None:
                trie.inserir(Consultas.chave_nome(corpo), corpo)
            # Corpos sem gravidade informada ficam fora do indice ordenado,
            # assim como ja eram ignorados no filtro por gravidade.
            if arvore is not None and corpo.gravidade is not None:
                arvore.inserir(Consultas.chave_gravidade(corpo), corpo)

    # -------------------------------------------------------------------------
    # Consultas da Parte 1
    # -------------------------------------------------------------------------

    def buscar_por_id(self, identificador):
        # 6.1 - Busca direta pela chave do corpo na Tabela Hash: O(1) em media.
        return self.tabela.buscar(identificador)

    def buscar_por_nome(self, nome):
        # 6.2 - Busca por TRECHO do nome (local ou ingles). Como o trecho pode
        # estar no meio do nome, nenhum indice ajuda: varre todos os corpos, O(n).
        # Para nomes que COMECAM com o texto, use buscar_por_prefixo (Trie).
        nome = nome.lower()

        return [
            corpo
            for corpo in self.tabela.listar()
            if nome in corpo.nome.lower()
            or nome in corpo.nome_ingles.lower()
        ]

    def listar_todos(self):
        # Devolve os valores armazenados no índice para operações de varredura.
        return self.tabela.listar()

    def filtrar_por_tipo(self, tipo):
        # 6.3 - A comparação sem diferenciar maiúsculas/minúsculas facilita a entrada.
        # Como não há índice por tipo, filtrar percorre todos os corpos: O(n).
        tipo = tipo.lower()

        return [
            corpo
            for corpo in self.tabela.listar()
            if corpo.tipo and corpo.tipo.lower() == tipo
        ]

    def filtrar_por_gravidade(self, gravidade_minima):
        # 6.3 - Corpos com gravidade >= minima. Com a Arvore B e uma busca por
        # intervalo aberto em cima: O(log n + k). Sem ela, varredura O(n).
        if self.arvore is not None:
            return self.filtrar_por_faixa_gravidade(gravidade_minima, float("inf"))

        return [
            corpo
            for corpo in self.tabela.listar()
            if corpo.gravidade is not None
            and corpo.gravidade >= gravidade_minima
        ]

    # 6.4 - Operação adicional: luas de um planeta
    def luas_de(self, id_planeta):
        # Primeiro localiza o planeta; depois resolve cada referência de lua no índice.
        planeta = self.tabela.buscar(id_planeta)
        if planeta is None or not planeta.luas:
            return []

        luas = []
        for lua in planeta.luas:
            id_lua = lua["rel"].rstrip("/").split("/")[-1]
            corpo = self.tabela.buscar(id_lua)
            if corpo is not None:
                luas.append(corpo)
        return luas

    # -------------------------------------------------------------------------
    # Consultas da Parte 2 (Trie e Arvore B)
    # -------------------------------------------------------------------------

    def buscar_por_prefixo(self, prefixo):
        # Corpos cujo nome COMECA com o prefixo, em ordem alfabetica (Trie).
        # Desce p caracteres e coleta a subarvore: O(p + k), sem varrer os
        # outros corpos. Sem Trie, faz a varredura O(n) equivalente.
        if self.trie is not None:
            return self.trie.buscar_por_prefixo(prefixo)

        prefixo = prefixo.strip().lower()
        resultado = [c for c in self.tabela.listar()
                     if self.chave_nome(c).lower().startswith(prefixo)]
        return sorted(resultado, key=lambda c: self.chave_nome(c).lower())

    def autocompletar(self, prefixo, limite=10):
        # Sugestoes de nomes completos para o prefixo digitado (Trie).
        if self.trie is not None:
            return self.trie.autocompletar(prefixo, limite)
        return [self.chave_nome(c).lower() for c in self.buscar_por_prefixo(prefixo)][:limite]

    def filtrar_por_faixa_gravidade(self, minima, maxima):
        # Corpos com minima <= gravidade <= maxima, em ordem crescente (Arvore B).
        # As chaves sao (gravidade, id): ("" e o menor id possivel e _ID_MAXIMO
        # o maior), entao o intervalo pega todos os ids de cada gravidade.
        # O(log n + k). Faixa invertida devolve lista vazia.
        if minima > maxima:
            return []
        if self.arvore is not None:
            return self.arvore.buscar_por_intervalo((minima, ""), (maxima, _ID_MAXIMO))

        resultado = [c for c in self.tabela.listar()
                     if c.gravidade is not None and minima <= c.gravidade <= maxima]
        return sorted(resultado, key=self.chave_gravidade)
