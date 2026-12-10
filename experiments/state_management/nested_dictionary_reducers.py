# below implementation does only one level merging of dictionary


from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated



# define custom nested reducer for dictionary
def nested_merge_dicts(original_dict : dict[str, str], incoming_dict : dict[str, str])->dict[str, str]:
    merged = original_dict.copy()
    for key, value in incoming_dict.items():
        if key in merged.keys() and isinstance(value, dict) and isinstance(merged[key], dict):
            merged[key]={**merged[key], **value}
        else:
             merged[key] = value
    return merged

# define state
class IncidentState(TypedDict):
    incident_id : str
    evidence : Annotated[dict[str, str],nested_merge_dicts]

# define node processes
def collect_gateway_evidence(state : IncidentState)->dict[str,dict[str,str]]:
    return{
        "evidence" : {
        "gateway": {
            "status": "DEGRADED",
            "response_code": 504
        }
    }
    }

def collect_backend_evidence(state : IncidentState)->dict[str,dict[str,str]]:
    return{
        "evidence" : {
        "gateway": {
            "status": "HEALTHY",
            "response_time_ms": 120
        },
        "backend": {
            "status": "HEALTHY"
        }
    }
    }


#define graph builder
builder = StateGraph(IncidentState)

# add nodes
builder.add_node("collect_gateway_evidence", collect_gateway_evidence)
builder.add_node("collect_backend_evidence",collect_backend_evidence)

#add edges
builder.add_edge(start_key=START, end_key="collect_gateway_evidence")
builder.add_edge(start_key="collect_gateway_evidence", end_key="collect_backend_evidence")
builder.add_edge(start_key="collect_backend_evidence", end_key=END)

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