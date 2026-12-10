# this implementation does only shallow merging of dictionary and 
# doesnt take care of nested dictionary merging


from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated



# define custom reducer for dictionary
def merge_dicts(original_dict : dict[str, str], incoming_dict : dict[str, str])->dict[str, str]:
    return {
        **original_dict, **incoming_dict
    }

# define state
class IncidentState(TypedDict):
    incident_id : str
    evidence : Annotated[dict[str, str],merge_dicts]

# define node processes
def collect_gateway_evidence(state : IncidentState)->dict[str,dict[str,str]]:
    return{
        "evidence" : {
            "gateway":"HTTP 504 detected"
                      }
    }

def collect_backend_evidence(state : IncidentState)->dict[str,dict[str,str]]:
    return{
        "evidence" : {
            "backend" : "Backend health check failed"
        }
    }

def collect_infrastructure_evidence(state : IncidentState)->dict[str,dict[str,str]]:
    return{
        "evidence" : {
            "infrastructure" : "Connection pool exhausted"
            }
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
    "evidence": {
        "authentication": "FAILED"
    }
    }
    )

    print("Graph response:\n",result)

if __name__ == "__main__":
    main()