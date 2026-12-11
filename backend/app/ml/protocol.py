"""Shared model and split settings for reproducible forecast evaluations."""

PROTOCOL_VERSION = 2
TEST_FRACTION = 0.2
MODEL_PARAMETERS = {
    "n_estimators": 150,
    "max_depth": 3,
    "learning_rate": 0.08,
    "random_state": 42,
}
