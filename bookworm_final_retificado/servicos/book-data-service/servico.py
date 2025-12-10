from flask import Flask, Response, request
from pymemcache.client import base
import json
import time # Importar time

VERSAO = "1.0.4" # Versão corrigida

INFO = {
    "versao": VERSAO,
    "autor": "André Victor",
    "email": "202011190027@ifba.edu.br",
    "descricao": "Book Data Service - Armazena e gerencia dados de livros."
}

# Memcached configuration
BANCO = "banco_books"
PORTA_BANCO = 11211
BOOKS_KEY = "books"

servico = Flask("book-data-service")

ALIVE = "sim"

def json_serializer(key, value):
    if isinstance(value, str):
        return value.encode('utf-8'), 1
    return json.dumps(value).encode('utf-8'), 2

def json_deserializer(key, value, flags):
    if flags == 1:
        return value.decode('utf-8')
    if flags == 2:
        return json.loads(value.decode('utf-8'))
    raise Exception("Unknown serialization format")

def get_memcached_client():
    # Aumentar o timeout de conexão para 1 segundo para ser mais tolerante
    return base.Client((BANCO, PORTA_BANCO), serializer=json_serializer, deserializer=json_deserializer, connect_timeout=1.0, timeout=1.0)

def get_all_books(client):
    books = client.get(BOOKS_KEY)
    if books is None:
        books = []
    return books

# Função para checar a conexão com o Memcached
def check_memcached_connection():
    max_retries = 15 # Aumentar o número de tentativas
    for i in range(max_retries):
        try:
            client = get_memcached_client()
            # Tenta setar um valor para confirmar a escrita
            client.set("check", "ok")
            if client.get("check") == "ok":
                client.close()
                print("Conexão com Memcached estabelecida com sucesso.")
                return True
            client.close()
        except Exception as e:
            print(f"Tentativa {i+1}/{max_retries}: Falha na conexão com Memcached ({BANCO}). Aguardando 2 segundos... Erro: {e}")
            time.sleep(2)
    print("ERRO FATAL: Não foi possível conectar ao Memcached. Encerrando o serviço.")
    return False

@servico.get("/")
def get_info():
    return Response(json.dumps(INFO), status=200, mimetype="application/json")

@servico.get("/alive")
def is_alive():
    return Response(ALIVE, status=200, mimetype="text/plain")

@servico.get("/books")
def list_books():
    try:
        client = get_memcached_client()
        books = get_all_books(client)
        
        # Popula com dados fictícios se estiver vazio (para o primeiro run)
        if not books:
            books = [
                {"titulo": "1984", "autor": "George Orwell", "genero": "ficcao"},
                {"titulo": "Admirável Mundo Novo", "autor": "Aldous Huxley", "genero": "ficcao"},
                {"titulo": "Orgulho e Preconceito", "autor": "Jane Austen", "genero": "romance"},
                {"titulo": "O Código Da Vinci", "autor": "Dan Brown", "genero": "misterio"},
                {"titulo": "O Iluminado", "autor": "Stephen King", "genero": "misterio"}
            ]
            client.set(BOOKS_KEY, books)

        client.close()
        return Response(json.dumps(books), status=200, mimetype="application/json")
    except Exception as e:
        print(f"Erro ao listar livros: {str(e)}")
        return Response(json.dumps({"erro": "Erro interno ao acessar o banco"}), status=500, mimetype="application/json")

@servico.post("/books")
def add_book():
    new_book = request.get_json()
    if not new_book or "titulo" not in new_book or "autor" not in new_book or "genero" not in new_book:
        return Response(json.dumps({"erro": "Dados do livro incompletos"}), status=400, mimetype="application/json")

    try:
        client = get_memcached_client()
        books = get_all_books(client)
        books.append(new_book)
        client.set(BOOKS_KEY, books)
        client.close()
        return Response(json.dumps({"mensagem": "Livro adicionado com sucesso"}), status=201, mimetype="application/json")
    except Exception as e:
        print(f"Erro ao adicionar livro: {str(e)}")
        return Response(json.dumps({"erro": "Erro interno ao acessar o banco"}), status=500, mimetype="application/json")

if __name__ == "__main__":
    if check_memcached_connection():
        servico.run(host="0.0.0.0", port=7001, debug=True)
