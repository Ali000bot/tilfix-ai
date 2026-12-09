from pathlib import Path

import pytest

from src.candidate_generator import CandidateGenerator, distances
from src.corrector import Corrector
from src.language_detector import detect
from src.tokenizer import tokenize


@pytest.fixture(scope="module")
def engine():
    rows = [{"text": "Мен бүгін файлды жіберемін. Потом митинг.", "lang": "kk"}]
    return Corrector(rows, names={"айгерім"})


def test_spans_with_emoji_and_punctuation():
    text = "⭐ Салем, Zoom-ға! https://example.org @qa x2"
    tokens = tokenize(text)
    assert all(text[token.start:token.end] == token.text for token in tokens)
    assert [token.text for token in tokens if token.protected] == ["https://example.org", "@qa", "x2"]


@pytest.mark.parametrize("model", ["baseline", "frequency", "character", "context"])
def test_correction_spans_never_change_special_tokens(engine, model):
    text = "Салем,  Айгерім! Zoom-ға, `data.raw` 👍 https://example.org."
    result = engine.correct(text, model)
    assert result["text"].endswith("  Айгерім! Zoom-ға, `data.raw` 👍 https://example.org.")
    assert result["suggestions"][0]["original"] == "Салем"
    assert not any(s["original"] == "Айгерім" for s in result["suggestions"])


def test_source_case_and_alternatives(engine):
    payload = engine.correct("Салем!", "context")
    assert payload["suggestions"][0]["alternatives"][0]["text"] == "Сәлем"
    assert payload["suggestions"][0]["reason"] == "Kazakh letter restoration"


def test_spell_preserves_word_order_and_valid_text(engine):
    text = "Мен бүгін файлды жіберемін. Потом митинг."
    assert engine.correct(text)["text"] == text
    assert detect("бүгін", engine.languages) == "kk"
    assert detect("zoom-ға", engine.languages) == "mixed"


def test_transposition_vs_levenshtein():
    assert distances("сәлме", "сәлем") == (2, 1)
    assert "сәлем" in CandidateGenerator(["сәлем"]).candidates("сәлме")


def test_exact_fold_beyond_two_changes():
    assert CandidateGenerator(["жіберші"]).candidates("жиберши") == ("жіберші",)


def test_reload_trained_state(engine, tmp_path):
    path = tmp_path / "model.json.gz"
    engine.save(path)
    reloaded = Corrector.load(path)
    assert reloaded.correct("Мен бугин!", "context") == engine.correct("Мен бугин!", "context")


def test_bundled_model_and_api():
    from fastapi.testclient import TestClient
    from backend.main import app

    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        assert client.get("/api/metrics").json()["synthetic_examples"] >= 500
        result = client.post("/api/correct", json={"model": "context", "text": "Ертен митинг."})
        assert result.status_code == 200
        assert any(s["original"] == "Ертен" for s in result.json()["suggestions"])
        ending = client.post("/api/correct", json={"text": "Бүгін банкқа барамын."}).json()
        assert ending["text"] == "Бүгін банкке барамын."
        assert "dative ending" in ending["suggestions"][0]["reason"]
        if Path("results/loan_morphology_comparison.json").is_file():
            comparison = client.get("/api/metrics").json()["loan_morphology"]
            assert comparison["before"]["natural_krcs"]["n"] == comparison["after"]["natural_krcs"]["n"]
        assert client.post("/api/correct", json={"model": "bad", "text": "мәтін"}).status_code == 422
        assert client.post("/api/correct", json={"text": "а" * 3501}).status_code == 422
        if Path("frontend/dist").exists():
            assert '<div id="root"></div>' in client.get("/").text
