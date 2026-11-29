"""Exercise definitions and routine builder."""
from dataclasses import dataclass, field
from pathlib import Path

LEVELS = ("beginner", "intermediate", "advanced")

PREP_SECONDS = 8
SIDE_SWITCH_SECONDS = 4
SIDES = ("Left", "Right")
IMAGE_DIR = Path(__file__).resolve().parent.parent / "media" / "images"


@dataclass(frozen=True)
class Step:
    exercise_index: int
    kind: str  # prep | work | rest | in | out
    label: str
    seconds: int
    rep: int = 0
    total_reps: int = 0
    side: str = ""


@dataclass
class Exercise:
    name: str
    description: str
    steps: list = field(default_factory=list)
    image: str = ""

    @property
    def seconds(self):
        return sum(s.seconds for s in self.steps)

    @property
    def image_path(self):
        return IMAGE_DIR / self.image if self.image else None


def _pick(level, values):
    return values[LEVELS.index(level)]


def _build(index, name, description, reps, phases, image="", sides=False):
    steps = [Step(index, "prep", "GET READY", PREP_SECONDS)]
    for side in (SIDES if sides else ("",)):
        if side and side != SIDES[0]:
            steps.append(Step(index, "rest", "SWITCH SIDES", SIDE_SWITCH_SECONDS, side=side))
        for rep in range(1, reps + 1):
            for kind, label, seconds in phases:
                steps.append(Step(index, kind, label, seconds, rep, reps, side))
    return Exercise(name, description, steps, image)


def _core_exercises(level):
    hold = _pick(level, (3, 5, 8))
    return {
        "breathing": dict(
            name="Diaphragmatic breathing",
            description="Sit or lie down comfortably. Breathe into your belly so your "
                        "pelvic floor relaxes and drops on the inhale, then gently "
                        "lifts on the exhale. No squeezing yet.",
            reps=_pick(level, (4, 5, 6)),
            phases=[("in", "BREATHE IN", 4), ("out", "BREATHE OUT", 4)]),
        "flicks": dict(
            name="Quick flicks",
            description="Squeeze the muscles you'd use to stop urine flow (lift up "
                        "and in), then fully release. Keep your abs, glutes and "
                        "thighs relaxed and keep breathing.",
            reps=_pick(level, (8, 12, 15)),
            phases=[("work", "SQUEEZE", 1), ("rest", "RELAX", 1)]),
        "contractions": dict(
            name="Pelvic floor contractions",
            description="Gently squeeze and lift; breathe. Hold steady without "
                        "holding your breath, then fully release and rest.",
            reps=_pick(level, (5, 8, 10)),
            phases=[("work", "HOLD", hold), ("rest", "RELAX", hold)],
            image="pelvicfloor_0_02.png"),
        "release": dict(
            name="Release & stretch",
            description="Reverse kegel: on each exhale let the pelvic floor drop and "
                        "widen as if starting to urinate. This undoes tension and "
                        "prevents overtraining.",
            reps=_pick(level, (4, 5, 6)),
            phases=[("rest", "LET GO", 5)]),
    }


def _movement_exercises(level):
    return {
        "bridge": dict(
            name="Glute bridge",
            description="Exhale to lift hips. Lower slowly.",
            reps=_pick(level, (8, 9, 10)),
            phases=[("work", "LIFT", 2), ("rest", "LOWER", 3)],
            image="pelvicfloor_0_03.png"),
        "bird_dog": dict(
            name="Bird dog",
            description="Reach opposite arm and leg. Keep hips level.",
            reps=_pick(level, (6, 7, 8)),
            phases=[("work", "REACH", 3), ("rest", "RETURN", 2)],
            image="pelvicfloor_0_04.png", sides=True),
        "hip_flexor": dict(
            name="Kneeling hip flexor stretch",
            description="Tuck pelvis slightly; shift gently forward.",
            reps=1,
            phases=[("work", "HOLD", 20)],
            image="pelvicfloor_0_05.png", sides=True),
        "clamshell": dict(
            name="Clamshell",
            description="Keep feet together. Open top knee without rolling.",
            reps=10,
            phases=[("work", "OPEN", 2), ("rest", "CLOSE", 2)],
            image="pelvicfloor_0_06.png", sides=True),
        "march": dict(
            name="Supine march",
            description="Lift one foot at a time. Keep pelvis still.",
            reps=8,
            phases=[("work", "LIFT", 2), ("rest", "LOWER", 2)],
            image="pelvicfloor_0_07.png", sides=True),
        "squat": dict(
            name="Controlled squat",
            description="Sit hips back. Exhale as you stand.",
            reps=_pick(level, (8, 9, 10)),
            phases=[("rest", "SIT BACK", 3), ("work", "STAND", 2)],
            image="pelvicfloor_0_11.png"),
        "cobra": dict(
            name="Gentle cobra stretch",
            description="Lift chest only as far as comfortable.",
            reps=1,
            phases=[("work", "HOLD", _pick(level, (10, 15, 20)))],
            image="pelvicfloor_0_12.png"),
        "figure_four": dict(
            name="Figure four stretch",
            description="Cross ankle over thigh. Draw legs toward chest.",
            reps=1,
            phases=[("work", "HOLD", 20)],
            image="pelvicfloor_0_13.png", sides=True),
    }


# Movement exercises per level, in session order (strength first, stretches last).
LEVEL_MOVEMENTS = {
    "beginner": ("bridge", "clamshell", "cobra"),
    "intermediate": ("bridge", "march", "clamshell", "squat", "cobra", "figure_four"),
    "advanced": ("bridge", "march", "clamshell", "bird_dog", "squat",
                 "hip_flexor", "cobra", "figure_four"),
}


def build_routine(level="beginner"):
    """Return the ordered list of exercises for a difficulty level."""
    if level not in LEVELS:
        level = "beginner"
    core = _core_exercises(level)
    moves = _movement_exercises(level)
    specs = [core["breathing"], core["flicks"], core["contractions"]]
    specs += [moves[key] for key in LEVEL_MOVEMENTS[level]]
    specs.append(core["release"])
    return [_build(i, **spec) for i, spec in enumerate(specs)]


def flatten(routine):
    return [step for exercise in routine for step in exercise.steps]
