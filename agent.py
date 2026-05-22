from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage
from surrealdb import BlockingWsSurrealConnection
import operator
import redis
import json
import asyncio

# 1. Conexões
cache = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)
llm = ChatOllama(model="gemma3:1b")

# 2. Estado
class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    sessao_id: str
    problema: str
    categoria: str
    solucao: str
    resolvido: bool

# 3. Salva sessão no cache
def salvar_sessao(sessao_id: str, state: dict):
    cache.setex(f"sessao:{sessao_id}", 3600, json.dumps({
        "problema": state.get("problema", ""),
        "categoria": state.get("categoria", ""),
        "solucao": state.get("solucao", "")
    }))

# 4. Salva no SurrealDB
def salvar_historico(state: dict):
    db = BlockingWsSurrealConnection("ws://localhost:8000")
    db.new_session()
    db.signin({"username": "root", "password": "root"})
    db.use("suporte", "tickets")
    db.create("ticket", {
        "sessao_id": state["sessao_id"],
        "problema": state["problema"],
        "categoria": state["categoria"],
        "solucao": state["solucao"],
        "resolvido": state["resolvido"]
    })
    db.close()

# 5. Nós do grafo
def classificar(state: AgentState) -> AgentState:
    print("🔍 Classificando problema...")
    
    # Verifica cache
    cached = cache.get(f"categoria:{state['problema'][:50]}")
    if cached:
        print(f"⚡ Cache hit! Categoria: {cached}")
        return {"categoria": cached}
    
    prompt = f"""Classifique o problema em uma dessas categorias:
    - HARDWARE
    - SOFTWARE
    - REDE
    - OUTRO
    
    Problema: {state['problema']}
    Responda APENAS com a categoria."""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    categoria = response.content.strip().upper()
    
    for cat in ["HARDWARE", "SOFTWARE", "REDE"]:
        if cat in categoria:
            categoria = cat
            break
    else:
        categoria = "OUTRO"
    
    # Salva no cache por 1 hora
    cache.setex(f"categoria:{state['problema'][:50]}", 3600, categoria)
    print(f"📂 Categoria: {categoria}")
    return {"categoria": categoria}

def buscar_solucao(state: AgentState) -> AgentState:
    print(f"💡 Buscando solução para {state['categoria']}...")
    prompt = f"""Você é um agente de suporte técnico.
    Categoria: {state['categoria']}
    Problema: {state['problema']}
    Forneça uma solução prática e objetiva em português."""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    salvar_sessao(state["sessao_id"], {**state, "solucao": response.content})
    print("✅ Solução encontrada!")
    return {"solucao": response.content, "resolvido": True}

def responder(state: AgentState) -> AgentState:
    print(f"\n🤖 Agente: {state['solucao']}")
    salvar_historico(state)
    print("\n💾 Ticket salvo no SurrealDB!")
    return state

# 6. Grafo
workflow = StateGraph(AgentState)
workflow.add_node("classificar", classificar)
workflow.add_node("buscar_solucao", buscar_solucao)
workflow.add_node("responder", responder)
workflow.set_entry_point("classificar")
workflow.add_edge("classificar", "buscar_solucao")
workflow.add_edge("buscar_solucao", "responder")
workflow.add_edge("responder", END)
agent = workflow.compile()

# 7. Loop interativo
if __name__ == "__main__":
    import uuid
    sessao_id = str(uuid.uuid4())[:8]
    print(f"🎫 Sessão: {sessao_id}\n")

    while True:
        problema = input("👤 Você: ").strip()
        if problema.lower() == "sair":
            break
        if not problema:
            continue

        agent.invoke({
            "messages": [],
            "sessao_id": sessao_id,
            "problema": problema,
            "categoria": "",
            "solucao": "",
            "resolvido": False
        })
        print()