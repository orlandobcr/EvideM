from src.temporal.tlink_engine import TLinkEngine


def test_lexical_tlinks_include_confidence():
    te = TLinkEngine()
    text = "Se realizó cirugía antes de la biopsia el 12/03/2023."
    # minimal event dicts similar to pipeline shape
    events = [
        {"event_id": "e1", "type": "procedure", "attributes": {"performed_on": "2023-03-12"}},
        {"event_id": "e2", "type": "procedure", "attributes": {"performed_on": "2023-03-12"}},
    ]
    links = te.infer_lexical_links(text, events)
    assert isinstance(links, list) and len(links) >= 1
    assert all(isinstance(l.get("confidence"), float) for l in links)
    assert all(0.0 <= l.get("confidence") <= 1.0 for l in links)


def test_extended_cues_luego_de_and_anterior_a():
    te = TLinkEngine()
    text = "Control posterior a cirugía; luego de la biopsia se indicó manejo; evento anterior a alta."
    events = [
        {"event_id": "e1", "type": "procedure", "attributes": {"performed_on": "2023-03-12"}},
        {"event_id": "e2", "type": "procedure", "attributes": {"performed_on": "2023-03-12"}},
    ]
    links = te.infer_lexical_links(text, events)
    # Expect at least one AFTER and one BEFORE and one OVERLAP/other may appear depending on positions
    assert isinstance(links, list)
    assert len(links) >= 1
