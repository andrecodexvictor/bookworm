import urllib.request, json, time
import urllib.error # Importar o módulo de erro

URL_BOOKS = "http://127.0.0.1:8001/"
URL_USERS = "http://127.0.0.1:8002/"
URL_RECS = "http://127.0.0.1:8003/"

BOOKS_IS_ALIVE = f"{URL_BOOKS}alive"
USERS_IS_ALIVE = f"{URL_USERS}alive"
RECS_IS_ALIVE = f"{URL_RECS}alive"

BOOKS_ENDPOINT = f"{URL_BOOKS}books"
USERS_ENDPOINT = f"{URL_USERS}users/1"
RECS_ENDPOINT = f"{URL_RECS}recommendations/1"


def acessar_get(url):
    try:
        # Aumentar o timeout para 10s para dar tempo do serviço inicializar
        with urllib.request.urlopen(url, timeout=10) as resposta:
            if resposta.code == 200:
                return True, resposta.read().decode("utf-8")
            return False, f"HTTP Error: {resposta.code}"
    except urllib.error.URLError as e:
        # URLError é comum quando o serviço não está acessível (conexão recusada)
        return False, f"Erro de Conexão: {e.reason}"
    except Exception as e:
        return False, f"Erro ao acessar {url}: {str(e)}"

def acessar_post(url, data):
    try:
        data = json.dumps(data).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(req, timeout=10) as resposta:
            if resposta.code in [200, 201]:
                return True, resposta.read().decode("utf-8")
            return False, f"HTTP Error: {resposta.code}"
    except urllib.error.HTTPError as e:
        try:
            error_msg = e.read().decode("utf-8")
        except:
            error_msg = f"HTTP Error {e.code}: {e.reason}"
        return False, error_msg
    except urllib.error.URLError as e:
        return False, f"Erro de Conexão: {e.reason}"
    except Exception as e:
        return False, f"Erro ao acessar POST {url}: {str(e)}"

def is_alive(url_alive, service_name):
    sucesso, resposta = acessar_get(url_alive)
    if sucesso and resposta.strip() == "sim":
        return True
    
    # Imprime o erro de conexão apenas no loop de espera
    if "Erro de Conexão" in resposta:
        print(f"Serviço de {service_name} inacessível: {resposta}")
    
    return False

def setup_example_books():
    print("\n--- Verificando e Populando Livros de Exemplo ---")
    sucesso, resposta = acessar_get(BOOKS_ENDPOINT)
    if sucesso:
        print("Livros de exemplo verificados/populados via GET /books.")
    else:
        print(f"Falha ao acessar serviço de livros para setup: {resposta}")

def update_user_preferences():
    preferences = {
        "generos_favoritos": ["ficcao", "misterio"],
        "livros_lidos": ["1984"]
    }
    
    print("\n--- Atualizando preferências do Usuário 1 ---")
    sucesso, msg = acessar_post(USERS_ENDPOINT, preferences)
    if sucesso:
        print(f"Preferências para Usuário 1 (gêneros: {preferences['generos_favoritos']}) atualizadas.")
    else:
        print(f"Falha ao atualizar preferências do Usuário 1: {msg}")

def get_recommendations():
    print("\n--- Consultando Recomendações para Usuário 1 ---")
    sucesso, resposta = acessar_get(RECS_ENDPOINT)
    
    if sucesso:
        try:
            recs = json.loads(resposta)
            if recs:
                print(f"Recomendações encontradas ({len(recs)}):")
                for rec in recs:
                    print(f"  - {rec.get('titulo')} (Gênero: {rec.get('genero')})")
            else:
                print("Nenhuma recomendação encontrada.")
        except json.JSONDecodeError:
            print(f"Erro ao decodificar JSON: {resposta}")
    else:
        print(f"Falha ao obter recomendações: {resposta}")


if __name__ == "__main__":
    print("--- Verificando Serviços ---")
    
    # Loop de espera até que todos os serviços estejam ativos
    while not (is_alive(BOOKS_IS_ALIVE, "Books") and is_alive(USERS_IS_ALIVE, "Users") and is_alive(RECS_IS_ALIVE, "Recommendations")):
        print("Aguardando todos os serviços estarem ativos...")
        time.sleep(2)
        
    print("Todos os serviços estão ativos.")

    # Setup inicial
    setup_example_books()
    update_user_preferences()

    # Loop de consulta
    print("\n--- Iniciando loop de consulta de recomendações (a cada 5s) ---")
    while True:
        get_recommendations()
        time.sleep(5)
