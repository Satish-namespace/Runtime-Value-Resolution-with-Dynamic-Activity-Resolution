# Runtime values to pass Output of a node as Input to subsequent nodes

A runtime value resolver workflow that resolve input for each node at runtime enabling output of one node to be used as input for subsequent nodes.

## Get Started


### 1. Install Dependencies
```bash
python -m venv env
source env/bin/activate
pip install -r requirements.txt
```
### 2. Start Temporal Server
```bash
temporal server start-dev
```
### 3. Start Worker (in another terminal)
```bash
python worker.py
```
### 4. Start the Flask API (in another terminal)
```bash
python app.py
```

## Simulate POST request for Workflow Execution

```bash
curl -X POST http://127.0.0.1:5000/start_workflow \
  -H "Content-Type: application/json" \
  -d '{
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
    {
      "id": "node1",
      "type": "validate_order",
      "data": {
        "orderId": "${trigger.data.orderId}",
        "items": "${trigger.data.items}"
      }
    },
    {
      "id": "node2",
      "type": "calculate_shipping",
      "data": {
        "orderId": "${node1.orderId}",
        "totalAmount": "${node1.totalAmount}",
        "destination": "US"
      }
    },
    {
      "id": "node3",
      "type": "send_email",
      "data": {
        "to": "${trigger.data.customerEmail}",
        "subject": "Your order ${node1.orderId} confirmed",
        "body": "Total: ${node2.totalAmount}\nShipping: ${node2.shippingCost}"
      }
    }
  ],
  "connections": [
    { "from": "node1", "to": "node2" },
    { "from": "node2", "to": "node3" }
  ]
}'
```


## How It Works

See [Runtime_Value_Resolution.md](Runtime_Value_Resolution.md) for detailed architecture and implementation details.

## Project Structure

```
├── app.py                             # Flask API server
├── worker.py                          # Temporal worker
├── workflow.py                        # Workflow definition and runtime resolution
├── activities.py                      # Activity implementations
├── activity_registry.py               # Maps node types to activities
└── Runtime_Value_Resolution.md        # Detailed documentation
```

## Available Activities

| Activity | Description | Inputs | Outputs |
|----------|-------------|--------|---------|
| `validate_order` | Validates order and calculates total | orderId, items | orderId, totalAmount |
| `calculate_shipping` | Computes shipping cost | orderId, totalAmount, destination | orderId, totalAmount, shippingCost |
| `send_email` | Simulates Sending email notification | to, subject, body | to, subject, body, status |
