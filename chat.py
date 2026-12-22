from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from rag import answer, llm


class ChatState(MessagesState):  # MessagesState already holds "messages"
    question: str
    references: list


def rewrite(state: ChatState):
    latest = state["messages"][-1].text
    history = state["messages"][-7:-1]  # up to 6 earlier messages
    if not history:
        return {"question": latest}
    transcript = "\n".join(f"{m.type}: {m.text}" for m in history)
    prompt = (
        "Rewrite the last question so it makes sense on its own. "
        "Write abbreviations in full if the conversation shows what they mean. "
        "Return only the question.\n\n"
        f"Conversation:\n{transcript}\n\nLast question: {latest}"
    )
    return {"question": llm.invoke(prompt).text}


def respond(state: ChatState):
    result = answer(str(state["question"]))
    return {
        "messages": [("ai", result["answer"])],
        "references": result["references"],
    }


builder = StateGraph(ChatState)
builder.add_node("rewrite", rewrite)
builder.add_node("respond", respond)
builder.add_edge(START, "rewrite")
builder.add_edge("rewrite", "respond")
builder.add_edge("respond", END)
graph = builder.compile(checkpointer=InMemorySaver())


def chat(question, session_id):
    config = {"configurable": {"thread_id": session_id}}
    state = graph.invoke({"messages": [("human", question)]}, config)
    return {
        "understood_as": state["question"],
        "answer": state["messages"][-1].text,
        "references": state["references"],
    }
