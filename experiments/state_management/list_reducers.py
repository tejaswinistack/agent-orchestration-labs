from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
import operator

# define stats
class IncidentState(TypedDict):
    incident_id : str
    evidence : Annotated[list[str],operator.add]

# define node processes
def collect_gateway_evidence(state : IncidentState)->dict[str,list[str]]:
    return{
        "evidence" : ["HTTP 504 detected"]
    }

def collect_backend_evidence(state : IncidentState)->dict[str,list[str]]:
    return{
        "evidence" : ["Backend health check failed"]
    }

def collect_infrastructure_evidence(state : IncidentState)->dict[str,list[str]]:
    return{
        "evidence" : ["Connection pool exhausted"]
    }

#define graph builder
builder = StateGraph(IncidentState)

# add nodes
builder.add_node("collect_gateway_evidence", collect_gateway_evidence)
builder.add_node("collect_backend_evidence",collect_backend_evidence)
builder.add_node("collect_infrastructure_evidence", collect_infrastructure_evidence)

#add edges
builder.add_edge(start_key=START, end_key="collect_gateway_evidence")
builder.add_edge(start_key="collect_gateway_evidence", end_key="collect_backend_evidence")
builder.add_edge(start_key="collect_backend_evidence", end_key="collect_infrastructure_evidence")
builder.add_edge(start_key="collect_infrastructure_evidence", end_key=END)

# compile the graph
graph = builder.compile()

def main():
    result=graph.invoke(
        {
    "incident_id": "INC-101",
    "evidence": []
    }
    )

    print("Graph response:\n",result)

if __name__ == "__main__":
    main()