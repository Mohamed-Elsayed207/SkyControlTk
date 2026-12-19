"""Elitist genetic minimization with order crossover."""
from operator import attrgetter
from random import Random

from atc.config import GeneticSettings, Rules
from atc.domain import Scenario

from .baselines import fcfs, random_code
from .fitness import Chromosome, ScheduleResult, evaluate


def crossover(parent_a: Chromosome, parent_b: Chromosome,
              rng: Random) -> Chromosome:
    """Copy a slice, then fill cyclically from the second parent (OX)."""
    size = len(parent_a.order)
    if size < 2:
        return parent_a
    left, right = sorted(rng.sample(range(size + 1), 2))
    order = list(parent_a.order)
    fixed = set(order[left:right])
    rotated = parent_b.order[right:] + parent_b.order[:right]
    remaining = (i for i in rotated if i not in fixed)
    for pos in (*range(right, size), *range(left)):
        order[pos] = next(remaining)
    pairs = zip(parent_a.assignment, parent_b.assignment, strict=True)
    lanes = tuple(rng.choice(pair) for pair in pairs)
    return Chromosome(tuple(order), lanes)


def mutate(code: Chromosome, cfg: GeneticSettings, rng: Random,
           runway_count: int) -> Chromosome:
    """Swap positions and independently allow a runway flip."""
    order = list(code.order)
    lanes = list(code.assignment)
    if len(order) > 1 and rng.random() < cfg.mutation:
        i, j = rng.sample(range(len(order)), 2)
        order[i], order[j] = order[j], order[i]
    if lanes and runway_count > 1 and rng.random() < cfg.reassign:
        i = rng.randrange(len(lanes))
        lanes[i] = rng.choice([lane for lane in range(runway_count)
                               if lane != lanes[i]])
    return Chromosome(tuple(order), tuple(lanes))


def optimize(scene: Scenario, rules: Rules, cfg: GeneticSettings,
             rng: Random, *, seeded: bool = True,
             history: list | None = None) -> ScheduleResult:
    """Seed with FCFS and retain the best individuals across generations."""
    if not (1 <= cfg.elites < cfg.population and
            1 <= cfg.tournament <= cfg.population):
        raise ValueError("Invalid tournament or elite size.")
    if len(scene.aircraft) < 2:
        return fcfs(scene, rules)
    score = attrgetter("fitness")
    population = [fcfs(scene, rules)] if seeded else []
    population.extend(evaluate(scene, random_code(scene, rng), rules)
                      for _ in range(cfg.population - len(population)))

    def select() -> Chromosome:
        """Pick the lowest-cost tournament contestant."""
        contenders = rng.sample(population, cfg.tournament)
        return min(contenders, key=score).chromosome

    def record() -> None:
        if history is not None:
            costs = [item.fitness for item in population]
            history.append((min(population, key=score), sum(costs)/len(costs),
                            max(costs)))

    record()
    for _ in range(cfg.generations):
        children = sorted(population, key=score)[:cfg.elites]
        while len(children) < cfg.population:
            code = select()
            if rng.random() < cfg.crossover:
                code = crossover(code, select(), rng)
            child = mutate(code, cfg, rng, len(scene.runways))
            lanes = list(child.assignment)
            for index, lane in enumerate(lanes):
                arrivals = scene.aircraft[index].arrivals
                if arrivals[lane] == float("inf"):
                    lanes[index] = rng.choice([i for i, eta in enumerate(arrivals)
                                               if eta < float("inf")])
            child = Chromosome(child.order, tuple(lanes))
            children.append(evaluate(scene, child, rules))
        population = children
        record()
    return min(population, key=score)
