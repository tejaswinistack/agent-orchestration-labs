from langgraph.graph import StateGraph, START, END
from typing import TypedDict

class IncidentState(TypedDict):
    incident_id : str
    api_name : str
    status : str
    retry_count : int

# define node processing logic

def normalize_incident(state : IncidentState)->dict:
    normalized_api_name = state["api_name"].strip().upper()

    return {
        "api_name" : normalized_api_name
    }

def start_investigation(state : IncidentState) ->dict:
    return{
        "status" : "INVESTIGATING"
    }

#test empty update
def temp_null_update(state : IncidentState):
    return{
       
    }

def record_retry(state : IncidentState) ->dict:
    retries=state["retry_count"] + 1
    return{
        "retry_count" : retries
    }

#define graph

builder = StateGraph(IncidentState)

# add nodes to graph
builder.add_node(normalize_incident)
builder.add_node(start_investigation)
#builder.add_node(temp_null_update)
builder.add_node(record_retry)

#define edges of graph
builder.add_edge(start_key=START, end_key="normalize_incident")
builder.add_edge(start_key="normalize_incident", end_key="start_investigation")
#builder.add_edge(start_key="start_investigation", end_key="temp_null_update")
#builder.add_edge(start_key="temp_null_update", end_key="record_retry")
builder.add_edge(start_key="start_investigation", end_key="record_retry")
builder.add_edge(start_key="record_retry", end_key=END)

#compile builder
graph = builder.compile()

def main():
    #invoke graph
    response=graph.invoke(
        {
    "incident_id": "INC-101",
    "api_name": "orders-api",
    "status": "RECEIVED",
    "retry_count": 0
    }
    )

    print("Graph Response:",response)


if __name__ == "__main__":
    main()
