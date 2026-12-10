"""Legal-domain ANGLE rank certificates and map-bound writer floors."""

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction

from qcompile.io import identity, nonnegative_int, positive_int
from qcompile.portfolio import is_digest

from .common_recovery import B128_WORDS, WRITER_SPLIT
from .endpoint_composition import require_wire_partition

# The folded B128 support has nineteen complete low-six banks and one
# partial final bank. Low addresses in that prefix are closed under subsets.
LOW_BITS = 6
LOW_SIZE = 1 << LOW_BITS
COMPLETE_BANKS = 19
PARTIAL_BANK_SIZE = 12
FOLDED_SIZE = COMPLETE_BANKS * LOW_SIZE + PARTIAL_BANK_SIZE
NONLINEAR_LOW_MASKS = tuple(mask for mask in range(LOW_SIZE) if mask.bit_count() >= 2)
NATURAL_CACHE = "separated natural address monomials"
CODED_CACHE = "separated coded natural address monomials"
WIDTH = 128
EXTERNAL = tuple(range(117, WIDTH))
WORKSPACE_VARIANTS = ((14, 7), (14, 8), (5, 7), (5, 8))


@dataclass(frozen=True)
class MaskRows:
    low_mask: int
    bank_zero_coefficient: int
    high_banks: tuple[int, ...]
    rows: tuple[int, ...]
    independent_banks: tuple[int, ...]

    @property
    def rank(self) -> int:
        return len(self.independent_banks)


@dataclass(frozen=True)
class ProjectedRanks:
    """The folded-transition identity, physical output order and legal rank witnesses."""

    table_sha256: str
    map_sha256: str
    transition_sha256: str
    output_wires: tuple[int, ...]
    masks: tuple[MaskRows, ...]
    chart: tuple[tuple[int, ...], tuple[int, ...]] = WRITER_SPLIT

    @property
    def rank_sum(self) -> int:
        return sum(row.rank for row in self.masks)

    def record(self) -> dict:
        return {
            "table_sha256": self.table_sha256,
            "map_sha256": self.map_sha256,
            "transition_sha256": self.transition_sha256,
            "output_wires": self.output_wires,
            "chart": self.chart,
            "bank_sizes": (LOW_SIZE,) * COMPLETE_BANKS + (PARTIAL_BANK_SIZE,),
            "rank_sum": self.rank_sum,
            "masks": [{**asdict(row), "rank": row.rank} for row in self.masks],
        }


def legal_projected_ranks(
    delta: Mapping[int, int],
    *,
    table_sha256: str,
    map_sha256: str,
    output_wires: tuple[int, ...],
) -> ProjectedRanks:
    """Use only the legal low subsets, projecting away the pure-low correction."""
    if not is_digest(table_sha256) or not is_digest(map_sha256):
        raise ValueError("Legal ranks require exact table and map SHA-256 identities")
    if (
        not output_wires
        or len(output_wires) != len(set(output_wires))
        or not set(output_wires) <= set(B128_WORDS)
    ):
        raise ValueError("Transition values require distinct ordered physical B128 output wires")
    if not all(address in delta for address in range(FOLDED_SIZE)):
        raise ValueError("Missing legal folded address in the B128 transition table")
    legal = {address: delta[address] for address in range(FOLDED_SIZE)}
    if any(type(word) is not int or not 0 <= word < 1 << len(output_wires) for word in legal.values()):
        raise ValueError("Legal folded transition does not fit the active output order")

    coefficients = []
    for start in range(0, FOLDED_SIZE, LOW_SIZE):
        bank = [legal[address] for address in range(start, min(start + LOW_SIZE, FOLDED_SIZE))]
        for bit in (1, 2, 4, 8, 16, 32):
            for mask in range(len(bank)):
                if mask & bit:
                    bank[mask] ^= bank[mask ^ bit]
        coefficients.append(bank)

    proofs = []
    for mask in NONLINEAR_LOW_MASKS:
        offset = coefficients[0][mask]
        highs = tuple(range(1, COMPLETE_BANKS + int(mask < PARTIAL_BANK_SIZE)))
        rows = tuple(coefficients[high][mask] ^ offset for high in highs)
        pivots: dict[int, int] = {}
        independent = []
        for high, value in zip(highs, rows, strict=True):
            while value:
                pivot = value.bit_length() - 1
                if pivot not in pivots:
                    pivots[pivot] = value
                    independent.append(high)
                    break
                value ^= pivots[pivot]
        proofs.append(MaskRows(mask, offset, highs, rows, tuple(independent)))

    return ProjectedRanks(table_sha256, map_sha256, identity(legal), output_wires, tuple(proofs))


@dataclass(frozen=True)
class FirstCreation:
    """A separately stated requirement on disjoint first-creation events."""

    count: int
    basis: str

    def __post_init__(self) -> None:
        nonnegative_int(self.count, "Required first creations")
        if not self.basis.strip():
            raise ValueError("A first-creation count requires its own stated basis")


@dataclass(frozen=True)
class MemberPremises:
    """Bind the incidence theorem to one direction of one member's emitted model."""

    slot: int
    ranks: ProjectedRanks
    capacity: int
    overhead: int
    overhead_sha256: str
    cache_grammar: str = NATURAL_CACHE
    fixed_output_directions: bool = True
    clean_boundaries: bool = True
    disjoint_overhead: bool = True
    mean_transfer: str = "unconditional"
    live_natural_monomials: tuple[tuple[int, ...], ...] | None = None
    low_creation: FirstCreation | None = None
    high_creation: FirstCreation | None = None

    def __post_init__(self) -> None:
        nonnegative_int(self.slot, "Member slot")
        positive_int(self.capacity, "Low cache capacity")
        nonnegative_int(self.overhead, "Disjoint stage overhead")
        if not is_digest(self.overhead_sha256):
            raise ValueError("Disjoint overhead requires an exact stage/event identity")

    def record(self) -> dict:
        return {
            "slot": self.slot,
            "ranks_sha256": identity(self.ranks.record()),
            "table_sha256": self.ranks.table_sha256,
            "map_sha256": self.ranks.map_sha256,
            "transition_sha256": self.ranks.transition_sha256,
            "chart": self.ranks.chart,
            "rank_sum": self.ranks.rank_sum,
            **{
                key: asdict(value) if isinstance(value, FirstCreation) else value
                for key, value in vars(self).items()
                if key not in {"slot", "ranks"}
            },
        }


def _applicability(actual: MemberPremises, proof: MemberPremises) -> tuple[str, str] | None:
    if actual != proof:
        return "not_applicable", "Member table, map, chart, capacity or schedule premises differ"
    if (
        actual.ranks.chart != WRITER_SPLIT
        or actual.cache_grammar not in {NATURAL_CACHE, CODED_CACHE}
        or not actual.fixed_output_directions
        or not actual.disjoint_overhead
        or not actual.clean_boundaries
    ):
        return (
            "not_applicable",
            "Schedule does not have the stated separated-cache and disjoint-event premises",
        )
    if actual.mean_transfer not in {"unconditional", "branchwise_bound"}:
        return "premise_unproved", "Static counts have no registered transfer to directional means"
    if actual.cache_grammar == CODED_CACHE:
        support = actual.live_natural_monomials
        if not support:
            return "premise_unproved", "The natural monomial support of each live coded block is unproved"
        if any(
            not block
            or len(block) != len(set(block))
            or len(block) > actual.capacity
            or any(not 0 <= mask < LOW_SIZE for mask in block)
            for block in support
        ):
            return "not_applicable", "A live coded block does not lie in the stated natural-monomial capacity"
    return None


def directional_writer_bound(
    forward: Sequence[MemberPremises],
    reverse: Sequence[MemberPremises],
    allowance: Fraction,
    *,
    proof_forward: Sequence[MemberPremises] | None = None,
    proof_reverse: Sequence[MemberPremises] | None = None,
) -> dict:
    """Sum ceilings per member in actual order, then compare the two directions."""
    slots = tuple(range(len(forward)))
    if (
        not slots
        or tuple(row.slot for row in forward) != slots
        or tuple(row.slot for row in reverse) != slots[::-1]
    ):
        raise ValueError("Expected complete ascending and descending member traversals")
    if allowance < 0:
        raise ValueError("The exact directional allowance must be nonnegative")
    actual = (*forward, *reverse)
    approved_forward = forward if proof_forward is None else proof_forward
    approved_reverse = reverse if proof_reverse is None else proof_reverse
    if len(approved_forward) != len(forward) or len(approved_reverse) != len(reverse):
        return {
            "outcome": "not_applicable",
            "reason": "Proof does not cover both traversals",
            "achieved_candidate": False,
        }
    for model, proof in zip(actual, (*approved_forward, *approved_reverse), strict=True):
        blocker = _applicability(model, proof)
        if blocker is not None:
            outcome, reason = blocker
            return {"outcome": outcome, "reason": reason, "slot": model.slot, "achieved_candidate": False}

    costs = []
    for member in actual:
        mixed = (member.ranks.rank_sum + member.capacity - 1) // member.capacity
        free = member.overhead + mixed
        low = None if member.low_creation is None else free + member.low_creation.count
        high = None if low is None or member.high_creation is None else low + member.high_creation.count
        costs.append((mixed, free, low, high))

    cases = {}
    names = ("all_preparation_free", "first_low_creations_only", "first_low_and_high_creations")
    for index, name in enumerate(names, start=1):
        needs = [row[index] for row in costs]
        if any(value is None for value in needs):
            cases[name] = {"outcome": "premise_unproved"}
            continue
        prices = [value for value in needs if value is not None]
        forward_floor = sum(prices[: len(forward)])
        reverse_floor = sum(prices[len(forward) :])
        combined = forward_floor + reverse_floor
        cases[name] = {
            "outcome": "conditional_lower_bound",
            "forward": forward_floor,
            "reverse": reverse_floor,
            "combined": combined,
            "excludes": combined > allowance,
        }

    members = [
        {**item.record(), "mixed_lower_bound": cost[0]} for item, cost in zip(actual, costs, strict=True)
    ]
    return {
        "outcome": "conditional_lower_bound",
        "achieved_candidate": False,
        "forward": members[: len(forward)],
        "reverse": members[len(forward) :],
        "allowance": str(allowance),
        "cases": cases,
    }


@dataclass(frozen=True)
class WorkspaceAllocation:
    name: str
    high: tuple[int, ...]
    low: tuple[int, ...]
    unused: tuple[int, ...]
    width: int = WIDTH


def workspace_allocations(
    active: Sequence[int], clean_words: Sequence[int]
) -> tuple[WorkspaceAllocation, ...]:
    """Plan identical 128-wire allocation opportunities for each proven word map."""
    pool = (*EXTERNAL, *sorted(clean_words))
    require_wire_partition(
        {"address": tuple(range(12)), "active": tuple(active), "scratch": pool},
        WIDTH,
    )
    return tuple(
        WorkspaceAllocation(
            f"high-{high}-low-{low}", pool[:high], pool[high : high + low], pool[high + low :]
        )
        for high, low in WORKSPACE_VARIANTS
        if high + low <= len(pool)
    )
