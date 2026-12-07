from langgraph.graph import StateGraph, START, END

from typing import TypedDict

# define the schema for graph state
class RequestState(TypedDict):
    raw_request : str
    normalized_request : str
    result : str

# define nodes

# Node 1 : to normalize the input request

def normalize_request(state : RequestState) -> dict:
    request=state["raw_request"]
    request=request.strip().lower()

    return {
        "normalized_request" : request
    }

# Node 2 : validate request
def validate_request(state : RequestState) -> None:
    normalize_request=state["normalized_request"]

    if not normalize_request:
        raise ValueError("Request is empty")


#Node 3 : generate result

def generate_result(state : RequestState):
    result = state["normalized_request"]
    if result:
        return{
            "result" : result
        }

# create State graph

builder = StateGraph(RequestState)

# register nodes

builder.add_node("normalize",normalize_request)
builder.add_node("validate",validate_request)
builder.add_node("generate_result",generate_result)

# create edges

builder.add_edge(start_key=START, end_key="normalize")
builder.add_edge(start_key="normalize", end_key="validate")
builder.add_edge(start_key="validate", end_key="generate_result")
builder.add_edge(start_key="generate_result", end_key=END)

#compile the graph

graph=builder.compile()


def main():
    # invoke the graph

    result = graph.invoke(
        {
            "raw_request" : "  Order creation API failed.    "
        }
    )

    print("Graph result:", result)

if __name__ == "__main__":
    main()


