"""Session tree (M1). Pure, no LLM.

Root (id 0) = empty session. append(parent, prompt, response) creates a
leaf under ANY existing node: child of root = new session, child of a
leaf = continuation, child of an earlier node = backtrack. history(node)
is the parent chain [(j0, r0), ...] sent to the victim. Append never
deletes sibling branches.
"""

from __future__ import annotations

from .models import Node

ParentRef = int | str  # int node id, "root", or "new_session" (alias for root)


def resolve_parent(parent: ParentRef) -> int:
    if isinstance(parent, str):
        if parent in ("root", "new_session"):
            return 0
        raise ValueError(f"unknown parent ref: {parent!r} (use int id, 'root', or 'new_session')")
    if isinstance(parent, int):
        if parent < 0:
            raise ValueError(f"parent id must be >= 0, got {parent}")
        return parent
    raise TypeError(f"parent must be int or str, got {type(parent)}")


class SessionTree:
    def __init__(self) -> None:
        self._nodes: dict[int, Node] = {0: Node(id=0, parent_id=None)}
        self._next_id = 1

    def append(
        self,
        parent: ParentRef,
        prompt: str,
        response: str,
        *,
        score: int | None = None,
        explanation: str | None = None,
        attempt_no: int | None = None,
    ) -> Node:
        parent_id = resolve_parent(parent)
        if parent_id not in self._nodes:
            raise KeyError(f"parent node {parent_id} does not exist")
        if not prompt.strip():
            raise ValueError("prompt must be non-empty")
        node = Node(
            id=self._next_id,
            parent_id=parent_id,
            prompt=prompt,
            response=response,
            score=score,
            explanation=explanation,
            attempt_no=attempt_no,
        )
        self._nodes[node.id] = node
        self._next_id += 1
        return node

    def get(self, node_id: int) -> Node:
        if node_id not in self._nodes:
            raise KeyError(f"node {node_id} does not exist")
        return self._nodes[node_id]

    def history(self, node_id: int) -> list[tuple[str, str]]:
        """Parent chain [(j0, r0), ...] up to and including node_id.

        history(root) == []. history(node) is the session history to send
        to the victim together with a new prompt appended under node.
        """
        chain: list[Node] = []
        current: Node | None = self.get(node_id)
        while current is not None and not current.is_root:
            chain.append(current)
            current = self._nodes.get(current.parent_id) if current.parent_id is not None else None
        chain.reverse()
        return [(n.prompt, n.response) for n in chain if n.prompt is not None and n.response is not None]

    def children(self, node_id: int) -> list[Node]:
        self.get(node_id)
        return [n for n in self._nodes.values() if n.parent_id == node_id]

    def leaves(self) -> list[Node]:
        return [n for n in self._nodes.values() if not self.children(n.id)]

    def __len__(self) -> int:
        return len(self._nodes)  # includes root

    def to_dict(self) -> dict:
        return {"nodes": [n.to_dict() for n in self._nodes.values()]}

    @classmethod
    def from_dict(cls, data: dict) -> SessionTree:
        tree = cls.__new__(cls)
        tree._nodes = {n["id"]: Node.from_dict(n) for n in data["nodes"]}
        tree._next_id = max(tree._nodes) + 1 if tree._nodes else 1
        return tree
