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
        """
        Computes the dominators for each basic block.
        """
        entry = self.cfg.entry_block
        blocks = self.cfg.get_blocks()
        all_blocks = set(blocks)
        self.dom = {block: all_blocks.copy() for block in blocks}
        self.dom[entry] = {entry}

        changed = True
        while changed:
            changed = False
            for block in blocks:
                if block is entry:
                    continue
                dominators = set.intersection(*(self.dom[pred] for pred in block.predecessors))
                dominators.add(block)
                if dominators != self.dom[block]:
                    self.dom[block] = dominators
                    changed = True

    def compute_idom(self):
        """
        Computes the immediate dominator for each basic block.
        """
        # The strict dominators form a chain. Its deepest member is the parent.
        self.idom = {
            block: max(dominators - {block}, key=lambda parent: len(self.dom[parent]))
            for block, dominators in self.dom.items()
            if block is not self.cfg.entry_block
        }

    def compute_dominance_frontiers(self):
        """
        Computes the dominance frontiers for each basic block.
        """
        self.dom_frontiers = {block: set() for block in self.cfg.get_blocks()}
        for block in self.cfg.get_blocks():
            if len(block.predecessors) < 2:
                continue
            parent = self.idom[block]
            for runner in block.predecessors:
                while runner is not parent:
                    self.dom_frontiers[runner].add(block)
                    runner = self.idom[runner]
