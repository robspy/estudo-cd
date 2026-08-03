# Dados

Este diretório contém os arquivos CSV originais utilizados nos projetos. Os dados são anônimos e os arquivos brutos não devem ser modificados diretamente. Limpezas, agregações e outras transformações devem ser reproduzidas por código.

## Relacionamentos

- `clientes.cliente_id` relaciona clientes a contratos, eventos e transações.
- `produtos_contratados.contrato_id` relaciona contratos a transações de receita.
- As chaves foram verificadas nos arquivos atuais: os identificadores principais são únicos e não foram encontrados relacionamentos órfãos.

## `clientes.csv`

**Granularidade:** uma linha por cliente.

**Quantidade de registros:** 30.000.

**Chave primária:** `cliente_id`.

| Coluna | Descrição | Tipo esperado | Observações |
|---|---|---|---|
| `cliente_id` | Identificador único do cliente | Inteiro | Usado nos relacionamentos entre as tabelas |
| `cpf_hash` | Representação anonimizada do CPF | Texto | Não corresponde ao CPF em formato aberto |
| `data_cadastro` | Data de cadastro do cliente | Data | Formato `AAAA-MM-DD` |
| `idade` | Idade do cliente | Inteiro | Unidade em anos |
| `genero` | Gênero informado para o cliente | Categoria 
| `bairro` | Bairro associado ao cadastro | Categoria | Localização em São Paulo |
| `zona_sp` | Zona da cidade de São Paulo | Categoria | Ex.: Norte, Sul, Leste, Oeste ou Centro |
| `renda_mensal_declarada` | Renda mensal declarada pelo cliente | Decimal | Unidade monetária reais |
| `score_interno` | Pontuação interna atribuída ao cliente | Inteiro 
| `canal_aquisicao` | Canal pelo qual o cliente foi adquirido | Categoria | — |
| `segmento` | Segmento cadastral ou comercial do cliente | Categoria | — |
| `status` | Situação atual do cliente | Categoria 

## `produtos_contratados.csv`

**Granularidade:** uma linha por contrato de produto.

**Quantidade de registros:** 82.793.

**Chave primária:** `contrato_id`.

**Chave estrangeira:** `cliente_id` referencia `clientes.cliente_id`.

| Coluna | Descrição | Tipo esperado | Observações |
|---|---|---|---|
| `contrato_id` | Identificador único do contrato | Inteiro | Usado no relacionamento com transações |
| `cliente_id` | Identificador do cliente titular | Inteiro | Referencia `clientes.csv` |
| `produto` | Produto contratado | Categoria | — |
| `data_contratacao` | Data de início da contratação | Data | Formato `AAAA-MM-DD` |
| `data_cancelamento` | Data de cancelamento do contrato | Data | Ausente para contratos não cancelados |
| `valor_contratado` | Valor associado à contratação | Decimal 
| `prazo_meses` | Prazo contratual | Inteiro | Unidade em meses; pode não se aplicar a alguns produtos |
| `taxa_juros_mensal` | Taxa mensal associada ao contrato | Decimal | Representação decimal; pode não se aplicar a alguns produtos |
| `status_contrato` | Situação atual do contrato | Categoria 

## `eventos_comportamento.csv`

**Granularidade:** uma linha por evento comportamental registrado para um cliente.

**Quantidade de registros:** 289.180.

**Período observado:** de 2022-01-01 a 2025-03-15.

**Chave primária:** `evento_id`.

**Chave estrangeira:** `cliente_id` referencia `clientes.cliente_id`.

| Coluna | Descrição | Tipo esperado | Observações |
|---|---|---|---|
| `evento_id` | Identificador único do evento | Inteiro | — |
| `cliente_id` | Identificador do cliente associado | Inteiro | Referencia `clientes.csv` |
| `data_evento` | Data de ocorrência do evento | Data | Formato `AAAA-MM-DD` |
| `tipo_evento` | Classificação principal do evento | Categoria | — |
| `detalhe` | Descrição padronizada do evento | Categoria/texto | Semântica deve ser avaliada em conjunto com `tipo_evento` |
| `valor_associado` | Valor numérico associado ao evento | Decimal 
## `transacoes_receita.csv`

**Granularidade:** uma linha por transação de receita vinculada a um cliente e contrato.

**Quantidade de registros:** 200.000.

**Período observado:** de 2022-01-07 a 2024-12-31.

**Chave primária:** `transacao_id`.

**Chaves estrangeiras:** `cliente_id` referencia `clientes.cliente_id`; `contrato_id` referencia `produtos_contratados.contrato_id`.

| Coluna | Descrição | Tipo esperado | Observações |
|---|---|---|---|
| `transacao_id` | Identificador único da transação | Inteiro | — |
| `cliente_id` | Identificador do cliente associado | Inteiro | Referencia `clientes.csv` |
| `contrato_id` | Identificador do contrato associado | Inteiro | Referencia `produtos_contratados.csv` |
| `data_transacao` | Data de ocorrência da transação | Data | Formato `AAAA-MM-DD` |
| `tipo_receita` | Origem ou natureza da receita | Categoria | — |
| `valor_receita` | Valor de receita registrado na transação | Decimal | Unidade monetária reais |
| `canal` | Canal em que a transação foi realizada ou registrada | Categoria | — |
| `categoria_produto` | Categoria do produto gerador da receita | Categoria | Deve ser comparada com `produtos_contratados.produto` |
| `mes_referencia` | Competência mensal da transação | Texto/data mensal | Formato `AAAA-MM`;

## Cuidados de uso

- Preservar os arquivos deste diretório como dados brutos.
- Respeitar a granularidade antes de realizar joins para evitar multiplicação de linhas e métricas infladas.
- Em modelos preditivos, usar apenas informações disponíveis até a data da previsão para evitar vazamento de informação.
