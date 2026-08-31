# Guia teórico e decisões — churn de contratos

> Documento vivo do projeto. Será atualizado durante a modelagem e servirá como fonte para o PDF final, a apresentação e a preparação para a sabatina.

## 1. Objetivo do projeto

O projeto busca identificar contratos com risco de cancelamento para apoiar ações preventivas de retenção. A unidade de análise é o contrato, porque um mesmo cliente pode possuir vários produtos e o cancelamento de um deles não significa necessariamente a saída completa do cliente. Ainda assim, informações do relacionamento do cliente podem ajudar a explicar o risco dos contratos remanescentes.

A decisão apoiada é a priorização de contratos e clientes para análise preventiva pelo time de políticas e por áreas de produtos, atendimento e comercial. A ação poderá variar conforme risco, produto e valor do relacionamento.

## 2. Definição do problema preditivo

- **Unidade:** uma linha por contrato elegível.
- **Evento:** cancelamento explícito do contrato.
- **Data de referência:** três meses após a contratação.
- **Janela de observação:** os três primeiros meses do contrato.
- **Horizonte de previsão:** os seis meses posteriores à data de referência.
- **Target:** `target_churn_6m`.
- **Valor 1:** o contrato foi cancelado durante o horizonte de seis meses.
- **Valor 0:** o contrato permaneceu sem cancelamento durante esse horizonte.
- **Corte dos dados:** `31/12/2024`.

Somente contratos cujo horizonte completo pode ser observado até a data de corte entram na modelagem. Isso impede rotular como não churn um contrato que ainda não teve tempo suficiente para cancelar.

### Linha temporal

```text
data_contratacao
      │
      ├──────── 3 meses de observação ────────┤
      │                               data_referencia
      │                                      │
      │                                      ├──── 6 meses de previsão ────┤
      │                                      │                       data_fim_target
```

Somente informações disponíveis até `data_referencia` podem entrar nas features. `data_cancelamento` e `status_contrato` são usados para construir o target, mas não entram em `X`, pois revelariam o resultado futuro.

## 3. Separação temporal

Os contratos são agrupados por coorte trimestral de contratação. Coorte significa uma safra de contratos que começou no mesmo período.

- **Treino:** coortes de `2022Q1` a `2023Q2`.
- **Embargo:** coortes de `2023Q3` e `2023Q4`.
- **Teste:** coorte `2024Q1`.
- **Exclusão:** contratos sem horizonte completo ou fora das coortes definidas.

O treino representa o passado usado para aprender. O teste representa um período futuro usado para avaliar. O embargo cria distância temporal entre eles e reduz o risco de sobreposição entre os horizontes dos targets.

## 4. M0, M1, X e y

### M0 — informações do contrato

| Feature | Tipo |
|---|---|
| `log_valor_contratado` | Numérica contínua |
| `prazo_meses` | Numérica contínua |
| `taxa_juros_mensal` | Numérica contínua |
| `produto` | Categórica |

### M1 — contrato mais contexto cadastral

O M1 contém todas as features do M0 e acrescenta:

| Feature | Tipo |
|---|---|
| `idade` | Numérica contínua |
| `tempo_relacionamento_dias` | Numérica contínua |
| `log_renda_mensal_declarada` | Numérica contínua |
| `renda_ausente` | Binária |
| `canal_aquisicao` | Categórica |
| `segmento` | Categórica |

- **X:** matriz das características usadas para produzir uma previsão.
- **y:** target observado que o modelo tenta aprender.
- **M0 versus M1:** comparação para avaliar se o contexto cadastral acrescenta capacidade preditiva além das características do contrato.

### Variáveis excluídas

- `contrato_id` e `cliente_id`: identificadores, não características preditivas.
- `data_cancelamento` e `status_contrato`: vazamento do evento futuro.
- `score_interno`: excluído desta versão por não possuir referência temporal e definição de cálculo suficientes para garantir que representava o valor conhecido na data de referência.
- `zona_sp`: preservada para análises descritivas, mas não priorizada no baseline.

## 5. Baseline ingênuo e desbalanceamento

O `DummyClassifier(strategy="most_frequent")` prevê sempre a classe mais frequente do treino. Ele não tenta aprender relações entre as features e o churn.

No teste existem 8.145 contratos, sendo 208 churns. Ao prever `0` para todos:

| Medida da matriz | Quantidade |
|---|---:|
| Verdadeiro positivo — TP | 0 |
| Falso positivo — FP | 0 |
| Verdadeiro negativo — TN | 7.937 |
| Falso negativo — FN | 208 |

A acurácia fica próxima de 97,45%, mas o recall de churn é zero. Isso mostra por que acurácia isolada é inadequada para uma classe rara: o modelo pode acertar a maioria sem identificar nenhum evento de interesse.

### Métricas principais

\[
Recall = \frac{TP}{TP + FN}
\]

O recall responde: entre os churns que realmente aconteceram, quantos o modelo encontrou?

\[
Precision = \frac{TP}{TP + FP}
\]

A precision responde: entre os contratos classificados como churn, quantos realmente cancelaram?

\[
F1 = 2 \times \frac{Precision \times Recall}{Precision + Recall}
\]

O F1 combina precision e recall por média harmônica. O limiar de classificação deverá ser ligado à capacidade operacional e ao custo de falsos positivos e falsos negativos.

## 6. Por que pré-processar

O pré-processamento transforma dados brutos em uma matriz que os algoritmos conseguem utilizar de forma consistente. Cada transformação resolve um problema específico e introduz uma hipótese que deve ser documentada.

### Imputação pela mediana

A regressão logística não aceita `NaN`. Excluir todas as linhas incompletas reduziria a amostra e poderia introduzir viés. A mediana funciona como um preenchimento técnico e é menos sensível a valores extremos que a média. Ela não recupera o valor verdadeiro.

No caso de prazo e juros, alguns nulos podem significar “não aplicável ao produto”. Portanto, o valor imputado não deve ser interpretado como uma estimativa real do contrato.

### Indicadores de ausência

Após a imputação, dois contratos poderiam apresentar o mesmo valor, embora um fosse verdadeiro e outro tivesse sido preenchido. O indicador preserva essa diferença:

| Valor após imputação | Indicador de ausência | Interpretação |
|---:|---:|---|
| 24 | 0 | O valor 24 estava presente |
| 24 | 1 | O valor era nulo e recebeu 24 |

No pipeline atual:

- `missingindicator_prazo_meses`: `1` quando o prazo original era nulo;
- `missingindicator_taxa_juros_mensal`: `1` quando a taxa original era nula;
- `renda_ausente`: `1` quando a renda original era nula.

Os indicadores permanecem em `0/1` e não são padronizados. Eles permitem testar se a ausência possui associação preditiva, mas não demonstram causalidade e podem ser redundantes com `produto`.

### Padronização

O `StandardScaler` aplica:

\[
z = \frac{x - média\ do\ treino}{desvio\ padrão\ do\ treino}
\]

Isso coloca variáveis contínuas com escalas diferentes em uma base comparável, facilita a otimização da regressão logística e evita que a regularização seja influenciada apenas pela unidade de medida. Padronizar não transforma necessariamente os dados em uma distribuição normal. Árvores e random forests não precisam de padronização para realizar seus cortes.

### One-hot encoding

O `OneHotEncoder` cria uma coluna binária para cada categoria aprendida no treino. Ele permite que modelos numéricos utilizem categorias sem impor uma ordem artificial como `produto A = 1`, `produto B = 2` e `produto C = 3`.

- M0 envia `produto` ao one-hot.
- M1 envia `produto`, `canal_aquisicao` e `segmento`.

## 7. Fit, transform e proteção contra vazamento

```text
TREINO
X_treino → fit_transform do pré-processamento
X_treino preparado + y_treino → fit do modelo

TESTE
X_teste → transform com as regras do treino
X_teste preparado → predict ou predict_proba
previsões + y_teste → métricas de avaliação
```

- `.fit(X)`: aprende parâmetros.
- `.transform(X)`: aplica parâmetros já aprendidos.
- `.fit_transform(X)`: aprende e transforma o mesmo conjunto.

O teste recebe os mesmos tratamentos, mas não participa do cálculo das medianas, da média e do desvio-padrão, nem da descoberta das categorias. Isso simula um futuro que ainda não existia quando o modelo foi treinado.

## 8. Mapa do scikit-learn

### Classes de pré-processamento e modelagem

| Classe | Função no projeto |
|---|---|
| `SimpleImputer(strategy="median")` | Preencher nulos numéricos com a mediana do treino |
| `SimpleImputer(strategy="most_frequent")` | Preencher nulos categóricos com a moda do treino |
| `MissingIndicator` | Criar indicadores binários de ausência |
| `StandardScaler` | Padronizar variáveis numéricas contínuas |
| `OneHotEncoder` | Converter categorias em colunas binárias |
| `Pipeline` | Executar transformações em sequência |
| `ColumnTransformer` | Direcionar grupos de colunas para transformações diferentes |
| `DummyClassifier` | Criar o baseline da classe majoritária |

### Métodos

| Método | Papel |
|---|---|
| `.fit(X)` | Aprender parâmetros a partir de X |
| `.transform(X)` | Aplicar transformações aprendidas |
| `.fit_transform(X)` | Aprender e transformar o treino |
| `.fit(X, y)` | Treinar um modelo supervisionado |
| `.predict(X)` | Produzir classes previstas |
| `.predict_proba(X)` | Produzir probabilidades por classe |
| `.get_feature_names_out()` | Auditar os nomes após o pré-processamento |

### Funções de avaliação

| Função | Resultado |
|---|---|
| `accuracy_score` | Proporção total de acertos |
| `recall_score` | Proporção dos churns reais encontrados |
| `precision_score` | Proporção das previsões de churn corretas |
| `f1_score` | Equilíbrio entre precision e recall |
| `confusion_matrix` | Contagens de TN, FP, FN e TP |

### Fluxo do preprocessador

```text
ColumnTransformer
├── numéricas contínuas → SimpleImputer(mediana) → StandardScaler
├── categóricas         → SimpleImputer(moda)    → OneHotEncoder
├── ausências           → MissingIndicator      → mantém 0/1
└── binárias            → passthrough           → mantém 0/1
```

## 9. Como enquadrar o problema antes de escolher o algoritmo

A escolha começa pelo tipo de resposta que se deseja prever:

```text
Existe um target conhecido?
├── Não → aprendizado não supervisionado
└── Sim → aprendizado supervisionado
    ├── Target é uma categoria → classificação
    │   ├── Duas classes → classificação binária
    │   └── Mais de duas classes → classificação multiclasse
    ├── Target é um valor numérico → regressão
    └── Target é tempo até um evento → análise de sobrevivência
```

Nosso projeto é de **aprendizado supervisionado** porque existe um target histórico conhecido. É uma **classificação binária** porque `target_churn_6m` responde se houve ou não cancelamento no horizonte: `1` ou `0`.

Se a pergunta mudasse para “qual será o valor de receita perdida nos próximos seis meses?”, o target seria uma quantidade numérica. O problema passaria a ser de **regressão supervisionada**, com possíveis modelos como regressão linear, random forest regressor ou gradient boosting regressor. Se houvesse muitos valores exatamente iguais a zero, também poderia ser avaliada uma solução em duas etapas: primeiro prever se haverá perda e depois estimar seu valor.

Se a pergunta fosse “quanto tempo falta até o cancelamento?”, a formulação seria de **sobrevivência**, pois o tempo e a censura dos contratos ativos seriam partes centrais do problema.

### Por que começar por regressão logística e random forest

A regressão logística, apesar do nome, é um classificador: modela a probabilidade da classe positiva por meio da função logística. Ela será o primeiro modelo supervisionado por ser rápida, interpretável e adequada para produzir um score de risco.

A random forest será o modelo desafiante porque possui natureza diferente: combina árvores e pode capturar relações não lineares e interações que a regressão logística não aprende automaticamente.

```text
DummyClassifier → referência ingênua
Regressão logística → baseline supervisionado simples e interpretável
Random forest → desafiante flexível e não linear
```

A complexidade não será aumentada apenas para elevar uma métrica. Um modelo mais complexo deverá demonstrar ganho fora do tempo que compense custos de interpretação, calibração, estabilidade, ajuste e operação. Se a random forest não apresentar ganho material, a regressão logística poderá ser a escolha preferível.

### Resposta curta para defesa

> O projeto é de aprendizado supervisionado porque possui um target histórico conhecido e de classificação binária porque o target indica cancelamento ou não cancelamento dentro de seis meses. Começamos pela regressão logística como baseline supervisionado simples, probabilístico e interpretável, e comparamos com random forest para investigar relações não lineares e interações. A escolha final considerará desempenho fora do tempo, métricas ligadas ao negócio, calibração, estabilidade e interpretabilidade, não apenas a maior métrica isolada.

## 10. Modelos planejados

### Regressão logística

Será usada como primeiro modelo supervisionado por produzir probabilidades e oferecer uma estrutura interpretável. Apesar do nome, é um classificador quando o target é categórico.

Seu funcionamento pode ser lido como uma única sequência:

```text
features preparadas
→ combinação linear com coeficientes
→ escore z, que representa o log-odds
→ função logística
→ probabilidade de churn
→ limiar
→ classe prevista
```

O escore linear é:

\[
z=\beta_0+\beta_1x_1+\cdots+\beta_px_p
\]

A função logística transforma qualquer valor de `z` em uma probabilidade entre zero e um:

\[
P(churn=1)=\frac{1}{1+e^{-z}}
\]

As odds representam a razão entre a probabilidade de ocorrência e a de não ocorrência:

\[
odds=\frac{p}{1-p}
\]

O modelo estabelece uma relação linear na escala do log das odds:

\[
\log\left(\frac{p}{1-p}\right)=z
\]

Um coeficiente positivo está associado ao aumento dos log-odds de churn; um coeficiente negativo, à redução. Para uma interpretação mais intuitiva, calcula-se o odds ratio `exp(β)`. Se `β = -0,40`, então `exp(-0,40) ≈ 0,67`: para um aumento de uma unidade da feature, as odds são multiplicadas por `0,67`, ou seja, ficam aproximadamente 33% menores, mantendo as demais features constantes. Como as contínuas foram padronizadas, uma unidade corresponde aproximadamente a um desvio-padrão.

Odds não são iguais a probabilidade. Um odds ratio de `0,67` não significa necessariamente probabilidade 33% menor, pois a alteração final da probabilidade depende do risco inicial e da curva logística. Também representa associação, não causalidade.

Durante o `fit`, o modelo escolhe coeficientes que minimizam a log loss:

\[
-\left[y\log(p)+(1-y)\log(1-p)\right]
\]

Previsões erradas e muito confiantes recebem penalidades maiores. A regularização entra no próprio treinamento, adicionando uma penalidade para evitar coeficientes excessivamente grandes e sensíveis a particularidades do treino:

\[
objetivo=log\ loss+penalidade\ dos\ coeficientes
\]

Na regularização L2, coeficientes grandes são penalizados ao quadrado. No scikit-learn, `C` controla inversamente essa força: `C` pequeno significa regularização mais forte; `C` grande, mais fraca. A padronização permite que essa penalidade trate de maneira mais comparável features medidas em unidades diferentes.

Principais pontos para defesa:

- função de custo: log loss acrescida da penalidade de regularização;
- principais hiperparâmetros: `C`, `penalty`, `solver`, `max_iter` e `class_weight`;
- o limiar converte probabilidade em classe e deve refletir custo e capacidade operacional;
- pressupõe uma relação aproximadamente linear entre features e log-odds;
- não exige normalidade das features;
- não aprende interações automaticamente;
- coeficientes indicam associação condicional às outras features, não causalidade.

### Random forest

Será usada como modelo desafiante para capturar relações não lineares e interações sem especificá-las manualmente. Ainda serão documentados critério das árvores, hiperparâmetros, importância de variáveis, risco de overfitting e comparação com a regressão.

A escolha definitiva não será baseada apenas em uma métrica. Serão considerados discriminação, recall, precision, estabilidade temporal, calibração, interpretabilidade e capacidade operacional.

## 11. Decisões e limitações registradas

- A análise principal permanece no nível do contrato; o cliente entra como contexto.
- A taxa de churn é baixa, tornando a acurácia isolada inadequada.
- As features cadastrais são tratadas como estáticas por ausência de histórico temporal; isso é uma limitação.
- O significado e a data de referência do `score_interno` não permitem seu uso seguro nesta versão.
- Nulos de prazo e juros podem ser estruturais por produto; a imputação é técnica e acompanhada por indicadores.
- Associação preditiva não implica causalidade nem garante que uma ação de retenção produzirá efeito.

## 12. Próximas atualizações deste documento

- [x] Escolha argumentada entre famílias de modelos.
- [x] Teoria aprofundada da regressão logística.
- [x] Exemplo de lousa ligando pré-processamento, treinamento e avaliação.
- [ ] Treinamento e resultados de M0 e M1 com regressão logística.
- [ ] Teoria aprofundada de árvores e random forest.
- [ ] Treinamento e resultados de M0 e M1 com random forest.
- [ ] Comparação de métricas, matrizes de confusão e erros.
- [ ] Escolha de threshold ligada à ação operacional.
- [ ] Limitações finais e próximos experimentos.
- [ ] Resumo executivo.
- [ ] Roteiro de apresentação de 10 minutos.
- [ ] Perguntas e respostas para a sabatina.
- [ ] Exportação da versão revisada para PDF.

## 13. Arquivos do projeto

- [`01_analise_sobrevivencia.ipynb`](01_analise_sobrevivencia.ipynb): duração, evento e censura.
- [`02_construcao_base_modelagem.ipynb`](02_construcao_base_modelagem.ipynb): população, target, coortes, M0 e M1.
- [`03_modelagem_baselines.ipynb`](03_modelagem_baselines.ipynb): baseline ingênuo e pré-processamento.
- [`exemplo-lousa-regressao-logistica.ipynb`](exemplo-lousa-regressao-logistica.ipynb): cálculo manual e equivalente em Python, do dado bruto à matriz de confusão.
- [`painel-progresso.html`](painel-progresso.html): visão visual das etapas.
