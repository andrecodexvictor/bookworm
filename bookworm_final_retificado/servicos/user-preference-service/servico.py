from flask import Flask, Response, request
from pymemcache.client import base
import json
import time # Importar time

VERSAO = "1.0.4" # Versão corrigida

INFO = {
    "versao": VERSAO,
    "autor": "André Victor",
    "email": "202011190027@ifba.edu.br",
    "descricao": "User Preference Service - Gerencia preferências de usuário."
}

# Memcached configuration
BANCO = "banco_users"
PORTA_BANCO = 11211
USERS_KEY = "users_data"

servico = Flask("user-preference-service")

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

def get_all_users(client):
    users = client.get(USERS_KEY)
    if users is None:
        users = {}
    return users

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

@servico.get("/")
def get_info():
    return Response(json.dumps(INFO), status=200, mimetype="application/json")

@servico.get("/alive")
def is_alive():
    return Response(ALIVE, status=200, mimetype="text/plain")

@servico.get("/users/<int:user_id>")
def get_user_preferences(user_id):
    try:
        client = get_memcached_client()
        users = get_all_users(client)
        user_data = users.get(str(user_id), None)
        client.close()

        if user_data:
            return Response(json.dumps(user_data), status=200, mimetype="application/json")
        else:
            return Response(json.dumps({"erro": "Usuário não encontrado"}), status=404, mimetype="application/json")
    except Exception as e:
        print(f"Erro ao buscar preferências do usuário {user_id}: {str(e)}")
        return Response(json.dumps({"erro": "Erro interno ao acessar o banco"}), status=500, mimetype="application/json")

@servico.post("/users/<int:user_id>")
def update_user_preferences(user_id):
    new_preferences = request.get_json()
    
    if not new_preferences or "generos_favoritos" not in new_preferences or "livros_lidos" not in new_preferences:
        return Response(json.dumps({"erro": "Dados de preferência incompletos"}), status=400, mimetype="application/json")

    try:
        client = get_memcached_client()
        users = get_all_users(client)
        
        users[str(user_id)] = {
            "user_id": user_id,
            "generos_favoritos": new_preferences["generos_favoritos"],
            "livros_lidos": new_preferences["livros_lidos"]
        }
        
        success = client.set(USERS_KEY, users)
        client.close()

        if success:
            return Response(json.dumps({"mensagem": f"Preferências do usuário {user_id} atualizadas com sucesso"}), status=200, mimetype="application/json")
        else:
            return Response(json.dumps({"erro": "Falha ao salvar dados no Memcached"}), status=500, mimetype="application/json")
            
    except Exception as e:
        print(f"Erro ao atualizar preferências do usuário {user_id}: {str(e)}")
        return Response(json.dumps({"erro": "Erro interno ao acessar o banco"}), status=500, mimetype="application/json")

if __name__ == "__main__":
    if check_memcached_connection():
        servico.run(host="0.0.0.0", port=7001, debug=True)
