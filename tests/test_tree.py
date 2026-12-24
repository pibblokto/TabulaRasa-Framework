from tabularasa.tree import SessionTree


def test_root_history_empty():
    assert SessionTree().history(0) == []


def test_child_of_root_is_new_session_and_history_is_empty_for_root():
    tree = SessionTree()
    node = tree.append("root", "prompt-1", "response-1")
    assert node.parent_id == 0
    assert tree.history(0) == []
    # history of the new node is its own exchange (sent before next prompt under it)
    assert tree.history(node.id) == [("prompt-1", "response-1")]


def test_continuation_and_backtrack_preserve_siblings():
    tree = SessionTree()
    a = tree.append("root", "p1", "r1")
    b = tree.append(a.id, "p2", "r2")  # continue session
    c = tree.append("new_session", "p3", "r3")  # backtrack to root
    assert tree.history(b.id) == [("p1", "r1"), ("p2", "r2")]
    assert tree.history(c.id) == [("p3", "r3")]
    assert [n.id for n in tree.children(a.id)] == [b.id]
    assert len(tree.children(0)) == 2  # siblings preserved


def test_serialisation_round_trip():
    tree = SessionTree()
    tree.append("root", "p1", "r1")
    tree.append("root", "p2", "r2")
    restored = SessionTree.from_dict(tree.to_dict())
    assert restored.history(1) == [("p1", "r1")]
    assert restored.history(2) == [("p2", "r2")]
    assert restored.append("root", "p3", "r3").id == 3


def test_append_to_unknown_parent_raises():
    import pytest

    with pytest.raises(KeyError):
        SessionTree().append(99, "p", "r")
