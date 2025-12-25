# worker.py
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker
from workflow import OrderProcessingWorkflow
from activities import validate_order, calculate_shipping, send_email

async def main():
    # Connect to Temporal server (default localhost:7233)
    client = await Client.connect("localhost:7233")

    # Create a worker for the task queue
    worker = Worker(
        client,
        task_queue="runtime_values_resolution_task_queue",  # Task queue for this workflow
        workflows=[OrderProcessingWorkflow],
        activities=[validate_order, calculate_shipping, send_email]
    )

    print("Worker started. Listening for workflow tasks...")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())
