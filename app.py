# app.py
from flask import Flask, request, jsonify
import asyncio
from temporalio.client import Client
from workflow import OrderProcessingWorkflow

app = Flask(__name__)

# Connect to Temporal (reuse a single client)
temporal_client = None

async def get_temporal_client():
    global temporal_client
    if not temporal_client:
        temporal_client = await Client.connect("localhost:7233")
    return temporal_client

@app.route("/start_workflow", methods=["POST"])
def start_workflow():
    payload = request.json

    if not payload:
        return jsonify({"error": "Missing JSON payload"}), 400

    # Run workflow asynchronously
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    client = loop.run_until_complete(get_temporal_client())

    # Start workflow
    workflow_handle = loop.run_until_complete(
        client.start_workflow(
            OrderProcessingWorkflow.run,
            payload,  # Send entire payload
            id=f"order-workflow-{payload.get('trigger', {}).get('data', {}).get('orderId', 'unknown')}",
            task_queue="runtime_values_resolution_task_queue"
        )
    )

    return jsonify({
        "message": "Workflow started",
        "workflow_id": workflow_handle.id,
        "run_id": workflow_handle.run_id
    })

if __name__ == "__main__":
    app.run(port=5000, debug=True)