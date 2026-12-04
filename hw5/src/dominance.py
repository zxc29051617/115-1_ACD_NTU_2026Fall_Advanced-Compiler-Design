from typing import Dict, Set

from cfg import CFG, BasicBlock


class DominatorTree:
    def __init__(self, cfg: CFG):
        self.cfg = cfg
        self.dom: Dict[BasicBlock, Set[BasicBlock]] = {}
        self.idom: Dict[BasicBlock, BasicBlock] = {}
        self.dom_frontiers: Dict[BasicBlock, Set[BasicBlock]] = {}
        self.compute_dominators()
        self.compute_idom()
        self.compute_dominance_frontiers()

    def compute_dominators(self):
        blocks = self.cfg.get_blocks()
        entry = self.cfg.entry_block
        self.dom = {block: set(blocks) for block in blocks}
        self.dom[entry] = {entry}

        changed = True
        while changed:
            changed = False
            for block in blocks[1:]:
                common = set.intersection(
                    *(self.dom[pred] for pred in block.predecessors)
                )
                updated = common | {block}
                if updated != self.dom[block]:
                    self.dom[block] = updated
                    changed = True

    def compute_idom(self):
        for block, dominators in self.dom.items():
            strict_dominators = dominators - {block}
            if strict_dominators:
                self.idom[block] = max(strict_dominators,
                                       key=lambda parent: len(self.dom[parent]))

    def compute_dominance_frontiers(self):
        self.dom_frontiers = {block: set() for block in self.dom}
        for block, parent in self.idom.items():
            if len(block.predecessors) < 2:
                continue
            for predecessor in block.predecessors:
                runner = predecessor
                while runner is not parent:
                    self.dom_frontiers[runner].add(block)
                    runner = self.idom[runner]
