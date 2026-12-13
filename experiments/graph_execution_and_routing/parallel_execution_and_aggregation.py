from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, TypedDict, NotRequired, Annotated
from langgraph.graph import StateGraph, START, END
import operator

# define pydantic for external input fields
class IncidentInput(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True)

    incident_id: str = Field(min_length=1)
    description: str = Field(min_length=1)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    component_hint: list[str] = Field(min_length=1)

# define input schema
class InputState(TypedDict):
    incident_id: str
    description: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    component_hint: list[str]

#define overall schema
class OverallState(InputState):
    is_valid: NotRequired[bool]
    validation_errors: NotRequired[list[str]]
    affected_component: NotRequired[list[str]]
    investigation_findings: Annotated[NotRequired[list[str]], operator.add]
    status: NotRequired[str]
    consolidated_summary: NotRequired[str]

#define output schema
class OutputState(TypedDict):
    incident_id: str
    status: str
    consolidated_summary: str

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
    affected_component=[]
    for components in state["component_hint"]:
        component = components.lower()
        if component in ["gateway", "api gateway"]:
            affected_component.append("gateway")
        elif component in ["backend", "backend service"]:
            affected_component.append("backend")
        elif component in ["deployment", "deployment service"]:
            affected_component.append("deployment")
        else:
            affected_component.append("unknown")

    return {
        "affected_component": affected_component
    }

#node 3 : Produce Gateway investigation findings
def investigate_gateway(state : OverallState) -> dict:
    findings = ["Gateway returned HTTP 504 errors."]

    return {
        "investigation_findings": findings
    }

#node 4 : Produce Backend investigation findings
def investigate_backend(state : OverallState) -> dict:
    findings = ["Backend service health check indicates service is healthy."]

    return {
        "investigation_findings": findings
    }
#node 5 : Produce deployment investigation findings
def investigate_deployment(state : OverallState) -> dict:
    findings = ["Latest deployment completed successfully."]

    return {
        "investigation_findings": findings
    }

#node 6 : Record rejection reason and produce a caller-facing summary
def reject_incident(state : OverallState) -> dict:
    reason = ", ".join(state["validation_errors"])

    return {
        "status": "REJECTED",
        "consolidated_summary": f"Incident {state['incident_id']} rejected: {reason}"
    }

#node 7 : reject unsupported componenet
def reject_unsupported_component(state: OverallState) -> dict:
    return {
        "status": "REJECTED",
        "consolidated_summary": (
            f"Incident {state['incident_id']} rejected: "
            f"Unsupported or incomplete component selection: "
            f"{state['component_hint']}"
        )
    }

#node 8 : consolidate findings
def consolidate_findings(state: OverallState) -> dict:
    findings = state.get("investigation_findings", [])
    consolidated_finding = ", ".join(findings)

    return {
        "status": "INVESTIGATED",
        "consolidated_summary": consolidated_finding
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
def route_component(state : OverallState)-> str | list[str]:
    component_list=state["affected_component"]
    
    # Reject the entire incident if any component is unsupported
    required_components = {"gateway", "backend", "deployment"}

    if "unknown" in component_list:
        return "reject_unsupported_component"

    if set(component_list) != required_components:
        return "reject_unsupported_component"

    # Schedule all three investigation nodes
    return [
        "investigate_gateway",
        "investigate_backend",
        "investigate_deployment"
    ]
    

    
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
graph_builder.add_node("consolidate_findings", consolidate_findings)
graph_builder.add_node("reject_incident", reject_incident)
graph_builder.add_node("reject_unsupported_component", reject_unsupported_component)

# add edges to graph
graph_builder.add_edge(START, "validate_incident")
graph_builder.add_conditional_edges("validate_incident",route_validation)
graph_builder.add_edge("reject_incident", END)
graph_builder.add_conditional_edges("classify_incident",route_component)
#parallel node execution
graph_builder.add_edge(["investigate_gateway", "investigate_backend","investigate_deployment"], "consolidate_findings")
graph_builder.add_edge("consolidate_findings", END)
graph_builder.add_edge("reject_unsupported_component", END)

# compile the graph
graph=graph_builder.compile()

def main():
    #sample input payload
    input_payload = {
    "incident_id": "INC-1001",
    "description": "API requests are failing with HTTP 504 errors",
    "severity": "HIGH",
    "component_hint": ["gateway", "backend", "deployment"],
    }

    # pydantic validation
    validated_input = validate_pydantic(input_payload)

    print("Validated input:\n", validated_input)

    #invoke graph - 1st graph call
    response = graph.invoke(
         input=validated_input
    )

    print("Graph response:",response)


if __name__ == "__main__":
    main()