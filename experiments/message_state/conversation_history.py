# dummy implementation to understand how converstation messages are stored using MessateState

from langgraph.graph import MessagesState, StateGraph, START, END
from langchain_core.messages import HumanMessage, AIMessage
from typing import Annotated
import operator

# define state with MessageState : Message state holds the langgraph provided conversation messages data structure 
#along with business state field
class AgentState(MessagesState):
    incident_id : str
    evidence : Annotated[list[str], operator.add]
    analysis : str
    investigation_status : str

# define user req to model node
def respond_to_user(state : AgentState):
    latest_message=state["messages"][-1]
    user_request=latest_message.content

    #assume you send this request to LLM and LLM responds with a message and tool call for 
    # gateway, backend, infra to get evidence and investigation status

    ai_response=AIMessage(
        content=f"I have received user request:{user_request}. Analysis in progress..."
    )

    return{
        "messages" : [ai_response]
    }

# define node processes
def collect_gateway_evidence(state : AgentState)->dict[str,list[str]]:
    return{
        "evidence" : ["HTTP 504 detected"]
    }

def collect_backend_evidence(state : AgentState)->dict[str,list[str]]:
    return{
        "evidence" : ["Backend health check failed"]
    }

def collect_infrastructure_evidence(state : AgentState)->dict[str,list[str]]:
    return{
        "evidence" : ["Connection pool exhausted"]
    }

def analyze_investigation_results(state : AgentState)->dict:
    consolidated_evidence = "; ".join(state["evidence"])

    return {
        "analysis" : f"Complete Analysis :{consolidated_evidence}"
    }

def investigation_results(state : AgentState)->dict:
    return{
        "investigation_status" : "COMPLETED"
    }

# ai response with investigation/resolution
def ai_resolution(state : AgentState)->dict:
    analysis= state["analysis"]
    investigation_stat=state["investigation_status"]

    ai_message= AIMessage(
        content=f"""Analysis completed. Please find below analysis and investigation status.\nEvidence:\n{analysis}\n\n
        Investigation Status:{investigation_stat}\n\nAI resolution: <<Dummy>> Take necessary action."""
    )

    return{
        "messages":[ai_message]
    }


#define graph builder
builder = StateGraph(AgentState)

# add nodes
builder.add_node("respond_to_user", respond_to_user)
builder.add_node("collect_gateway_evidence", collect_gateway_evidence)
builder.add_node("collect_backend_evidence",collect_backend_evidence)
builder.add_node("collect_infrastructure_evidence", collect_infrastructure_evidence)
builder.add_node("analyze_investigation_results", analyze_investigation_results)
builder.add_node("investigation_results", investigation_results)
builder.add_node("ai_resolution", ai_resolution)

#add edges
builder.add_edge(start_key=START, end_key="respond_to_user")
builder.add_edge(start_key="respond_to_user", end_key="collect_gateway_evidence")
builder.add_edge(start_key="respond_to_user", end_key="collect_backend_evidence")
builder.add_edge(start_key="respond_to_user", end_key="collect_infrastructure_evidence")
builder.add_edge(start_key=[
    "collect_gateway_evidence",
    "collect_backend_evidence",
    "collect_infrastructure_evidence"
], end_key="analyze_investigation_results")
builder.add_edge(start_key="analyze_investigation_results", end_key="investigation_results")
builder.add_edge(start_key="investigation_results", end_key="ai_resolution")
builder.add_edge(start_key="ai_resolution", end_key=END)

# compile the graph
graph = builder.compile()

def main():
    result=graph.invoke(
       {
    "messages": [
        HumanMessage(content="Investigate why the Orders API is failing.")
    ],
    "incident_id": "INC-101",
    "evidence": []
    }
    )

    print("Graph response:\n",result)
    print(result["messages"])

if __name__ == "__main__":
    main()