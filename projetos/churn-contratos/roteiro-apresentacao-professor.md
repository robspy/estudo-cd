# Roteiro de apresentação — progresso do projeto de churn

Tempo sugerido: **8 a 10 minutos**. O objetivo é apresentar uma evolução tecnicamente defensável, não fingir que o modelo está concluído.

## Slide 1 — Abertura

> Este projeto parte de uma pergunta de negócio: em vez de descobrir que um contrato foi cancelado quando já é tarde, conseguimos reconhecer antes os sinais de enfraquecimento do relacionamento? A proposta é transformar esses sinais em uma fila preventiva, para que as áreas de políticas, produtos e relacionamento saibam quais contratos e clientes merecem atenção. O MVP analisa uma fonte com 82.793 contratos e trabalha com um horizonte de seis meses. Hoje eu vou mostrar o que já foi validado, o que os primeiros modelos revelaram e qual informação ainda precisa ser incorporada antes que essa fila possa ser usada.

Tempo: 35 segundos.

## Slide 2 — Problema e decisão

> O problema parte da hipótese de que o cancelamento de um produto pode ser o começo da redução do relacionamento. Escolhi contrato como unidade porque um cliente pode ter vários produtos e cancelar apenas um. Ao mesmo tempo, preservo a visão do cliente como contexto, pois histórico da carteira, movimentação e receita podem explicar o risco dos contratos remanescentes. A decisão seria priorizar uma fila para atuação preventiva.

Tempo: 45 segundos.

## Slide 3 — Fontes de dados

> Até esta etapa, usei efetivamente duas bases. `produtos_contratados` é a base principal, com uma linha por contrato, e `clientes` possui uma linha por cliente. O cruzamento foi feito por `produtos_contratados.cliente_id = clientes.cliente_id`: vários contratos podem receber os dados de um mesmo cliente. O `contrato_id` continuou identificando cada linha, mas não foi usado como chave desse cruzamento nem como variável do modelo. Depois do join, validei que a granularidade permaneceu uma linha por contrato. Eventos e transações serão usados apenas no próximo modelo, portanto não os apresento como fontes já aplicadas.

Tempo: 40 segundos.

## Slide 4 — Formulação temporal

> A formulação atual observa os três primeiros meses do contrato e, a partir da data de referência, prevê cancelamento nos seis meses seguintes. O target vale um se houver cancelamento nesse horizonte. Só uso contratos com horizonte completo até 31 de dezembro de 2024. Leakage, ou vazamento de informação, acontece quando o modelo recebe durante o treino algo que não estaria disponível no momento real da previsão. Por exemplo: se quero prever um cancelamento futuro e entrego `data_cancelamento` ou `status_contrato`, é como dar o gabarito da pergunta. O desempenho pareceria ótimo no teste, mas não seria reproduzível na operação. Por isso essas colunas servem para construir o target, porém são retiradas das features, e todas as demais informações devem existir até a data de referência.

Tempo: 50 segundos.

## Slide 5 — Sobrevivência

> Comecei pelo tempo até o evento porque eu precisava entender em que momento o cancelamento acontece antes de transformar o problema em classificação. Uma média ou proporção calculada somente entre os cancelados excluiria a maior parte da carteira: entre esses 2.206 contratos, a mediana foi 199 dias e 45,6% cancelaram até seis meses, mas isso não significa que 45,6% da carteira cancelou nesse prazo. No corte, havia 80.584 contratos ainda ativos. Eles são chamados de censurados à direita: sei que sobreviveram até a última data observada, mas não posso afirmar que nunca cancelarão. Kaplan–Meier foi escolhido porque combina os cancelamentos observados com o tempo de exposição desses contratos ativos e estima a probabilidade de permanência ao longo do tempo. Assim, o cancelamento acumulado estimado para a carteira foi 0,69% em três meses, 1,88% em seis e 4,45% em doze. Essa análise evitou superestimar o churn precoce e ajudou a fundamentar as janelas temporais do projeto.

Tempo: 55 segundos.

## Slide 6 — Separação temporal

> Organizei os contratos por coorte trimestral. O treino usa 2022Q1 a 2023Q2 e o teste futuro usa 2024Q1. Entre eles, as coortes de 2023Q3 e Q4 formam o embargo: elas não entram nem no ajuste do modelo nem na avaliação final. Essa distância é necessária porque a data da contratação não encerra a linha temporal de uma observação. Depois dela, ainda uso três meses para observar características e seis meses para descobrir se houve cancelamento. Portanto, os contratos mais recentes do treino continuam consumindo meses futuros para que seu target fique completo. O embargo permite terminar essa apuração antes do momento de avaliar o teste, preservando a lógica de aprender com um passado já conhecido e testar em um período realmente posterior. As coortes a partir de 2024Q2 também ficam excluídas, mas por outro motivo: até o corte de 31 de dezembro de 2024 elas ainda não possuem os seis meses completos do target.

Tempo: 45 segundos.

## Slide 7 — M0 e M1

> O M0 usa somente informações do contrato. O M1 acrescenta características cadastrais do cliente. IDs foram excluídos, cancelamento e status são leakage e o score interno ficou fora porque não conheço sua data de referência nem sua regra de cálculo. O objetivo da comparação é medir se cadastro acrescenta sinal além do contrato.

Tempo: 45 segundos.

## Slide 8 — Pipeline

> O pipeline preenche nulos, padroniza contínuas, transforma categorias com one-hot e preserva indicadores de ausência. Tudo é ajustado somente no treino e apenas aplicado ao teste. Comparei um DummyClassifier, regressão logística e Random Forest. A regressão é o baseline supervisionado interpretável; a floresta testa relações não lineares e interações.

Tempo: 45 segundos.

## Slide 9 — Resultado no threshold padrão

> Com threshold de 50%, todos os modelos classificaram tudo como não churn. A acurácia ficou em 97,45%, mas o recall foi zero: os 208 churns do teste escaparam. Além disso, a AUC ficou próxima de 0,5, indicando que os scores quase não ordenam churns acima de não churns. Portanto, o problema não é apenas o corte de 50%; falta discriminação.

Tempo: 55 segundos.

## Slide 10 — Thresholds

> Recall e precision avaliam o mesmo conjunto de previsões por ângulos diferentes. Suponha que 20 contratos realmente cancelem e que o modelo sinalize 50 contratos como risco. Se 10 dos sinalizados realmente cancelarem, haverá 10 acertos e 40 falsos alertas. O recall será 10 dividido pelos 20 cancelamentos reais, ou 50%: o modelo conseguiu identificar metade de todos os cancelamentos ocorridos. A precision será 10 dividido pelos 50 contratos sinalizados, ou 20%: somente 20% dos alertas estavam corretos. Fiz então uma varredura de threshold com previsões fora da amostra dentro do treino e agrupamento por cliente. Reduzir o threshold faz o modelo classificar mais contratos como risco e normalmente aumenta o recall, mas também pode aumentar os falsos positivos. No Random Forest, o corte de 2,5% identifica cerca de 46% dos churns, porém sinaliza 44% da carteira e apresenta precision próxima de 2,6%, praticamente igual à prevalência. Isso mostra que mudar o threshold altera quantos casos são classificados como risco, mas não cria separação onde o score ainda possui pouco sinal. O corte final permanece em aberto porque deve equilibrar cancelamentos identificados, falsos alertas e capacidade operacional.

Tempo: 60 segundos.

## Slide 11 — Conclusão parcial

> A conclusão não é que churn seja imprevisível. A conclusão é que cadastro e características contratuais, nesta formulação, não carregaram sinal suficiente. O resultado negativo é útil porque evita escolher um threshold artificial e direciona o próximo experimento para a hipótese original: enfraquecimento do relacionamento.

Tempo: 45 segundos.

## Slide 12 — Próximos passos

> O próximo modelo, M2, deverá agregar somente os três primeiros meses: frequência, valor e tendência de transações, receita, recência, eventos, produtos ativos e cancelamentos anteriores. Depois repetirei regressão e Random Forest e avaliarei discriminação, calibração e threshold ligado à capacidade operacional.

Tempo: 40 segundos.

## Slide 13 — Fechamento e pedido de feedback

> Neste momento, tenho um MVP metodológico reproduzível: o problema está formulado, os riscos temporais estão controlados e os baselines mostraram onde o projeto precisa ganhar informação. Gostaria de validar se as janelas estão adequadas, se o desenho de coortes está correto e quais sinais comportamentais o professor priorizaria no próximo experimento.

Tempo: 35 segundos.

---

# Resumo de dois minutos

> O projeto busca priorizar contratos com risco de cancelamento para atuação preventiva. A unidade é o contrato, com o cliente como contexto. Após análise de sobrevivência, defini três meses de observação e seis meses de horizonte, com corte em 31/12/2024. Construí treino, embargo e teste por coortes e protegi o pipeline contra vazamento. O baseline mostrou que 97% de acurácia pode esconder recall zero. Regressão logística e Random Forest, usando contrato e cadastro, apresentaram AUC próxima de 0,5 e precision próxima da prevalência mesmo após varrer thresholds. Portanto, ainda não existe modelo operacional. A evidência aponta para o próximo passo: criar features comportamentais e transacionais anteriores à data de referência e testar se elas representam o enfraquecimento do relacionamento.

# Perguntas prováveis e respostas curtas

## Por que contrato e não cliente?

Um cliente pode ter vários produtos e cancelar somente um. O contrato identifica qual produto está em risco; informações do cliente entram como contexto e depois os riscos podem ser consolidados no cliente.

## Por que observar três meses e prever seis?

É uma hipótese inicial que equilibra tempo para observar comportamento e antecedência para agir. A sobrevivência sustentou a relevância do primeiro ano, mas a janela ainda deve ser validada com utilidade de negócio e volume comportamental.

## Por que Kaplan–Meier?

Porque contratos ativos são censurados: sabemos que não cancelaram até o fim observado, mas não sabemos quando cancelarão. Kaplan–Meier usa essa informação sem tratá-los como cancelamentos inexistentes para sempre.

## Por que a acurácia não serve sozinha?

Com 2,55% de churn, prever não churn para todos gera 97,45% de acurácia e encontra zero cancelamentos.

## O que significa AUC próxima de 0,5?

Ao comparar um churn e um não churn, o modelo escolhe qual tem maior risco praticamente como uma moeda. Isso indica baixa capacidade de ordenação.

## Por que não basta baixar o threshold?

O threshold muda quantos contratos são classificados como risco, mas não melhora a ordem dos scores. Nos resultados atuais, ganhar recall exigiu sinalizar grande parte da carteira, mantendo precision próxima da taxa natural de churn.

## Por que o Random Forest não resolveu?

Um algoritmo mais flexível pode aprender interações, mas não cria informação que não está nas features. O resultado reforça a necessidade de comportamento e transações.

## O threshold de maior F1 foi escolhido?

Não. Ele foi calculado apenas como referência técnica. A aplicação final está pausada porque o corte deve considerar capacidade operacional, custo de contato, falsos positivos e falsos negativos.

## Como foi evitado vazamento?

Status e cancelamento não entram em X; as features devem existir até a data de referência; transformações aprendem somente no treino; e treino e teste são separados por coortes com embargo.

## Qual é a principal limitação atual?

As features M0 e M1 são predominantemente contratuais e cadastrais, enquanto a hipótese central é comportamental. Além disso, atributos cadastrais são tratados como estáticos por falta de histórico temporal.

# Antes de apresentar

- Abrir o HTML no Chrome ou Edge.
- Usar `F` para tela cheia e setas para navegar.
- Testar a apresentação uma vez com cronômetro.
- Não dizer que existe um “melhor modelo” ou “threshold ideal”.
- Diferenciar claramente resultado entre cancelados e estimativa Kaplan–Meier da carteira.
- Se faltar tempo, apresentar os slides 1, 2, 4, 5, 6, 8, 9, 10, 11 e 12.
