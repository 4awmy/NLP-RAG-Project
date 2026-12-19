"""Evaluation metrics helpers."""

from collections.abc import Iterable


def exact_match(prediction: str, reference: str) -> float:
    return float(" ".join(prediction.lower().split()) == " ".join(reference.lower().split()))


def accuracy(predictions: Iterable[str | None], references: Iterable[str | None]) -> float:
    pairs = list(zip(predictions, references))
    return sum(predicted == expected for predicted, expected in pairs) / len(pairs) if pairs else 0.0


def macro_f1(predictions: Iterable[str | None], references: Iterable[str | None]) -> float:
    pairs = list(zip(predictions, references))
    labels = {value for pair in pairs for value in pair if value is not None}
    scores = []
    for label in labels:
        tp = sum(p == label and r == label for p, r in pairs)
        fp = sum(p == label and r != label for p, r in pairs)
        fn = sum(p != label and r == label for p, r in pairs)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        scores.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return sum(scores) / len(scores) if scores else 0.0
