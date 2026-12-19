"""Evaluation metrics helpers."""


def exact_match(prediction: str, reference: str) -> float:
    return float(" ".join(prediction.lower().split()) == " ".join(reference.lower().split()))
