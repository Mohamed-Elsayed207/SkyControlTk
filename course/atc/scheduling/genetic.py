"""Elitist genetic minimization with order crossover."""
from operator import attrgetter
from random import Random

from atc.config import GeneticSettings, Rules
from atc.domain import Scenario

from .baselines import fcfs, random_code
from .fitness import Chromosome, ScheduleResult, evaluate


def crossover(a: Chromosome, b: Chromosome, rng: Random) -> Chromosome:
    """Copy a slice, then fill cyclically from the second parent (OX)."""
    size = len(a.order)
    left, right = sorted(rng.sample(range(size + 1), 2))
    order = list(a.order)
    fixed = set(order[left:right])
    rotated = b.order[right:] + b.order[:right]
    remaining = (i for i in rotated if i not in fixed)
    for pos in (*range(right, size), *range(left)):
        order[pos] = next(remaining)
    lanes = tuple(rng.choice(pair) for pair in zip(a.assignment, b.assignment))
    return Chromosome(tuple(order), lanes)


def mutate(code: Chromosome, cfg: GeneticSettings, rng: Random) -> Chromosome:
    """Swap positions and independently allow a runway flip."""
    order = list(code.order)
    lanes = list(code.assignment)
    if len(order) > 1 and rng.random() < cfg.mutation:
        i, j = rng.sample(range(len(order)), 2)
        order[i], order[j] = order[j], order[i]
    if lanes and rng.random() < cfg.reassign:
        i = rng.randrange(len(lanes))
        lanes[i] = 1 - lanes[i]
    return Chromosome(tuple(order), tuple(lanes))


def optimize(scene: Scenario, rules: Rules, cfg: GeneticSettings,
             rng: Random) -> ScheduleResult:
    """Seed with FCFS and retain the best individuals across generations."""
    if not (1 <= cfg.elites < cfg.population and
            1 <= cfg.tournament <= cfg.population):
        raise ValueError("Invalid tournament or elite size.")
    score = attrgetter("fitness")
    population = [fcfs(scene, rules)]
    population.extend(evaluate(scene, random_code(scene, rng), rules)
                      for _ in range(cfg.population - 1))

    def select() -> Chromosome:
        """Pick the lowest-cost tournament contestant."""
        contenders = rng.sample(population, cfg.tournament)
        return min(contenders, key=score).chromosome

    for _ in range(cfg.generations):
        children = sorted(population, key=score)[:cfg.elites]
        while len(children) < cfg.population:
            code = select()
            if rng.random() < cfg.crossover:
                code = crossover(code, select(), rng)
            children.append(evaluate(scene, mutate(code, cfg, rng), rules))
        population = children
    return min(population, key=score)
