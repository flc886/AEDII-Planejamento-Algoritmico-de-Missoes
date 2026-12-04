
# maior que qualquer id, usado como limite de cima na busca por faixa (Arvore B)
_ID_MAXIMO = "\U0010ffff"


class Consultas:
    def __init__(self, tabela, trie=None, arvore=None):
        # tabela: busca por id | trie: prefixo do nome | arvore: faixa de gravidade
        # sem trie/arvore as consultas varrem a tabela, como na Parte 1
        self.tabela = tabela
        self.trie = trie
        self.arvore = arvore

    # ---------- Montagem dos indices ----------

    @staticmethod
    def chave_nome(corpo):
        # alguns corpos vem sem englishName
        return corpo.nome_ingles or corpo.nome or corpo.id

    @staticmethod
    def chave_gravidade(corpo):
        # so a gravidade repete muito (494 corpos com 0), o id desempata
        return (corpo.gravidade, corpo.id)

    @staticmethod
    def indexar(corpos, tabela, trie=None, arvore=None):
        # insere cada corpo nas estruturas recebidas
        for corpo in corpos:
            tabela.inserir(corpo.id, corpo)
            if trie is not None:
                trie.inserir(Consultas.chave_nome(corpo), corpo)
            # sem gravidade nao entra na Arvore B
            if arvore is not None and corpo.gravidade is not None:
                arvore.inserir(Consultas.chave_gravidade(corpo), corpo)

    # ---------- Consultas da Parte 1 ----------

    def buscar_por_id(self, identificador):
        # 6.1 - Tabela Hash, O(1) em media
        return self.tabela.buscar(identificador)

    def buscar_por_nome(self, nome):
        # 6.2 - trecho pode estar no meio do nome, entao varre tudo, O(n)
        nome = nome.lower()

        return [
            corpo
            for corpo in self.tabela.listar()
            if nome in corpo.nome.lower()
            or nome in corpo.nome_ingles.lower()
        ]

    def listar_todos(self):
        return self.tabela.listar()

    def filtrar_por_tipo(self, tipo):
        # 6.3 - sem indice por tipo, O(n)
        tipo = tipo.lower()

        return [
            corpo
            for corpo in self.tabela.listar()
            if corpo.tipo and corpo.tipo.lower() == tipo
        ]

    def filtrar_por_gravidade(self, gravidade_minima):
        # 6.3 - gravidade >= minima, pela Arvore B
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
        # o id da lua vem do link: .../bodies/phobos -> phobos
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

    # ---------- Consultas da Parte 2 ----------

    def buscar_por_prefixo(self, prefixo):
        # Trie: O(p + k)
        if self.trie is not None:
            return self.trie.buscar_por_prefixo(prefixo)

        prefixo = prefixo.strip().lower()
        resultado = [c for c in self.tabela.listar()
                     if self.chave_nome(c).lower().startswith(prefixo)]
        return sorted(resultado, key=lambda c: self.chave_nome(c).lower())

    def autocompletar(self, prefixo, limite=10):
        if self.trie is not None:
            return self.trie.autocompletar(prefixo, limite)
        return [self.chave_nome(c).lower() for c in self.buscar_por_prefixo(prefixo)][:limite]

    def filtrar_por_faixa_gravidade(self, minima, maxima):
        # Arvore B, O(log n + k). ("" e _ID_MAXIMO pegam todos os ids de cada gravidade)
        if minima > maxima:
            return []
        if self.arvore is not None:
            return self.arvore.buscar_por_intervalo((minima, ""), (maxima, _ID_MAXIMO))

        resultado = [c for c in self.tabela.listar()
                     if c.gravidade is not None and minima <= c.gravidade <= maxima]
        return sorted(resultado, key=self.chave_gravidade)
