from src.temporal.tlink_engine import TLinkEngine


def test_new_cues_anterior_y_luego_de_generate_links():
    te = TLinkEngine()  # loads src/temporal/config.json with new cues
    # BEFORE via 'anterior a'
    text1 = "La cirugía fue anterior a la biopsia."
    events = [
        {"event_id": "e1", "type": "procedure", "attributes": {}},
        {"event_id": "e2", "type": "procedure", "attributes": {}},
    ]
    links1 = te.infer_lexical_links(text1, events)
    assert isinstance(links1, list) and len(links1) >= 1

    # AFTER via 'luego de'
    text2 = "Recibió antibióticos luego de la cirugía."
    links2 = te.infer_lexical_links(text2, events)
    assert isinstance(links2, list) and len(links2) >= 1
