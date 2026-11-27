"""Exercise definitions and routine builder."""
from dataclasses import dataclass, field

LEVELS = ("beginner", "intermediate", "advanced")

PREP_SECONDS = 8


@dataclass(frozen=True)
class Step:
    exercise_index: int
    kind: str  # prep | work | rest | in | out
    label: str
    seconds: int
    rep: int = 0
    total_reps: int = 0


@dataclass
class Exercise:
    name: str
    description: str
    steps: list = field(default_factory=list)

    @property
    def seconds(self):
        return sum(s.seconds for s in self.steps)


def _pick(level, values):
    return values[LEVELS.index(level)]


def _build(index, name, description, reps, phases):
    steps = [Step(index, "prep", "GET READY", PREP_SECONDS)]
    for rep in range(1, reps + 1):
        for kind, label, seconds in phases:
            steps.append(Step(index, kind, label, seconds, rep, reps))
    return Exercise(name, description, steps)


def build_routine(level="beginner"):
    """Return the ordered list of exercises for a difficulty level."""
    if level not in LEVELS:
        level = "beginner"
    hold = _pick(level, (3, 5, 8))
    exercises = [
        ("Diaphragmatic breathing",
         "Sit or lie down comfortably. Breathe into your belly so your pelvic "
         "floor relaxes and drops on the inhale, then gently lifts on the exhale. "
         "No squeezing yet.",
         _pick(level, (4, 5, 6)),
         [("in", "BREATHE IN", 4), ("out", "BREATHE OUT", 4)]),
        ("Quick flicks",
         "Squeeze the muscles you'd use to stop urine flow (lift up and in), "
         "then fully release. Keep your abs, glutes and thighs relaxed and "
         "keep breathing.",
         _pick(level, (8, 12, 15)),
         [("work", "SQUEEZE", 1), ("rest", "RELAX", 1)]),
        ("Endurance holds",
         "Squeeze and lift, hold steady without holding your breath, then "
         "release completely. Rest as long as you held.",
         _pick(level, (5, 8, 10)),
         [("work", "HOLD", hold), ("rest", "RELAX", hold)]),
        ("Release & stretch",
         "Reverse kegel: on each exhale let the pelvic floor drop and widen "
         "as if starting to urinate. This undoes tension and prevents "
         "overtraining.",
         _pick(level, (4, 5, 6)),
         [("rest", "LET GO", 5)]),
    ]
    return [_build(i, *spec) for i, spec in enumerate(exercises)]


def flatten(routine):
    return [step for exercise in routine for step in exercise.steps]
