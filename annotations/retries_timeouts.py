from prefect import flow, task
import random


@task(retries=10)
def get_customer_ids(x: int) -> list[str]:
    # Fetch customer IDs from a database or API
    
    # if random.random() < 0.7:
    #     raise Exception("Test error")
    return [f"customer{n}" for n in random.choices(range(100), k=x)]


@task(log_prints=True)
def process_customer(customer_id: str, y: str) -> str:
    # Process a single customer
    msg = f"{y} {customer_id}"
    print(msg)
   
    return msg


@flow(
    timeout_seconds=0.1,
    # timeout_seconds=120,
)
def customer_flow(x: int, y: str) -> list[str]:
    customer_ids = get_customer_ids(x)
    # Map the process_customer task across all customer IDs
    results = process_customer.map(customer_ids, y=y)
    return results


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        customer_flow(x=20, y="Processed completed for ")  # Run flow directly
    else:
        customer_flow.serve(
            name="my-first-deployment",
            cron="0 8 * * *",
            parameters={"x": 20, "y": "Processed completed for "},
        )
