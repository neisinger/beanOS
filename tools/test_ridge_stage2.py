#!/usr/bin/env python3
import math

FEATURE_COUNT = 11
LAMBDA = 1.0


def solve(values, end_ord):
    xtx = [0.0] * (FEATURE_COUNT * FEATURE_COUNT)
    xty = [0.0] * FEATURE_COUNT
    examples = 0

    for target_ord in range(end_ord - 167, end_ord + 1):
        if target_ord not in values:
            continue
        lag2 = values.get(target_ord - 2)
        lag7 = values.get(target_ord - 7)
        mean_values = [values[o] for o in range(target_ord - 8, target_ord - 2 + 1) if o in values]
        if lag2 is None or lag7 is None or len(mean_values) < 4:
            continue

        weekday = target_ord % 7
        features = [1.0] + [1.0 if i == weekday else 0.0 for i in range(7)]
        features += [lag2 / 10.0, lag7 / 10.0, (sum(mean_values) / len(mean_values)) / 10.0]
        y = values[target_ord]
        examples += 1
        for i in range(FEATURE_COUNT):
            xty[i] += features[i] * y
            for j in range(FEATURE_COUNT):
                xtx[i * FEATURE_COUNT + j] += features[i] * features[j]

    if examples < 42:
        return None, examples

    for i in range(1, FEATURE_COUNT):
        xtx[i * FEATURE_COUNT + i] += LAMBDA

    lower = [0.0] * (FEATURE_COUNT * FEATURE_COUNT)
    for i in range(FEATURE_COUNT):
        for j in range(i + 1):
            subtotal = xtx[i * FEATURE_COUNT + j]
            for k in range(j):
                subtotal -= lower[i * FEATURE_COUNT + k] * lower[j * FEATURE_COUNT + k]
            if i == j:
                if subtotal <= 1e-8:
                    return None, examples
                lower[i * FEATURE_COUNT + j] = math.sqrt(subtotal)
            else:
                lower[i * FEATURE_COUNT + j] = subtotal / lower[j * FEATURE_COUNT + j]

    forward = [0.0] * FEATURE_COUNT
    for i in range(FEATURE_COUNT):
        subtotal = xty[i]
        for j in range(i):
            subtotal -= lower[i * FEATURE_COUNT + j] * forward[j]
        forward[i] = subtotal / lower[i * FEATURE_COUNT + i]

    weights = [0.0] * FEATURE_COUNT
    for i in range(FEATURE_COUNT - 1, -1, -1):
        subtotal = forward[i]
        for j in range(i + 1, FEATURE_COUNT):
            subtotal -= lower[j * FEATURE_COUNT + i] * weights[j]
        weights[i] = subtotal / lower[i * FEATURE_COUNT + i]

    return weights, examples


def test_feature_count_and_cholesky():
    values = {}
    for day in range(220):
        values[day] = 2 + (day % 3)

    weights, examples = solve(values, 219)
    assert examples >= 42
    assert weights is not None
    assert len(weights) == 11


def test_changed_training_changes_weights():
    values_a = {day: 2 + (day % 3) for day in range(220)}
    values_b = {day: 8 + (day % 3) for day in range(220)}

    weights_a, examples_a = solve(values_a, 219)
    weights_b, examples_b = solve(values_b, 219)
    assert examples_a == examples_b
    assert weights_a != weights_b


def ridge_model_is_better(base_mae, model_mae):
    return base_mae is not None and base_mae > 0 and model_mae is not None and model_mae < base_mae


def test_model_release_requires_only_strict_mae_improvement():
    assert ridge_model_is_better(2.0, 1.9)
    assert not ridge_model_is_better(2.0, 2.0)
    assert not ridge_model_is_better(2.0, 2.1)
    assert not ridge_model_is_better(0.0, 0.0)


if __name__ == "__main__":
    test_feature_count_and_cholesky()
    test_changed_training_changes_weights()
    test_model_release_requires_only_strict_mae_improvement()
    print("Stage 2 ridge tests passed")
