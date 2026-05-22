# Lab 4: IA Baseada em Agentes Reativos (LangGraph)

Agente de suporte técnico autônomo com grafos computacionais, cache ultrarrápido e persistência multi-modelo.

## Arquitetura
[Usuário] → [Grafo LangGraph] → [Valkey Cache] → [SurrealDB]
↓
classificar → buscar_solucao → responder

## Tecnologias
- **LangGraph** — orquestração do grafo computacional
- **Ollama (gemma3:1b)** — LLM local para classificação e geração de soluções
- **Valkey** — cache ultrarrápido para classificações (evita chamadas desnecessárias ao LLM)
- **SurrealDB** — banco multi-modelo para persistência dos tickets
- **Docker Compose** — orquestração dos serviços

## Como funciona

1. Usuário descreve o problema
2. Nó `classificar` — LLM categoriza em HARDWARE/SOFTWARE/REDE/OUTRO (com cache no Valkey)
3. Nó `buscar_solucao` — LLM gera solução baseada na categoria
4. Nó `responder` — exibe a solução e persiste o ticket no SurrealDB

## Como rodar

### 1. Sobe os serviços
```bash
docker compose up -d
```

### 2. Instala dependências
```bash
conda create -n lab-langgraph python=3.11 -y
conda activate lab-langgraph
pip install langgraph langchain-ollama langchain-core surrealdb redis
```

### 3. Roda o agente
```bash
python agent.py
```

## Estrutura
lab-langgraph/
├── docker-compose.yml   # Valkey + SurrealDB
└── agent.py             # Agente LangGraph