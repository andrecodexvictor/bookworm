# Bookworm - Sistema de Recomendação de Livros

Este projeto é um sistema de recomendação de livros baseado em microsserviços, utilizando Python, Flask, Memcached e Docker.

## Visão Geral

O sistema é composto por três serviços principais que se comunicam entre si para fornecer recomendações personalizadas aos usuários.

### Serviços

1.  **Book Data Service (`book-data-service`)**:
    *   **Responsabilidade**: Gerencia o catálogo de livros.
    *   **Porta**: 8001 (Host) / 7001 (Container)
    *   **Dependências**: Memcached (`banco_books`)
    *   **Endpoints**:
        *   `GET /books`: Lista todos os livros.
        *   `POST /books`: Adiciona um novo livro.

2.  **User Preference Service (`user-preference-service`)**:
    *   **Responsabilidade**: Gerencia as preferências dos usuários (gêneros favoritos, livros lidos).
    *   **Porta**: 8002 (Host) / 7001 (Container)
    *   **Dependências**: Memcached (`banco_users`)
    *   **Endpoints**:
        *   `GET /users/<id>`: Obtém preferências do usuário.
        *   `POST /users/<id>`: Atualiza preferências do usuário.

3.  **Recommendation Engine Service (`recommendation-engine-service`)**:
    *   **Responsabilidade**: Gera recomendações de livros baseadas nas preferências do usuário.
    *   **Porta**: 8003 (Host) / 7001 (Container)
    *   **Dependências**:
        *   `book-data-service`: Para obter a lista de livros disponíveis.
        *   `user-preference-service`: Para obter as preferências do usuário.
        *   Memcached (`banco_recs`): Para cachear recomendações.
    *   **Endpoints**:
        *   `GET /recommendations/<user_id>`: Retorna livros recomendados.

### Infraestrutura

*   **Rede**: Todos os serviços se comunicam através de uma rede interna Docker chamada `intranet`.
*   **Banco de Dados**: Cada serviço possui sua própria instância de Memcached para garantir isolamento e independência de dados.

## Como Executar

### Pré-requisitos
*   **Docker Desktop** (com Docker Compose instalado)
*   **Python 3** (para rodar o script cliente localmente)

### Executando em Windows (PowerShell)

**1. Iniciar os Serviços e Visualizar Logs em Tempo Real**
Abra o PowerShell e navegue até a pasta do projeto.

**Opção A: Rodar e ver logs (Terminal Preso)**
```powershell
docker-compose up --build
```

**Opção B: Rodar em background (Terminal Livre)**
```powershell
docker-compose up --build -d
```

**2. Verificar Containers Rodando (Em outro terminal)**
Para ver se tudo está de pé em segundo plano (se tiver rodado com `-d`) ou checar status:
```powershell
docker-compose ps
```

**3. Testar o Cliente (Usuário Simulado)**
Em uma nova janela do PowerShell, navegue até a pasta e execute:
```powershell
python bookworm-client.py
```
Isso iniciará um ciclo contínuo de verificação de serviços, atualização de dados e consulta de recomendações a cada 5 segundos.

---

### Executando em Linux (Bash)

**1. Iniciar os Serviços (Modo Detached)**
Recomenda-se rodar em background para liberar o terminal:
```bash
docker-compose up --build -d
```

**2. Acompanhar os Logs**
Para ver o que está acontecendo nos serviços:
```bash
# Ver logs de todos os serviços
docker-compose logs -f

# Ver logs de um serviço específico (ex: recomendação)
docker-compose logs -f recommendation-engine-service
```
> Pressione `CTRL+C` para sair da visualização de logs.

**3. Testar o Cliente**
```bash
python3 bookworm-client.py
```

## Independência e Falhas

Cada serviço foi desenhado para ser independente:
*   **Isolamento de Dados**: Cada serviço tem seu próprio banco de dados (Memcached).
*   **Comunicação via API**: A interação é via HTTP (REST).
*   **Resiliência**: Se o banco de "Livros" cair, o serviço de "Usuários" continua no ar. O sistema de recomendação tenta conectar e reporta erro se uma dependência falhar, sem "crashar" o processo principal.

## Rodando Individualmente

Para rodar ou reiniciar apenas um serviço específico (ex: `book-data-service`):

```bash
docker-compose up -d --no-deps --build book-data-service
```
Isso recria apenas o container alvo sem afetar o resto da malha.
