"""Compose the existing legacy controller with its maintained pending guard."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def legacy_forms_script(root=ROOT):
    root = Path(root)
    return (root / '_templates/enquiry-submission-guard.js').read_text() + '\n' + (root / '_templates/legacy-forms.js').read_text()
