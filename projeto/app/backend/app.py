
import re
import json
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


# ==========================================
# CONFIGURAÇÕES
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "prontend"

MAX_FILES = 20
MAX_FILE_SIZE = 10 * 1024 * 1024

app = FastAPI(title="Analisador de Logs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)


# ==========================================
# PADRÕES
# ==========================================

TIMESTAMP_RE = re.compile(
    r"^\s*(\d{4}-\d{2}-\d{2})\s+"
    r"(\d{2}:\d{2}:\d{2}(?:[.,]\d{1,6})?)\s*(.*)$"
)

CPF_RE = re.compile(
    r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)"
)

CNPJ_RE = re.compile(
    r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)"
)


# ==========================================
# SEPARAR REGISTROS
# ==========================================

def separar_registros(conteudo):

    registros = []
    atual = None

    for linha in conteudo.splitlines():

        resultado = TIMESTAMP_RE.match(linha)

        if resultado:

            if atual:
                registros.append(atual)

            data, horario, mensagem = resultado.groups()

            atual = {
                "data": data,
                "horario": horario,
                "mensagem": mensagem.strip()
            }

        elif atual:
            atual["mensagem"] += "\n" + linha

    if atual:
        registros.append(atual)

    return registros


# ==========================================
# IDENTIFICAR CATEGORIA
# ==========================================

def identificar_categoria(mensagem):

    texto = mensagem.upper()

    if re.search(r"\b(INSERT|UPDATE|DELETE|SELECT)\b", texto):
        return "Banco de dados"

    if any(x in texto for x in [
        "SEFAZ", "NFC-E", "NFCE", "NF-E", "NFE", "TNFE"
    ]):
        return "Documento fiscal"

    if any(x in texto for x in [
        "ERRO", "EXCEPTION", "FALHA", "FAILED", "TIMEOUT"
    ]):
        return "Erro"

    if any(x in texto for x in [
        "JSON", "PACOTE"
    ]):
        return "Integração"

    if any(x in texto for x in [
        "CONEXAO", "CONEXÃO", "HTTP", "SOCKET", "WEBSERVICE"
    ]):
        return "Comunicação"

    if "FUNCAO:" in texto or "FUNÇÃO:" in texto:
        return "Requisição"

    return "Evento"


# ==========================================
# IDENTIFICAR OPERAÇÃO E ORIGEM
# ==========================================

def identificar_operacao(mensagem):

    resultado = re.search(
        r"\b(INSERT|UPDATE|DELETE|SELECT)\b",
        mensagem,
        re.IGNORECASE
    )

    if resultado:

        operacao = resultado.group(1).upper()

        tabela = None

        padroes = [
            r"\bINSERT\s+INTO\s+[`\"]?([\w.]+)",
            r"\bUPDATE\s+[`\"]?([\w.]+)",
            r"\bDELETE\s+FROM\s+[`\"]?([\w.]+)",
            r"\bFROM\s+[`\"]?([\w.]+)"
        ]

        for padrao in padroes:
            encontrado = re.search(padrao, mensagem, re.IGNORECASE)

            if encontrado:
                tabela = encontrado.group(1).split(".")[-1]
                break

        return operacao, tabela or "Não identificada"

    funcao = re.search(
        r"Funcao:\s*([A-Za-z0-9_]+)",
        mensagem,
        re.IGNORECASE
    )

    if funcao:
        return "Requisição", funcao.group(1)

    if "JSON" in mensagem.upper() or "PACOTE" in mensagem.upper():
        return "Integração", "JSON"

    return "Evento", "Sistema"


# ==========================================
# IDENTIFICAR SITUAÇÃO
# ==========================================

def identificar_situacao(mensagem):

    texto = mensagem.upper()

    if any(x in texto for x in [
        "ERRO", "EXCEPTION", "FALHA", "FAILED",
        "TIMEOUT", "REJEITADO", "REJEITADA"
    ]):
        return "Erro"

    if any(x in texto for x in [
        "PENDENTE", "NAO ENVIADA", "NÃO ENVIADA"
    ]):
        return "Pendente"

    if any(x in texto for x in [
        "SUCESSO", "AUTORIZADO O USO",
        "ENVIOU SEFAZ", "RET 0", "STATUS 100"
    ]):
        return "Sucesso"

    return "Informativo"


# ==========================================
# EXTRAIR INFORMAÇÕES
# ==========================================

def extrair_informacoes(mensagem):

    cpf = CPF_RE.search(mensagem)
    cnpj = CNPJ_RE.search(mensagem)

    nome = re.search(
        r'["\']?(?:nome|name)["\']?\s*[:=]\s*["\']([^"\']+)',
        mensagem,
        re.IGNORECASE
    )

    return {
        "nome": nome.group(1).strip() if nome else "",
        "cpf": cpf.group(0) if cpf else "",
        "cnpj": cnpj.group(0) if cnpj else ""
    }


# ==========================================
# PROCESSAR REGISTRO
# ==========================================

def processar_registro(registro, arquivo):

    mensagem = registro["mensagem"]

    operacao, origem = identificar_operacao(mensagem)
    informacoes = extrair_informacoes(mensagem)

    return {
        "data": registro["data"],
        "horario": registro["horario"],
        "categoria": identificar_categoria(mensagem),
        "operacao": operacao,
        "origem": origem,
        "detalhes": mensagem,
        "situacao": identificar_situacao(mensagem),
        "arquivo": arquivo,
        "nome": informacoes["nome"],
        "cpf": informacoes["cpf"],
        "cnpj": informacoes["cnpj"]
    }


# ==========================================
# PÁGINA INICIAL
# ==========================================

@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")


# ==========================================
# ANALISAR ARQUIVOS
# ==========================================

@app.post("/api/analisar-log")
async def analisar_log(
    arquivos: list[UploadFile] = File(...)
):

    if not arquivos:
        raise HTTPException(
            status_code=400,
            detail="Envie pelo menos um arquivo."
        )

    if len(arquivos) > MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"O limite é de {MAX_FILES} arquivos."
        )

    todos_registros = []
    quantidade_arquivos = 0

    for arquivo in arquivos:

        nome_arquivo = Path(
            arquivo.filename or "arquivo.txt"
        ).name

        if not nome_arquivo.lower().endswith((".txt", ".log")):
            raise HTTPException(
                status_code=400,
                detail=f"Formato não permitido: {nome_arquivo}"
            )

        conteudo_bytes = await arquivo.read()

        if len(conteudo_bytes) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"O arquivo {nome_arquivo} ultrapassa 10 MB."
            )

        try:
            conteudo = conteudo_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            conteudo = conteudo_bytes.decode(
                "latin-1",
                errors="replace"
            )

        registros = separar_registros(conteudo)

        for registro in registros:
            resultado = processar_registro(
                registro,
                nome_arquivo
            )

            todos_registros.append(resultado)

        quantidade_arquivos += 1

    return {
        "quantidadeArquivos": quantidade_arquivos,
        "quantidadeRegistros": len(todos_registros),
        "registros": todos_registros
    }


# ==========================================
# EXECUÇÃO
# ==========================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )
