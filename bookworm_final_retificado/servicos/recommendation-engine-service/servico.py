from flask import Flask, Response, request
import json
import urllib.request
import time
from pymemcache.client import base

VERSAO = "1.0.4" # Versão corrigida

INFO = {
    "versao": VERSAO,
    "autor": "André Victor",
    "email": "202011190027@ifba.edu.br",
    "descricao": "Recommendation Engine Service - Gera recomendações de livros."
}

# Memcached configuration for caching recommendations
BANCO = "banco_recs"
PORTA_BANCO = 11211
RECS_KEY_PREFIX = "recs_"

servico = Flask("recommendation-engine-service")

ALIVE = "sim"

# Service URLs (using service names from docker-compose)
BOOKS_SERVICE_URL = "http://book-data-service:7001"
USERS_SERVICE_URL = "http://user-preference-service:7001"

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

# Função para checar a conexão com o Memcached
def check_memcached_connection():
    max_retries = 15 # Aumentar o número de tentativas
    for i in range(max_retries):
        try:
            client = get_memcached_client()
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

def fetch_data(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            data = response.read().decode("utf-8")
            if response.getcode() == 200:
                return json.loads(data), True
            return {"erro": f"HTTP Status {response.getcode()}"}, False
    except urllib.error.HTTPError as e:
        try:
            error_data = e.read().decode("utf-8")
            return json.loads(error_data), False
        except:
            return {"erro": f"HTTP Error {e.code}: {e.reason}"}, False
    except Exception as e:
        print(f"Erro ao acessar {url}: {str(e)}")
        return {"erro": f"Erro de conexão: {str(e)}"}, False

@servico.get("/")
def get_info():
    return Response(json.dumps(INFO), status=200, mimetype="application/json")

@servico.get("/alive")
def is_alive():
    return Response(ALIVE, status=200, mimetype="text/plain")

@servico.get("/recommendations/<int:user_id>")
def get_recommendations(user_id):
    cache_key = f"{RECS_KEY_PREFIX}{user_id}"
    
    # 1. Check cache
    try:
        client = get_memcached_client()
        cached_recs = client.get(cache_key)
        client.close()
        if cached_recs:
            print(f"Recomendações para user {user_id} encontradas no cache.")
            return Response(json.dumps(cached_recs), status=200, mimetype="application/json")
    except Exception as e:
        print(f"Erro ao acessar cache: {str(e)}")

    # 2. Fetch user preferences
    user_data, success = fetch_data(f"{USERS_SERVICE_URL}/users/{user_id}")
    if not success:
        error_msg = user_data.get("erro", "Erro desconhecido")
        status_code = 503
        if "HTTP Status" in error_msg:
            try:
                status_code = int(error_msg.split(" ")[2])
            except (ValueError, IndexError):
                pass
        return Response(json.dumps({"erro": f"Falha ao obter preferências do usuário: {error_msg}"}), status=status_code, mimetype="application/json")
    
    # 3. Fetch all books
    all_books, success = fetch_data(f"{BOOKS_SERVICE_URL}/books")
    if not success:
        error_msg = all_books.get("erro", "Erro desconhecido")
        status_code = 503
        if "HTTP Status" in error_msg:
            try:
                status_code = int(error_msg.split(" ")[2])
            except (ValueError, IndexError):
                pass
        return Response(json.dumps({"erro": f"Falha ao obter dados de livros: {error_msg}"}), status=status_code, mimetype="application/json")

    # 4. Simple Recommendation Logic: Filter by favorite genres and exclude read books
    favorite_genres = [g.lower() for g in user_data.get("generos_favoritos", [])]
    read_books = [b.lower() for b in user_data.get("livros_lidos", [])]
    
    recommended_books = []
    
    for book in all_books:
        book_genre_lower = str(book.get("genero", "")).lower()
        book_title_lower = str(book.get("titulo", "")).lower()
        
        if book_genre_lower in favorite_genres and book_title_lower not in read_books:
            recommended_books.append(book)
            if len(recommended_books) >= 3:
                break
    
    if not recommended_books:
        recommended_books = all_books[:3] 

    # 5. Cache the results for 60 seconds
    try:
        client = get_memcached_client()
        client.set(cache_key, recommended_books, expire=60)
        client.close()
        print(f"Recomendações para user {user_id} cacheadas.")
    except Exception as e:
        print(f"Erro ao salvar no cache: {str(e)}")

    return Response(json.dumps(recommended_books), status=200, mimetype="application/json")

if __name__ == "__main__":
    if check_memcached_connection():
        servico.run(host="0.0.0.0", port=7001, debug=True)
