"""Evaluation metrics helpers."""

from collections.abc import Iterable


def exact_match(prediction: str, reference: str) -> float:
    return float(" ".join(prediction.lower().split()) == " ".join(reference.lower().split()))


def accuracy(predictions: Iterable[str | None], references: Iterable[str | None]) -> float:
    pairs = list(zip(predictions, references))
    return sum(predicted == expected for predicted, expected in pairs) / len(pairs) if pairs else 0.0
