import re
from datetime import timedelta
from temporalio import workflow
from activity_registry import ACTIVITY_REGISTRY

# Helper method to resolve the runtime values so that each nodes output can be used as input by the subsequent nodes
def resolve_runtime_value(value, context):
    """
    Receives the unresolved data as value argument - > ${trigger.data.orderId}, ${node1.totalAmount}
    context is the combination of (nodes_output + trigger). It provides context so that output of the current node can be used as input for the subsequent nodes
    """
    
    # if the unresolved data is of type string eg. "${trigger.data.orderId}" being the resolve operation  
    if isinstance(value, str):
        pattern = re.compile(r"\${([a-zA-Z0-9_.]+)}")
        match = pattern.fullmatch(value)
        if match:
            # Full match - return the actual value  
            path = match.group(1)
            parts = path.split(".")
            
            # Navigate through the nested structure
            result = context
            for part in parts:
                if isinstance(result, dict) and part in result:
                    result = result[part]
                else:
                    raise ValueError(f"Missing value for {path}")
            return result
        else:
            def replacer(m):
                path = m.group(1)
                parts = path.split(".")
                result = context
                for part in parts:
                    if isinstance(result, dict) and part in result:
                        result = result[part]
                    else:
                        raise ValueError(f"Missing value for {path}")
                return str(result)
            return pattern.sub(replacer, value)
        
    # payload can contain list and dictionary therefore we are have to resolve them using recursion 
    # such that each item in inside the list or dictionary is also resolved and correct values are provided in each node
    elif isinstance(value, list):
        return [resolve_runtime_value(v, context) for v in value]
    elif isinstance(value, dict):
        return {k: resolve_runtime_value(v, context) for k, v in value.items()}
    else:
        return value

# Helper method to define the node["type"] as activity and resolve_inputs as the arguments of each of the activity
def dict_to_args(node_type: str, resolved_inputs: dict):
    arg_order = {
        "validate_order": ["orderId", "items"],
        "calculate_shipping": ["orderId", "totalAmount", "destination"],
        "send_email": ["to", "subject", "body"],
    }
    return tuple(resolved_inputs[key] for key in arg_order[node_type])


@workflow.defn
class OrderProcessingWorkflow:
    @workflow.run
    async def run(self, payload: dict):
        nodes = payload.get("nodes", [])
        connections = payload.get("connections", [])

        # Build dependencies map as DAG implementation to establish relationship between nodes 
        # such that dependent nodes are executed only after the execution of Dependency node
        # for example:
        # A: [] -> Dependency
        # B: [A]-> Dependent, B must only be executed after the execution of A 
        dependencies = {node["id"]: [] for node in nodes}
        for conn in connections:
            dependencies[conn["to"]].append(conn["from"])

        nodes_output = {}  # Stores the output of each node for central memory of outputs

        executed_nodes = set()
        while len(executed_nodes) < len(nodes):
            for node in nodes:
                node_id = node["id"]
                if node_id in executed_nodes:
                    continue

                # Check if all dependencies are executed
                if all(dep in executed_nodes for dep in dependencies[node_id]):
                    # Store the resolved data as input for the next node after each activity's execution 
                    resolved_inputs = {}
                    for key, value in node.get("data", {}).items():
                        # Actual resolution of the runtime values so that one activity's output can be used as another activity's input
                        resolved_inputs[key] = resolve_runtime_value(
                            value, {**nodes_output, "trigger": payload.get("trigger", {})}
                        )

                    # Mapping the node_type and arguments for each of the activity so that an activity will be executed with their appropriate list of arguments
                    args = dict_to_args(node["type"], resolved_inputs)

                    # Executes activity and provides the output to be stored in the central memory i.e. nodes_output
                    output = await workflow.execute_activity(
                        ACTIVITY_REGISTRY[node["type"]],
                        args=args,
                        schedule_to_close_timeout=timedelta(seconds=30)
                    )

                    # Store output so that it can be provided as context when resolving values for next node
                    nodes_output[node_id] = output
                    executed_nodes.add(node_id)

        return nodes_output
