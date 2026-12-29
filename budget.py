"""A one-year, incremental resource exercise. No policy rates or individual data."""

from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

LAKH = 100_000
SCENARIOS = ("Conservative", "Expected", "High growth")


@dataclass(frozen=True)
class Assumptions:
    cohort: int = 1000
    horizon: int = 3
    spread_pct: int = 3
    cap: int = 45 * LAKH
    existing_rooms: int = 25
    existing_teachers: int = 27
    room_size: int = 35
    teacher_load: int = 30
    books_each: int = 5
    room_cost: int = 180_000
    teacher_cost: int = 480_000
    book_cost: int = 120
    kit_cost: int = 400

    def __post_init__(self):
        for key, value in asdict(self).items():
            floor = 0 if key in {"cap", "existing_rooms", "existing_teachers"} else 1
            if type(value) is not int or value < floor:
                raise ValueError(f"Invalid whole count for {key}")
        if self.horizon > 3 or self.spread_pct > 15:
            raise ValueError("Use 1–3 years and a 1–15% annual spread")


def units(n, capacity):
    return (n + capacity - 1) // capacity


def bundle(n, a):
    """Minimum whole resources to cover n learners and incremental rupee cost."""
    if type(n) is not int or n < 0:
        raise ValueError("Learners must be a nonnegative integer")
    rooms, teachers = units(n, a.room_size), units(n, a.teacher_load)
    extra_rooms = max(0, rooms - a.existing_rooms)
    extra_teachers = max(0, teachers - a.existing_teachers)
    costs = dict(rooms_inr=extra_rooms * a.room_cost, teaching_inr=extra_teachers * a.teacher_cost,
                 books_inr=n * a.books_each * a.book_cost, kits_inr=n * a.kit_cost)
    return dict(learners=n, rooms=rooms, teachers=teachers, new_rooms=extra_rooms,
                new_teachers=extra_teachers, textbooks=n*a.books_each, kits=n,
                total_inr=sum(costs.values()), **costs)


def allocate(demand, a):
    """Maximize complete bundles. Break ties by buying only the capacity needed."""
    required = bundle(demand, a)
    # Variables are covered learners, additional classroom-years, teacher-years.
    matrix = [
        [1, -a.room_size, 0],
        [1, 0, -a.teacher_load],
        [a.books_each*a.book_cost + a.kit_cost, a.room_cost, a.teacher_cost],
    ]
    limits = [a.existing_rooms*a.room_size, a.existing_teachers*a.teacher_load, a.cap]
    result = milp(c=[-1, 0, 0], integrality=np.ones(3),
                  bounds=Bounds([0]*3, [demand, required["new_rooms"], required["new_teachers"]]),
                  constraints=LinearConstraint(matrix, -np.inf, limits),
                  options={"mip_rel_gap": 0.0})
    if not result.success:
        raise ArithmeticError("The integer resource problem did not converge.")
    count = int(round(result.x[0]))
    funded = bundle(count, a)
    # A direct certificate works because minimum cost is monotone in headcount.
    if count > demand or funded["total_inr"] > a.cap or (
            count < demand and bundle(count+1, a)["total_inr"] <= a.cap):
        raise ArithmeticError("Capacity or optimality check failed")
    return dict(required=required, funded=funded, uncovered=demand-count,
                balance_inr=a.cap-funded["total_inr"],
                shortfall_inr=max(0, required["total_inr"]-a.cap))


def paths(series, a=Assumptions(), model=None):
    """Scale a hypothetical base cohort by the model's regional growth factor."""
    name = model or series["selected"]
    if name not in series["projections"]:
        raise ValueError("Unknown model")
    out = []
    for h, (year, projected) in enumerate(zip(series["future"], series["projections"][name]), 1):
        if projected <= 0:
            raise ValueError("Nonpositive projection requires review.")
        base = Decimal(a.cohort) * Decimal(str(projected)) / Decimal(series["holdout_actual"])
        row = {"year": year}
        for case, sign in zip(SCENARIOS, (-1, 0, 1)):
            factor = Decimal(100 + sign * a.spread_pct) / 100
            row[case] = int((base * factor**h).quantize(Decimal(1), rounding=ROUND_HALF_UP))
        out.append(row)
    return out


def scenarios(series, a=Assumptions(), model=None):
    demand = paths(series, a, model)[a.horizon-1]
    return [dict(scenario=name, year=demand["year"], **allocate(demand[name], a))
            for name in SCENARIOS]
