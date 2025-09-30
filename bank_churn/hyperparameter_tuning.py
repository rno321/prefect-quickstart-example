import random
import pandas as pd
import skops.io as sio
from prefect import flow, task
from sklearn.feature_selection import SelectKBest, chi2
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from prefect.serializers import PickleSerializer
from prefect.cache_policies import INPUTS
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, OrdinalEncoder
import time
from typing import Optional
from prefect.task_runners import ConcurrentTaskRunner


@task(
    retries=3,
    retry_delay_seconds=[10, 20, 30],
    log_prints=True,
)
def load_data(filename: str):
    bank_df = pd.read_csv(filename, index_col="id", nrows=1000)
    bank_df = bank_df.drop(["CustomerId", "Surname"], axis=1)
    return bank_df


@task(
    persist_result=True,
    result_serializer=PickleSerializer(),
    cache_policy=INPUTS,
)
def preprocessing(bank_df: pd.DataFrame):
    bank_df = bank_df.sample(frac=1)
    time.sleep(20)
    cat_col = [1, 2]
    num_col = [0, 3, 4, 5, 6, 7, 8, 9]

    # Filling missing categorical values
    cat_impute = SimpleImputer(strategy="most_frequent")
    bank_df.iloc[:, cat_col] = cat_impute.fit_transform(bank_df.iloc[:, cat_col])

    # Filling missing numerical values
    num_impute = SimpleImputer(strategy="median")
    bank_df.iloc[:, num_col] = num_impute.fit_transform(bank_df.iloc[:, num_col])

    # Encode categorical features as an integer array.
    cat_encode = OrdinalEncoder()
    bank_df.iloc[:, cat_col] = cat_encode.fit_transform(bank_df.iloc[:, cat_col])

    # Scaling numerical values.
    scaler = MinMaxScaler()
    bank_df.iloc[:, num_col] = scaler.fit_transform(bank_df.iloc[:, num_col])
    return bank_df


@task
def data_split(bank_df: pd.DataFrame):
    # Splitting data into training and testing sets
    X = bank_df.drop(["Exited"], axis=1)
    y = bank_df.Exited

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=125
    )
    return X_train, X_test, y_train, y_test


@task(retries=10, log_prints=True)
def train_model(X_train, X_test, y_train, C: float = 1.0):
    # Selecting the best features
    KBest = SelectKBest(chi2, k="all")
    X_train = KBest.fit_transform(X_train, y_train)
    X_test = KBest.transform(X_test)

    time.sleep(10)
    # Train the model with specified C parameter
    model = LogisticRegression(C=C, max_iter=1000, random_state=125)
    model.fit(X_train, y_train)

    return model


@task
def get_prediction(X_test, model: LogisticRegression):
    return model.predict(X_test)


@task
def evaluate_model(y_test, prediction: pd.DataFrame):
    accuracy = accuracy_score(y_test, prediction)
    f1 = f1_score(y_test, prediction, average="macro")

    print(f"Accuracy: {round(accuracy, 2) * 100}%, F1: {round(f1, 2)}")

    # Return metrics for comparison
    return {"accuracy": accuracy, "f1": f1}


@task
def save_model(
    model: LogisticRegression, filename: str = "./bank_churn/bank_model.skops"
):
    sio.dump(model, filename)
    print(f"Model saved to {filename}")


@flow(
    name="ml_workflow_with_C",
    description="Train/evaluate model with specified C parameter",
)
def ml_workflow(filename: str = "./bank_churn/train.csv", C: float = 1.0):
    data = load_data(filename)
    prep_data = preprocessing(data)
    X_train, X_test, y_train, y_test = data_split(prep_data)
    model = train_model(X_train, X_test, y_train, C)
    predictions = get_prediction(X_test, model)
    metrics = evaluate_model(y_test, predictions)

    # Return both model and metrics for parent flow to determine best
    return {"model": model, "metrics": metrics, "C": C}


@task
def run_ml_subflow(filename: str, C: float):
    # Wrapper task so we can submit concurrent subflow runs
    return ml_workflow(filename=filename, C=C)


@flow(
    name="hyperparameter_tuning",
    description="Run ML workflow concurrently with different C values and save best model",
    log_prints=True,
    task_runner=ConcurrentTaskRunner(max_workers=8),
)
def hyperparameter_tuning_flow(
    filename: str = "./bank_churn/train.csv", C_values: Optional[list[float]] = None
):
    if C_values is None:
        # Default C values to try
        C_values = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0]

    print(f"Testing {len(C_values)} different C values: {C_values}")

    # Submit subflow runs concurrently for each C value via a task wrapper
    futures = []
    for C in C_values:
        future = run_ml_subflow.submit(filename=filename, C=C)
        futures.append(future)

    # Wait for all subflows to complete and get results
    results = [future.result() for future in futures]

    # Find the best model based on F1 score
    best_result = None
    best_f1 = -1

    for result in results:
        f1 = result["metrics"]["f1"]
        C = result["C"]
        accuracy = result["metrics"]["accuracy"]

        print(f"C={C}: Accuracy={round(accuracy, 4)}, F1={round(f1, 4)}")

        if f1 > best_f1:
            best_f1 = f1
            best_result = result

    # Save the best model
    print(f"\nBest model: C={best_result['C']}, F1={round(best_f1, 4)}")
    save_model(best_result["model"], "./bank_churn/best_model.skops")

    return best_result


if __name__ == "__main__":
    hyperparameter_tuning_flow()
