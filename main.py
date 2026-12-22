import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction


@dataclass(frozen=True)
class Clue:
    name: str
    factors: tuple[Fraction, ...]


def number(text: str) -> Fraction:
    try:
        value = Decimal(text.strip())
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError("нужно число с точкой в дробной части") from error
    if not value.is_finite() or not 0 <= value <= 1_000_000 or value.as_tuple().exponent < -6:
        raise argparse.ArgumentTypeError("допустимо от 0 до 1000000 и до шести знаков после точки")
    return Fraction(value) if value else Fraction(0)


def hypothesis(text: str) -> tuple[str, Fraction]:
    label, separator, raw = text.partition("=")
    if not separator or not label.strip():
        raise argparse.ArgumentTypeError("формат версии — имя=начальный вес")
    weight = number(raw)
    if weight == 0:
        raise argparse.ArgumentTypeError("начальный вес должен быть положительным")
    return label.strip(), weight


def clue(text: str) -> Clue:
    label, separator, raw = text.partition("=")
    if not separator or not label.strip():
        raise argparse.ArgumentTypeError("формат улики — имя=коэффициент,коэффициент,...")
    factors = tuple(number(item) for item in raw.split(","))
    return Clue(label.strip(), factors)


def normalize(weights: list[Fraction]) -> list[Fraction]:
    total = sum(weights, Fraction(0))
    if total == 0:
        raise ValueError("улики обнулили все версии, пересчёт невозможен")
    return [part / total for part in weights]


def percent(part: Fraction) -> str:
    value = (Decimal(part.numerator) * 100) / Decimal(part.denominator)
    return f"{value:.2f}%"


def main() -> int:
    parser = argparse.ArgumentParser(description="Тетрадь смерти — веса версий в вымышленном расследовании.")
    parser.add_argument("--prior", action="append", type=hypothesis, required=True, metavar="ИМЯ=ВЕС")
    parser.add_argument("--clue", action="append", type=clue, default=[], metavar="ИМЯ=К1,К2,...")
    args = parser.parse_args()
    labels = [name for name, _ in args.prior]
    if not 2 <= len(labels) <= 10 or len({label.casefold() for label in labels}) != len(labels):
        parser.error("укажите от 2 до 10 версий с разными именами")
    if len(args.clue) > 20:
        parser.error("допустимо до 20 улик")

    weights = [weight for _, weight in args.prior]
    before = normalize(weights)
    for evidence in args.clue:
        if len(evidence.factors) != len(weights):
            parser.error(f"у улики «{evidence.name}» должен быть один коэффициент на каждую версию")
        weights = [weight * factor for weight, factor in zip(weights, evidence.factors)]
    try:
        after = normalize(weights)
    except ValueError as error:
        parser.error(str(error))

    print("Версии расследования — начальная доля → доля после улик")
    for index in sorted(range(len(labels)), key=lambda index: -after[index]):
        print(f"{labels[index]} — {percent(before[index])} → {percent(after[index])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
