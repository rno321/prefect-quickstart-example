from prefect import flow, task
import random
import time
from prefect.futures import wait

from prefect.task_runners import ConcurrentTaskRunner

@task
def get_customer_ids() -> list[str]:
    # Fetch customer IDs from a database or API
    return [f"customer{n}" for n in random.choices(range(100), k=10)]


@task
def process_customer(customer_id: str) -> str:
    # Process a single customer
    time.sleep(4)
    return f"Processed {customer_id}"


@flow(
    task_runner=ConcurrentTaskRunner(max_workers=4)
    )
def customer_flow() -> list[str]:
    customer_ids = get_customer_ids()
    # Map the process_customer task across all customer IDs
    futures = process_customer.map(customer_ids)
    results = futures.result()

    print(results)
    # raise Exception("Test error")
    return results


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        customer_flow()  # Run flow directly
    else:
        customer_flow.serve(
            name="my-first-deployment", cron="0 8 * * *"  # Run every day at 8:00 AM
        )
