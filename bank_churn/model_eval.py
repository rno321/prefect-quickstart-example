from prefect import task, flow
from prefect.task_runners import ConcurrentTaskRunner


@task
def load_and_preprocess_data():
    # Load and clean data
    return X_train, X_test, y_train, y_test


@task
def train_logistic_regression(X_train, y_train):
    from sklearn.linear_model import LogisticRegression

    model = LogisticRegression()
    return model.fit(X_train, y_train)


@task
def train_random_forest(X_train, y_train):
    from sklearn.ensemble import RandomForestClassifier

    model = RandomForestClassifier()
    return model.fit(X_train, y_train)


@task
def train_svm(X_train, y_train):
    from sklearn.svm import SVC

    model = SVC()
    return model.fit(X_train, y_train)


@task
def evaluate_model(model, X_test, y_test, model_name):
    predictions = model.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)
    return {model_name: accuracy}


@task
def select_best_model(results):
    return max(results.items(), key=lambda x: x[1])


@flow(
    task_runner=ConcurrentTaskRunner(max_workers=4),
    name="model_comparison_pipeline",
    description="Compare models",
    tags=["ml", "training"],
    validate_parameters=True,
)
def model_comparison_pipeline():
    X_train, X_test, y_train, y_test = load_and_preprocess_data()

    # Train 3 models in parallel
    lr_model = train_logistic_regression(X_train, y_train)
    rf_model = train_random_forest(X_train, y_train)
    svm_model = train_svm(X_train, y_train)

    # Evaluate all models in parallel
    lr_results = evaluate_model(lr_model, X_test, y_test, "LogisticRegression")
    rf_results = evaluate_model(rf_model, X_test, y_test, "RandomForest")
    svm_results = evaluate_model(svm_model, X_test, y_test, "SVM")

    # Combine and select best
    all_results = {**lr_results, **rf_results, **svm_results}
    return select_best_model(all_results)
