# this implementation covers pydantic, input/output schema and runtime context concepts

from pydantic import BaseModel, ConfigDict, ValidationError, Field
from typing import Literal
from typing import TypedDict, NotRequired
from dataclasses import dataclass
from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime

class IncidentInput(BaseModel):
    model_config = ConfigDict(
        extra = "forbid",                # validates that no extra fields apart from the defined are received in the input
        str_strip_whitespace=True       #strips whitespace from input values | normalization taken care off
    )
    incident_id : str = Field(min_length=1)
    service_name : str = Field(min_length=1)
    severity : Literal["LOW","MEDIUM","HIGH", "CRITICAL"]
    error_code : str = Field(min_length=1)
    description : str | None = None

# define input schema : hold only the fields which are to be input to graph
class InputState(TypedDict):
    incident_id: str
    service_name: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    error_code: str
    description: str | None

# define overall schema : hold all the fields which are required throughout the graph, extending inputstate to include input fields
class OverallState(InputState):
    gateway_logs: NotRequired[str]
    backend_health: NotRequired[str]
    investigation_status: NotRequired[str]
    diagnosis: NotRequired[str]

# define output schema : hold only the fields which are to be output to caller
class OutputState(TypedDict):
    incident_id: str
    investigation_status: str
    diagnosis: str

#define runtime context class : hold non-business config items

@dataclass(frozen=True)
class RunContext:
    environment: str
    llm: object
    api_client: object

#define graph node
def collect_input(state: InputState):
    print(f"Starting investigation for {state['incident_id']}")

    return {
        "investigation_status": "IN_PROGRESS"
    }

# add runtime config only to node where you need it
def investigate(state: OverallState, runtime: Runtime[RunContext]):

    print("Environment:", runtime.context.environment)
    print("LLM configured:", runtime.context.llm)
    print("API client configured:", runtime.context.api_client)

    return {
        "investigation_status": "COMPLETED",
        "diagnosis": f"Investigation executed in {runtime.context.environment}"
    }

def respond_to_caller(state: OverallState):

    return {
        "incident_id": state["incident_id"],
        "investigation_status": state["investigation_status"],
        "diagnosis": state["diagnosis"]
    }

#define stategraph
graph_builder= StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState,
    context_schema=RunContext)


#add nodes
graph_builder.add_node("collect_input", collect_input)
graph_builder.add_node("investigate", investigate)
graph_builder.add_node("respond_to_caller", respond_to_caller)

#define edges
graph_builder.add_edge(start_key=START, end_key="collect_input")
graph_builder.add_edge(start_key="collect_input", end_key="investigate")
graph_builder.add_edge(start_key="investigate", end_key="respond_to_caller")
graph_builder.add_edge(start_key="respond_to_caller", end_key=END)


#compile the graph
graph = graph_builder.compile()

def main():

    # define sample input incident 
    input_payload = {
        "incident_id" : "INC-1024",
        "service_name" : "Payment API",
        "severity" : "HIGH",
        "error_code" : "HTTP_504"
    }

    # configure runtime context values
    runtime=RunContext(
        environment="DEV",
        llm="test_llm",
        api_client="test_client"
    )

    # validate the input against pydantic model
    try:
        incident = IncidentInput.model_validate(input_payload)
        # print incident dict from input pydantic
        print("Pydantic validated successfully",incident.model_dump())

    #invoke graph
        response= graph.invoke(
            input=incident.model_dump(),
            context=runtime
        )

        print("graph response:", response)

    except ValidationError as e:
        print("Pydantic validation failed with exception :", e)


if __name__ == "__main__":
    main()


















