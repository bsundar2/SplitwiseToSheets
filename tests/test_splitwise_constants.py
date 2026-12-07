from src.constants.splitwise import parent_category_for


def test_parent_is_found_by_id_even_for_a_shared_name():
    # Two different "Other" subcategories, told apart by their ids
    assert parent_category_for(category_id=5, name="Electricity") == "Utilities"
    others = {parent_category_for(category_id=i, name="Other") for i in range(1, 100)}
    assert {"Utilities", "Home", "Life"} <= others


def test_parent_by_name_only_when_unambiguous():
    assert parent_category_for(name="Dining out") == "Food and drink"
    assert parent_category_for(name="Other") is None
    assert parent_category_for(name="No such category") is None
    assert parent_category_for() is None
