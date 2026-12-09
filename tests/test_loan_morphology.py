import pytest

from src.corrector import Corrector
from src.morphology import loan_case


@pytest.mark.parametrize(("stem", "typo", "corrected", "case"), [
    ("барабан", "барабаннын", "барабанның", "genitive"),
    ("компьютер", "компьютердын", "компьютердің", "genitive"),
    ("клуб", "клубдың", "клубтың", "genitive"),
    ("группа", "группадын", "группаның", "genitive"),
    ("подарок", "подарокка", "подарокқа", "dative"),
    ("банк", "банкқа", "банкке", "dative"),
    ("завод", "заводға", "заводқа", "dative"),
    ("медаль", "медальге", "медальға", "dative"),
])
def test_loan_case_agreement(stem, typo, corrected, case):
    analysis = loan_case(typo, {stem: 1})
    assert (analysis.form, analysis.case) == (corrected, case)
    assert loan_case(corrected, {stem: 1}).form == corrected
    assert loan_case(typo, {}) is None


def test_model_generates_missing_form_and_preserves_case():
    rows = [{"text": "Подарок и барабан.", "lang": "ru"}]
    before = Corrector(rows, loan_morphology=False)
    after = Corrector(rows)
    assert "подарокқа" not in after.frequency
    assert before.correct("Подарокка!")["text"] != "Подарокқа!"
    result = after.correct("Подарокка!")
    assert result["text"] == "Подарокқа!"
    assert result["suggestions"][0]["alternatives"][0]["language"] == "mixed"
    assert result["suggestions"][0]["reason"] == "Kazakh dative ending on a Russian stem"
    assert after.correct("Подарокқа!")["suggestions"] == []
    assert after.correct("ПОДАРОККА!")["suggestions"] == []
    assert after.correct("https://example.org/подарокка")["suggestions"] == []


def test_keeps_attested_full_russian_word_and_declines_complex_stems():
    engine = Corrector([{"text": "Чат чатка, факт, подъезд, фестиваль.", "lang": "ru"}])
    assert engine.correct("чатка")["suggestions"] == []
    assert loan_case("фактка", engine.languages["ru"]) is None
    assert loan_case("подъездга", engine.languages["ru"]) is None
    assert loan_case("фестивальға", engine.languages["ru"]).form == "фестивальға"
