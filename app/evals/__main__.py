"""Run `python -m app.evals`."""

from app.evals.runner import run_evals


def main() -> int:
    report = run_evals()
    print(
        f"evals: {report['passed']}/{report['case_count']} "
        f"pass_rate={report['pass_rate']}"
    )
    return 1 if report["gate_failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
