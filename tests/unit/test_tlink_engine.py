from src.temporal.tlink_engine import TLinkEngine


def test_infer_lab_links_order_before_result():
    tlink = TLinkEngine()
    text = "Resultados: Glucosa 6.7 mmol/L."
    events = [
        {"event_id": "e1", "attributes": {"test_name": "glucosa", "test_span": [10, 17]}},  # order (no value)
        {"event_id": "e2", "attributes": {"test_name": "glucosa", "test_span": [10, 17], "value_std": 6.7}},  # result
    ]
    links = tlink.infer_lab_links(text, events)
    assert any(l["rel"] == "BEFORE" and l["source_event_id"] == "e1" and l["target_event_id"] == "e2" for l in links)


def test_infer_lexical_links_before():
    tlink = TLinkEngine()
    text = "Glucosa 6.7 mmol/L antes de Hemoglobina 14.5 g/dL."
    events = [
        {"event_id": "g", "attributes": {"test_span": [0, 7]}},
        {"event_id": "h", "attributes": {"test_span": [28, 38]}},
    ]
    links = tlink.infer_lexical_links(text, events)
    assert any(l["rel"] == "BEFORE" and l["source_event_id"] == "g" and l["target_event_id"] == "h" for l in links)


def test_infer_lexical_links_after():
    tlink = TLinkEngine()
    text = "Hemoglobina 14.5 g/dL después de Glucosa 6.7 mmol/L."
    events = [
        {"event_id": "h", "attributes": {"test_span": [0, 10]}},
        {"event_id": "g", "attributes": {"test_span": [33, 40]}},
    ]
    links = tlink.infer_lexical_links(text, events)
    assert any(l["rel"] == "AFTER" and l["source_event_id"] == "g" and l["target_event_id"] == "h" for l in links)


def test_infer_lexical_links_overlap():
    tlink = TLinkEngine()
    text = "Glucosa 6.7 mmol/L durante Hemoglobina 14.5 g/dL."
    events = [
        {"event_id": "g", "attributes": {"test_span": [0, 7]}},
        {"event_id": "h", "attributes": {"test_span": [30, 40]}},
    ]
    links = tlink.infer_lexical_links(text, events)
    assert any(l["rel"] == "OVERLAP" and l["source_event_id"] == "g" and l["target_event_id"] == "h" for l in links)
