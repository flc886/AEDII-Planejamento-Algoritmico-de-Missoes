# Crônicas do Espaço: Planejamento Algorítmico de Missões

Sistema em Python que consome a **Solar System OpenData API** e apoia o planejamento de missões no Sistema Solar: indexa os corpos celestes em três estruturas próprias (**Tabela Hash, Trie e Árvore B**), escolhe destinos com **guloso** (Parte 1) e **programação dinâmica** (Parte 2), planeja uma **rede de exploração** com algoritmos de grafos e, como funcionalidade adicional, traça rotas com **A\*** (Opção B).

**Grupo:** João Falcão, Gustavo Bergmann e Théo Chatkin.

## Como executar

```bash
pip install -r requirements.txt
# opcional: na raiz, criar o arquivo .env com  SOLAR_SYSTEM_API_KEY=<sua chave>
cd src
python main.py              # menu com todas as funcionalidades
python testar_parte2.py     # testes: estruturas, programação dinâmica e A*
python testar_grafos.py     # testes: módulo de grafos (seção 5)
```

A chave é gratuita em https://api.le-systeme-solaire.net/generatekey.html. Sem chave ou sem internet, o programa usa a cópia salva em `dados/corpos_celestes.json` (os testes usam sempre essa cópia).

---

## 1. Arquitetura e evolução do sistema (9.1)

### API e dados

| | |
|---|---|
| API | Solar System OpenData |
| Endereço | `https://api.le-systeme-solaire.net/rest` |
| Endpoint usado | `GET /bodies/` (todos os corpos) |
| Autenticação | header `Authorization: Bearer <chave>` |
| Data da consulta | 08/10/2026 (554 corpos) |
| Modalidade | Nível 1 — consumo dinâmico, com cópia local |

**Justificativa:** dados reais e variados (planetas, luas, asteroides, cometas) com atributos físicos e orbitais, suficientes para consultas, filtros e para calcular custo e benefício de cada destino.

**Exemplo de requisição** (`src/aquisicao/api_client.py`):

```python
requests.get("https://api.le-systeme-solaire.net/rest/bodies/",
             headers={"Authorization": f"Bearer {chave}"}, timeout=30)
```

**Estrutura retornada** (campos usados, exemplo de Marte):

```json
{
  "id": "mars", "name": "Mars", "englishName": "Mars", "bodyType": "Planet",
  "semimajorAxis": 227939200, "gravity": 3.71, "meanRadius": 3389.5, "avgTemp": 210,
  "moons": [{"moon": "Phobos", "rel": "..."}, {"moon": "Deïmos", "rel": "..."}],
  "aroundPlanet": null
}
```

### Módulos

| Pasta | Responsabilidade |
|---|---|
| `aquisicao/` | cliente da API, cópia local em JSON e mapeamento JSON → objeto |
| `modelos/` | `CorpoCeleste` (atributos usados pelo sistema) |
| `estruturas/` | `Interfaces.py`, `HashTable.py`, `Trie.py`, `B_Tree.py` |
| `servicos/` | consultas, pesquisas e filtros sobre as estruturas |
| `guloso/` | planejamento guloso (Parte 1) |
| `otimizacao/` | mochila por programação dinâmica (Parte 2) |
| `grafos/` | grafo comum, Dijkstra, Kahn, Kruskal, Ford-Fulkerson, análise, A\* e a rede real |
| `main.py` | monta tudo uma vez (classe `Sistema`) e abre o menu com 19 opções |

### Modelagem

Cada corpo vira um objeto `CorpoCeleste` (`src/modelos/corpo_celeste.py`), criado pelo `Mapeador`.

| Atributo | Campo da API | Uso |
|---|---|---|
| `id` | `id` | chave da Tabela Hash |
| `nome`, `nome_ingles` | `name`, `englishName` | pesquisa por nome |
| `tipo` | `bodyType` | filtro e benefício |
| `semieixo_maior` | `semimajorAxis` | distância (custo) |
| `gravidade` | `gravity` | filtro e custo |
| `raio_medio`, `temperatura_media` | `meanRadius`, `avgTemp` | benefício |
| `luas`, `ao_redor_de` | `moons`, `aroundPlanet` | benefício e planeta-mãe das luas |

### Alterações desde a Parte 1

- Trie e Árvore B implementadas seguindo as interfaces `IndicePrefixo` e `IndiceOrdenado` da Parte 1 (sem mudar as assinaturas; a Trie ganhou `autocompletar` como extra).
- `Consultas` passou a usar as três estruturas: id na Hash, início do nome na Trie e faixa de gravidade na Árvore B (chave `(gravidade, id)`).
- Novos módulos `grafos/` e `otimizacao/`, todos ligados ao menu.
- Relação entre antigo e novo: o custo e o benefício do guloso são reaproveitados pela programação dinâmica; a Hash é usada pela PD e pela rede para achar o planeta-mãe das luas; a rota do Dijkstra define a duração da viagem no cronograma de atividades (5.2).

**Operação adicional: luas de um planeta** (`luas_de(id)`). Para planejar uma missão a um sistema planetário, a agência precisa saber quais luas existem nele. O método busca o planeta na Hash, extrai o `id` de cada lua do link em `moons` (`.../bodies/phobos` → `phobos`) e busca cada lua na Hash. Custo O(k), onde k é o número de luas, sem varrer os 554 corpos.

---

## 2. Estruturas de dados (9.2)

### Interfaces

As interfaces foram definidas na Parte 1 em `src/estruturas/Interfaces.py` e mantidas na Parte 2 sem mudar nenhuma assinatura:

```python
class EstruturaIndice(ABC):        # contrato comum das três estruturas
    inserir(chave, objeto)
    buscar(chave)                  # objeto ou None
    remover(chave)                 # objeto removido ou None
    listar()                       # todos os objetos
    imprimir_metricas()            # métricas da própria estrutura

class IndicePrefixo(EstruturaIndice):     # Trie
    buscar_por_prefixo(prefixo)

class IndiceOrdenado(EstruturaIndice):    # Árvore B
    buscar_por_intervalo(minimo, maximo)
```

O resto do sistema só chama esses métodos. A classe `Consultas` (`src/servicos/consultas.py`) recebe as três estruturas prontas e escolhe qual usar em cada consulta, sem saber como elas funcionam por dentro. As três guardam o mesmo objeto `CorpoCeleste`, então não há cópia dos dados: cada estrutura é só um índice diferente para os mesmos 554 objetos.

As únicas adições foram métodos extras que não quebram a interface: `autocompletar`, `listar_chaves`, `contem_prefixo` e `exibir` na Trie, e `altura` e `exibir` na Árvore B.

| Estrutura | Chave | Uso no sistema | inserir / buscar / remover | consulta própria |
|---|---|---|---|---|
| Tabela Hash | `id` | consulta por id, planeta-mãe das luas, montagem da rede | O(1) médio, O(n) pior | — |
| Trie | nome | busca por início do nome e autocompletar | O(m), m = tamanho da chave | prefixo: O(m + k) |
| Árvore B (ordem 5) | `(gravidade, id)` | filtro por gravidade mínima e por faixa | O(log n) | intervalo: O(log n + k) |

(k = quantidade de resultados)

**Onde cada estrutura é usada no menu:**

| Opção | Estrutura | O que faz |
|---|---|---|
| 1 | Hash | consulta um corpo pelo id |
| 4 | Árvore B | corpos com gravidade ≥ valor digitado |
| 5 | Hash | luas de um planeta |
| 6, 18 | Hash | acha o planeta-mãe das luas para calcular custo |
| 7, 10, 11 | as três | métricas instrumentadas |
| 8 | Trie | busca por início do nome e sugestões |
| 9 | Árvore B | corpos numa faixa de gravidade |
| 12 a 19 | Hash | a rede de exploração é montada buscando cada corpo na Hash |

### Tabela Hash

Implementada na Parte 1 (`src/estruturas/HashTable.py`), sem `dict` nem `hash()` do Python:
- encadeamento externo: cada posição do vetor aponta para uma lista ligada de nós;
- função hash polinomial base 31 (método de Horner) com módulo pela capacidade, então a ordem dos caracteres importa;
- capacidade inicial 53 (primo); ao atingir fator de carga 0,75 a capacidade dobra e todas as chaves são reposicionadas (rehashing). Os nós são reaproveitados, só os ponteiros mudam;
- chave repetida atualiza o objeto, sem criar nó novo;
- a remoção guarda o nó anterior para religar a lista.

| Operação | Médio | Pior |
|---|---|---|
| `inserir` | O(1) amortizado | O(n) |
| `buscar` / `remover` | O(1) | O(n) |
| `listar` | O(m + n) | O(m + n) |
| `_rehashing` | O(n) | O(n) |

**Instrumentação:** a própria estrutura conta colisões (chave nova em posição ocupada), fator de carga, rehashings e nós movidos. Saída da opção 7 com os 554 corpos:

```
Elementos: 554
Capacidade: 848
Colisões: 228
Fator de carga: 0.653
Rehashings: 4
```

### Trie

Arquivo `src/estruturas/Trie.py`, implementa `IndicePrefixo`.

**Como funciona.** Cada nível da árvore é um caractere da chave. O caminho da raiz até um nó marcado com `fim_palavra` forma a chave, e o objeto fica guardado nesse nó. As chaves são normalizadas (minúsculas, sem espaços nas pontas), então "Saturn", "saturn" e " SATURN " levam ao mesmo nó. A chave usada é o nome em inglês; os corpos que vêm da API sem `englishName` usam o nome original.

Os filhos de cada nó ficam num dicionário `{caractere: nó}`. O dicionário é só o mapa de filhos de cada nó (no lugar de um vetor de 26 posições, que não aceitaria acentos e desperdiçaria memória); toda a lógica da Trie (descida, inserção, poda na remoção e coleta por prefixo) é própria.

| Operação | Como faz | Complexidade |
|---|---|---|
| `inserir` | desce criando os nós que faltam; prefixos comuns são reaproveitados | O(m) |
| `buscar` | desce caractere por caractere; se o caminho existe mas não é `fim_palavra`, é só prefixo de outra chave | O(m) |
| `remover` | desce guardando o caminho, desmarca a chave e sobe podando os nós sem filhos que não terminam outra chave | O(m) |
| `buscar_por_prefixo` | desce até o nó do prefixo e coleta a subárvore em ordem alfabética | O(p + k) |
| `autocompletar` | igual, mas devolve só as chaves, com limite | O(p + k) |
| `listar` | DFS em pré-ordem a partir da raiz, em ordem alfabética | O(nós) |

**Instrumentação:** nós criados e removidos, buscas, buscas por prefixo e nós visitados (na última operação e no total). Com os 554 nomes a Trie tem 2.083 nós e altura 30.

**Por que Trie:** pesquisar nomes que começam com um texto na Hash exigiria varrer os 554 corpos. Na Trie o custo depende só do tamanho do prefixo e da quantidade de resultados. Exemplo da opção 8:

```
Início do nome (ex.: mar, sat): sat
Sugestões: saturn
  Saturn (saturne) - Tipo: Planet
Total: 1
(Trie percorreu 7 nós de 2083)
```

### Árvore B

Arquivo `src/estruturas/B_Tree.py`, implementa `IndiceOrdenado`. Ordem 5: cada página tem de 2 a 4 chaves (a raiz pode ter menos) e todas as folhas ficam no mesmo nível.

| Operação | Como faz | Complexidade |
|---|---|---|
| `buscar` | em cada página acha a primeira chave ≥ a procurada e desce no filho certo | O(log n) |
| `inserir` | insere na folha; se a página passa de 4 chaves faz split e a mediana sobe para o pai. Se a raiz dividir, a árvore ganha um nível | O(log n) |
| `remover` | chave em folha sai direto; em página interna é trocada pelo predecessor ou sucessor, ou as páginas são unidas (merge). Página com menos de 2 chaves pega emprestado de um irmão ou faz merge | O(log n) |
| `buscar_por_intervalo` | percurso em ordem que só desce nos ramos que podem ter chaves da faixa e para ao passar do máximo | O(log n + k) |
| `listar` | percurso em ordem, devolve tudo ordenado pela chave | O(n) |

**Chave composta.** A chave é `(gravidade, id)`. Só a gravidade não serve: 494 dos 554 corpos têm gravidade 0 na API, e a árvore substitui o objeto quando a chave se repete. O `id` desempata e mantém a ordem por gravidade. Para buscar uma faixa, o sistema usa `(mínima, "")` e `(máxima, "\U0010ffff")` como limites, o que pega todos os ids de cada gravidade.

**Instrumentação:** splits, merges, empréstimos, altura e número de páginas. Saída da opção 11:

```
Elementos: 554
Ordem: 5 (chaves por página: 2 a 4)
Altura: 5
Páginas: 213
Splits: 208
```

**Por que Árvore B:** mantém as chaves ordenadas, o que a Hash não faz. Filtrar uma faixa de gravidade não precisa olhar todos os corpos, só o caminho até o início da faixa e os resultados.

### Análise amortizada do rehashing

Um rehashing move todos os elementos, custo O(n). Tomar esse pior caso para toda inserção daria O(n²) para n inserções, o que é pessimista: como a capacidade dobra, os rehashings ficam cada vez mais espaçados.

**Método contábil.** Logo após um rehashing para capacidade m, há 0,375 * m elementos (0,75 da capacidade anterior m/2).
1. O próximo rehashing ocorre em 0,75 * m elementos, ou seja, após 0,375 * m inserções.
2. Ele move 0,75 * m nós.
3. Cobrando **3 unidades por inserção** (1 paga a inserção, 2 ficam de crédito), as 0,375 * m inserções acumulam 0,75 * m créditos, exatamente o custo do rehashing.
4. O saldo nunca fica negativo, então o custo amortizado por inserção é **O(1)**.

**Confirmação nos dados:** os 4 rehashings moveram 40 + 80 + 159 + 318 = **597 nós** em 554 inserções, cerca de 1,08 movimento por inserção, longe do O(n) do pior caso.

### Testes das estruturas

`testar_parte2.py`, função `testar_estruturas`:

| Teste | O que confere |
|---|---|
| 2.000 chaves aleatórias em cada estrutura | todas são encontradas depois de inseridas |
| chave inexistente | `buscar` e `remover` devolvem `None` |
| remover 1.000 chaves | as removidas somem e `listar` devolve exatamente as outras 1.000 |
| Hash | fez rehashing e o fator de carga ficou abaixo de 0,75 |
| Trie | prefixo "mar" devolve `mar` e `marte`; prefixo inexistente devolve lista vazia |
| Árvore B | intervalo 10 a 15 devolve 10..15 em ordem; intervalo vazio; altura ≤ 7 com 100 chaves inseridas em ordem crescente numa árvore de ordem 3 (continua balanceada) |

---

## 3. Otimização de recursos: programação dinâmica (9.3)

Arquivo: `src/otimizacao/mochila_pd.py` (menu, opção 18).

### Formulação

Escolher para quais destinos mandar sondas, maximizando o benefício científico total, com:
- **dois recursos limitados:** combustível (t) e orçamento (US$ mi). Os limites são digitados pelo usuário, então dá para testar vários cenários;
- **restrição de combinação:** no máximo **uma sonda por sistema planetário** (planeta + suas luas), para não mandar duas missões para o mesmo lugar. Marte e Fobos, por exemplo, não podem ser escolhidos juntos.

É uma mochila 0/1 com dois pesos e grupos. Custo e benefício de cada destino vêm das mesmas funções do guloso da Parte 1 (seção 4), assim os dois métodos podem ser comparados direto. A Hash acha o planeta-mãe de cada lua para montar os grupos.

### Pré-processamento

1. A Terra (origem) e o Sol ficam de fora: sobram 552 destinos.
2. Cada destino vira uma `Opcao(nome, sistema, combustível, orçamento, benefício)` e é colocado no grupo do seu sistema.
3. Dentro de cada sistema, opções dominadas são descartadas: se outra opção do mesmo sistema custa menos ou igual nos dois recursos e rende pelo menos o mesmo, a dominada nunca seria escolhida. Assim 552 destinos viram 83 opções em 74 sistemas.

### Por que programação dinâmica

O guloso escolhe pela melhor razão benefício/custo e nunca volta atrás. Uma escolha boa no momento pode ocupar recurso que duas outras aproveitariam melhor (ver tabela de resultados). A PD resolve o problema de forma exata, testando implicitamente todas as combinações e reaproveitando subproblemas.

### Solução (bottom-up)

`dp[c][o]` = maior benefício possível usando os sistemas já processados, com até `c` unidades de combustível e `o` unidades de orçamento. Os sistemas são processados um de cada vez:

```
dp_novo[c][o] = max( dp[c][o],                       não manda sonda ao sistema
                     dp[c - wc][o - wo] + b )        manda a opção (wc, wo, b) do sistema
```

Como cada sistema usa o `dp` da etapa anterior (e não o que está sendo preenchido), cada sistema entra no máximo uma vez, o que garante a regra de uma sonda por sistema.

Para cada sistema é guardada uma tabela `esc[c][o]` com a opção escolhida (0 = nenhuma). A resposta é reconstruída de trás para frente: começa em `(C, O)`, vê qual opção o último sistema escolheu, desconta o custo dela e passa para o sistema anterior.

**Grade de custos.** Os limites viram uma grade de 1000 × 1000 unidades (cada unidade é 0,1% do limite). Os custos de cada opção são arredondados **para cima** nessa grade, então toda solução da PD respeita os limites reais. Com isso o tempo não depende do tamanho dos números digitados.

### Complexidade

- Tempo: O(K · C · O), com K = 83 opções e C = O = 1000. Leva cerca de 3 s.
- Memória: O(G · C · O) para as tabelas de escolha (G = 74 sistemas), guardadas como `bytearray` para ocupar 1 byte por célula.
- É pseudo-polinomial: depende do tamanho da grade, não só do número de destinos.

### Resultados

O menu mostra a solução da PD e logo abaixo o guloso com a mesma regra de um por sistema. Exemplo com os valores padrão (opção 18, Enter nos dois limites):

```
--- Programação dinâmica (ótimo, 1 sonda por sistema) ---
  Mars                       62 pts     5.43 t      176 mi
  Mercury                    40 pts     5.69 t      181 mi
  Venus                      40 pts     7.27 t      164 mi
  Moon                       30 pts     2.81 t      150 mi
  4769 Castalia              25 pts     2.19 t      153 mi
  3753 Cruithne              25 pts     2.01 t      150 mi
Destinos: 6 | Benefício: 222 | Combustível: 25.39/30 t | Orçamento: 974/1000 mi

--- Guloso com a mesma regra (comparação) ---
  ...
Destinos: 6 | Benefício: 207 | Combustível: 20.22/30 t | Orçamento: 962/1000 mi
A PD ganhou 15 pontos: o guloso não volta atrás nas escolhas.
```

| Limites | PD | Guloso | Diferença |
|---|---|---|---|
| 30 t / 1.000 mi | **222** (Marte, Mercúrio, Vênus, Lua, Castalia, Cruithne) | 207 (Aten no lugar de Vênus) | +15 |
| 50 t / 1.500 mi | **302** | 297 | +5 |
| 100 t / 5.000 mi | **662** | 662 | 0 |
| 1 t / 1 mi | nenhum destino cabe | nenhum | — |

Com recursos sobrando os dois empatam, porque quase tudo cabe. A diferença aparece quando os recursos são apertados.

### Tratamento de entradas

- Limite zero ou negativo: a função lança `ValueError` e o menu mostra a mensagem, sem fechar o programa.
- Nenhum destino cabe: mostra "Nenhum destino cabe nos limites informados".
- Texto em vez de número: `ler_numero` pede de novo.

### Testes (`testar_parte2.py`, `testar_pd`)

- exemplo pequeno em que o guloso erra (A tem a melhor razão, mas B + C é o ótimo): PD dá 16, guloso 10;
- restrição de sistema: Marte e Fobos caberiam juntos, mas só um entra;
- sem solução viável (`1, 1`) e limite inválido (`0`);
- dados reais em 3 cenários: a solução respeita os dois limites, tem no máximo uma sonda por sistema, o benefício bate com a soma e nunca perde do guloso;
- cenário 30 t / 1.000 mi dá exatamente 222.

### Limitações

- A PD é ótima para os custos arredondados na grade, não para os valores exatos (a diferença é menor que uma unidade da grade por destino).
- Tempo e memória crescem com a grade; uma grade mais fina seria mais precisa e mais lenta.
- O modelo de custo e benefício é simplificado (não usa física orbital real).

---

## 4. Algoritmo guloso (Parte 1, mantido)

Opção 6 do menu, `src/guloso/planejamento_guloso.py`.

**Custo** (`distância = |órbita − órbita da Terra| / órbita da Terra`, em UA; luas usam a órbita do planeta-mãe, achado na Hash):
- combustível = 2 + 3 · distância + 0,5 · gravidade
- orçamento = 150 + 50 · distância

**Benefício:** pontos por tipo (planeta 30, planeta anão 25, lua 20, asteroide 15, outros 10), +10 se sólido (raio < 10.000 km), +20 se a temperatura média está entre 180 e 320 K, +25 se é gelado e grande (possível oceano), +1 por lua (máx. 20).

**Critério guloso:** ordenar por `benefício / (combustível/limite + orçamento/limite)` e aceitar cada destino se couber nos dois recursos. Dividir pelo limite põe toneladas e dólares na mesma escala. Escolher só pelo maior benefício gastaria tudo em poucos alvos caros (Plutão, Éris); só pelo menor custo pegaria alvos baratos e pouco interessantes. Complexidade O(n log n).

**Resultado:** com 100 t / 5.000 mi são 24 destinos e benefício 698. Não garante o ótimo: trocar **8 Flora** por **(243) Ida I Dactyl** ainda caberia e daria 703. Isso motivou a programação dinâmica da Parte 2, que agora reaproveita as mesmas funções de custo e benefício.

---

## 5. Redes e planejamento (9.4)

Pasta `src/grafos/` (menu, opções 12 a 17).

### Representação

Todas as funcionalidades usam a mesma classe `Grafo` (`grafo.py`), em **lista de adjacência**: `adj[u] = {vizinho: Aresta}`.
- Memória O(V + E), adequada porque a rede é esparsa (densidade 0,12).
- Percorrer os vizinhos de um vértice custa O(grau), e testar se a aresta (u, v) existe é O(1).
- No grafo não direcionado o mesmo objeto `Aresta` fica em `adj[u][v]` e `adj[v][u]`.
- Cada aresta guarda todos os atributos (custo, distância, capacidade e extras), e o algoritmo escolhe qual usar como peso com `aresta.peso(atributo)`.
- O mesmo `Grafo` com `direcionado=True` é usado para as dependências de atividades (5.2).

### Modelagem da rede de exploração

A rede é montada em `integracao.py` a partir dos corpos já carregados, buscando cada um na Tabela Hash:
- **vértices (28):** Terra, os outros planetas, planetas anões (Plutão, Haumea, Makemake, Éris), Vesta, Ceres e as principais luas (Lua, Fobos, Deimos, Io, Europa, Ganimedes, Calisto, Encélado, Reia, Titã, Titânia, Oberon, Tritão, Caronte). Os nomes são mostrados em português;
- **arestas (46), não direcionadas:**
  - os corpos que orbitam o Sol são ordenados pela distância ao Sol e cada um liga aos 2 seguintes. Ligar também ao segundo vizinho cria rotas alternativas (ex.: Terra → Marte direto ou passando por Vênus);
  - cada lua liga ao seu planeta;
  - luas vizinhas do mesmo planeta ligam entre si (transferência sem voltar ao planeta).

| Atributo da aresta | Fórmula (d = distância em UA) | Usado em | Justificativa |
|---|---|---|---|
| `custo` (t de combustível) | 1 + 3·d + 0,25·(gravidade u + gravidade v) | 5.1 e A\* | mais longe gasta mais; gravidade alta gasta mais para pousar e decolar (Júpiter é caro, luas pequenas são baratas). Mesma ideia do custo do guloso |
| `implantacao` (mi US$) | 20 + 40·d | 5.3 | equipamento fixo + custo que cresce com a distância do enlace |
| `capacidade` (unid./ciclo, inteira) | max(5, 100 / (1 + d)) | 5.4 | enlaces longos perdem sinal e levam menos carga por janela |

Para a distância entre planeta e lua é usado o semieixo maior da lua. Cada vértice também guarda a `posicao` (distância ao Sol; a lua usa a do planeta), usada pela heurística do A\*.

### 5.1 Planejamento de deslocamentos (Dijkstra)

`deslocamentos.py`, opção 12. Encontra a rota de menor combustível entre dois pontos com Dijkstra e min-heap (`heapq`). Como o `heapq` não tem "diminuir chave", quando a distância de um vértice melhora ele é inserido de novo e a entrada antiga é ignorada ao sair. O caminho é reconstruído pelos ponteiros `anterior`.

- **Sem percurso:** se o destino não é alcançável, o resultado vem vazio e o sistema avisa "Não existe rota entre X e Y".
- **Origem igual ao destino:** custo 0.
- **Ponto inexistente:** o menu pede de novo; aceita o id (`titan`) ou o nome (`Titã`).
- **Peso negativo:** rejeitado antes de rodar.
- **Complexidade:** O((V + E) log V).

```
--- Percurso de menor custo: Terra -> Titã ---
  Trecho                             Custo  Acumulado
  Terra -> Vesta                      7.54       7.54
  Vesta -> Ceres                      2.29       9.83
  Ceres -> Saturno                   23.99      33.82
  Saturno -> Titã                     3.63      37.45
Percurso: Terra -> Vesta -> Ceres -> Saturno -> Titã
Custo total: 37.45 t de combustível | Distância: 1,278,290,264 km | Saltos: 4
(Dijkstra fechou 18 vértices e fez 21 relaxamentos)
```

### 5.2 Organização de atividades (ordenação topológica)

`atividades.py`, opção 13. As 13 atividades de uma missão (selecionar destino, montar a sonda, testar, abastecer, lançar, viajar, pousar, coletar, transmitir...) formam um grafo direcionado: a aresta u → v quer dizer que u precisa terminar antes de v começar.

- **Algoritmo de Kahn:** começa pelas atividades sem pré-requisitos e vai liberando as seguintes. Se sobrar atividade que nunca ficou livre, existe dependência circular. Escolhemos Kahn porque ele já diz quais atividades ficaram bloqueadas; o ciclo exato é encontrado com a DFS de 3 cores do 5.5.
- **Cronograma:** percorrendo a ordem topológica, o início de cada atividade é o maior término entre seus pré-requisitos. A sequência que define a duração total é o **caminho crítico** (marcado com `*`).
- **Integração:** a duração da viagem vem da rota do 5.1 (distância / 20 km/s).
- **Complexidade:** O(V + E).

```
   #  Atividade                              Dur.  Início   Fim
   1  Selecionar destino e carga                2       0     2 *
   4  Montar a sonda                           30       2    32 *
   6  Testar sistemas da sonda                  7      32    39 *
   ...
   9  Viagem até Titã                         740      43   783 *
  13  Transmitir dados para a Terra             3     800   803 *
Duração mínima da missão: 803 dias (* = caminho crítico)
```

Respondendo `s` na pergunta "Simular dependência circular?", a coleta de amostras passa a ser pré-requisito dos testes, o que é impossível:

```
As dependências são INCOMPATÍVEIS: não existe sequência válida.
Atividades executáveis antes do bloqueio: 5
Atividades bloqueadas: Testar sistemas da sonda, Abastecer combustível, ...
Dependência circular: Abastecer combustível -> Lançamento da Terra -> Viagem até Titã ->
  Inserção orbital -> Pouso -> Coleta de amostras -> Testar sistemas da sonda -> Abastecer combustível
```

### 5.3 Planejamento de conexões (Kruskal)

`conexoes.py`, opção 14. Escolhe os enlaces de comunicação que ligam todas as bases com o menor custo de implantação (árvore geradora mínima). As arestas são ordenadas pelo custo e cada uma entra se ligar dois grupos diferentes. Para saber se dois vértices já estão no mesmo grupo usamos **Union-Find** com compressão de caminho e união por posto.

- Se a rede não for conexa, o resultado é uma floresta e o sistema avisa quantas partes isoladas existem.
- O resultado é convertido de volta em `Grafo` e o 5.5 confere se é mesmo uma árvore.
- **Complexidade:** O(E log E).

```
Conexões selecionadas: 27 de 46 possíveis (18 descartadas por formar ciclo)
Custo total: 3247.72 mi US$ (implantar todas custaria 8120.67; economia de 60.0%)
A infraestrutura escolhida é uma árvore? sim
```

### 5.4 Transferência de recursos (Ford-Fulkerson)

`transferencia.py`, opção 15. Calcula a quantidade máxima de carga que pode ir de um ponto a outro por ciclo, respeitando a capacidade de cada conexão. Usa Ford-Fulkerson com DFS no grafo residual (com as arestas reversas, que permitem desfazer uma escolha ruim). Como a rede é não direcionada, cada conexão pode ser usada nos dois sentidos.

No final, os vértices ainda alcançáveis a partir da origem no grafo residual definem o **corte mínimo**: as conexões saturadas que limitam a transferência. Ampliar justamente essas conexões é o que aumentaria o fluxo.

- Sem rota entre os pontos: fluxo 0 e mensagem.
- Origem igual ao destino: rejeitado com mensagem.
- **Complexidade:** O(E · f\*), f\* = fluxo máximo (por isso as capacidades são inteiras).

```
--- Transferência máxima: Terra -> Titã (Ford-Fulkerson) ---
Caminhos aumentantes encontrados:
  +  19  Terra -> Mercúrio -> Vênus -> Marte -> Vesta -> Ceres -> Júpiter -> Saturno -> Encélado -> Reia -> Titã
  +   7  Terra -> ... -> Júpiter -> Urano -> Saturno -> Encélado -> Reia -> Titã
  +  13  Terra -> ... -> Ceres -> Saturno -> Encélado -> Reia -> Titã
Fluxo máximo: 39 unidades/ciclo
Conexões gargalo (corte mínimo, saturadas):
  Ceres -> Saturno  (capacidade 13)
  Júpiter -> Saturno  (capacidade 19)
  Júpiter -> Urano  (capacidade 7)
Capacidade do corte: 39 = fluxo máximo.
```

### 5.5 Análise das relações

`analise.py`, opção 16. Avalia a estrutura da rede:

| Análise | Como | Para que serve na missão |
|---|---|---|
| graus e hubs | grau de cada vértice | hubs concentram rotas; uma falha neles afeta muita coisa |
| densidade e grau médio | E / (V(V−1)/2) | mostra que a rede é esparsa |
| conectividade | BFS a partir de cada vértice não visitado | se houver mais de um componente, há destinos inalcançáveis |
| ciclos (não direcionado) | DFS verificando o pai | um ciclo é uma rota alternativa (redundância) |
| ciclos (direcionado) | DFS com 3 cores | nas atividades, um ciclo é um bloqueio (usado pelo 5.2) |
| pontos de falha única | remove cada vértice e conta os componentes com BFS | bases que, se caírem, isolam parte da rede |
| saltos a partir da origem | BFS | quão longe cada destino está em número de trechos |
| é árvore? | conexo e sem ciclos | confere o resultado do 5.3 |

BFS e DFS são O(V + E); os pontos de falha única custam O(V · (V + E)), tranquilo para 28 vértices.

```
Elementos: 28 | Conexões: 46 | Grau médio: 3.29 | Densidade: 0.122
Hubs (mais conexões): Júpiter (8), Saturno (7), Marte (6), Urano (6), Netuno (5)
Conectividade: rede CONEXA (todo elemento alcança todos os outros).
Ciclo encontrado: Mercúrio -> Terra -> Vênus -> Mercúrio
Pontos de falha única (se ficarem fora do ar, isolam parte da rede):
   - Júpiter: isola 4 elemento(s)
   - Saturno: isola 3 elemento(s)
   ...
A partir de Terra: 27 elementos alcançáveis; o mais distante está a 6 salto(s) (Éris).
```

### 5.6 Integração

A opção 17 roda tudo em sequência sobre a mesma rede e liga os resultados:
1. 5.1 calcula a rota Terra → destino;
2. 5.2 usa a duração dessa rota no cronograma e mostra também o cenário com dependência circular;
3. 5.3 monta a infraestrutura e o 5.5 confere que ela é uma árvore;
4. 5.4 calcula o fluxo máximo entre os mesmos pontos;
5. 5.5 analisa a rede;
6. **cenários de falha:** cada base intermediária da rota do 5.1 é removida de uma cópia da rede e o Dijkstra replaneja. Sem Saturno, por exemplo, Titã fica inalcançável, o que mostra o tratamento de "sem percurso" com dados reais.

### Resumo

| Funcionalidade | Algoritmo | Complexidade | Resultado com os dados reais |
|---|---|---|---|
| 5.1 Deslocamentos | Dijkstra (heap) | O((V + E) log V) | Terra → Titã: Terra, Vesta, Ceres, Saturno, Titã = 37,45 t |
| 5.2 Atividades | Kahn + cronograma | O(V + E) | 13 atividades, 803 dias; com conflito mostra bloqueadas e o ciclo |
| 5.3 Conexões | Kruskal + Union-Find | O(E log E) | 27 conexões, 3.247,72 mi (60% mais barato que todas) |
| 5.4 Transferência | Ford-Fulkerson (DFS) + corte mínimo | O(E · f\*) | Terra → Titã: 39 unid./ciclo; gargalos Ceres–Saturno, Júpiter–Saturno, Júpiter–Urano |
| 5.5 Análise | BFS/DFS, graus, ciclos, pontos de falha | O(V + E) a O(V·(V + E)) | rede conexa; hubs Júpiter (8) e Saturno (7); Júpiter isola 4 corpos se cair |
| 5.6 Integração | todos sobre a mesma rede | — | opção 17 |

### Testes (`testar_grafos.py`)

| Bloco | Casos |
|---|---|
| Representação | aresta não direcionada é o mesmo objeto nos dois sentidos, aresta repetida substitui sem duplicar, remoção de vértice remove as arestas, grafo direcionado e graus de entrada |
| 5.1 | exemplo do Cormen com distâncias conhecidas; caminho direto caro x indireto barato; vértice isolado (sem caminho); origem = destino; peso negativo e vértice inexistente rejeitados |
| 5.2 | DAG com ordem válida; ciclo d → a detectado; rede da missão válida e bloqueada com conflito |
| 5.3 | exemplo do Cormen com AGM de peso 37; grafo desconexo vira floresta com 2 árvores |
| 5.4 | exemplo do Cormen com fluxo 23; conservação de fluxo; nenhuma aresta passa da capacidade; grafo não direcionado; sem caminho dá 0 |
| 5.5 | caminho a–b–c (sem ciclo, b é ponto crítico); triângulo (ciclo, sem ponto crítico); dois componentes; ciclo direcionado |
| 5.6 | rede real: custo = soma das arestas do caminho, heurística do A\* nunca superestima, AGM é árvore, fluxo = corte mínimo, sem Saturno Titã fica inalcançável e a rede original não muda |

---

## 6. Funcionalidade adicional: Opção B, busca A\* (9.5)

Arquivo: `src/grafos/a_estrela.py` (menu, opção 19). Opção escolhida: **B — busca orientada por estimativas (A\*)**.

**Problema.** O mesmo do 5.1 (rota de menor combustível entre dois corpos da rede), mas usando uma estimativa da distância até o destino para abrir menos vértices.

**Modelagem.** A fila de prioridade é ordenada por `f(v) = g(v) + h(v)`, onde `g` é o custo real acumulado desde a origem e `h` é a estimativa do que falta:

```
h(v) = 3 · |distância ao Sol de v − distância ao Sol do destino| / 1 UA
```

(luas usam a posição do seu planeta). A ideia é que, para ir de uma órbita a outra, a nave precisa pelo menos cobrir a diferença de distância ao Sol.

**Condições para a resposta ser ótima.** `h` não pode superestimar o custo real (admissível) e deve ser consistente (`h(u) ≤ custo(u, v) + h(v)`). Toda aresta custa pelo menos 3 · (distância do trecho em UA), e a diferença de distância ao Sol nunca é maior que a distância percorrida, então as duas condições valem. O teste `testar_grafos.py` confere isso para todos os vértices da rede real. Com `h = 0` o A\* vira o Dijkstra.

**Solução.** Igual ao Dijkstra, mas a heap guarda `(f, g, vértice)` e a busca para quando o destino é fechado. O resultado usa a mesma classe `ResultadoCaminho` do 5.1, então é impresso do mesmo jeito.

**Complexidade:** O((V + E) log V) no pior caso, igual ao Dijkstra; na prática fecha menos vértices.

**Exemplo de execução** (opção 19, Enter nos dois pontos):

```
--- Percurso de menor custo: Terra -> Titã ---
  Trecho                             Custo  Acumulado
  Terra -> Vesta                      7.54       7.54
  Vesta -> Ceres                      2.29       9.83
  Ceres -> Saturno                   23.99      33.82
  Saturno -> Titã                     3.63      37.45
Percurso: Terra -> Vesta -> Ceres -> Saturno -> Titã
Custo total: 37.45 t de combustível | Distância: 1,278,290,264 km | Saltos: 4
(A* fechou 14 vértices e fez 19 relaxamentos)
A* fechou 14 vértices; Dijkstra fechou 18 para o mesmo custo (37.45).
```

**Comportamento em diferentes cenários:**

| Rota | Custo | Vértices fechados A\* | Dijkstra |
|---|---|---|---|
| Terra → Titã | 37,45 t | 14 | 18 |
| Mercúrio → Caronte | 140,23 t | 24 | 25 |
| Terra → Éris | 220,95 t | 28 | 28 |
| Todos os 756 pares | iguais | 7.874 | 11.340 (−31%) |

**Limitações.** O ganho depende da estimativa. Para destinos no extremo da rede (Éris), quase todos os vértices estão "no caminho" e o A\* abre tantos quanto o Dijkstra. A estimativa só usa a distância ao Sol, sem considerar a gravidade, então subestima bastante as rotas que passam por planetas gigantes. Também não serve se a rede tiver pesos que não seguem a distância (ex.: custo por tempo de espera), porque aí `h` poderia superestimar.

**Testes** (`testar_parte2.py`, `testar_a_estrela`): grafo pequeno com resposta conhecida (a → b → c → d, custo 3), destino isolado (sem caminho) e, na rede real, mesmo custo do Dijkstra em todos os pares com menos vértices fechados no total.

---

## 7. Integração e testes (9.6)

### Execução

Ver "Como executar" no início. Precisa de Python 3.10+ e das bibliotecas `requests` e `python-dotenv`. Sem chave da API ou sem internet, o programa usa `dados/corpos_celestes.json` e mostra:

```
Falha na API (...). Usando dados salvos localmente.
Corpos carregados: 554
```

Ao iniciar, as três estruturas são montadas e as métricas de carregamento são impressas. Depois aparece o menu:

| Opções | Parte | Funcionalidade |
|---|---|---|
| 1 a 7 | Parte 1 | consulta por id, pesquisa por nome, filtro por tipo e gravidade, luas, guloso, métricas da Hash |
| 8 a 11 | Parte 2 | Trie (prefixo), Árvore B (faixa de gravidade) e métricas das duas |
| 12 a 17 | Parte 2 | rede de exploração (5.1 a 5.6) |
| 18 | Parte 2 | programação dinâmica |
| 19 | Parte 2 | A\* x Dijkstra |
| 0 | — | sair |

### Exemplos de uso

Consulta por id (opção 1, Hash):

```
Id do corpo (ex.: mars, terre): mars
  Nome:              Mars (Mars)
  Id:                mars
  Tipo:              Planet
  Semieixo maior:    227939200 km
  Gravidade:         3.71 m/s²
  Luas:              2
```

Faixa de gravidade (opção 9, Árvore B), de 8 a 12 m/s²:

```
  Uranus (uranus) - Tipo: Planet - Gravidade: 8.87 m/s²
  Venus (venus) - Tipo: Planet - Gravidade: 8.87 m/s²
  Earth (terre) - Tipo: Planet - Gravidade: 9.80665 m/s²
  Saturn (saturne) - Tipo: Planet - Gravidade: 10.44 m/s²
  Neptune (neptune) - Tipo: Planet - Gravidade: 11.15 m/s²
Total: 5
```

Rota com destino diferente do padrão (opção 12, origem `eris`, destino `mars`):

```
Percurso: Éris -> Haumea -> Netuno -> Saturno -> Ceres -> Marte
Custo total: 216.85 t de combustível | Distância: 9,952,183,652 km | Saltos: 5
```

Os demais exemplos (opções 13 a 19) estão nas seções 3, 5 e 6.

### Entradas inválidas e casos sem solução

| Situação | O que acontece |
|---|---|
| id ou nome inexistente | "Corpo não encontrado" / "Nenhum resultado" |
| texto onde se espera número | pede de novo |
| ponto que não está na rede | pede de novo, aceitando id ou nome |
| origem igual ao destino | custo 0 (rota) ou mensagem (fluxo) |
| destino sem rota | "Não existe rota entre X e Y" |
| faixa de gravidade invertida | lista vazia |
| limites zero ou negativos na PD | mensagem de erro |
| nenhum destino cabe | "Nenhum destino cabe nos limites informados" |
| dependência circular | lista as atividades bloqueadas e o ciclo |
| opção de menu inexistente | "Opção inválida" |

Nenhum desses casos encerra o programa.

### Testes automáticos

```bash
cd src
python testar_parte2.py     # estruturas, programação dinâmica e A*
python testar_grafos.py     # módulo de grafos (5.1 a 5.6)
```

Os dois usam `assert`, não dependem da API (leem `dados/corpos_celestes.json`) e terminam com "Todos os testes ... passaram". Os resultados esperados vêm de exemplos com resposta conhecida (Cormen e slides) ou de propriedades que sempre devem valer (custo = soma das arestas, fluxo = corte mínimo, PD ≥ guloso, A\* = Dijkstra). Os casos estão descritos nas seções 2, 3, 5 e 6. Os scripts `testar_api.py`, `testar_carregador.py`, `testar_mapeador.py` e `testar_armazenamento.py` (Parte 1) testam a aquisição manualmente.

### Limitações conhecidas

- Modelos de custo, benefício e capacidade simplificados, sem física orbital real.
- A rede usa 28 corpos escolhidos, não os 554.
- A PD trabalha com custos arredondados numa grade.
- A Tabela Hash não diminui depois de remoções.
- A estimativa do A\* ignora a gravidade.

### Possíveis extensões

- Usar a Trie para escolher origem e destino das rotas pelo nome, com autocompletar.
- Estimativa do A\* que considere a gravidade do destino.
- Janelas de lançamento (tempo) como terceiro recurso da PD.
- Gerar a rede automaticamente a partir de todos os corpos, não só de uma lista fixa.
