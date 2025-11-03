from src.temporal.tlink_engine import TLinkEngine


def test_tlink_custom_config_after_cue_switches_behavior():
    text = "Procedimiento B ulterior a Procedimiento A."
    events = [
        {"event_id": "A", "attributes": {"test_span": [0, 14]}},
        {"event_id": "B", "attributes": {"test_span": [15, 28]}},
    ]

    # Default engine likely does not include 'ulterior a' as AFTER cue
    default_engine = TLinkEngine()
    links_default = default_engine.infer_lexical_links(text, events)
    assert not any(l["rel"] == "AFTER" for l in links_default)

    # Custom config with new AFTER cue
    custom = {"after_cues": ["ulterior a"], "before_cues": [], "overlap_cues": []}
    custom_engine = TLinkEngine(config=custom)
    links_custom = custom_engine.infer_lexical_links(text, events)
    assert any(l["rel"] == "AFTER" and l["source_event_id"] == "B" and l["target_event_id"] == "A" for l in links_custom)
