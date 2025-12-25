# Temporal Workflow Runtime Value Resolution

This document describes the working of a Temporal workflow that executes activities in a user-defined order with runtime value resolution.

---

## 1. Payload Received by the Workflow

The workflow receives a payload similar to the following structure:

```json
{
  "trigger": {
    "type": "webhook",
    "data": {
      "orderId": "ORD-1001",
      "customerEmail": "customer@example.com",
      "items": [
        {"name": "Laptop", "qty": 1, "price": 1200},
        {"name": "Mouse", "qty": 2, "price": 25}
      ]
    }
  },
  "nodes": [
    { "id": "node1", "type": "validate_order", "data": { "orderId": "${trigger.data.orderId}", "items": "${trigger.data.items}" } },
    { "id": "node2", "type": "calculate_shipping", "data": { "orderId": "${node1.orderId}", "totalAmount": "${node1.totalAmount}", "destination": "US" } },
    { "id": "node3", "type": "send_email", "data": { "to": "${trigger.data.customerEmail}", "subject": "Your order ${node1.orderId} confirmed", "body": "Total: ${node2.totalAmount}\nShipping: ${node2.shippingCost}" } }
  ],
  "connections": [
    { "from": "node1", "to": "node2" },
    { "from": "node2", "to": "node3" }
  ]
}
```

- `trigger` contains the initial event data that starts the workflow.
- `nodes` contains the activities to execute.
- `connections` define dependencies between nodes.

---

## 2. Nodes, Connections, Dependencies, and Executed Nodes

- **Nodes**: Each node has an `id`, `type`, and `data`. The `data` may contain placeholders that need to be resolved.
- **Connections**: Each connection defines a dependency: `from` -> `to`.
- **Dependencies**: A mapping `{ node_id: [dependent_node_ids] }` constructed from connections.
- **Executed Nodes**: A set of node IDs that have already been executed to avoid re-processing.

Example:
```python
dependencies = { 'node1': [], 'node2': ['node1'], 'node3': ['node2'] }
executed_nodes = set()
```

---

## 3. `nodes_output` Dictionary

- Central memory to store the resolved output of each node.
- Acts as part of the `context` for resolving subsequent nodes' runtime values.
- Updated after each activity execution.

Example:
```python
nodes_output = {
    'node1': { 'orderId': 'ORD-1001', 'totalAmount': 1250 },
    'node2': { 'totalAmount': 1250, 'shippingCost': 50 }
}
```

---

## 4. `resolve_runtime_value()` Method

The `resolve_runtime_value(value, context)` method is responsible for replacing placeholders with actual runtime values.

- **Arguments:**
  - `value`: The unresolved input, e.g., `${trigger.data.orderId}` or `${node1.totalAmount}`.
  - `context`: Combined dictionary of `nodes_output` and `trigger`.

- **Returns:** The resolved value, which can be of type string, list, or dict.

### 4.1 Resolving a String

- If the value is a string and fully matches the placeholder pattern (`${...}`), it is replaced with the actual value from the context.
- Embedded placeholders in a larger string are resolved with `str()` conversion.

Example:
```python
value = "${trigger.data.orderId}"
context = {"trigger": {"data": {"orderId": "ORD-1001"}}}
resolved = resolve_runtime_value(value, context)  # returns 'ORD-1001'
```

### 4.2 Resolving Lists and Dicts Using Recursion

- If the value is a **list**, recursion resolves each element.
- If the value is a **dict**, recursion resolves each key-value pair.
- This ensures all placeholders nested inside lists or dictionaries are resolved.

Example:
```python
value = [{"name": "Laptop", "qty": "${trigger.data.qty_laptop}"}]
context = {"trigger": {"data": {"qty_laptop": 1}}}
resolved = resolve_runtime_value(value, context)  # returns [{'name': 'Laptop', 'qty': 1}]
```

---

## 5. Mapping Node Type and Resolved Inputs to Activity Execution

- Each node's `type` corresponds to an activity in `ACTIVITY_REGISTRY`.
- `dict_to_args()` maps the resolved `data` dictionary to a tuple of positional arguments required by `execute_activity()`.
- After resolution, the activity is executed with runtime values:

```python
args = dict_to_args(node["type"], resolved_inputs)
output = await workflow.execute_activity(
    ACTIVITY_REGISTRY[node["type"]],
    args=args,
    schedule_to_close_timeout=timedelta(seconds=30)
)
nodes_output[node_id] = output
```

- This ensures that each activity receives the correct arguments with runtime values resolved from both the trigger and previous nodes.

---

## Summary

1. **Trigger:** Provides initial runtime data.
2. **Nodes & Connections:** Define the activities and their dependencies.
3. **Dependencies & Executed Nodes:** Ensure proper order execution.
4. **`nodes_output` Dictionary:** Acts as central memory for resolved outputs.
5. **`resolve_runtime_value()` Method:** Resolves placeholders in strings, lists, and dicts recursively.
6. **Activity Execution:** `dict_to_args()` maps resolved inputs to activity arguments for proper execution.

This flow allows activities to execute in **user-defined order** while dynamically using **runtime values from both trigger and previously executed nodes**.

