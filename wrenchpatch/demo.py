"""Generate a portable HTML file. All numerical analysis happens in Python."""

import json
from fractions import Fraction
from pathlib import Path

from .geometry import torque
from .scan import scan

_HERE = Path(__file__).resolve().parent
_CASES = {
    "left": "左区辨识", "right": "右区辨识", "gap": "间隙孤点", "flat": "平行板面的力",
    "impossible": "约束矛盾", "fraction": "分数坐标", "late": "较粗档才可行", "zero": "零力零力矩",
}


def _summary(result: dict) -> str:
    maximum = result["max_ok_nmm"]
    first = result["first_conflict_nmm"]
    best = f"候选中最大可用半宽 {maximum} N·mm" if maximum is not None else "候选中没有可用档"
    conflict = f"{first} N·mm 起两区均可" if first is not None else "候选档内未出现两区冲突"
    return f"{best}，{conflict}"


def _checks(data: dict, result: dict) -> dict:
    """Keep derived moment checks separate from the exact scan JSON contract."""
    checks = {}
    for side, point in (result["witnesses_mm"] or {}).items():
        predicted = torque(tuple(map(Fraction, point)), data["force_n"])
        errors = [abs(t - measured) for t, measured in zip(predicted, data["torque_nmm"])]
        checks[side] = {
            "predicted_nmm": list(map(str, predicted)),
            "errors_nmm": list(map(str, errors)),
        }
    return checks


def _inline(data: dict) -> str:
    return json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")


def generate(out: Path) -> None:
    """Embed the eight repository examples, their full results and exact checks."""
    examples = {name: _HERE.parent / "examples" / f"{name}.json" for name in _CASES}
    template_path = _HERE / "template.html"
    cases = {}
    checks = {}
    options = []
    for i, (name, label) in enumerate(_CASES.items(), 1):
        path = examples[name]
        data = json.loads(path.read_text(encoding="utf-8"))
        result = scan(data)
        cases[name] = {"input": data, "result": result}
        checks[name] = _checks(data, result)
        options.append(f'<option value="{name}" data-summary="{_summary(result)}">'
                       f'{i:02}　{label} · {name}</option>')

    template = template_path.read_text(encoding="utf-8")
    template = template.replace("{{OPTIONS}}", "\n".join(options))
    html = template.replace("{{CASES}}", _inline(cases)).replace("{{CHECKS}}", _inline(checks))
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and any(out.samefile(src) for src in (template_path, *examples.values())):
        raise ValueError("demo output would overwrite an input file")
    out.write_text(html, encoding="utf-8", newline="\n")
