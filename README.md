# Smart Finance

Projeto acadêmico de análise de séries temporais e machine learning, retomado para integrar o portfólio de Carlos Eduardo Fontes Camacho. A aplicação reúne cadastro e autenticação locais, um painel de análises e uma rotina reproduzível de comparação de modelos para estimar o fechamento do próximo dia.

## Origem e evolução

A base vem do trabalho acadêmico em equipe mantido em [matheuspaiva3/Smart_Finance](https://github.com/matheuspaiva3/Smart_Finance), revisão original `1e009cbabca27f95744186844504e13548510e0d`. O histórico e os créditos do trabalho original permanecem disponíveis nessa origem. Este repositório independente registra a revisão mantida por Carlos: execução local, autenticação, preparação temporal dos dados e documentação. As novas alterações são de manutenção dessa versão e não mudam a autoria dos trabalhos anteriores nem atribuem o projeto acadêmico inteiro a uma única pessoa.

A versão anterior usava Django 4.2 e MongoDB, dependia de arquivos locais ausentes, gravava senhas diretamente e apresentava falhas na rotina de predição. Nesta revisão, SQLite e a autenticação do próprio Django tornam a instalação independente de contas externas. Não é feita importação automática de bancos ou senhas da versão anterior.

## O que o projeto faz

- Cadastra contas locais com e-mail normalizado, validação de senha e armazenamento de hash.
- Autentica com sessão, protege o painel e encerra a sessão por uma requisição POST com CSRF.
- Prepara séries OHLC diárias, valida colunas, preços, datas e duplicações e ordena as observações cronologicamente.
- Compara regressão linear, random forest e gradient boosting usando apenas o treino para escolher parâmetros.
- Avalia os modelos em um período posterior, separado do treino, e compara o erro do ensemble com a referência que repete o último fechamento.
- Armazena as análises no SQLite com fonte, datas, métricas e indicação de dados sintéticos.
- Exporta uma demonstração estática que inclui somente análises sintéticas e pode ser hospedada no GitHub Pages.

## Tecnologias e organização

Python 3.12, Django 5.2 LTS, pandas, NumPy, scikit-learn, requests, SQLite, HTML, CSS e JavaScript. As versões diretas estão em `requirements.txt`; a instalação usada na verificação está fixada em `requirements.lock.txt`.

| Pasta | Responsabilidade |
|---|---|
| `smartfinance/` | Configuração e rotas do Django |
| `crypto/` | Contas, sessões, painel, modelos persistentes e comandos |
| `machine_learning/` | Leitura, validação, atributos temporais, treino e avaliação |
| `static/` e `templates/` | Interface e demonstração |
| `docs/` | Demonstração estática exportada, com dados sintéticos |
| `.github/workflows/` | Verificação automatizada e publicação estática |

## Executar localmente

No Windows, na pasta do projeto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py train_models --source sample
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

No Linux ou macOS, use `python3.12 -m venv .venv` e `.venv/bin/python` nos comandos seguintes. Abra http://127.0.0.1:8001/. A rota `/demo/` mostra as análises sintéticas sem cadastro. Em `/create_account/`, crie uma conta local para testar cadastro, login e painel protegido.

A execução padrão não precisa de MongoDB, senha de serviço, chave de API ou acesso à internet depois da instalação. A chave de sessão de desenvolvimento é gerada a cada inicialização; reiniciar o processo pode encerrar as sessões existentes.

## Dados e avaliação

O modo `sample` gera séries artificiais, determinísticas, para BTC, ETH e BNB. Esses números não são cotações reais. Eles servem para verificar o fluxo completo, sem comprovar capacidade de prever o mercado.

Para uma série local de um único ativo:

```powershell
.\.venv\Scripts\python.exe manage.py train_models --source csv --symbol BTC --csv caminho/serie.csv
```

O CSV deve conter `Date`, `Open`, `High`, `Low` e `Close`, com pelo menos 60 observações diárias consecutivas, sem datas repetidas e com preços positivos. As datas podem vir em ordem decrescente; o processamento as ordena. Não são inventadas observações para preencher dias ausentes.

O modo `--source remote --symbol BTC` tenta baixar o CSV público do CryptoDataDownload/Binance BRL, com limite de tempo. A disponibilidade e o formato da fonte externa podem mudar; uma falha não é substituída silenciosamente por dados artificiais. O sucesso do modo remoto precisa ser verificado separadamente.

O alvo é o fechamento do dia seguinte. Os atributos de uma observação usam somente dados disponíveis até o fechamento daquele dia. O conjunto de teste fica no final da série; um intervalo de um dia evita sobreposição da última data-alvo do treino com a primeira observação do teste. O ajuste usa `TimeSeriesSplit` com `gap=1`.

São apresentados MAE, R² e o erro da referência simples. R² pode ser negativo, e um modelo pode perder para a referência. A média dos modelos não é uma probabilidade de lucro. Não há integração com corretora, execução de ordens ou recomendação validada de compra e venda.

Referências: [validação temporal no scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html), [prevenção de vazamento de dados](https://scikit-learn.org/stable/common_pitfalls.html).

## Testar e exportar

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test crypto
.\.venv\Scripts\python.exe -m unittest machine_learning.test_pipeline
.\.venv\Scripts\python.exe manage.py export_demo --output docs
```

Os testes cobrem hashes de senha, cadastro inválido e duplicado, sessão, acesso protegido, redirecionamento externo, CSRF, logout, ordenação, validação dos dados e separação temporal. A exportação usa uma lista explícita de arquivos e exclui contas, banco de dados e análises importadas.

## Hospedagem gratuita

O GitHub Pages serve a demonstração estática, com filtros e tema claro/escuro no navegador. Ele [não executa um servidor Python](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site). O cadastro, o login, a persistência SQLite e o treinamento ficam na aplicação Django local; não são simulados como serviços ativos na página pública.

O workflow de publicação está em `.github/workflows/pages.yml`. No repositório de destino, selecione GitHub Actions como origem do Pages. A demonstração só é considerada publicada quando o GitHub confirmar a implantação e fornecer a URL; este README não inventa um endereço ativo.

Para hospedar o Django de verdade, é necessário configurar um serviço Python, banco persistente, HTTPS e proteção contra abuso. O arquivo `.env.example` apenas descreve as variáveis: elas devem ser definidas no ambiente. Com `DJANGO_DEBUG=false`, uma chave `DJANGO_SECRET_KEY` é obrigatória e cookies seguros/HTTPS são exigidos.

## Limites e próximos passos

Esta é uma aplicação acadêmica, não um serviço financeiro de produção. Antes de expor o cadastro na internet, faltam controles de abuso, recuperação e verificação de e-mail, operação de backups e uma revisão específica da hospedagem. A comparação dos modelos exige dados reais e um protocolo experimental mais amplo para qualquer conclusão sobre desempenho financeiro.

Não foi adicionada uma nova licença sobre o código de origem. Créditos e condições de reutilização anteriores devem ser preservados.
