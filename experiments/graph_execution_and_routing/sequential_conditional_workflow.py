from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, TypedDict, NotRequired
from langgraph.graph import StateGraph, START, END

# define pydantic for external input fields
class IncidentInput(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True)

    incident_id: str = Field(min_length=1)
    description: str = Field(min_length=1)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    component_hint: str = Field(min_length=1)

# define input schema
class InputState(TypedDict):
    incident_id: str
    description: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    component_hint: str

#define overall schema
class OverallState(InputState):
    is_valid: NotRequired[bool]
    validation_errors: NotRequired[list[str]]
    affected_component: NotRequired[str]
    investigation_findings: NotRequired[str]
    status: NotRequired[str]
    result_summary: NotRequired[str]

#define output schema
class OutputState(TypedDict):
    incident_id: str
    status: str
    result_summary: str

#define node functions

# node 1 : business level validation of incident input
def validate_incident(state : OverallState)-> dict:
    errors = []

    if len(state["description"]) < 10:
        errors.append("Incident description is too short")

    return {
        "is_valid": len(errors) == 0,
        "validation_errors": errors
    }

#node 2 : Normalise and classify the component
def classify_incident(state : OverallState) -> dict:
    component = state["component_hint"].lower()

    if component in ["gateway", "api gateway"]:
        affected_component = "gateway"
    elif component in ["backend", "backend service"]:
        affected_component = "backend"
    elif component in ["deployment", "deployment service"]:
        affected_component = "deployment"
    else:
        affected_component = "unknown"

    return {
        "affected_component": affected_component
    }

#node 3 : Produce Gateway investigation findings
def investigate_gateway(state : OverallState) -> dict:
    findings = "Gateway returned HTTP 504 errors."

    return {
        "investigation_findings": findings,
        "status": "INVESTIGATED",
        "result_summary": findings
    }

#node 4 : Produce Backend investigation findings
def investigate_backend(state : OverallState) -> dict:
    findings = "Backend service health check indicates service is healthy."

    return {
        "investigation_findings": findings,
        "status": "INVESTIGATED",
        "result_summary": findings
    }
#node 5 : Produce deployment investigation findings
def investigate_deployment(state : OverallState) -> dict:
    findings = "Latest deployment completed successfully."

    return {
        "investigation_findings": findings,
        "status": "INVESTIGATED",
        "result_summary": findings
    }

#node 6 : Record rejection reason and produce a caller-facing summary
def reject_incident(state : OverallState) -> dict:
    reason = ", ".join(state["validation_errors"])

    return {
        "status": "REJECTED",
        "result_summary": f"Incident {state['incident_id']} rejected: {reason}"
    }

#node 7 : reject unsupported componenet
def reject_unsupported_component(state: OverallState) -> dict:
    return {
        "status": "REJECTED",
        "result_summary": (
            f"Incident {state['incident_id']} rejected: "
            f"Unsupported component '{state['component_hint']}'"
        )
    }

# validate external input against the pydantic defined
def validate_pydantic(incident_input : dict)->dict:
    validated_input = IncidentInput.model_validate(incident_input)
    return validated_input.model_dump()

#define routing function for route validation
def route_validation(state : OverallState):
    if state["is_valid"]:
        return "classify_incident"
    else:
        return "reject_incident"

# define routing function for route_component
def route_component(state : OverallState)-> str:
    component=state["affected_component"]
    if component == "gateway":
        return "investigate_gateway"

    elif component == "backend":
        return "investigate_backend"

    elif component == "deployment":
        return "investigate_deployment"

    else:
        return "reject_unsupported_component"
    

    
# define graph builder
graph_builder = StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState)

#add nodes to graph
graph_builder.add_node("validate_incident", validate_incident)
graph_builder.add_node("classify_incident", classify_incident)
graph_builder.add_node("investigate_gateway", investigate_gateway)
graph_builder.add_node("investigate_backend", investigate_backend)
graph_builder.add_node("investigate_deployment", investigate_deployment)
graph_builder.add_node("reject_incident", reject_incident)
graph_builder.add_node("reject_unsupported_component", reject_unsupported_component)

# add edges to graph
graph_builder.add_edge(START, "validate_incident")
graph_builder.add_conditional_edges("validate_incident",route_validation)
graph_builder.add_edge("reject_incident", END)
graph_builder.add_conditional_edges("classify_incident",route_component)
#sequential single node execution
graph_builder.add_edge("investigate_gateway", END)
graph_builder.add_edge("investigate_backend", END)
graph_builder.add_edge("investigate_deployment", END)
graph_builder.add_edge("reject_unsupported_component", END)

# compile the graph
graph=graph_builder.compile()

def main():
    #sample input payload
    input_payload = {
    "incident_id": "INC-1001",
    "description": "API requests are failing with HTTP 504 errors",
    "severity": "HIGH",
    "component_hint": "deployment",
    }

    # pydantic validation
    validated_input = validate_pydantic(input_payload)

    print("Validated input:\n", validated_input)

    #invoke graph - 1st graph call
    response = graph.invoke(
         input=validated_input
    )

    print("Graph response:",response)

    ##inspect execution - 2nd time graph invokaction just to see updates using stream
    for chunk in graph.stream(validated_input, stream_mode="updates"):
        print(chunk)

if __name__ == "__main__":
    main()