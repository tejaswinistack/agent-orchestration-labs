from langgraph.graph import StateGraph, START, END
from typing import TypedDict, NotRequired

# define typedict schema for Initial state of graph

class IncidentState(TypedDict):
    #mandatory fields
    incident_id : str
    api_name : str
    error_message : str

    #fields populated during graph execution
    normalized_api_name: NotRequired[str]
    normalized_request : NotRequired [str]
    gateway_logs : NotRequired [str]
    backend_health : NotRequired [str]
    investigation_result : NotRequired [str]
    recommended_action : NotRequired [str]

# define nodes

def normalize_incident(state : IncidentState)-> dict:
    normalized_incident_id = state["incident_id"].strip().lower()
    normalized_api_name = state["api_name"].strip().lower()
    normalized_error_message = state["error_message"].strip().lower()

    normalized_request = (
        f"Incident ID: {normalized_incident_id}; "
        f"API Name: {normalized_api_name}; "
        f"Error Message: {normalized_error_message}"
    )

    return {
        "normalized_api_name": normalized_api_name,
        "normalized_request": normalized_request
    }

def validate_incident(state : IncidentState) ->None:
    required_fields = [
        "incident_id",
        "api_name",
        "error_message"
    ]

    for field in required_fields:
        if not state[field].strip():
            raise ValueError(
                f"Mandatory field '{field}' cannot be empty"
            )


def collect_evidence(state : IncidentState) ->dict:
    logs=get_gateway_logs(state["incident_id"], state["normalized_api_name"])
    health=get_backend_health(state["normalized_api_name"])
    return{
        "gateway_logs" : logs,
        "backend_health" : health
    }

def investigate_incident(state : IncidentState) -> dict:
    gateway_logs = state["gateway_logs"].lower()
    backend_health = state["backend_health"].lower()

    if("timeout" in gateway_logs and "unhealthy" in backend_health):
        investigation="Gateway reports a timeout. Backend health is unhealthy"
    elif("timeout" in gateway_logs and "healthy" in backend_health):
        investigation="Gateway reports a timeout. Backend health is healthy. Further investigation required."
    else:
        investigation = "Insufficient details for investigation"

    return{
        "investigation_result":investigation
    }   

def generate_result(state : IncidentState)->dict:
    return{
        "recommended_action":f"{state["investigation_result"]}, take necessary action."
    }


def get_gateway_logs(incident_id:str, api_name:str)->str:
    return (
        f"HTTP 504: Upstream request timeout "
        f"for {api_name}, incident {incident_id}"
    )

def get_backend_health(api_name:str)->str:
    return f"API: {api_name}; Status: UNHEALTHY"

#define graph builder

builder=StateGraph(IncidentState)

#add nodes to builder
builder.add_node(normalize_incident)
builder.add_node(validate_incident)
builder.add_node(collect_evidence)
builder.add_node(investigate_incident)
builder.add_node(generate_result)

#define graph edges
builder.add_edge(start_key=START,end_key="normalize_incident")
builder.add_edge(start_key="normalize_incident",end_key="validate_incident")
builder.add_edge(start_key="validate_incident",end_key="collect_evidence")
builder.add_edge(start_key="collect_evidence",end_key="investigate_incident")
builder.add_edge(start_key="investigate_incident",end_key="generate_result")
builder.add_edge(start_key="generate_result",end_key=END)

#compile the builder
graph=builder.compile()
    
def main():
    #invoke the graph 
    result = graph.invoke(
        {
    "incident_id": "INC-101",
    "api_name": " Orders API ",
    "error_message": " Connection Timeout "
    }
    )

    print(result)

    #get graph representation
    graph_representation=graph.get_graph()
    mermaid_def=graph_representation.draw_mermaid()
    print(mermaid_def)


if __name__ == "__main__":
    main()

