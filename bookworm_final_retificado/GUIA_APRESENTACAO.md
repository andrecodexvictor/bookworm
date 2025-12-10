# Guia de Apresentação do Projeto Bookworm

Este guia serve como roteiro para apresentar o projeto, destacando a arquitetura de microsserviços, a independência dos componentes e o funcionamento do código.

## 1. Introdução e Arquitetura

*   **Conceito**: Apresente o Bookworm como um sistema distribuído para recomendação de livros.
*   **Arquitetura**: Explique que o sistema não é monolítico. Ele é dividido em três serviços autônomos:
    1.  **Dados de Livros**: A "biblioteca" do sistema.
    2.  **Preferências do Usuário**: O "perfil" do leitor.
    3.  **Motor de Recomendação**: O "cérebro" que cruza as informações.
*   **Rede Intranet**: Destaque que todos conversam em uma rede privada (`intranet`) criada pelo Docker, simulando um ambiente de produção seguro onde os serviços não precisam estar expostos publicamente (apenas suas portas mapeadas para teste).

## 2. Independência dos Serviços (Ponto Chave)

Ao apresentar, enfatize como cada serviço é uma ilha:

*   **Banco de Dados Próprio**: Mostre no `docker-compose.yml` que cada serviço tem seu próprio Memcached (`banco_books`, `banco_users`, `banco_recs`).
    *   *Por que isso é bom?* Se o banco de usuários cair, o serviço de livros continua funcionando perfeitamente. Não há um "ponto único de falha" no nível de dados.
*   **Desacoplamento**: O Motor de Recomendação não acessa o banco de livros diretamente. Ele "pergunta" ao Serviço de Livros (via HTTP) quais livros existem. Isso permite mudar o banco de dados de um serviço sem quebrar os outros.

## 3. Explicação do Código (Passo a Passo)

### Docker Compose (`docker-compose.yml`)
*   Mostre a definição da rede `intranet` no final do arquivo.
*   Aponte como cada serviço está conectado a essa rede (`networks: - intranet`).
*   Mostre o `depends_on`, que garante que o banco de dados inicie antes do serviço.

### Serviços (`servico.py`)
Escolha um serviço (ex: `recommendation-engine-service`) para detalhar:

1.  **Conexão Resiliente**: Mostre a função `check_memcached_connection`. Explique que ela tenta conectar várias vezes antes de desistir. Isso é crucial em sistemas distribuídos onde serviços podem demorar tempos diferentes para iniciar.
2.  **Correção de Serialização**: (Opcional) Destaque que usamos um serializer customizado para o `pymemcache` (funções `json_serializer` e `json_deserializer`), garantindo que os objetos JSON sejam gravados corretamente em bytes.
3.  **Lógica de Recomendação**:
    *   O código busca preferências do usuário (Chamada HTTP para `user-preference-service`).
    *   Busca lista de livros (Chamada HTTP para `book-data-service`).
    *   Filtra localmente: `Gênero Favorito` + `Não Lido`.
4.  **Cache**: Mostre como o resultado é salvo no Memcached (`client.set`) por 60 segundos. Se o usuário pedir de novo, a resposta é instantânea e economiza processamento.

## 4. Demonstração Prática (Roteiro)

Abaixo estão os comandos exatos para usar durante a apresentação.

### Cenario 1: Inicialização Limpa

**Objetivo**: Mostrar o sistema subindo do zero.

**No Terminal 1 (Servidor):**
*(Windows/PowerShell)*
```powershell
docker-compose down  # Garante que não tem nada rodando
docker-compose up --build
```
*(Explicação)*: "Vejam que cada container sobe independentemente. O 'recommendation-engine' aguarda seus pares."

### Cenario 2: O Cliente Consumidor

**Objetivo**: Mostrar o sistema funcionando sob a ótica do usuário.

**No Terminal 2 (Cliente):**
*(Windows/PowerShell)*
```powershell
python bookworm-client.py
```
*(Explicação)*: "Este script simula um app mobile ou site acessando nossa API. Ele verifica a saúde dos serviços ('Alive?'), popula dados iniciais e pede recomendações a cada 5 segundos. Vejam as recomendações chegando!"

### Cenario 3: Resiliência (Caos)

**Objetivo**: Derrubar um serviço e ver o sistema sobreviver.

**No Terminal 3 (Admin):**
```powershell
docker stop book-data-service
```
*(Ação)*: Volte para a tela do Terminal 2 (Cliente).
*(Explicação)*: "Derrubei o catálogo de livros. O cliente vai receber um erro tratado (503 Service Unavailable), mas o script NÃO QUEBRA. O serviço de Usuários continua respondendo."

**Recuperação:**
```powershell
docker start book-data-service
```
*(Explicação)*: "Assim que o serviço volta, o sistema se cura sozinho e as recomendações voltam a aparecer."

## 5. Comandos Rápidos de Referência

| Ação | Windows (PowerShell) | Linux (Bash) |
| :--- | :--- | :--- |
| **Subir tudo** | `docker-compose up --build` | `docker-compose up --build` |
| **Subir (Background)** | `docker-compose up -d` | `docker-compose up -d` |
| **Ver Logs** | (Na tela do comando up) | `docker-compose logs -f` |
| **Parar tudo** | `docker-compose down` | `docker-compose down` |
| **Rodar Cliente** | `python bookworm-client.py` | `python3 bookworm-client.py` |

## 6. Conclusão

Finalize reforçando que esta arquitetura facilita:
*   **Escalabilidade**: Poderíamos ter 10 instâncias do serviço de recomendação para 1 de livros.
*   **Manutenção**: Equipes diferentes podem cuidar de serviços diferentes.
*   **Resiliência**: O sistema tenta sobreviver a falhas parciais.
