# Backend - Organização dos logs SIGAF

Este projeto é somente o **back-end**. Ele lê arquivos de log `.txt`/`.log` do
`webPostoSIGAFServer`, organiza os registros em um banco SQLite e disponibiliza
uma API para o futuro front-end.

## 1. Preparar no VS Code

1. Extraia o arquivo `29.rar` no seu computador.
2. Crie/abra a pasta `backend_sigaf` no VS Code.
3. Copie os arquivos deste projeto para essa pasta.
4. Abra o terminal do VS Code.

Crie um ambiente virtual (recomendado):

### Windows
```powershell
py -m venv .venv
.venv\Scripts\activate
```

Instale as dependências:
```powershell
pip install -r requirements.txt
```

## 2. Executar

```powershell
uvicorn main:app --reload
```

A API ficará em `http://127.0.0.1:8000`.

Documentação interativa:
`http://127.0.0.1:8000/docs`

## 3. Importar os arquivos

Na documentação `/docs`:

1. Abra `POST /api/import`.
2. Clique em **Try it out**.
3. Selecione os arquivos `.txt` extraídos do RAR (pode selecionar vários).
4. Clique em **Execute**.

Os dados serão salvos em `dados_sigaf.db`, criado automaticamente na pasta do projeto.
O mesmo arquivo não é importado duas vezes: a API verifica o conteúdo por hash.

## 4. Rotas disponíveis

| Método | Rota | Para que serve |
|---|---|---|
| GET | `/api/health` | Verifica se a API está funcionando |
| POST | `/api/import` | Importa um ou vários arquivos `.txt`/`.log` |
| GET | `/api/files` | Lista os arquivos importados |
| GET | `/api/summary` | Resumo geral, categorias, operações SQL e tabelas |
| GET | `/api/logs` | Consulta os registros de log com filtros e paginação |
| GET | `/api/sql` | Consulta operações SQL, filtrando por operação/tabela |
| GET | `/api/transactions` | Consulta pacotes JSON encontrados nos logs |
| DELETE | `/api/data` | Apaga todos os dados do banco local |

### Exemplos de consulta

- `GET /api/logs?category=SQL_INSERT`
- `GET /api/logs?search=GERAR_VENDA_COMPLETA`
- `GET /api/sql?operation=UPDATE`
- `GET /api/sql?table=pedido`
- `GET /api/transactions?function=GERAR_VENDA_COMPLETA`

## 5. O que o processamento identifica

- Data e horário do registro.
- Nome do arquivo de origem e número da linha.
- Categoria do evento (SQL_INSERT, SQL_UPDATE, SQL_DELETE, SQL_SELECT,
  REQUISICAO, JSON, ERRO, BANCO_DADOS ou OUTRO).
- Operação SQL e tabela, quando identificáveis.
- Nome da função de integração, por exemplo `GERAR_VENDA_COMPLETA`.
- Primeiro objeto JSON encontrado em linhas de pacote/integração.
- Mensagem original, preservada para não perder informações do log.

## 6. Observações importantes

- O parser é uma primeira versão baseada no formato dos arquivos enviados.
  Logs que tenham outro formato continuam sendo armazenados como `OUTRO`,
  preservando a linha original.
- Os arquivos parecem conter dados operacionais e identificadores pessoais
  (por exemplo CPF/CNPJ, IPs e dados de transação). Mantenha o servidor local,
  não publique a API na internet e não compartilhe o banco sem revisar/
  anonimizar esses dados.
- O front-end poderá consumir esta API depois, usando `fetch` nas rotas acima.
