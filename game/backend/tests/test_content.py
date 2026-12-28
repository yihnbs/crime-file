from app.content import load_content


def test_three_npcs_present():
    c = load_content()
    assert {"sua", "boss", "sunja"} <= set(c.characters)


def test_every_lie_contradicted_by_existing_clue():
    c = load_content()
    for ch in c.characters.values():
        fact_ids = {f["id"] for f in ch["facts"]}
        for lie in ch["lies"]:
            assert lie["contradicted_by"], lie["id"]
            for cid in lie["contradicted_by"]:
                assert cid in c.clues, (lie["id"], cid)
            assert lie["on_contradiction_reveals"] in fact_ids


def test_fact_keywords_nonempty_for_secrets():
    c = load_content()
    for ch in c.characters.values():
        for f in ch["facts"]:
            if f.get("secret"):
                assert f.get("keywords"), f["id"]


def test_docs_have_unique_ids_and_25_plus():
    c = load_content()
    ids = [d["id"] for d in c.docs]
    assert len(ids) == len(set(ids))
    assert len(ids) >= 25
    for d in c.docs:
        if d["clue"]:
            assert d["clue"] in c.clues


def test_objects_reference_existing_clues():
    c = load_content()
    for o in c.objects.values():
        if o["clue"]:
            assert o["clue"] in c.clues
