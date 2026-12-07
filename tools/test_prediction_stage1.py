#!/usr/bin/env python3


def median_integer(values):
    if not values:
        return None
    ordered = sorted(values)
    count = len(ordered)
    middle = count // 2
    if count % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle] + 1) // 2


def base_prediction(target, values):
    # Target weekday is represented by a 0..6 key.
    target_weekday = target % 7
    prior = []
    for history in range(target - 56, target, 7):
        if history in values and history % 7 == target_weekday:
            prior.append(values[history])
            if len(prior) >= 8:
                break
    if len(prior) >= 3:
        return median_integer(prior)
    previous_week = target - 7
    if previous_week in values:
        return int(values[previous_week])
    return None


def backtest(values, today):
    errors = []
    compared = 0
    for target in range(today - 28, today):
        if target not in values:
            continue
        predicted = base_prediction(target, values)
        if predicted is None:
            continue
        compared += 1
        errors.append(abs(predicted - values[target]))
    mae = sum(errors) / compared if compared else None
    return mae, compared


def test_median_and_fallback():
    assert median_integer([1, 2, 9]) == 2
    assert median_integer([1, 2]) == 2

    values = {0: 2, 7: 3, 14: 4, 21: 5}
    assert base_prediction(28, values) == 4


    assert base_prediction(35, {28: 6}) == 6


def test_zero_is_known():
    values = {21: 0, 28: 0, 35: 0, 42: 0}
    assert base_prediction(49, values) == 0


def test_backtest():
    values = {}
    for day in range(100):
        values[day] = 2 if day % 7 in (0, 1) else 1
    mae, count = backtest(values, 100)
    assert count > 0
    assert mae is not None


if __name__ == "__main__":
    test_median_and_fallback()
    test_zero_is_known()
    test_backtest()
    print("Stage 1 prognosis tests passed")
