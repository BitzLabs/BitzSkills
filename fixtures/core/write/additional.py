"""適合fixture仕様 §1.3 の追加ケースを静的監査と CLI 実行で共有する。"""
from write import base_cases, save_cases

GROUPS = (
    (base_cases, ("WRITE-017", "WRITE-018", "WRITE-019")),
    (save_cases, ("WRITE-020", "WRITE-021")),
)


def validate():
    errors = []
    for module, required in GROUPS:
        if not isinstance(module.CASES, dict) or set(module.CASES) != set(required):
            errors.append(f"{module.__name__}: 必須の ID と一致しません（{', '.join(required)}）")
            continue
        errors.extend(module.validate())
    return errors


def cases():
    for module, _ in GROUPS:
        if isinstance(module.CASES, dict):
            for identifier in module.CASES:
                yield identifier, module.run_case
